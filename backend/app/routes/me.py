from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth import get_current_user
from ..database import get_db
from ..models import Organization, User, UserProfile
from ..services import orgs as org_service

router = APIRouter()


class OnboardingPayload(BaseModel):
    learning_style: str = Field(pattern="^(visual|reading|hands_on|mixed)$")
    time_availability: str = Field(pattern="^(under_30|30_to_60|over_60)$")
    motivation: str = Field(pattern="^(career_switch|upskilling|curiosity|interview_prep)$")
    tech_background: str = Field(pattern="^(none|some_scripting|professional_dev|data_adjacent)$")
    tone_preference: str = Field(pattern="^(playful|professional|neutral)$")
    role_title: str | None = None
    industry: str | None = None
    daily_tools: str | None = None
    years_experience: str | None = None
    raw_answers: dict = Field(default_factory=dict)
    display_name: str | None = None


PROFILE_FIELDS = (
    "learning_style",
    "time_availability",
    "motivation",
    "tech_background",
    "tone_preference",
    "role_title",
    "industry",
    "daily_tools",
    "years_experience",
)


def _profile_dict(profile: UserProfile | None) -> dict | None:
    if profile is None:
        return None
    return {k: getattr(profile, k) for k in PROFILE_FIELDS}


@router.get("/me")
async def get_me(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    profile = (
        await db.execute(select(UserProfile).where(UserProfile.user_id == user.id))
    ).scalar_one_or_none()
    mem = await org_service.primary_membership(db, user.id)
    org_payload = None
    membership_payload = None
    if mem:
        org = await db.get(Organization, mem.organization_id)
        if org:
            seat_count = await org_service.active_seat_count(db, org.id)
            org_payload = org_service.org_dict(org, seat_count=seat_count)
            membership_payload = {
                "role": mem.role,
                "organization_id": mem.organization_id,
            }
    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "is_admin": user.is_admin,
        "email_verified": user.email_verified,
        "onboarded": profile is not None,
        "profile": _profile_dict(profile),
        "organization": org_payload,
        "membership": membership_payload,
    }


@router.post("/onboarding")
async def save_onboarding(
    payload: OnboardingPayload,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    profile = (
        await db.execute(select(UserProfile).where(UserProfile.user_id == user.id))
    ).scalar_one_or_none()
    values = {k: getattr(payload, k) for k in PROFILE_FIELDS}
    if profile is None:
        profile = UserProfile(
            user_id=user.id,
            **values,
            raw_onboarding_answers=payload.raw_answers,
        )
        db.add(profile)
    else:
        for k, v in values.items():
            setattr(profile, k, v)
        profile.raw_onboarding_answers = payload.raw_answers
    if payload.display_name:
        user.display_name = payload.display_name
    await db.commit()
    return {"ok": True, "profile": _profile_dict(profile)}
