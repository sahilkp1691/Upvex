"""Unit tests for org helpers (no live DB)."""

from app.services.orgs import slugify


def test_slugify_basic():
    assert slugify("Acme Data") == "acme-data"
    assert slugify("  Hello!!! World  ") == "hello-world"


def test_slugify_empty_fallback():
    assert slugify("@@@") == "org"
