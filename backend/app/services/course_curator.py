"""Guide a manager from a requirement to a curated course outline.

The interview has a fixed spine so it cannot wander: subject, who it is for,
what they must be able to do, the real situation, then an outline they can
edit. Documents are optional. A model is optional; the same spine runs
without one so a course can still be shaped offline.
"""

from __future__ import annotations

import copy
import json
import logging
import re

from ..config import settings
from ..generation import openrouter

logger = logging.getLogger("upvex.curator")

BAR = "that's the bar"
SITUATION_DONE = "that's the situation"
RETUNE = "retune the outline"

# Each pack is a domain the stub curator knows well enough to be specific.
# The model path is not limited to these; the stub is.
PACKS = (
    {
        "id": "security",
        "keys": ("cyber", "phish", "security", "email", "link", "inbox", "malware"),
        "audience": [
            "Everyone who opens supplier or customer email, not only IT",
            "People who receive invoices, shipping notices, or plant updates",
            "Office and plant staff who might click under time pressure",
        ],
        "outcomes": [
            "Stop and report a suspicious email instead of clicking",
            "Tell a real supplier request from a forged one",
            "Know what to do in the first minutes after a click",
        ],
        "moments": [
            "An email that looks like a supplier, with a link to view the invoice",
            "A shipment-delay message that asks them to log in",
            "A forwarded link in chat marked urgent from a manager",
        ],
        "concepts": [
            ("Why this company gets these emails", "Explain how invoice, supplier, and shipment mail is used against a company like theirs."),
            ("What the message wants", "Name whether the email is after a click, a login, or a payment change."),
            ("Sender versus the ask", "Compare who the message claims to be with what it wants done."),
            ("Links and attachments", "Treat the link or file as the risk, not the story around it."),
            ("Urgency and authority", "Recognize pressure — today, the CEO, a stopped line — as a tactic."),
            ("The safe way to do the task", "Finish the real task through the channel they already use, not the link."),
            ("Reporting the message", "Report it so the next person on the team is warned."),
            ("After a click", "Say what happened quickly. Hiding the click is the larger failure."),
        ],
        "extras": [
            ("Payment-detail changes", "Refuse an email that changes a bank account until it is confirmed on a known channel."),
        ],
    },
    {
        "id": "pricing",
        "keys": ("pric", "discount", "margin", "quote", "deal", "commercial"),
        "audience": [
            "Commercial managers who quote deals",
            "Sellers who are asked for a discount in the room",
            "Anyone who sets a price against a target, not only finance",
        ],
        "outcomes": [
            "Set a target price from cost, market, and the deal in front of them",
            "Treat a discount as a decision with a reason",
            "Walk away when the price cannot clear the floor",
        ],
        "moments": [
            "A customer asks for 15% off in the meeting",
            "A competitor price is mentioned and the room goes quiet",
            "A quarter-end deal where the target and the floor disagree",
        ],
        "concepts": [
            ("What the target price is for", "State the job of a target price: a decision, not a wish."),
            ("The floor under the price", "Separate cost and the lowest acceptable price from the number they hope for."),
            ("Reading the market signal", "Use a competitor price or a customer budget as evidence, not as an order."),
            ("The discount as a decision", "Give a discount only with what the company gets back."),
            ("Packaging the offer", "Change scope, term, or bundle before cutting the price."),
            ("When to hold or walk", "Say no when the deal cannot clear the floor."),
        ],
        "extras": [
            ("Writing the price down", "Record the reason for the price so the next deal does not start from a one-off exception."),
        ],
    },
    {
        "id": "supply",
        "keys": ("excel", "spreadsheet", "reorder", "supply", "inventory", "order", "stock", "warehouse"),
        "audience": [
            "Planners who raise and chase orders",
            "People who already live in a spreadsheet and need it to answer a stock question",
            "Supervisors who decide what to reorder this week",
        ],
        "outcomes": [
            "Build a sheet that shows what to reorder and why",
            "Use filters and a simple formula to answer a stock question",
            "Spot a coming stockout from lead time, not from an empty shelf",
        ],
        "moments": [
            "A weekly reorder where the sheet and the warehouse disagree",
            "A supplier lead time changes and the order quantity should change with it",
            "Someone asks which items will stock out before the next delivery",
        ],
        "concepts": [
            ("The table that matches the decision", "Lay out one row per item with the columns the reorder decision needs."),
            ("A question the filter can answer", "Filter the sheet to the items that need a decision this week."),
            ("The reorder point", "Calculate when to order from usage and lead time, not from habit."),
            ("Lead time and a buffer", "Show how a longer lead time changes the quantity, in the sheet."),
            ("Seeing a stockout coming", "Read a simple view that flags items that will run out before delivery."),
            ("What not to trust in an export", "Check the download for blanks, old dates, and units before deciding."),
        ],
        "extras": [
            ("A chart for the weekly meeting", "Turn the same table into one chart a supervisor can read in a minute."),
        ],
    },
)

