"""Public contact-form helpers: rate limit and optional Resend notification."""

import logging
import time
from collections import defaultdict, deque

import httpx

from ..config import settings

logger = logging.getLogger("upvex.contact")

WINDOW_SECONDS = 3600
MAX_PER_WINDOW = 5
_hits: dict[str, deque] = defaultdict(deque)


def reset_limits() -> None:
    _hits.clear()


def allow_submission(key: str, *, now: float | None = None) -> bool:
    """True when this client is still under the hourly submission cap."""
    ts = time.time() if now is None else now
    bucket = _hits[key]
    while bucket and ts - bucket[0] > WINDOW_SECONDS:
        bucket.popleft()
    if len(bucket) >= MAX_PER_WINDOW:
        return False
    bucket.append(ts)
    return True


def is_honeypot(website: str) -> bool:
    return bool(website and website.strip())


async def send_contact_email(
    *,
    name: str,
    email: str,
    company: str,
    team_size: str,
    message: str,
) -> bool:
    """Send the inquiry to the inbox. Returns False when email is unconfigured or fails."""
    if not settings.resend_api_key or not settings.contact_to_email:
        return False
    body = (
        f"Name: {name}\n"
        f"Email: {email}\n"
        f"Company: {company}\n"
        f"Team size: {team_size or '—'}\n\n"
        f"{message}\n"
    )
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            res = await client.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {settings.resend_api_key}"},
                json={
                    "from": settings.contact_from_email,
                    "to": [settings.contact_to_email],
                    "reply_to": email,
                    "subject": f"Upvex contact — {company}",
                    "text": body,
                },
            )
        if res.status_code >= 400:
            logger.warning("Resend contact email failed: %s %s", res.status_code, res.text[:300])
            return False
        return True
    except Exception:
        logger.exception("Resend contact email error")
        return False
