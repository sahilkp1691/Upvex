"""Build a prerequisite concept DAG + starter diagnostic questions from course materials."""

from __future__ import annotations

import json
import logging
import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..generation import openrouter
from ..models import (
    Category,
    ConceptEdge,
    ConceptNode,
    CourseBuild,
    CourseMaterial,
    DiagnosticQuestion,
    Topic,
    new_id,
)

logger = logging.getLogger("upvex.curriculum")

SYSTEM = """You are Upvex Curriculum Architect. Given excerpts from company training materials,
design a prerequisite knowledge graph (DAG) for an adaptive learning platform.

Rules:
- 8–22 concept nodes. Prefer fewer sharp concepts over fluff.
- Each node: stable snake_case id (unique), title, learning_objective, difficulty_tag
  (beginner|intermediate|advanced), bloom_level (remember|understand|apply|analyse),
  estimated_duration_mins (5–25), is_root (true only for entry concepts with no required prereqs).
- Edges: from_id → to_id means from_id is a prerequisite of to_id. edge_type required|recommended.
- Graph MUST be a DAG (no cycles). Every non-root concept should have at least one required path from a root.
- Also produce 12–24 diagnostic multiple_choice questions tagged to concept ids, mix of easy/medium/hard.
- Ground content in the uploaded materials; do not invent unrelated domains.
- Respond with JSON only matching the schema in the user message.
"""


def _stub_curriculum(title: str, corpus: str) -> dict:
    """Deterministic fallback when OpenRouter is not configured."""
    words = re.findall(r"[A-Za-z][A-Za-z0-9_-]{3,}", corpus)[:40]
    themes = []
    seen = set()
    for w in words:
        key = w.lower()
        if key in seen:
            continue
        seen.add(key)
        themes.append(w.replace("_", " ").title())
        if len(themes) >= 6:
            break
    while len(themes) < 4:
        themes.append(f"Topic Area {len(themes) + 1}")

    nodes = []
    for i, theme in enumerate(themes):
        nid = f"c_{i+1}_{re.sub(r'[^a-z0-9]+', '_', theme.lower())[:28]}"
        nodes.append(
            {
                "id": nid,
                "title": theme[:80],
                "learning_objective": f"Explain the core ideas of {theme} as covered in the course materials.",
                "difficulty_tag": "beginner" if i < 2 else ("intermediate" if i < 4 else "advanced"),
                "bloom_level": "understand" if i < 3 else "apply",
                "estimated_duration_mins": 10 + i,
                "is_root": i < 2,
            }
        )
    edges = []
    for i in range(2, len(nodes)):
        edges.append(
            {
                "from_id": nodes[i % 2]["id"],
                "to_id": nodes[i]["id"],
                "edge_type": "required",
            }
        )
    questions = []
    for i, n in enumerate(nodes[:8]):
        questions.append(
            {
                "concept_id": n["id"],
                "difficulty": "easy" if i % 3 == 0 else ("medium" if i % 3 == 1 else "hard"),
                "question_text": f"Which statement best reflects '{n['title']}' from the course?",
                "options": [
                    f"Core idea of {n['title']}",
                    "Unrelated trivia",
                    "Opposite of the objective",
                    "Not covered in materials",
                ],
                "correct_option": 0,
            }
        )
    return {
        "topic_name": title,
        "topic_description": f"Personalized roadmap generated from uploaded materials for {title}.",
        "nodes": nodes,
        "edges": edges,
        "diagnostic_questions": questions,
    }


async def propose_from_brief(state: dict) -> dict:
    """Build a graph from a curated brief. The brief is the source, not a file upload."""
    from . import course_curator

    brief = course_curator.render_brief(state)
    title = (state.get("subject") or "Course").strip()[:200]
    description = (state.get("audience") or "").strip()
    if openrouter.is_configured() and brief.strip():
        user = {
            "course_title": title,
            "course_description": description,
            "brief": brief[:80_000],
            "instruction": (
                "The brief is the source of truth. Teach the curated concepts in an order "
                "that respects prerequisites. You may split a concept that is too large. "
                "Do not change the domain or add unrelated topics."
            ),
        }
        try:
            data = await openrouter.chat_json(
                settings.model_curriculum_builder,
                SYSTEM,
                json.dumps(user),
                temperature=0.3,
                max_tokens=12000,
                timeout=180.0,
            )
            if isinstance(data, dict) and data.get("nodes"):
                return data
        except Exception as exc:  # noqa: BLE001
            logger.warning("Brief curriculum LLM failed (%s); using the curated outline", exc)
    return course_curator.proposal_from_brief(state)


