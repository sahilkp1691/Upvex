"""Stripe Checkout, Customer Portal, and webhooks for per-seat Team/Business plans."""

from __future__ import annotations

import logging

import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth import get_current_user
from ..config import settings
from ..database import get_db
from ..models import Organization, User
from ..services import orgs as org_service

logger = logging.getLogger("upvex.billing")
router = APIRouter(prefix="/billing")

PLAN_TEAM = "team"
PLAN_BUSINESS = "business"


def _stripe():
    if not settings.stripe_secret_key:
        raise HTTPException(503, "Stripe is not configured")
    stripe.api_key = settings.stripe_secret_key
    return stripe


def _price_for_plan(plan: str) -> str:
    if plan == PLAN_TEAM:
        price = settings.stripe_price_team
    elif plan == PLAN_BUSINESS:
        price = settings.stripe_price_business
    else:
        raise HTTPException(422, "plan must be team or business")
    if not price:
        raise HTTPException(503, f"Stripe price for {plan} is not configured")
    return price


class CheckoutPayload(BaseModel):
    organization_id: str
    plan: str = Field(pattern="^(team|business)$")
    seats: int = Field(ge=5, le=500, default=5)


class PortalPayload(BaseModel):
    organization_id: str


@router.get("/plans")
async def list_plans():
    return {
        "plans": [
            {
                "id": PLAN_TEAM,
                "name": "Team",
                "price_per_seat_month": 79,
                "currency": "gbp",
                "features": [
                    "Diagnostics & personalized roadmaps",
                    "AI lessons",
                    "Org leaderboard",
                    "Seat management",
                ],
            },
            {
                "id": PLAN_BUSINESS,
                "name": "Business",
                "price_per_seat_month": 129,
                "currency": "gbp",
                "features": [
                    "Everything in Team",
                    "Manager gap heatmap",
                    "Company skill graph editor",
                    "CSV export",
                    "Priority generation",
                ],
            },
        ],
        "currency": "gbp",
        "minimum_seats": 5,
        "stripe_configured": bool(settings.stripe_secret_key),
    }


@router.post("/checkout")
async def create_checkout(
    payload: CheckoutPayload,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    s = _stripe()
    org, _ = await org_service.require_membership(
        db, user, payload.organization_id, manager=True
    )
    price_id = _price_for_plan(payload.plan)

    if not org.stripe_customer_id:
        customer = s.Customer.create(
            email=user.email,
            name=org.name,
            metadata={"organization_id": org.id},
        )
        org.stripe_customer_id = customer.id
        await db.commit()

    session = s.checkout.Session.create(
        mode="subscription",
        customer=org.stripe_customer_id,
        line_items=[{"price": price_id, "quantity": payload.seats}],
        success_url=settings.stripe_success_url,
        cancel_url=settings.stripe_cancel_url,
        metadata={
            "organization_id": org.id,
            "plan": payload.plan,
            "seats": str(payload.seats),
        },
        subscription_data={
            "metadata": {
                "organization_id": org.id,
                "plan": payload.plan,
            }
        },
        allow_promotion_codes=True,
    )
    return {"checkout_url": session.url, "session_id": session.id}


@router.post("/portal")
async def customer_portal(
    payload: PortalPayload,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    s = _stripe()
    org, _ = await org_service.require_membership(
        db, user, payload.organization_id, manager=True
    )
    if not org.stripe_customer_id:
        raise HTTPException(400, "No Stripe customer yet — start checkout first")
    portal = s.billing_portal.Session.create(
        customer=org.stripe_customer_id,
        return_url=f"{settings.public_app_url.rstrip('/')}/org/billing",
    )
    return {"portal_url": portal.url}


async def _apply_subscription(
    db: AsyncSession,
    org: Organization,
    *,
    plan: str | None,
    seats: int | None,
    status: str,
    subscription_id: str | None,
) -> None:
    if plan in (PLAN_TEAM, PLAN_BUSINESS):
        org.plan_tier = plan
    if seats is not None and seats >= 1:
        org.seat_limit = seats
    org.subscription_status = status
    if subscription_id:
        org.stripe_subscription_id = subscription_id
    await db.commit()


@router.post("/webhook")
async def stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    if not settings.stripe_secret_key:
        raise HTTPException(503, "Stripe is not configured")
    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")
    s = _stripe()
    try:
        if settings.stripe_webhook_secret:
            event = s.Webhook.construct_event(
                payload, sig, settings.stripe_webhook_secret
            )
        else:
            # Local/dev fallback — parse without verification
            import json

            event = stripe.Event.construct_from(json.loads(payload), s.api_key)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Webhook signature/parse error: %s", exc)
        raise HTTPException(400, f"Webhook error: {exc}") from exc

    etype = event["type"]
    data = event["data"]["object"]
    logger.info("Stripe webhook: %s", etype)

    if etype == "checkout.session.completed":
        org_id = (data.get("metadata") or {}).get("organization_id")
        plan = (data.get("metadata") or {}).get("plan")
        seats_raw = (data.get("metadata") or {}).get("seats")
        seats = int(seats_raw) if seats_raw else None
        if org_id:
            org = await db.get(Organization, org_id)
            if org:
                if data.get("customer") and not org.stripe_customer_id:
                    org.stripe_customer_id = data["customer"]
                await _apply_subscription(
                    db,
                    org,
                    plan=plan,
                    seats=seats,
                    status="active",
                    subscription_id=data.get("subscription"),
                )

    elif etype in (
        "customer.subscription.updated",
        "customer.subscription.created",
    ):
        meta = data.get("metadata") or {}
        org_id = meta.get("organization_id")
        org = None
        if org_id:
            org = await db.get(Organization, org_id)
        if org is None and data.get("customer"):
            org = (
                await db.execute(
                    select(Organization).where(
                        Organization.stripe_customer_id == data["customer"]
                    )
                )
            ).scalar_one_or_none()
        if org:
            qty = None
            items = (data.get("items") or {}).get("data") or []
            if items:
                qty = items[0].get("quantity")
            plan = meta.get("plan") or org.plan_tier
            status_map = {
                "active": "active",
                "trialing": "trialing",
                "past_due": "past_due",
                "canceled": "canceled",
                "unpaid": "past_due",
                "incomplete": "incomplete",
                "incomplete_expired": "canceled",
            }
            await _apply_subscription(
                db,
                org,
                plan=plan,
                seats=qty,
                status=status_map.get(data.get("status"), data.get("status") or "active"),
                subscription_id=data.get("id"),
            )

    elif etype == "customer.subscription.deleted":
        customer = data.get("customer")
        org = (
            await db.execute(
                select(Organization).where(Organization.stripe_customer_id == customer)
            )
        ).scalar_one_or_none()
        if org:
            await _apply_subscription(
                db,
                org,
                plan=org.plan_tier,
                seats=org.seat_limit,
                status="canceled",
                subscription_id=data.get("id"),
            )

    elif etype == "invoice.payment_failed":
        customer = data.get("customer")
        org = (
            await db.execute(
                select(Organization).where(Organization.stripe_customer_id == customer)
            )
        ).scalar_one_or_none()
        if org:
            org.subscription_status = "past_due"
            await db.commit()

    return {"received": True}
