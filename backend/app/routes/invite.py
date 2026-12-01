"""Public invite-gate helpers (no auth required for status/validate)."""

from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..config import settings

router = APIRouter()


class ValidateInvitePayload(BaseModel):
    code: str = Field(min_length=1)
    email: str | None = None


@router.get("/invite/status")
async def invite_status():
    return {
        "gate_enabled": settings.invite_gate_enabled,
        "message": (
            "This Upvex environment is invite-only for design partners."
            if settings.invite_gate_enabled
            else None
        ),
    }


@router.post("/invite/validate")
async def validate_invite(payload: ValidateInvitePayload):
    email_ok = bool(
        payload.email and payload.email.strip().lower() in settings.invite_allowlist_set
    )
    code_ok = payload.code.strip() in settings.invite_codes_set
    ok = email_ok or code_ok or not settings.invite_gate_enabled
    return {"ok": ok, "email_allowlisted": email_ok, "code_valid": code_ok}