GENERIC = {
    "id": "general",
    "audience": [
        "The people who do this work every week, not a general audience",
        "New hires in that role",
        "Experienced people who need one shared way of working",
    ],
    "outcomes": [
        "Do the core task correctly without a colleague beside them",
        "Recognize the common mistake before it ships",
        "Know when to stop and ask",
    ],
    "moments": [
        "The ordinary Tuesday when this work actually happens",
        "The case where the usual shortcut causes the problem",
    ],
    "concepts": [],
    "extras": [],
}


def opening() -> dict:
    return {
        "stage": "subject",
        "subject": "",
        "audience": "",
        "outcomes": [],
        "moments": [],
        "out_of_scope": "",
        "concepts": [],
        "rejected": [],
        "log": [],
        "message": (
            "What should this course teach, and who is it for? "
            "One or two sentences is enough. You do not need documents — "
            "a security lead, a commercial manager, and a supply-chain manager all start here."
        ),
        "question": "What is the course about?",
        "suggestions": [
            {"id": "s1", "label": "Phishing emails for automotive employees"},
            {"id": "s2", "label": "How our commercial team should set a target price"},
            {"id": "s3", "label": "Reorder decisions in Excel for supply-chain planners"},
        ],
    }


def _pack_for(text: str) -> dict:
    lowered = text.lower()
    best = None
    best_hits = 0
    for pack in PACKS:
        hits = sum(1 for key in pack["keys"] if key in lowered)
        if hits > best_hits:
            best = pack
            best_hits = hits
    return best or GENERIC


def _blob(state: dict) -> str:
    parts = [
        state.get("subject") or "",
        state.get("audience") or "",
        " ".join(state.get("outcomes") or []),
        " ".join(state.get("moments") or []),
    ]
    return " ".join(parts)


def _chips(labels: list[str]) -> list[dict]:
    return [{"id": f"s{i+1}", "label": label} for i, label in enumerate(labels[:3])]


def _remember(state: dict, role: str, text: str) -> None:
    if not text.strip():
        return
    log = list(state.get("log") or [])
    log.append({"role": role, "text": text.strip()})
    state["log"] = log[-12:]


def _concept(state: dict, title: str, objective: str) -> dict:
    existing = {c["id"] for c in state.get("concepts") or []}
    n = 1
    while f"c{n}" in existing:
        n += 1
    audience = state.get("audience") or "this team"
    return {
        "id": f"c{n}",
        "title": title[:140],
        "objective": objective[:400],
        "why": f"For {audience}: {objective[:220]}",
        "kept": True,
    }


def _draft_concepts(state: dict) -> list[dict]:
    pack = _pack_for(_blob(state))
    rejected = {t.lower() for t in state.get("rejected") or []}
    concepts = []
    rows = pack.get("concepts") or []
    if not rows:
        subject = state.get("subject") or "this work"
        rows = [
            (f"What good looks like in {subject[:60]}", "Describe the finished work this course is aiming at."),
            ("The everyday situation", "Walk through the real moment this skill is used."),
            ("The decision", "Make the call the job actually requires."),
            ("The common mistake", "Catch the shortcut that causes the failure."),
            ("Checking your own work", "Verify the result before it leaves their desk."),
            ("When to ask", "Name the point where they should stop and get help."),
        ]
    for title, objective in rows:
        if title.lower() in rejected:
            continue
        concepts.append(_concept({**state, "concepts": concepts}, title, objective))
    return concepts


