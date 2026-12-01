"""Organization membership, seats, and company topic cloning."""

from __future__ import annotations

import re
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..models import (
    ConceptEdge,
    ConceptNode,
    DiagnosticQuestion,
    OrgInvite,
    OrgMembership,
    Organization,
    Topic,
    User,
    new_id,
    utcnow,
)

MANAGER_ROLES = frozenset({"owner", "manager"})
ACTIVE_STATUSES = frozenset({"active", "trialing"})
SOFT_LOCK_STATUSES = frozenset({"past_due", "canceled", "incomplete"})


def slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "org"
    return base[:60]


async def unique_slug(db: AsyncSession, name: str) -> str:
    base = slugify(name)
    candidate = base
    n = 1
    while (
        await db.execute(select(Organization.id).where(Organization.slug == candidate))
    ).scalar_one_or_none():
        n += 1
        candidate = f"{base}-{n}"
    return candidate


async def active_seat_count(db: AsyncSession, org_id: str) -> int:
    return int(
        (
            await db.execute(
                select(func.count())
                .select_from(OrgMembership)
                .where(
                    OrgMembership.organization_id == org_id,
                    OrgMembership.status == "active",
                )
            )
        ).scalar_one()
    )


async def get_membership(
    db: AsyncSession, user_id: str, org_id: str
) -> OrgMembership | None:
    return (
        await db.execute(
            select(OrgMembership).where(
                OrgMembership.user_id == user_id,
                OrgMembership.organization_id == org_id,
                OrgMembership.status == "active",
            )
        )
    ).scalar_one_or_none()


async def primary_membership(db: AsyncSession, user_id: str) -> OrgMembership | None:
    """First active membership (users typically belong to one org in v1)."""
    return (
        await db.execute(
            select(OrgMembership)
            .where(OrgMembership.user_id == user_id, OrgMembership.status == "active")
            .order_by(OrgMembership.created_at.asc())
            .limit(1)
        )
    ).scalar_one_or_none()


async def require_membership(
    db: AsyncSession, user: User, org_id: str, *, manager: bool = False
) -> tuple[Organization, OrgMembership]:
    org = await db.get(Organization, org_id)
    if org is None:
        raise HTTPException(404, "Organization not found")
    membership = await get_membership(db, user.id, org_id)
    if membership is None and not user.is_admin:
        raise HTTPException(403, "Not a member of this organization")
    if manager and membership and membership.role not in MANAGER_ROLES and not user.is_admin:
        raise HTTPException(403, "Manager access required")
    if membership is None and user.is_admin:
        # Synthetic membership view for platform admins
        membership = OrgMembership(
            user_id=user.id,
            organization_id=org_id,
            role="owner",
            status="active",
        )
    assert membership is not None
    return org, membership


def org_dict(org: Organization, *, seat_count: int | None = None) -> dict:
    return {
        "id": org.id,
        "name": org.name,
        "slug": org.slug,
        "plan_tier": org.plan_tier,
        "seat_limit": org.seat_limit,
        "subscription_status": org.subscription_status,
        "seat_count": seat_count,
        "billing_locked": org.subscription_status in SOFT_LOCK_STATUSES,
        "has_manager_features": org.plan_tier in ("business", "trial")
        or org.subscription_status == "trialing",
        "created_at": org.created_at.isoformat() if org.created_at else None,
    }


async def create_organization(
    db: AsyncSession, user: User, name: str, *, plan_tier: str = "trial"
) -> Organization:
    existing = await primary_membership(db, user.id)
    if existing:
        raise HTTPException(400, "You already belong to an organization")
    org = Organization(
        name=name.strip(),
        slug=await unique_slug(db, name),
        plan_tier=plan_tier,
        seat_limit=settings.default_seat_limit,
        subscription_status="trialing",
    )
    db.add(org)
    await db.flush()
    db.add(
        OrgMembership(
            user_id=user.id,
            organization_id=org.id,
            role="owner",
            status="active",
        )
    )
    await db.commit()
    await db.refresh(org)
    return org


async def assert_seat_available(db: AsyncSession, org: Organization) -> None:
    count = await active_seat_count(db, org.id)
    if count >= org.seat_limit:
        raise HTTPException(
            402,
            f"Seat limit reached ({org.seat_limit}). Upgrade seats in billing.",
        )


async def create_invite(
    db: AsyncSession,
    org: Organization,
    *,
    email: str,
    role: str,
    invited_by: User,
) -> OrgInvite:
    if role not in ("manager", "learner"):
        raise HTTPException(422, "Role must be manager or learner")
    email_l = email.strip().lower()
    await assert_seat_available(db, org)
    existing_user = (
        await db.execute(select(User).where(User.email == email_l))
    ).scalar_one_or_none()
    if existing_user:
        mem = await get_membership(db, existing_user.id, org.id)
        if mem:
            raise HTTPException(400, "User is already a member")
    pending = (
        await db.execute(
            select(OrgInvite).where(
                OrgInvite.organization_id == org.id,
                OrgInvite.email == email_l,
                OrgInvite.status == "pending",
            )
        )
    ).scalar_one_or_none()
    if pending:
        return pending
    invite = OrgInvite(
        organization_id=org.id,
        email=email_l,
        role=role,
        token=new_id() + new_id()[:16],
        invited_by_user_id=invited_by.id,
        expires_at=utcnow() + timedelta(days=14),
    )
    db.add(invite)
    await db.commit()
    await db.refresh(invite)
    return invite


