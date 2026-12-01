"""Guided course interview, with no model and no database."""

from app.services.course_curator import proposal_from_brief, ready, step


def _until_outline(first: str) -> dict:
    state = step(None, first)
    state = step(state, state["suggestions"][0]["label"])
    state = step(state, state["suggestions"][0]["label"])
    state = step(state, "That's the bar")
    state = step(state, "Skip to an outline")
    return state


def test_phishing_course_centers_on_email_and_builds_an_outline():
    state = step(
        None,
        "Cybersecurity for automotive employees. Phishing links in email are the main risk.",
    )
    assert state["stage"] == "audience"
    assert "email" in state["message"].lower()
    assert any("email" in s["label"].lower() for s in state["suggestions"])

    state = _until_outline(
        "Cybersecurity for automotive employees. Phishing links in email are the main risk."
    )
    kept = [c for c in state["concepts"] if c["kept"]]
    titles = " ".join(c["title"].lower() for c in kept)
    assert state["stage"] == "outline"
    assert "link" in titles
    assert ready(state)[0] is True

    state = step(state, state["suggestions"][0]["label"])
    assert any(not c["kept"] or "payment" in c["title"].lower() for c in state["concepts"])

    proposal = proposal_from_brief(state)
    assert len(proposal["nodes"]) >= 4
    assert proposal["edges"]
    assert proposal["diagnostic_questions"]
    assert "automotive" in proposal["topic_name"].lower() or "phish" in proposal["topic_name"].lower() or "cyber" in proposal["topic_name"].lower()


def test_pricing_and_supply_do_not_share_an_audience():
    pricing = step(None, "How our commercial team should set a target price")
    supply = step(None, "Reorder decisions in Excel for supply-chain planners")
    assert "price" in pricing["message"].lower() or "pricing" in pricing["message"].lower()
    assert "reorder" in supply["message"].lower() or "sheet" in supply["message"].lower()
    assert pricing["suggestions"][0]["label"] != supply["suggestions"][0]["label"]


def test_supply_outline_is_about_the_reorder_not_excel_the_product():
    state = _until_outline("Reorder decisions in Excel for supply-chain planners")
    blob = " ".join(c["title"].lower() for c in state["concepts"] if c["kept"])
    assert "reorder" in blob
    assert ready(state)[0] is True