def _missing_extras(state: dict) -> list[str]:
    pack = _pack_for(_blob(state))
    have = {c["title"].lower() for c in state.get("concepts") or [] if c.get("kept", True)}
    labels = []
    for title, _objective in pack.get("extras") or []:
        if title.lower() not in have and title.lower() not in {t.lower() for t in state.get("rejected") or []}:
            labels.append(f"Add: {title}")
    return labels


def ready(state: dict) -> tuple[bool, str]:
    if not (state.get("subject") or "").strip():
        return False, "Name the course first."
    if not (state.get("audience") or "").strip():
        return False, "Say who has to take it."
    if not state.get("outcomes"):
        return False, "Add what they must be able to do."
    kept = [c for c in state.get("concepts") or [] if c.get("kept", True)]
    if len(kept) < 4:
        return False, "Keep at least four concepts. Ask for an outline if you do not have one yet."
    return True, "The outline is solid enough to build. You can still drop a concept or add one."


def _speak(state: dict, message: str, question: str, labels: list[str]) -> dict:
    state["message"] = message
    state["question"] = question
    state["suggestions"] = _chips(labels)
    _remember(state, "agent", message)
    ok, reason = ready(state)
    state["ready"] = ok
    state["ready_reason"] = reason
    return state


def step(state: dict | None, message: str) -> dict:
    """One turn of the interview. Pure: no network, no database."""
    state = copy.deepcopy(state or opening())
    text = (message or "").strip()
    if not text:
        if not state.get("message"):
            return opening()
        state["message"] = state.get("message") or "Write a sentence, or pick one of the suggestions."
        return state

    _remember(state, "user", text)
    lowered = text.lower().rstrip(".")
    stage = state.get("stage") or "subject"
    pack = _pack_for(_blob(state) + " " + text)

    if stage == "subject":
        state["subject"] = text[:400]
        state["stage"] = "audience"
        focus = ""
        if pack["id"] == "security":
            focus = " I'll center it on the email and the link, unless the real risk is somewhere else."
        elif pack["id"] == "pricing":
            focus = " I'll treat this as a pricing decision, not a finance theory course."
        elif pack["id"] == "supply":
            focus = " I'll keep this on the reorder decision in the sheet, not on Excel as a product tour."
        return _speak(
            state,
            "Who has to take this, and what do they actually do all day? "
            "The course should match that job." + focus,
            "Who is this course for?",
            pack.get("audience") or GENERIC["audience"],
        )

    if stage == "audience":
        state["audience"] = text[:400]
        state["stage"] = "outcome"
        return _speak(
            state,
            "When the course is over, what must they be able to do on a real day? "
            "Say the action, not the topic name.",
            "What must they be able to do?",
            pack.get("outcomes") or GENERIC["outcomes"],
        )

    if stage == "outcome":
        if lowered == BAR and state.get("outcomes"):
            state["stage"] = "moments"
            return _speak(
                state,
                "Name one real situation this course has to change. "
                "A specific email, meeting, or weekly task is more useful than a category.",
                "What is the situation?",
                (pack.get("moments") or GENERIC["moments"])[:2] + ["Skip to an outline"],
            )
        if lowered != BAR:
            outcomes = list(state.get("outcomes") or [])
            if text not in outcomes:
                outcomes.append(text[:400])
            state["outcomes"] = outcomes[:4]
        if len(state["outcomes"]) >= 2 or lowered == BAR:
            state["stage"] = "moments"
            return _speak(
                state,
                "Name one real situation this course has to change.",
                "What is the situation?",
                (pack.get("moments") or GENERIC["moments"])[:2] + ["Skip to an outline"],
            )
        others = [o for o in (pack.get("outcomes") or []) if o not in state["outcomes"]]
        return _speak(
            state,
            "That is one outcome. Add another they must be able to do, or say that is the bar.",
            "Anything else they must be able to do?",
            others[:2] + [BAR.capitalize()],
        )

    if stage == "moments":
        if lowered in {SITUATION_DONE, "skip to an outline"} or (
            lowered == SITUATION_DONE
        ):
            if not state.get("moments"):
                state["moments"] = [(state.get("outcomes") or ["The ordinary day this work happens"])[0]]
            state["concepts"] = _draft_concepts(state)
            state["stage"] = "outline"
            return _outline_message(state)
        moments = list(state.get("moments") or [])
        if text not in moments:
            moments.append(text[:400])
        state["moments"] = moments[:4]
        if len(moments) >= 2:
            state["concepts"] = _draft_concepts(state)
            state["stage"] = "outline"
            return _outline_message(state)
        others = [m for m in (pack.get("moments") or []) if m not in moments]
        return _speak(
            state,
            "That situation is in the course. Add another, or say that is the one that matters.",
            "Another situation?",
            others[:2] + [SITUATION_DONE.capitalize()],
        )

    return _revise_outline(state, text)


