"""Contact-form helpers (no live DB or Resend)."""

import pytest
from pydantic import ValidationError

from app.routes.contact import ContactPayload
from app.services.contact import allow_submission, is_honeypot, reset_limits


def test_honeypot_ignores_blank():
    assert is_honeypot("") is False
    assert is_honeypot("   ") is False
    assert is_honeypot("https://spam.example") is True


def test_rate_limit_per_client():
    reset_limits()
    for _ in range(5):
        assert allow_submission("203.0.113.8", now=1_000) is True
    assert allow_submission("203.0.113.8", now=1_000) is False
    assert allow_submission("203.0.113.9", now=1_000) is True
    assert allow_submission("203.0.113.8", now=1_000 + 3601) is True


def test_payload_normalizes_email():
    payload = ContactPayload(
        name="Ada Lovelace",
        email="  Ada@Example.com ",
        company="Analytical Engines",
        team_size="21-50",
        message="We need a diagnostic for the data platform team.",
    )
    assert payload.email == "ada@example.com"


def test_payload_rejects_bad_email_and_team_size():
    with pytest.raises(ValidationError):
        ContactPayload(
            name="Ada",
            email="not-an-email",
            company="Analytical Engines",
            message="We need a diagnostic for the data platform team.",
        )
    with pytest.raises(ValidationError):
        ContactPayload(
            name="Ada",
            email="ada@example.com",
            company="Analytical Engines",
            team_size="huge",
            message="We need a diagnostic for the data platform team.",
        )
