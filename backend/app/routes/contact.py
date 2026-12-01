"""Public contact form. No auth. Submissions are stored; email is best-effort."""

import re

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import ContactInquiry
from ..services.contact import allow_submission, is_honeypot, send_contact_email

router = APIRouter()

TEAM_SIZES = {"", "5-20", "21-50", "51-200", "200+"}
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ContactPayload(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    company: str = Field(min_length=2, max_length=200)
    team_size: str = ""
    message: str = Field(min_length=10, max_length=4000)
    website: str = Field(default="", max_length=200)  # honeypot; humans leave this empty

    @field_validator("name", "company", "message")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not _EMAIL.fullmatch(value):
            raise ValueError("Enter a valid email address")
        return value

    @field_validator("team_size")
    @classmethod
    def known_team_size(cls, value: str) -> str:
        value = value.strip()
        if value not in TEAM_SIZES:
            raise ValueError("Choose a team size")
        return value


def _client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()[:80] or "unknown"
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


@router.post("/contact")
async def submit_contact(
    payload: ContactPayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    # Same success shape as a real submit so bots cannot probe the honeypot.
    if is_honeypot(payload.website):
        return {"ok": True}

    if not allow_submission(_client_key(request)):
        raise HTTPException(status_code=429, detail="Too many messages. Please try again in an hour.")

    inquiry = ContactInquiry(
        name=payload.name,
        email=payload.email,
        company=payload.company,
        team_size=payload.team_size,
        message=payload.message,
    )
    db.add(inquiry)
    await db.commit()

    emailed = await send_contact_email(
        name=inquiry.name,
        email=inquiry.email,
        company=inquiry.company,
        team_size=inquiry.team_size,
        message=inquiry.message,
    )
    if emailed:
        inquiry.emailed = True
        await db.commit()
    return {"ok": True}