async def accept_invite(db: AsyncSession, user: User, token: str) -> Organization:
    invite = (
        await db.execute(select(OrgInvite).where(OrgInvite.token == token))
    ).scalar_one_or_none()
    if invite is None or invite.status != "pending":
        raise HTTPException(404, "Invite not found")
    if invite.expires_at and invite.expires_at < utcnow():
        raise HTTPException(410, "Invite expired")
    if user.email.lower() != invite.email.lower():
        raise HTTPException(403, "Invite email does not match your account")
    org = await db.get(Organization, invite.organization_id)
    if org is None:
        raise HTTPException(404, "Organization not found")
    existing = await primary_membership(db, user.id)
    if existing and existing.organization_id != org.id:
        raise HTTPException(400, "You already belong to another organization")
    mem = await get_membership(db, user.id, org.id)
    if mem is None:
        await assert_seat_available(db, org)
        db.add(
            OrgMembership(
                user_id=user.id,
                organization_id=org.id,
                role=invite.role,
                status="active",
            )
        )
    invite.status = "accepted"
    await db.commit()
    await db.refresh(org)
    return org


def assert_generation_allowed(org: Organization | None) -> None:
    if org is None:
        return
    if org.subscription_status in SOFT_LOCK_STATUSES:
        raise HTTPException(
            402,
            "Organization billing is past due. Managers can update billing to resume generation.",
        )


async def clone_topic_for_org(
    db: AsyncSession,
    *,
    source_topic_id: str,
    org: Organization,
    name: str | None = None,
    created_by: User,
) -> Topic:
    source = await db.get(Topic, source_topic_id)
    if source is None or not source.is_active:
        raise HTTPException(404, "Source topic not found")
    if source.organization_id is not None:
        raise HTTPException(400, "Can only clone platform (global) topics")

    topic = Topic(
        category_id=source.category_id,
        name=name or f"{source.name} ({org.name})",
        description=source.description,
        is_active=True,
        created_by_admin_id=created_by.id,
        organization_id=org.id,
        cloned_from_topic_id=source.id,
    )
    db.add(topic)
    await db.flush()

    nodes = (
        await db.execute(select(ConceptNode).where(ConceptNode.topic_id == source.id))
    ).scalars().all()
    id_map: dict[str, str] = {}
    for n in nodes:
        new_nid = new_id()
        id_map[n.id] = new_nid
        db.add(
            ConceptNode(
                id=new_nid,
                topic_id=topic.id,
                title=n.title,
                learning_objective=n.learning_objective,
                difficulty_tag=n.difficulty_tag,
                bloom_level=n.bloom_level,
                estimated_duration_mins=n.estimated_duration_mins,
                is_root=n.is_root,
            )
        )
    await db.flush()

    edges = (
        await db.execute(select(ConceptEdge).where(ConceptEdge.topic_id == source.id))
    ).scalars().all()
    for e in edges:
        if e.from_concept_id not in id_map or e.to_concept_id not in id_map:
            continue
        db.add(
            ConceptEdge(
                topic_id=topic.id,
                from_concept_id=id_map[e.from_concept_id],
                to_concept_id=id_map[e.to_concept_id],
                edge_type=e.edge_type,
            )
        )

    questions = (
        await db.execute(
            select(DiagnosticQuestion).where(DiagnosticQuestion.topic_id == source.id)
        )
    ).scalars().all()
    for q in questions:
        new_concept = id_map.get(q.concept_node_id)
        if not new_concept:
            continue
        db.add(
            DiagnosticQuestion(
                topic_id=topic.id,
                concept_node_id=new_concept,
                difficulty=q.difficulty,
                type=q.type,
                question_text=q.question_text,
                options=q.options,
                correct_option=q.correct_option,
                expected_concepts=q.expected_concepts,
            )
        )

    await db.commit()
    await db.refresh(topic)
    return topic


async def visible_topics_query(db: AsyncSession, user: User):
    """Platform topics + topics owned by the user's org."""
    mem = await primary_membership(db, user.id)
    if mem:
        return select(Topic).where(
            Topic.is_active.is_(True),
            or_(
                Topic.organization_id.is_(None),
                Topic.organization_id == mem.organization_id,
            ),
        )
    return select(Topic).where(
        Topic.is_active.is_(True),
        Topic.organization_id.is_(None),
    )