def _outline_message(state: dict) -> dict:
    titles = [c["title"] for c in state.get("concepts") or [] if c.get("kept", True)]
    preview = "; ".join(titles[:4])
    extras = _missing_extras(state)
    labels = (extras[:1] + ["Leave out the scene-setting", "Make the first lessons shorter"])[:3]
    return _speak(
        state,
        "Here is a first outline, in the order they should learn it: "
        f"{preview}. Drop anything that is not their job, or tell me what is missing. "
        "Each line is something they practice, not a chapter title.",
        "What should change in the outline?",
        labels,
    )


def _revise_outline(state: dict, text: str) -> dict:
    lowered = text.lower().rstrip(".")
    pack = _pack_for(_blob(state) + " " + text)

    if lowered == RETUNE or lowered == "retune the outline":
        state["concepts"] = _draft_concepts(state)
        return _outline_message(state)

    if "shorter" in lowered or lowered.startswith("make the first"):
        return _speak(
            state,
            "The opening concepts stay, and they will be kept short — one skill each, not a survey. "
            "Drop a title if the first lesson is still the wrong one.",
            "What else should change?",
            _missing_extras(state)[:2] + ["Leave out the scene-setting"],
        )

    if lowered in {"leave out the scene-setting", "leave out the theory"}:
        for concept in state.get("concepts") or []:
            if concept["title"].lower().startswith("why "):
                concept["kept"] = False
                state.setdefault("rejected", []).append(concept["title"])
        state["out_of_scope"] = (state.get("out_of_scope") or "Scene-setting is out.").strip()
        return _speak(
            state,
            "I took out the scene-setting concept. The outline now starts on the task itself. "
            "Say if something else should go.",
            "What else should change?",
            _missing_extras(state)[:2] + ["Retune the outline"],
        )

    if lowered.startswith("add:"):
        title = text.split(":", 1)[1].strip()
        objective = f"Practice {title[:80]} in the situation this course is built around."
        for extra_title, extra_objective in (pack.get("extras") or []) + (pack.get("concepts") or []):
            if extra_title.lower() == title.lower():
                objective = extra_objective
                title = extra_title
                break
        state.setdefault("concepts", []).append(_concept(state, title, objective))
        return _speak(
            state,
            f"Added “{title}”. It sits after the concepts they already need. Drop it if it is a different job.",
            "What else should change?",
            [s for s in _missing_extras(state) if title.lower() not in s.lower()][:2] + ["Retune the outline"],
        )

    if lowered.startswith("leave out") or lowered.startswith("drop ") or lowered.startswith("remove "):
        needle = re.sub(r"^(leave out|drop|remove)\s+", "", lowered).strip()
        hit = False
        for concept in state.get("concepts") or []:
            if needle and needle in concept["title"].lower() and concept.get("kept", True):
                concept["kept"] = False
                state.setdefault("rejected", []).append(concept["title"])
                hit = True
        note = f"Removed anything matching “{needle}”." if hit else "I could not see that concept in the outline. Name it as it appears."
        state["out_of_scope"] = (state.get("out_of_scope") or "").strip()
        if hit:
            state["out_of_scope"] = (state["out_of_scope"] + f" Left out: {needle}.").strip()
        return _speak(state, note, "What else should change?", _missing_extras(state)[:3] or ["Retune the outline"])

    # A free note becomes another concept they want taught.
    state.setdefault("concepts", []).append(
        _concept(state, text[:80], f"Be able to handle this: {text[:220]}")
    )
    return _speak(
        state,
        "I added that as its own concept, using your words. "
        "If it was a correction instead of a new skill, say what to drop.",
        "What else should change?",
        _missing_extras(state)[:2] + ["Retune the outline"],
    )


