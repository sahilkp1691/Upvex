"""Admin surface: catalog + knowledge graph management, GenerationContract
versioning, read-only content review queue, and basic analytics."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth import get_admin_user
from ..database import get_db
from ..models import (
    Category,
    ConceptEdge,
    ConceptNode,
    ContactInquiry,
    ConceptVisit,
    DiagnosticQuestion,
    GeneratedContent,
    GenerationContract,
    LessonCompletion,
    OrgMembership,
    Organization,
    Topic,
    User,
    UserGoal,
)
from ..services import orgs as org_service

router = APIRouter(dependencies=[Depends(get_admin_user)])


# ---------- Categories / Topics ----------

class CategoryPayload(BaseModel):
    name: str
    description: str = ""
    is_active: bool = True


class TopicPayload(BaseModel):
    category_id: str
    name: str
    description: str = ""
    is_active: bool = True


@router.get("/categories")
async def list_categories(db: AsyncSession = Depends(get_db)):
    cats = (await db.execute(select(Category))).scalars().all()
    return [{"id": c.id, "name": c.name, "description": c.description, "is_active": c.is_active} for c in cats]


@router.post("/categories")
async def create_category(payload: CategoryPayload, db: AsyncSession = Depends(get_db)):
    cat = Category(**payload.model_dump())
    db.add(cat)
    await db.commit()
    return {"id": cat.id}


@router.patch("/categories/{category_id}")
async def update_category(category_id: str, payload: CategoryPayload, db: AsyncSession = Depends(get_db)):
    cat = await db.get(Category, category_id)
    if cat is None:
        raise HTTPException(404, "Category not found")
    for k, v in payload.model_dump().items():
        setattr(cat, k, v)
    await db.commit()
    return {"ok": True}


@router.get("/topics")
async def list_topics(
    scope: str | None = None,
    organization_id: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """scope=platform → templates only; organization_id → that org's company topics."""
    from ..services import diagnostic_bank as bank

    query = select(Topic)
    if organization_id:
        query = query.where(Topic.organization_id == organization_id)
    elif scope == "platform":
        query = query.where(Topic.organization_id.is_(None))
    topics = (await db.execute(query)).scalars().all()
    node_counts = dict(
        (await db.execute(select(ConceptNode.topic_id, func.count()).group_by(ConceptNode.topic_id))).all()
    )
    result = []
    for t in topics:
        ready = await bank.readiness(db, t.id)
        result.append(
            {
                "id": t.id,
                "category_id": t.category_id,
                "name": t.name,
                "description": t.description,
                "is_active": t.is_active,
                "organization_id": t.organization_id,
                "concept_count": node_counts.get(t.id, 0),
                "diagnostic_ready": ready["ready"],
                "diagnostic_question_count": ready["question_count"],
                "diagnostic_issues": ready["issues"],
            }
        )
    return result