async def propose_curriculum(title: str, description: str, corpus: str) -> dict:
    if not corpus.strip():
        return _stub_curriculum(title, title)

    if not openrouter.is_configured():
        return _stub_curriculum(title, corpus)

    user = {
        "course_title": title,
        "course_description": description,
        "materials_excerpt": corpus[:120_000],
        "schema": {
            "topic_name": "string",
            "topic_description": "string",
            "nodes": [
                {
                    "id": "snake_case",
                    "title": "string",
                    "learning_objective": "string",
                    "difficulty_tag": "beginner|intermediate|advanced",
                    "bloom_level": "remember|understand|apply|analyse",
                    "estimated_duration_mins": 10,
                    "is_root": False,
                }
            ],
            "edges": [{"from_id": "id", "to_id": "id", "edge_type": "required|recommended"}],
            "diagnostic_questions": [
                {
                    "concept_id": "id",
                    "difficulty": "easy|medium|hard",
                    "question_text": "string",
                    "options": ["A", "B", "C", "D"],
                    "correct_option": 0,
                }
            ],
        },
    }
    try:
        return await openrouter.chat_json(
            settings.model_curriculum_builder,
            SYSTEM,
            json.dumps(user),
            temperature=0.35,
            max_tokens=12000,
            timeout=180.0,
        )
    except Exception as exc:  # noqa: BLE001 — fall back so uploads still produce a graph
        logger.warning("Curriculum LLM failed (%s); using deterministic stub", exc)
        return _stub_curriculum(title, corpus)


def org_topic_cap(plan_tier: str) -> int:
    if plan_tier == "business":
        return settings.max_org_topics_business
    if plan_tier == "team":
        return settings.max_org_topics_team
    return settings.max_org_topics_trial


async def materialize_topic(
    db: AsyncSession,
    build: CourseBuild,
    proposal: dict,
) -> Topic:
    """Persist Topic + ConceptNode/Edge + DiagnosticQuestion from builder JSON."""
    cat_id = build.category_id
    if not cat_id:
        cat = (
            await db.execute(select(Category).where(Category.is_active.is_(True)).limit(1))
        ).scalar_one_or_none()
        if cat is None:
            cat = Category(
                name="Custom Courses",
                description="Organization-uploaded courses",
                is_active=True,
            )
            db.add(cat)
            await db.flush()
        cat_id = cat.id

    topic_name = (proposal.get("topic_name") or build.title or "Course").strip()[:120]
    topic_desc = (proposal.get("topic_description") or build.description or "").strip()
    topic = Topic(
        category_id=cat_id,
        name=topic_name,
        description=topic_desc,
        is_active=True,
        created_by_admin_id=build.created_by_user_id,
        organization_id=build.organization_id,
    )
    db.add(topic)
    await db.flush()

    raw_nodes = proposal.get("nodes") or []
    id_map: dict[str, str] = {}
    for n in raw_nodes:
        if not isinstance(n, dict):
            continue
        src = str(n.get("id") or new_id())
        nid = new_id()
        id_map[src] = nid
        db.add(
            ConceptNode(
                id=nid,
                topic_id=topic.id,
                title=str(n.get("title") or "Concept")[:200],
                learning_objective=str(n.get("learning_objective") or "Master this concept."),
                difficulty_tag=str(n.get("difficulty_tag") or "beginner"),
                bloom_level=str(n.get("bloom_level") or "understand"),
                estimated_duration_mins=int(n.get("estimated_duration_mins") or 10),
                is_root=bool(n.get("is_root")),
            )
        )
    await db.flush()

    for e in proposal.get("edges") or []:
        if not isinstance(e, dict):
            continue
        frm = id_map.get(str(e.get("from_id")))
        to = id_map.get(str(e.get("to_id")))
        if not frm or not to or frm == to:
            continue
        db.add(
            ConceptEdge(
                topic_id=topic.id,
                from_concept_id=frm,
                to_concept_id=to,
                edge_type=str(e.get("edge_type") or "required"),
            )
        )

    for q in proposal.get("diagnostic_questions") or []:
        if not isinstance(q, dict):
            continue
        cid = id_map.get(str(q.get("concept_id")))
        if not cid:
            continue
        options = q.get("options")
        if not isinstance(options, list) or len(options) < 2:
            continue
        correct = int(q.get("correct_option") or 0)
        if correct < 0 or correct >= len(options):
            correct = 0
        db.add(
            DiagnosticQuestion(
                topic_id=topic.id,
                concept_node_id=cid,
                difficulty=str(q.get("difficulty") or "medium"),
                type="multiple_choice",
                question_text=str(q.get("question_text") or "Select the best answer."),
                options=[str(o) for o in options[:6]],
                correct_option=correct,
            )
        )

    build.topic_id = topic.id
    build.status = "ready"
    build.error = None
    await db.commit()
    await db.refresh(topic)
    return topic


def combine_extracted_texts(materials: list[CourseMaterial]) -> str:
    chunks = []
    for m in materials:
        if m.extract_status == "ready" and m.extracted_text:
            chunks.append(f"===== FILE: {m.filename} =====\n{m.extracted_text}")
    return "\n\n".join(chunks)