def drop_concept(state: dict, concept_id: str) -> dict:
    state = copy.deepcopy(state)
    for concept in state.get("concepts") or []:
        if concept.get("id") == concept_id and concept.get("kept", True):
            concept["kept"] = False
            state.setdefault("rejected", []).append(concept["title"])
            return _speak(
                state,
                f"Dropped “{concept['title']}”. The rest of the order stays. Tell me if a gap opened up.",
                "What else should change?",
                _missing_extras(state)[:3] or ["Retune the outline"],
            )
    return state


def edit_field(state: dict, field: str, value: str) -> dict:
    state = copy.deepcopy(state)
    value = (value or "").strip()[:400]
    if field == "subject":
        state["subject"] = value
    elif field == "audience":
        state["audience"] = value
    elif field == "out_of_scope":
        state["out_of_scope"] = value
    elif field == "outcomes":
        state["outcomes"] = [line.strip() for line in value.split("\n") if line.strip()][:4]
    elif field == "moments":
        state["moments"] = [line.strip() for line in value.split("\n") if line.strip()][:4]
    else:
        return state
    note = "Updated."
    labels = ["Retune the outline"] if state.get("concepts") else ["That's the bar"]
    if state.get("concepts"):
        note += " The outline was written for the previous version. Retune it if this should change what they learn."
    return _speak(state, note, "What should change?", labels)


def apply_suggestion(state: dict, suggestion_id: str) -> str:
    for suggestion in state.get("suggestions") or []:
        if suggestion.get("id") == suggestion_id:
            return suggestion.get("label") or ""
    return ""


def public_state(state: dict) -> dict:
    ok, reason = ready(state)
    kept = [c for c in state.get("concepts") or [] if c.get("kept", True)]
    return {
        "stage": state.get("stage") or "subject",
        "subject": state.get("subject") or "",
        "audience": state.get("audience") or "",
        "outcomes": list(state.get("outcomes") or []),
        "moments": list(state.get("moments") or []),
        "out_of_scope": state.get("out_of_scope") or "",
        "concepts": list(state.get("concepts") or []),
        "kept_concepts": kept,
        "log": list(state.get("log") or [])[-8:],
        "message": state.get("message") or "",
        "question": state.get("question") or "",
        "suggestions": list(state.get("suggestions") or []),
        "ready": ok,
        "ready_reason": reason,
    }


def render_brief(state: dict) -> str:
    """The brief is the source the graph is built from when there are no files."""
    kept = [c for c in state.get("concepts") or [] if c.get("kept", True)]
    lines = [
        f"Subject: {state.get('subject') or ''}",
        f"Audience: {state.get('audience') or ''}",
        "They must be able to:",
        *[f"- {item}" for item in state.get("outcomes") or []],
        "Real situations:",
        *[f"- {item}" for item in state.get("moments") or []],
        f"Out of scope: {state.get('out_of_scope') or 'Not specified'}",
        "Curated concepts, in teaching order:",
    ]
    for concept in kept:
        lines.append(f"- {concept['title']}: {concept.get('objective') or ''}")
    return "\n".join(lines)


def proposal_from_brief(state: dict) -> dict:
    """Deterministic graph when no model is configured. Uses the curated concepts as the spine."""
    kept = [c for c in state.get("concepts") or [] if c.get("kept", True)]
    nodes = []
    for i, concept in enumerate(kept):
        slug = re.sub(r"[^a-z0-9]+", "_", concept["title"].lower()).strip("_")[:28] or f"c_{i+1}"
        nodes.append(
            {
                "id": f"c_{i+1}_{slug}",
                "title": concept["title"][:80],
                "learning_objective": concept.get("objective") or concept["title"],
                "difficulty_tag": "beginner" if i < 2 else ("intermediate" if i < 5 else "advanced"),
                "bloom_level": "understand" if i < 2 else "apply",
                "estimated_duration_mins": 12,
                "is_root": i < 2,
            }
        )
    edges = []
    for i in range(2, len(nodes)):
        edges.append({"from_id": nodes[i - 1]["id"], "to_id": nodes[i]["id"], "edge_type": "required"})
        if i > 2:
            edges.append({"from_id": nodes[0]["id"], "to_id": nodes[i]["id"], "edge_type": "recommended"})
    questions = []
    for i, node in enumerate(nodes[:10]):
        questions.append(
            {
                "concept_id": node["id"],
                "difficulty": "easy" if i < 3 else "medium",
                "question_text": f"Which action matches '{node['title']}' for this team?",
                "options": [
                    node["learning_objective"][:140],
                    "Ignore the situation and continue as usual",
                    "Hand it to someone else with no note",
                    "Treat it as outside this course",
                ],
                "correct_option": 0,
            }
        )
    subject = (state.get("subject") or "Course").strip()
    audience = state.get("audience") or "the team"
    return {
        "topic_name": subject[:120],
        "topic_description": f"For {audience}. Built from a curated brief, not from a document upload.",
        "nodes": nodes,
        "edges": edges,
        "diagnostic_questions": questions,
    }