@router.post("/topics")
async def create_topic(
    payload: TopicPayload,
    admin: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    if await db.get(Category, payload.category_id) is None:
        raise HTTPException(404, "Category not found")
    topic = Topic(**payload.model_dump(), created_by_admin_id=admin.id)
    db.add(topic)
    await db.commit()
    return {"id": topic.id}


@router.patch("/topics/{topic_id}")
async def update_topic(topic_id: str, payload: TopicPayload, db: AsyncSession = Depends(get_db)):
    topic = await db.get(Topic, topic_id)
    if topic is None:
        raise HTTPException(404, "Topic not found")
    for k, v in payload.model_dump().items():
        setattr(topic, k, v)
    await db.commit()
    return {"ok": True}


# ---------- Knowledge graph: ConceptNodes + ConceptEdges ----------

class ConceptNodePayload(BaseModel):
    title: str
    learning_objective: str
    difficulty_tag: str = Field(pattern="^(beginner|intermediate|advanced)$")
    bloom_level: str = Field(pattern="^(remember|understand|apply|analyse)$")
    estimated_duration_mins: int = 10
    is_root: bool = False


class ConceptEdgePayload(BaseModel):
    from_concept_id: str
    to_concept_id: str
    edge_type: str = Field(default="required", pattern="^(required|recommended)$")


@router.get("/topics/{topic_id}/graph")
async def get_graph(topic_id: str, db: AsyncSession = Depends(get_db)):
    topic = await db.get(Topic, topic_id)
    if topic is None:
        raise HTTPException(404, "Topic not found")
    nodes = (
        await db.execute(select(ConceptNode).where(ConceptNode.topic_id == topic_id))
    ).scalars().all()
    edges = (
        await db.execute(select(ConceptEdge).where(ConceptEdge.topic_id == topic_id))
    ).scalars().all()
    return {
        "topic_id": topic.id,
        "topic_name": topic.name,
        "nodes": [
            {
                "id": n.id, "title": n.title, "learning_objective": n.learning_objective,
                "difficulty_tag": n.difficulty_tag, "bloom_level": n.bloom_level,
                "estimated_duration_mins": n.estimated_duration_mins, "is_root": n.is_root,
            }
            for n in nodes
        ],
        "edges": [
            {"id": e.id, "from": e.from_concept_id, "to": e.to_concept_id, "type": e.edge_type}
            for e in edges
        ],
    }


@router.get("/topics/{topic_id}/graph/validate")
async def validate_graph(topic_id: str, db: AsyncSession = Depends(get_db)):
    """Run DAG health checks via the in-process knowledge graph runtime."""
    from ..services.knowledge_graph import load_topic_graph

    if await db.get(Topic, topic_id) is None:
        raise HTTPException(404, "Topic not found")
    kg = await load_topic_graph(db, topic_id)
    return kg.validate()


@router.get("/topics/{topic_id}/graph/suggestions")
async def graph_suggestions(
    topic_id: str,
    use_ai: bool = False,
    db: AsyncSession = Depends(get_db),
):
    """Suggested subtopics + concept nodes for building this topic's graph."""
    from ..services import graph_suggestions as suggestions

    topic = await db.get(Topic, topic_id)
    if topic is None:
        raise HTTPException(404, "Topic not found")
    return await suggestions.build_suggestions(db, topic, use_ai=use_ai)


class SuggestedNodePayload(BaseModel):
    title: str
    learning_objective: str
    difficulty_tag: str = Field(default="beginner", pattern="^(beginner|intermediate|advanced)$")
    bloom_level: str = Field(default="understand", pattern="^(remember|understand|apply|analyse)$")
    estimated_duration_mins: int = Field(default=10, ge=1, le=180)
    is_root: bool = False


class SuggestedEdgePayload(BaseModel):
    from_title: str
    to_title: str
    type: str = Field(default="required", pattern="^(required|recommended)$")


class ApplySuggestionsPayload(BaseModel):
    nodes: list[SuggestedNodePayload] = Field(default_factory=list)
    edges: list[SuggestedEdgePayload] = Field(default_factory=list)
    # When true, also create suggested edges whose endpoints exist after node apply
    include_catalog_edges: bool = False


@router.post("/topics/{topic_id}/graph/apply-suggestions")
async def apply_suggestions(
    topic_id: str,
    payload: ApplySuggestionsPayload,
    db: AsyncSession = Depends(get_db),
):
    """Add suggested concept nodes (skipping title duplicates) and optional edges."""
    topic = await db.get(Topic, topic_id)
    if topic is None:
        raise HTTPException(404, "Topic not found")

    existing = (
        await db.execute(select(ConceptNode).where(ConceptNode.topic_id == topic_id))
    ).scalars().all()
    by_title = {n.title.strip().lower(): n for n in existing}

    created_ids: list[str] = []
    skipped: list[str] = []
    for item in payload.nodes:
        key = item.title.strip().lower()
        if not key:
            continue
        if key in by_title:
            skipped.append(item.title)
            continue
        node = ConceptNode(topic_id=topic_id, **item.model_dump())
        db.add(node)
        await db.flush()
        by_title[key] = node
        created_ids.append(node.id)

    edges_created = 0
    edges_skipped = 0
    for e in payload.edges:
        frm = by_title.get(e.from_title.strip().lower())
        to = by_title.get(e.to_title.strip().lower())
        if not frm or not to:
            edges_skipped += 1
            continue
        if frm.id == to.id:
            edges_skipped += 1
            continue
        # Skip if edge already exists
        existing_edge = (
            await db.execute(
                select(ConceptEdge).where(
                    ConceptEdge.topic_id == topic_id,
                    ConceptEdge.from_concept_id == frm.id,
                    ConceptEdge.to_concept_id == to.id,
                )
            )
        ).scalar_one_or_none()
        if existing_edge:
            edges_skipped += 1
            continue
        if await _would_create_cycle(db, topic_id, frm.id, to.id):
            edges_skipped += 1
            continue
        db.add(
            ConceptEdge(
                topic_id=topic_id,
                from_concept_id=frm.id,
                to_concept_id=to.id,
                edge_type=e.type,
            )
        )
        edges_created += 1

    await db.commit()
    return {
        "created_node_ids": created_ids,
        "created_count": len(created_ids),
        "skipped_titles": skipped,
        "edges_created": edges_created,
        "edges_skipped": edges_skipped,
    }


class GraphResetPayload(BaseModel):
    confirm: bool = False


@router.post("/topics/{topic_id}/graph/reset")
async def reset_graph(
    topic_id: str,
    payload: GraphResetPayload,
    db: AsyncSession = Depends(get_db),
):
    """Delete all concept nodes/edges for a topic (and dependent content)."""
    if not payload.confirm:
        raise HTTPException(400, "Pass confirm=true to reset this topic's knowledge graph")

    topic = await db.get(Topic, topic_id)
    if topic is None:
        raise HTTPException(404, "Topic not found")

    node_ids = list(
        (
            await db.execute(select(ConceptNode.id).where(ConceptNode.topic_id == topic_id))
        ).scalars().all()
    )
    if not node_ids:
        return {"ok": True, "deleted_nodes": 0, "deleted_edges": 0}

    # Dependent rows that FK to concept_nodes / topic
    await db.execute(delete(LessonCompletion).where(LessonCompletion.concept_node_id.in_(node_ids)))
    await db.execute(delete(ConceptVisit).where(ConceptVisit.concept_node_id.in_(node_ids)))
    await db.execute(delete(GeneratedContent).where(GeneratedContent.topic_id == topic_id))
    await db.execute(delete(DiagnosticQuestion).where(DiagnosticQuestion.topic_id == topic_id))
    edge_result = await db.execute(delete(ConceptEdge).where(ConceptEdge.topic_id == topic_id))
    node_result = await db.execute(delete(ConceptNode).where(ConceptNode.topic_id == topic_id))

    # Clear learner roadmap state for this topic so stale concept ids disappear
    goals = (
        await db.execute(select(UserGoal).where(UserGoal.topic_id == topic_id))
    ).scalars().all()
    for goal in goals:
        goal.concept_gap_map = {}
        goal.root_gap_concepts = []
        goal.completed_concepts = []
        goal.level_score = None
        goal.status = "diagnostic_pending"

    await db.commit()
    return {
        "ok": True,
        "deleted_nodes": node_result.rowcount or len(node_ids),
        "deleted_edges": edge_result.rowcount or 0,
        "goals_reset": len(goals),
    }


# ---------- Diagnostic question bank ----------

class DiagnosticQuestionPayload(BaseModel):
    concept_node_id: str
    difficulty: str = Field(pattern="^(easy|medium|hard)$")
    type: str = Field(pattern="^(multiple_choice|short_answer)$")
    question_text: str
    options: list[str] | None = None
    correct_option: int | None = None
    expected_concepts: list[str] | None = None


class DiagnosticDraftPayload(BaseModel):
    concept_ids: list[str] | None = None
    count_per_concept: int = Field(default=2, ge=1, le=4)


class DiagnosticBulkCreatePayload(BaseModel):
    questions: list[DiagnosticQuestionPayload]


@router.get("/topics/{topic_id}/diagnostics")
async def list_diagnostics(topic_id: str, db: AsyncSession = Depends(get_db)):
    from ..services import diagnostic_bank as bank

    topic = await db.get(Topic, topic_id)
    if topic is None:
        raise HTTPException(404, "Topic not found")
    nodes = (
        await db.execute(select(ConceptNode).where(ConceptNode.topic_id == topic_id))
    ).scalars().all()
    questions = await bank.list_questions(db, topic_id)
    ready = await bank.readiness(db, topic_id)
    return {
        "topic_id": topic.id,
        "topic_name": topic.name,
        "readiness": ready,
        "concepts": [
            {
                "id": n.id,
                "title": n.title,
                "difficulty_tag": n.difficulty_tag,
                "learning_objective": n.learning_objective,
            }
            for n in nodes
        ],
        "questions": questions,
    }


@router.post("/topics/{topic_id}/diagnostics")
async def create_diagnostic(topic_id: str, payload: DiagnosticQuestionPayload, db: AsyncSession = Depends(get_db)):
    from ..services import diagnostic_bank as bank

    if await db.get(Topic, topic_id) is None:
        raise HTTPException(404, "Topic not found")
    node = await db.get(ConceptNode, payload.concept_node_id)
    if node is None or node.topic_id != topic_id:
        raise HTTPException(404, "Concept not found in this topic")
    err = bank.validate_question_payload(payload.model_dump())
    if err:
        raise HTTPException(422, err)
    q = DiagnosticQuestion(topic_id=topic_id, **payload.model_dump())
    db.add(q)
    await db.commit()
    return {"id": q.id}


@router.post("/topics/{topic_id}/diagnostics/bulk")
async def bulk_create_diagnostics(
    topic_id: str,
    payload: DiagnosticBulkCreatePayload,
    db: AsyncSession = Depends(get_db),
):
    from ..services import diagnostic_bank as bank

    if await db.get(Topic, topic_id) is None:
        raise HTTPException(404, "Topic not found")
    created: list[str] = []
    skipped: list[str] = []
    for item in payload.questions:
        node = await db.get(ConceptNode, item.concept_node_id)
        if node is None or node.topic_id != topic_id:
            skipped.append(item.question_text[:60])
            continue
        err = bank.validate_question_payload(item.model_dump())
        if err:
            skipped.append(item.question_text[:60])
            continue
        q = DiagnosticQuestion(topic_id=topic_id, **item.model_dump())
        db.add(q)
        await db.flush()
        created.append(q.id)
    await db.commit()
    return {"created_ids": created, "created_count": len(created), "skipped_count": len(skipped)}


@router.post("/topics/{topic_id}/diagnostics/draft")
async def draft_diagnostics(
    topic_id: str,
    payload: DiagnosticDraftPayload,
    db: AsyncSession = Depends(get_db),
):
    from ..services import diagnostic_bank as bank
    from ..generation import openrouter

    topic = await db.get(Topic, topic_id)
    if topic is None:
        raise HTTPException(404, "Topic not found")
    drafts = await bank.draft_questions(
        db,
        topic,
        concept_ids=payload.concept_ids,
        count_per_concept=payload.count_per_concept,
    )
    return {
        "source": "ai" if openrouter.is_configured() else "stub",
        "drafts": drafts,
        "count": len(drafts),
    }


@router.patch("/diagnostics/{question_id}")
async def update_diagnostic(
    question_id: str,
    payload: DiagnosticQuestionPayload,
    db: AsyncSession = Depends(get_db),
):
    from ..services import diagnostic_bank as bank

    q = await db.get(DiagnosticQuestion, question_id)
    if q is None:
        raise HTTPException(404, "Question not found")
    node = await db.get(ConceptNode, payload.concept_node_id)
    if node is None or node.topic_id != q.topic_id:
        raise HTTPException(404, "Concept not found in this topic")
    err = bank.validate_question_payload(payload.model_dump())
    if err:
        raise HTTPException(422, err)
    for k, v in payload.model_dump().items():
        setattr(q, k, v)
    await db.commit()
    return {"ok": True}


@router.delete("/diagnostics/{question_id}")
async def delete_diagnostic(question_id: str, db: AsyncSession = Depends(get_db)):
    q = await db.get(DiagnosticQuestion, question_id)
    if q is None:
        raise HTTPException(404, "Question not found")
    await db.delete(q)
    await db.commit()
    return {"ok": True}


@router.post("/topics/{topic_id}/nodes")
async def create_node(topic_id: str, payload: ConceptNodePayload, db: AsyncSession = Depends(get_db)):
    if await db.get(Topic, topic_id) is None:
        raise HTTPException(404, "Topic not found")
    node = ConceptNode(topic_id=topic_id, **payload.model_dump())
    db.add(node)
    await db.commit()
    return {"id": node.id}


@router.patch("/nodes/{node_id}")
async def update_node(node_id: str, payload: ConceptNodePayload, db: AsyncSession = Depends(get_db)):
    node = await db.get(ConceptNode, node_id)
    if node is None:
        raise HTTPException(404, "Node not found")
    for k, v in payload.model_dump().items():
        setattr(node, k, v)
    await db.commit()
    return {"ok": True}


@router.delete("/nodes/{node_id}")
async def delete_node(node_id: str, db: AsyncSession = Depends(get_db)):
    node = await db.get(ConceptNode, node_id)
    if node is None:
        raise HTTPException(404, "Node not found")
    await db.execute(delete(DiagnosticQuestion).where(DiagnosticQuestion.concept_node_id == node_id))
    await db.execute(delete(LessonCompletion).where(LessonCompletion.concept_node_id == node_id))
    await db.execute(delete(ConceptVisit).where(ConceptVisit.concept_node_id == node_id))
    await db.execute(delete(GeneratedContent).where(GeneratedContent.concept_node_id == node_id))
    await db.execute(delete(ConceptEdge).where(
        (ConceptEdge.from_concept_id == node_id) | (ConceptEdge.to_concept_id == node_id)
    ))
    await db.delete(node)
    await db.commit()
    return {"ok": True}


async def _would_create_cycle(db: AsyncSession, topic_id: str, from_id: str, to_id: str) -> bool:
    """Adding from->to creates a cycle iff `from` is reachable from `to`."""
    from ..services.knowledge_graph import load_topic_graph

    kg = await load_topic_graph(db, topic_id)
    return kg.would_create_cycle(from_id, to_id)


@router.post("/topics/{topic_id}/edges")
async def create_edge(topic_id: str, payload: ConceptEdgePayload, db: AsyncSession = Depends(get_db)):
    from_node = await db.get(ConceptNode, payload.from_concept_id)
    to_node = await db.get(ConceptNode, payload.to_concept_id)
    if not from_node or not to_node or from_node.topic_id != topic_id or to_node.topic_id != topic_id:
        raise HTTPException(404, "Both concepts must exist in this topic")
    if payload.from_concept_id == payload.to_concept_id:
        raise HTTPException(422, "A concept cannot be its own prerequisite")
    if await _would_create_cycle(db, topic_id, payload.from_concept_id, payload.to_concept_id):
        raise HTTPException(422, "Edge would create a cycle — the graph must stay a DAG")
    edge = ConceptEdge(
        topic_id=topic_id,
        from_concept_id=payload.from_concept_id,
        to_concept_id=payload.to_concept_id,
        edge_type=payload.edge_type,
    )
    db.add(edge)
    await db.commit()
    return {"id": edge.id}


class ConceptEdgeUpdatePayload(BaseModel):
    edge_type: str = Field(pattern="^(required|recommended)$")


@router.patch("/edges/{edge_id}")
async def update_edge(edge_id: str, payload: ConceptEdgeUpdatePayload, db: AsyncSession = Depends(get_db)):
    edge = await db.get(ConceptEdge, edge_id)
    if edge is None:
        raise HTTPException(404, "Edge not found")
    edge.edge_type = payload.edge_type
    await db.commit()
    return {"ok": True}


@router.delete("/edges/{edge_id}")
async def delete_edge(edge_id: str, db: AsyncSession = Depends(get_db)):
    edge = await db.get(ConceptEdge, edge_id)
    if edge is None:
        raise HTTPException(404, "Edge not found")
    await db.delete(edge)
    await db.commit()
    return {"ok": True}


# ---------- GenerationContract ----------

class ContractPayload(BaseModel):
    persona_text: str
    structural_template: str
    constraints_text: str


@router.get("/contracts")
async def list_contracts(db: AsyncSession = Depends(get_db)):
    contracts = (
        await db.execute(select(GenerationContract).order_by(GenerationContract.version.desc()))
    ).scalars().all()
    return [
        {
            "id": c.id, "version": c.version, "is_active": c.is_active,
            "persona_text": c.persona_text, "structural_template": c.structural_template,
            "constraints_text": c.constraints_text, "created_at": c.created_at.isoformat(),
        }
        for c in contracts
    ]


@router.post("/contracts")
async def create_contract_version(payload: ContractPayload, db: AsyncSession = Depends(get_db)):
    """Saving always creates a NEW version and activates it; old versions are retained."""
    max_version = (
        await db.execute(select(func.coalesce(func.max(GenerationContract.version), 0)))
    ).scalar_one()
    active = (
        await db.execute(select(GenerationContract).where(GenerationContract.is_active.is_(True)))
    ).scalars().all()
    for c in active:
        c.is_active = False
    contract = GenerationContract(version=max_version + 1, is_active=True, **payload.model_dump())
    db.add(contract)
    await db.commit()
    return {"id": contract.id, "version": contract.version}


# ---------- Content review queue (read-only in v1) ----------

@router.get("/content")
async def review_content(
    topic_id: str | None = None,
    concept_node_id: str | None = None,
    status: str | None = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    query = select(GeneratedContent).order_by(GeneratedContent.created_at.desc()).limit(min(limit, 200))
    if topic_id:
        query = query.where(GeneratedContent.topic_id == topic_id)
    if concept_node_id:
        query = query.where(GeneratedContent.concept_node_id == concept_node_id)
    if status:
        query = query.where(GeneratedContent.status == status)
    items = (await db.execute(query)).scalars().all()
    node_titles = dict((await db.execute(select(ConceptNode.id, ConceptNode.title))).all())
    return [
        {
            "id": c.id, "signature": c.signature, "signature_inputs": c.signature_inputs,
            "topic_id": c.topic_id, "concept_node_id": c.concept_node_id,
            "concept_title": node_titles.get(c.concept_node_id),
            "status": c.status, "model_used": c.model_used,
            "generation_contract_version": c.generation_contract_version,
            "created_at": c.created_at.isoformat(), "error": c.error,
        }
        for c in items
    ]


@router.get("/content/{content_id}")
async def review_content_detail(content_id: str, db: AsyncSession = Depends(get_db)):
    c = await db.get(GeneratedContent, content_id)
    if c is None:
        raise HTTPException(404, "Content not found")
    return {
        "id": c.id, "signature": c.signature, "signature_inputs": c.signature_inputs,
        "topic_id": c.topic_id, "concept_node_id": c.concept_node_id,
        "status": c.status, "model_used": c.model_used,
        "generation_contract_version": c.generation_contract_version,
        "lesson_body": c.lesson_body, "quiz_body": c.quiz_body,
        "created_at": c.created_at.isoformat(), "error": c.error,
    }


# ---------- Organizations & billing (platform admin) ----------

class OrgAdminPatch(BaseModel):
    name: str | None = None
    plan_tier: str | None = Field(default=None, pattern="^(trial|team|business)$")
    seat_limit: int | None = Field(default=None, ge=1, le=500)
    subscription_status: str | None = Field(
        default=None,
        pattern="^(trialing|active|past_due|canceled|incomplete)$",
    )


@router.get("/organizations")
async def list_organizations(db: AsyncSession = Depends(get_db)):
    orgs = (
        await db.execute(select(Organization).order_by(Organization.created_at.desc()))
    ).scalars().all()
    out = []
    for org in orgs:
        seat_count = await org_service.active_seat_count(db, org.id)
        owners = (
            await db.execute(
                select(User.email, User.display_name, OrgMembership.role)
                .join(OrgMembership, OrgMembership.user_id == User.id)
                .where(
                    OrgMembership.organization_id == org.id,
                    OrgMembership.status == "active",
                    OrgMembership.role.in_(("owner", "manager")),
                )
            )
        ).all()
        out.append(
            {
                **org_service.org_dict(org, seat_count=seat_count),
                "stripe_customer_id": org.stripe_customer_id,
                "stripe_subscription_id": org.stripe_subscription_id,
                "managers": [
                    {"email": email, "display_name": name, "role": role}
                    for email, name, role in owners
                ],
            }
        )
    return {
        "organizations": out,
        "summary": {
            "total_orgs": len(out),
            "active_subs": sum(1 for o in out if o["subscription_status"] == "active"),
            "trialing": sum(1 for o in out if o["subscription_status"] == "trialing"),
            "past_due": sum(1 for o in out if o["subscription_status"] == "past_due"),
            "seats_used": sum(o["seat_count"] or 0 for o in out),
            # List prices are GBP: Team £79, Business £129 per seat / month.
            "currency": "gbp",
            "estimated_mrr": sum(
                (o["seat_count"] or 0)
                * (79 if o["plan_tier"] == "team" else 129 if o["plan_tier"] == "business" else 0)
                for o in out
                if o["subscription_status"] == "active"
            ),
        },
    }


@router.get("/organizations/{org_id}")
async def get_organization(org_id: str, db: AsyncSession = Depends(get_db)):
    org = await db.get(Organization, org_id)
    if org is None:
        raise HTTPException(404, "Organization not found")
    seat_count = await org_service.active_seat_count(db, org.id)
    members = (
        await db.execute(
            select(OrgMembership, User)
            .join(User, User.id == OrgMembership.user_id)
            .where(
                OrgMembership.organization_id == org_id,
                OrgMembership.status == "active",
            )
            .order_by(OrgMembership.created_at.asc())
        )
    ).all()
    topics = (
        await db.execute(
            select(Topic).where(Topic.organization_id == org_id, Topic.is_active.is_(True))
        )
    ).scalars().all()
    return {
        "organization": {
            **org_service.org_dict(org, seat_count=seat_count),
            "stripe_customer_id": org.stripe_customer_id,
            "stripe_subscription_id": org.stripe_subscription_id,
        },
        "members": [
            {
                "user_id": u.id,
                "email": u.email,
                "display_name": u.display_name or u.email,
                "role": m.role,
            }
            for m, u in members
        ],
        "company_topics": [
            {"id": t.id, "name": t.name, "cloned_from_topic_id": t.cloned_from_topic_id}
            for t in topics
        ],
    }


@router.patch("/organizations/{org_id}")
async def patch_organization(
    org_id: str,
    payload: OrgAdminPatch,
    db: AsyncSession = Depends(get_db),
):
    """Platform admin can adjust plan/seats/status (e.g. design-partner comps)."""
    org = await db.get(Organization, org_id)
    if org is None:
        raise HTTPException(404, "Organization not found")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        if v is not None:
            setattr(org, k, v)
    await db.commit()
    seat_count = await org_service.active_seat_count(db, org.id)
    return org_service.org_dict(org, seat_count=seat_count)


@router.get("/organizations/{org_id}/analytics")
async def organization_analytics(org_id: str, db: AsyncSession = Depends(get_db)):
    org = await db.get(Organization, org_id)
    if org is None:
        raise HTTPException(404, "Organization not found")

    member_ids = list(
        (
            await db.execute(
                select(OrgMembership.user_id).where(
                    OrgMembership.organization_id == org_id,
                    OrgMembership.status == "active",
                )
            )
        ).scalars().all()
    )
    goals = (
        await db.execute(select(UserGoal).where(UserGoal.organization_id == org_id))
    ).scalars().all()
    goals_by_status: dict[str, int] = {}
    root_gap_counts: dict[str, int] = {}
    for g in goals:
        goals_by_status[g.status] = goals_by_status.get(g.status, 0) + 1
        if g.status == "active":
            for cid in g.root_gap_concepts or []:
                root_gap_counts[cid] = root_gap_counts.get(cid, 0) + 1

    org_topic_ids = list(
        (
            await db.execute(
                select(Topic.id).where(Topic.organization_id == org_id)
            )
        ).scalars().all()
    )
    goal_ids = [g.id for g in goals]
    completions_by_concept: dict[str, int] = {}
    avg_quiz_by_concept: dict[str, float] = {}
    if goal_ids:
        completions_by_concept = dict(
            (
                await db.execute(
                    select(LessonCompletion.concept_node_id, func.count())
                    .where(LessonCompletion.user_goal_id.in_(goal_ids))
                    .group_by(LessonCompletion.concept_node_id)
                )
            ).all()
        )
        avg_quiz_by_concept = {
            cid: round(float(avg), 1)
            for cid, avg in (
                await db.execute(
                    select(LessonCompletion.concept_node_id, func.avg(LessonCompletion.quiz_score))
                    .where(LessonCompletion.user_goal_id.in_(goal_ids))
                    .group_by(LessonCompletion.concept_node_id)
                )
            ).all()
        }
    if org_topic_ids:
        cache_stats = dict(
            (
                await db.execute(
                    select(GeneratedContent.status, func.count())
                    .where(GeneratedContent.topic_id.in_(org_topic_ids))
                    .group_by(GeneratedContent.status)
                )
            ).all()
        )
    else:
        cache_stats = {}

    node_titles = dict((await db.execute(select(ConceptNode.id, ConceptNode.title))).all())
    return {
        "organization_id": org_id,
        "member_count": len(member_ids),
        "total_goals": len(goals),
        "goals_by_status": goals_by_status,
        "generated_content_by_status": cache_stats,
        "concept_stats": [
            {
                "concept_node_id": cid,
                "title": node_titles.get(cid, cid),
                "completions": count,
                "avg_quiz_score": avg_quiz_by_concept.get(cid),
            }
            for cid, count in sorted(completions_by_concept.items(), key=lambda kv: -kv[1])
        ],
        "common_root_gaps": [
            {"concept_node_id": cid, "title": node_titles.get(cid, cid), "user_count": count}
            for cid, count in sorted(root_gap_counts.items(), key=lambda kv: -kv[1])[:15]
        ],
    }


@router.get("/organizations/{org_id}/content")
async def organization_content(
    org_id: str,
    status: str | None = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    org = await db.get(Organization, org_id)
    if org is None:
        raise HTTPException(404, "Organization not found")
    org_topic_ids = list(
        (
            await db.execute(select(Topic.id).where(Topic.organization_id == org_id))
        ).scalars().all()
    )
    if not org_topic_ids:
        return []
    query = (
        select(GeneratedContent)
        .where(GeneratedContent.topic_id.in_(org_topic_ids))
        .order_by(GeneratedContent.created_at.desc())
        .limit(min(limit, 200))
    )
    if status:
        query = query.where(GeneratedContent.status == status)
    items = (await db.execute(query)).scalars().all()
    node_titles = dict((await db.execute(select(ConceptNode.id, ConceptNode.title))).all())
    return [
        {
            "id": c.id,
            "topic_id": c.topic_id,
            "concept_node_id": c.concept_node_id,
            "concept_title": node_titles.get(c.concept_node_id),
            "status": c.status,
            "model_used": c.model_used,
            "generation_contract_version": c.generation_contract_version,
            "created_at": c.created_at.isoformat(),
            "error": c.error,
        }
        for c in items
    ]


# ---------- Analytics (legacy global — prefer org-scoped) ----------

@router.get("/analytics")
async def analytics(db: AsyncSession = Depends(get_db)):
    total_users = (await db.execute(select(func.count(User.id)))).scalar_one()
    total_goals = (await db.execute(select(func.count(UserGoal.id)))).scalar_one()
    goals_by_status = dict(
        (await db.execute(select(UserGoal.status, func.count()).group_by(UserGoal.status))).all()
    )
    return {
        "total_users": total_users,
        "total_goals": total_goals,
        "goals_by_status": goals_by_status,
        "note": "Prefer GET /admin/organizations/{id}/analytics for tenant oversight.",
    }


@router.get("/inquiries")
async def list_inquiries(db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(select(ContactInquiry).order_by(ContactInquiry.created_at.desc()).limit(100))
    ).scalars().all()
    return [
        {
            "id": row.id,
            "name": row.name,
            "email": row.email,
            "company": row.company,
            "team_size": row.team_size,
            "message": row.message,
            "emailed": row.emailed,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
        for row in rows
    ]