CURATOR_SYSTEM = """You are Upvex's course curator. A manager is designing a course for their own team.
They may have no documents. The brief they are building is the source of truth.

On every turn:
- Stay in their domain. Do not swap in a different industry or a generic compliance course.
- Fold what they just said into the structured brief.
- Ask exactly one question, unless you are showing an outline for review.
- Suggestions are short replies they might click, written as they would say them, specific to their job. Never "tell me more".
- A concept is a skill a person practices in the situation they described, not a chapter title.
- When you draft or retune an outline, return 6 to 10 concepts in teaching order. Each why names the audience.
- If they say to leave something out, drop it and record it as out of scope.
- stage is one of: subject, audience, outcome, moments, outline.

Return JSON only with keys:
stage, subject, audience, outcomes (array of strings), moments (array of strings), out_of_scope,
concepts (array of {title, objective, why, kept}),
message (2 to 4 sentences), question (one line), suggestions (array of 3 short strings).
"""


def _state_from_model(previous: dict, payload: dict) -> dict:
    state = copy.deepcopy(previous)
    for key in ("stage", "subject", "audience", "out_of_scope"):
        if isinstance(payload.get(key), str) and payload[key].strip():
            state[key] = payload[key].strip()[:400]
    if payload.get("stage") in {"subject", "audience", "outcome", "moments", "outline"}:
        state["stage"] = payload["stage"]
    for key in ("outcomes", "moments"):
        values = payload.get(key)
        if isinstance(values, list):
            state[key] = [str(v).strip()[:400] for v in values if str(v).strip()][:4]
    concepts = payload.get("concepts")
    if isinstance(concepts, list) and concepts:
        built = []
        for item in concepts[:12]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            if not title:
                continue
            concept = _concept({**state, "concepts": built}, title, str(item.get("objective") or title))
            if item.get("why"):
                concept["why"] = str(item["why"])[:300]
            concept["kept"] = bool(item.get("kept", True))
            built.append(concept)
        if built:
            state["concepts"] = built
    labels = payload.get("suggestions") if isinstance(payload.get("suggestions"), list) else []
    labels = [str(s).strip() for s in labels if str(s).strip()][:3]
    message = str(payload.get("message") or "").strip()
    question = str(payload.get("question") or "").strip()
    if not message:
        raise ValueError("curator model returned no message")
    return _speak(state, message[:800], question[:200] or "What should we decide next?", labels or ["Retune the outline"])


async def curate(
    state: dict | None,
    message: str = "",
    *,
    suggestion_id: str | None = None,
    drop_concept_id: str | None = None,
    edit_field: str | None = None,
    edit_value: str | None = None,
) -> dict:
    state = copy.deepcopy(state or opening())
    if drop_concept_id:
        return drop_concept(state, drop_concept_id)
    if edit_field:
        return edit_field(state, edit_field, edit_value or "")
    if suggestion_id:
        message = apply_suggestion(state, suggestion_id) or message
    text = (message or "").strip()
    if openrouter.is_configured() and text:
        try:
            payload = await openrouter.chat_json(
                settings.model_curriculum_builder,
                CURATOR_SYSTEM,
                json.dumps({"brief": public_state(state), "manager_says": text}),
                temperature=0.4,
                max_tokens=2500,
                timeout=60.0,
            )
            if isinstance(payload, dict):
                return _state_from_model(state, payload)
        except Exception as exc:  # noqa: BLE001 — the interview must continue offline
            logger.warning("Course curator model failed (%s); using the guided script", exc)
    return step(state, text)
