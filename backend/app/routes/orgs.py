"""Organization CRUD, invites, manager dashboard, and company skill graphs."""

from __future__ import annotations

import csv
import io
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth import get_current_user
from ..config import settings
from ..database import get_db
from ..models import (
    Category,
    ConceptEdge,
    ConceptNode,
    CourseBuild,
    CourseMaterial,
    LessonCompletion,
    OrgInvite,
    OrgMembership,
    Organization,
    Streak,
    Topic,
    User,
    UserGoal,
    XPLedger,
    new_id,
)
from ..services import course_curator, curriculum_builder, orgs as org_service
from ..services import xp as xp_service
from ..services.extract_text import ALLOWED_EXTENSIONS
from ..tasks.course_build import build_course_from_materials

router = APIRouter(prefix="/orgs")


class CreateOrgPayload(BaseModel):
    name: str = Field(min_length=2, max_length=200)


class InvitePayload(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    role: str = Field(default="learner", pattern="^(manager|learner)$")


class AcceptInvitePayload(BaseModel):
    token: str


class CloneTopicPayload(BaseModel):
    source_topic_id: str
    name: str | None = None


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


class ConceptEdgeUpdatePayload(BaseModel):
    edge_type: str = Field(pattern="^(required|recommended)$")


def _membership_dict(m: OrgMembership, user: User | None = None) -> dict:
    return {
        "id": m.id,
        "user_id": m.user_id,
        "organization_id": m.organization_id,
        "role": m.role,
        "status": m.status,
        "email": user.email if user else None,
        "display_name": (user.display_name if user else None) or (user.email if user else None),
    }


@router.get("/mine")
async def my_org(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    mem = await org_service.primary_membership(db, user.id)
    if mem is None:
        return {"organization": None, "membership": None}
    org = await db.get(Organization, mem.organization_id)
    seat_count = await org_service.active_seat_count(db, org.id)
    return {
        "organization": org_service.org_dict(org, seat_count=seat_count),
        "membership": _membership_dict(mem, user),
    }


@router.post("")
async def create_org(
    payload: CreateOrgPayload,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org = await org_service.create_organization(db, user, payload.name)
    seat_count = await org_service.active_seat_count(db, org.id)
    return org_service.org_dict(org, seat_count=seat_count)


@router.post("/invites/accept")
async def accept_invite(
    payload: AcceptInvitePayload,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org = await org_service.accept_invite(db, user, payload.token)
    seat_count = await org_service.active_seat_count(db, org.id)
    return org_service.org_dict(org, seat_count=seat_count)


@router.get("/{org_id}")
async def get_org(
    org_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org, mem = await org_service.require_membership(db, user, org_id)
    seat_count = await org_service.active_seat_count(db, org.id)
    return {
        "organization": org_service.org_dict(org, seat_count=seat_count),
        "membership": _membership_dict(mem, user),
    }


@router.post("/{org_id}/invites")
async def invite_member(
    org_id: str,
    payload: InvitePayload,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org, _ = await org_service.require_membership(db, user, org_id, manager=True)
    invite = await org_service.create_invite(
        db, org, email=payload.email, role=payload.role, invited_by=user
    )
    return {
        "id": invite.id,
        "email": invite.email,
        "role": invite.role,
        "token": invite.token,
        "status": invite.status,
        "expires_at": invite.expires_at.isoformat() if invite.expires_at else None,
        "accept_path": f"/org/join?token={invite.token}",
    }


@router.get("/{org_id}/invites")
async def list_invites(
    org_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await org_service.require_membership(db, user, org_id, manager=True)
    invites = (
        await db.execute(
            select(OrgInvite)
            .where(OrgInvite.organization_id == org_id)
            .order_by(OrgInvite.created_at.desc())
        )
    ).scalars().all()
    return [
        {
            "id": i.id,
            "email": i.email,
            "role": i.role,
            "token": i.token,
            "status": i.status,
            "expires_at": i.expires_at.isoformat() if i.expires_at else None,
            "created_at": i.created_at.isoformat(),
        }
        for i in invites
    ]


@router.get("/{org_id}/members")
async def list_members(
    org_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await org_service.require_membership(db, user, org_id, manager=True)
    rows = (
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
    return [_membership_dict(m, u) for m, u in rows]


# ---------- Manager dashboard ----------

@router.get("/{org_id}/dashboard")
async def manager_dashboard(
    org_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org, _ = await org_service.require_membership(db, user, org_id, manager=True)
    if org.plan_tier == "team" and org.subscription_status == "active":
        # Team plan: roster only; Business/trial get full heatmap
        pass

    member_rows = (
        await db.execute(
            select(OrgMembership, User)
            .join(User, User.id == OrgMembership.user_id)
            .where(
                OrgMembership.organization_id == org_id,
                OrgMembership.status == "active",
            )
        )
    ).all()
    member_ids = [m.user_id for m, _ in member_rows]

    goals = []
    if member_ids:
        goals = (
            await db.execute(
                select(UserGoal, Topic.name)
                .join(Topic, Topic.id == UserGoal.topic_id)
                .where(UserGoal.user_id.in_(member_ids))
            )
        ).all()

    streaks = {}
    if member_ids:
        for s in (
            await db.execute(select(Streak).where(Streak.user_id.in_(member_ids)))
        ).scalars().all():
            streaks[s.user_id] = s

    goals_by_user: dict[str, list] = {}
    root_gap_counts: dict[str, int] = {}
    for goal, topic_name in goals:
        goals_by_user.setdefault(goal.user_id, []).append(
            {
                "goal_id": goal.id,
                "topic_id": goal.topic_id,
                "topic_name": topic_name,
                "status": goal.status,
                "level_score": goal.level_score,
                "completed_concepts": len(goal.completed_concepts or []),
                "root_gap_concepts": goal.root_gap_concepts or [],
            }
        )
        for cid in goal.root_gap_concepts or []:
            root_gap_counts[cid] = root_gap_counts.get(cid, 0) + 1

    node_titles = dict((await db.execute(select(ConceptNode.id, ConceptNode.title))).all())

    roster = []
    for mem, u in member_rows:
        total = await xp_service.total_xp(db, u.id)
        streak = streaks.get(u.id)
        last_xp = (
            await db.execute(
                select(XPLedger.created_at)
                .where(XPLedger.user_id == u.id)
                .order_by(XPLedger.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        roster.append(
            {
                "user_id": u.id,
                "email": u.email,
                "display_name": u.display_name or u.email,
                "role": mem.role,
                "total_xp": total,
                "streak": streak.current_streak if streak else 0,
                "last_active": last_xp.isoformat() if last_xp else None,
                "goals": goals_by_user.get(u.id, []),
            }
        )

    # Completion / drop-off by concept among org members
    concept_stats = []
    if member_ids:
        completions = dict(
            (
                await db.execute(
                    select(LessonCompletion.concept_node_id, func.count())
                    .where(LessonCompletion.user_id.in_(member_ids))
                    .group_by(LessonCompletion.concept_node_id)
                )
            ).all()
        )
        avg_quiz = {
            cid: round(float(avg), 1)
            for cid, avg in (
                await db.execute(
                    select(
                        LessonCompletion.concept_node_id,
                        func.avg(LessonCompletion.quiz_score),
                    )
                    .where(LessonCompletion.user_id.in_(member_ids))
                    .group_by(LessonCompletion.concept_node_id)
                )
            ).all()
        }
        concept_stats = [
            {
                "concept_node_id": cid,
                "title": node_titles.get(cid, cid),
                "completions": count,
                "avg_quiz_score": avg_quiz.get(cid),
            }
            for cid, count in sorted(completions.items(), key=lambda kv: -kv[1])
        ]

    include_heatmap = org.plan_tier != "team" or org.subscription_status == "trialing"
    return {
        "organization": org_service.org_dict(
            org, seat_count=await org_service.active_seat_count(db, org.id)
        ),
        "roster": roster,
        "gap_heatmap": [
            {
                "concept_node_id": cid,
                "title": node_titles.get(cid, cid),
                "learner_count": count,
            }
            for cid, count in sorted(root_gap_counts.items(), key=lambda kv: -kv[1])[:25]
        ]
        if include_heatmap
        else [],
        "concept_stats": concept_stats if include_heatmap else [],
        "manager_features": include_heatmap,
    }


@router.get("/{org_id}/export.csv")
async def export_csv(
    org_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org, _ = await org_service.require_membership(db, user, org_id, manager=True)
    if org.plan_tier == "team" and org.subscription_status not in ("trialing",):
        raise HTTPException(403, "CSV export requires Business plan")

    dash = await manager_dashboard(org_id, user, db)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "display_name",
            "email",
            "role",
            "total_xp",
            "streak",
            "last_active",
            "topic",
            "level_score",
            "status",
            "completed_concepts",
        ]
    )
    for row in dash["roster"]:
        goals = row["goals"] or [None]
        for g in goals:
            writer.writerow(
                [
                    row["display_name"],
                    row["email"],
                    row["role"],
                    row["total_xp"],
                    row["streak"],
                    row["last_active"] or "",
                    g["topic_name"] if g else "",
                    g["level_score"] if g else "",
                    g["status"] if g else "",
                    g["completed_concepts"] if g else "",
                ]
            )
    buf.seek(0)
    filename = f"upvex-{org.slug}-roster-{datetime.now(timezone.utc).date()}.csv"
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ---------- Company skill graphs ----------

@router.get("/{org_id}/topics")
async def list_org_topics(
    org_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await org_service.require_membership(db, user, org_id)
    topics = (
        await db.execute(
            select(Topic).where(
                Topic.organization_id == org_id,
                Topic.is_active.is_(True),
            )
        )
    ).scalars().all()
    counts = dict(
        (
            await db.execute(
                select(ConceptNode.topic_id, func.count()).group_by(ConceptNode.topic_id)
            )
        ).all()
    )
    return [
        {
            "id": t.id,
            "name": t.name,
            "description": t.description,
            "cloned_from_topic_id": t.cloned_from_topic_id,
            "concept_count": counts.get(t.id, 0),
        }
        for t in topics
    ]


@router.post("/{org_id}/topics/clone")
async def clone_topic(
    org_id: str,
    payload: CloneTopicPayload,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org, _ = await org_service.require_membership(db, user, org_id, manager=True)
    if org.plan_tier == "team" and org.subscription_status == "active":
        raise HTTPException(403, "Company skill graphs require Business plan")
    topic = await org_service.clone_topic_for_org(
        db,
        source_topic_id=payload.source_topic_id,
        org=org,
        name=payload.name,
        created_by=user,
    )
    return {"id": topic.id, "name": topic.name}


async def _require_org_topic(
    db: AsyncSession, user: User, org_id: str, topic_id: str, *, manager: bool = True
) -> Topic:
    await org_service.require_membership(db, user, org_id, manager=manager)
    topic = await db.get(Topic, topic_id)
    if topic is None or topic.organization_id != org_id:
        raise HTTPException(404, "Org topic not found")
    return topic


@router.get("/{org_id}/topics/{topic_id}/graph")
async def get_org_graph(
    org_id: str,
    topic_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    topic = await _require_org_topic(db, user, org_id, topic_id, manager=False)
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
                "id": n.id,
                "title": n.title,
                "learning_objective": n.learning_objective,
                "difficulty_tag": n.difficulty_tag,
                "bloom_level": n.bloom_level,
                "estimated_duration_mins": n.estimated_duration_mins,
                "is_root": n.is_root,
            }
            for n in nodes
        ],
        "edges": [
            {
                "id": e.id,
                "from": e.from_concept_id,
                "to": e.to_concept_id,
                "type": e.edge_type,
            }
            for e in edges
        ],
    }


@router.post("/{org_id}/topics/{topic_id}/nodes")
async def create_org_node(
    org_id: str,
    topic_id: str,
    payload: ConceptNodePayload,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _require_org_topic(db, user, org_id, topic_id)
    node = ConceptNode(topic_id=topic_id, **payload.model_dump())
    db.add(node)
    await db.commit()
    return {"id": node.id}


@router.patch("/{org_id}/nodes/{node_id}")
async def update_org_node(
    org_id: str,
    node_id: str,
    payload: ConceptNodePayload,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    node = await db.get(ConceptNode, node_id)
    if node is None:
        raise HTTPException(404, "Node not found")
    await _require_org_topic(db, user, org_id, node.topic_id)
    for k, v in payload.model_dump().items():
        setattr(node, k, v)
    await db.commit()
    return {"ok": True}


@router.delete("/{org_id}/nodes/{node_id}")
async def delete_org_node(
    org_id: str,
    node_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    node = await db.get(ConceptNode, node_id)
    if node is None:
        raise HTTPException(404, "Node not found")
    await _require_org_topic(db, user, org_id, node.topic_id)
    await db.execute(
        delete(ConceptEdge).where(
            (ConceptEdge.from_concept_id == node_id)
            | (ConceptEdge.to_concept_id == node_id)
        )
    )
    await db.delete(node)
    await db.commit()
    return {"ok": True}


async def _would_create_cycle(
    db: AsyncSession, topic_id: str, from_id: str, to_id: str
) -> bool:
    edges = (
        await db.execute(select(ConceptEdge).where(ConceptEdge.topic_id == topic_id))
    ).scalars().all()
    adjacency: dict[str, list[str]] = {}
    for e in edges:
        adjacency.setdefault(e.from_concept_id, []).append(e.to_concept_id)
    stack, seen = [to_id], set()
    while stack:
        current = stack.pop()
        if current == from_id:
            return True
        if current in seen:
            continue
        seen.add(current)
        stack.extend(adjacency.get(current, []))
    return False


@router.post("/{org_id}/topics/{topic_id}/edges")
async def create_org_edge(
    org_id: str,
    topic_id: str,
    payload: ConceptEdgePayload,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _require_org_topic(db, user, org_id, topic_id)
    from_node = await db.get(ConceptNode, payload.from_concept_id)
    to_node = await db.get(ConceptNode, payload.to_concept_id)
    if (
        not from_node
        or not to_node
        or from_node.topic_id != topic_id
        or to_node.topic_id != topic_id
    ):
        raise HTTPException(404, "Both concepts must exist in this topic")
    if payload.from_concept_id == payload.to_concept_id:
        raise HTTPException(422, "A concept cannot be its own prerequisite")
    if await _would_create_cycle(
        db, topic_id, payload.from_concept_id, payload.to_concept_id
    ):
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


@router.patch("/{org_id}/edges/{edge_id}")
async def update_org_edge(
    org_id: str,
    edge_id: str,
    payload: ConceptEdgeUpdatePayload,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    edge = await db.get(ConceptEdge, edge_id)
    if edge is None:
        raise HTTPException(404, "Edge not found")
    await _require_org_topic(db, user, org_id, edge.topic_id)
    edge.edge_type = payload.edge_type
    await db.commit()
    return {"ok": True}


@router.delete("/{org_id}/edges/{edge_id}")
async def delete_org_edge(
    org_id: str,
    edge_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    edge = await db.get(ConceptEdge, edge_id)
    if edge is None:
        raise HTTPException(404, "Edge not found")
    await _require_org_topic(db, user, org_id, edge.topic_id)
    await db.delete(edge)
    await db.commit()
    return {"ok": True}


# ---------- Course from materials (MVP) ----------

def _safe_filename(name: str) -> str:
    base = Path(name).name
    return re.sub(r"[^\w.\-]+", "_", base)[:180] or "file"


def _course_build_dict(b: CourseBuild) -> dict:
    return {
        "id": b.id,
        "organization_id": b.organization_id,
        "title": b.title,
        "description": b.description,
        "status": b.status,
        "topic_id": b.topic_id,
        "error": b.error,
        "curation": course_curator.public_state(b.curation) if b.curation else None,
        "created_at": b.created_at.isoformat() if b.created_at else None,
        "updated_at": b.updated_at.isoformat() if b.updated_at else None,
    }


class GuidePayload(BaseModel):
    build_id: str | None = None
    message: str = ""
    suggestion_id: str | None = None
    drop_concept_id: str | None = None
    edit_field: str | None = None
    edit_value: str | None = None


async def _assert_course_capacity(db: AsyncSession, org: Organization) -> None:
    existing = int(
        (
            await db.execute(
                select(func.count())
                .select_from(Topic)
                .where(Topic.organization_id == org.id, Topic.is_active.is_(True))
            )
        ).scalar_one()
    )
    pending = int(
        (
            await db.execute(
                select(func.count())
                .select_from(CourseBuild)
                .where(
                    CourseBuild.organization_id == org.id,
                    CourseBuild.status.in_(("pending", "extracting", "generating")),
                )
            )
        ).scalar_one()
    )
    cap = curriculum_builder.org_topic_cap(org.plan_tier)
    if existing + pending >= cap:
        raise HTTPException(
            402,
            f"Company course limit reached ({cap} for {org.plan_tier} plan). Upgrade or archive a topic.",
        )


@router.post("/{org_id}/courses")
async def create_course_from_materials(
    org_id: str,
    title: str = Form(...),
    description: str = Form(""),
    category_id: str | None = Form(None),
    files: list[UploadFile] = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org, _ = await org_service.require_membership(db, user, org_id, manager=True)
    org_service.assert_generation_allowed(org)

    existing = int(
        (
            await db.execute(
                select(func.count())
                .select_from(Topic)
                .where(Topic.organization_id == org_id, Topic.is_active.is_(True))
            )
        ).scalar_one()
    )
    pending = int(
        (
            await db.execute(
                select(func.count())
                .select_from(CourseBuild)
                .where(
                    CourseBuild.organization_id == org_id,
                    CourseBuild.status.in_(("pending", "extracting", "generating")),
                )
            )
        ).scalar_one()
    )
    cap = curriculum_builder.org_topic_cap(org.plan_tier)
    if existing + pending >= cap:
        raise HTTPException(
            402,
            f"Company course limit reached ({cap} for {org.plan_tier} plan). Upgrade or archive a topic.",
        )

    if not files:
        raise HTTPException(422, "Upload at least one file")
    if len(files) > settings.max_files_per_course:
        raise HTTPException(422, f"Max {settings.max_files_per_course} files per course")

    if category_id and await db.get(Category, category_id) is None:
        raise HTTPException(404, "Category not found")

    build = CourseBuild(
        organization_id=org_id,
        created_by_user_id=user.id,
        category_id=category_id,
        title=title.strip()[:200],
        description=(description or "").strip(),
        status="pending",
    )
    db.add(build)
    await db.flush()

    root = Path(settings.upload_dir) / org_id / build.id
    root.mkdir(parents=True, exist_ok=True)

    saved = 0
    for uf in files:
        raw_name = uf.filename or "upload.bin"
        suffix = Path(raw_name).suffix.lower()
        if suffix not in ALLOWED_EXTENSIONS:
            shutil.rmtree(root, ignore_errors=True)
            raise HTTPException(
                422,
                f"Unsupported type '{suffix}' for {raw_name}. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
            )
        data = await uf.read()
        if len(data) > settings.max_upload_bytes:
            shutil.rmtree(root, ignore_errors=True)
            raise HTTPException(
                422,
                f"{raw_name} exceeds {settings.max_upload_bytes // (1024 * 1024)} MB limit",
            )
        if not data:
            continue
        dest = root / f"{new_id()}_{_safe_filename(raw_name)}"
        dest.write_bytes(data)
        db.add(
            CourseMaterial(
                course_build_id=build.id,
                filename=raw_name[:255],
                content_type=uf.content_type or "",
                size_bytes=len(data),
                storage_path=str(dest),
                extract_status="pending",
            )
        )
        saved += 1

    if saved == 0:
        shutil.rmtree(root, ignore_errors=True)
        raise HTTPException(422, "No non-empty files uploaded")

    await db.commit()
    await db.refresh(build)
    build_course_from_materials.delay(build.id)
    return _course_build_dict(build)


@router.post("/{org_id}/courses/guide")
async def guide_course(
    org_id: str,
    payload: GuidePayload,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """One turn of the course interview. Creates a draft on the first call."""
    await org_service.require_membership(db, user, org_id, manager=True)
    if payload.build_id:
        build = await db.get(CourseBuild, payload.build_id)
        if build is None or build.organization_id != org_id:
            raise HTTPException(404, "Course build not found")
        if build.status not in ("curating", "failed") or build.topic_id:
            raise HTTPException(409, "This course is already being built.")
        build.status = "curating"
    else:
        build = CourseBuild(
            organization_id=org_id,
            created_by_user_id=user.id,
            title="New course",
            description="",
            status="curating",
            curation=course_curator.opening(),
        )
        db.add(build)
        await db.flush()

    state = await course_curator.curate(
        build.curation,
        payload.message,
        suggestion_id=payload.suggestion_id,
        drop_concept_id=payload.drop_concept_id,
        edit_field=payload.edit_field,
        edit_value=payload.edit_value,
    )
    build.curation = state
    subject = (state.get("subject") or "").strip()
    build.title = (subject or "New course")[:200]
    audience = (state.get("audience") or "").strip()
    outcomes = "; ".join(state.get("outcomes") or [])
    build.description = "\n".join(part for part in (audience, outcomes) if part)[:4000]
    await db.commit()
    await db.refresh(build)
    return _course_build_dict(build)


@router.post("/{org_id}/courses/{build_id}/build")
async def build_guided_course(
    org_id: str,
    build_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Turn a finished brief into a skill graph. No upload required."""
    org, _ = await org_service.require_membership(db, user, org_id, manager=True)
    org_service.assert_generation_allowed(org)
    build = await db.get(CourseBuild, build_id)
    if build is None or build.organization_id != org_id:
        raise HTTPException(404, "Course build not found")
    if build.status != "curating":
        raise HTTPException(409, "This course is already being built.")
    ok, reason = course_curator.ready(build.curation or {})
    if not ok:
        raise HTTPException(422, reason)
    await _assert_course_capacity(db, org)
    build.status = "pending"
    await db.commit()
    build_course_from_materials.delay(build.id)
    await db.refresh(build)
    return _course_build_dict(build)


@router.get("/{org_id}/courses")
async def list_courses(
    org_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await org_service.require_membership(db, user, org_id, manager=True)
    rows = (
        await db.execute(
            select(CourseBuild)
            .where(CourseBuild.organization_id == org_id)
            .order_by(CourseBuild.created_at.desc())
        )
    ).scalars().all()
    return [_course_build_dict(b) for b in rows]


@router.get("/{org_id}/courses/{build_id}")
async def get_course(
    org_id: str,
    build_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org, _ = await org_service.require_membership(db, user, org_id, manager=True)
    build = await db.get(CourseBuild, build_id)
    if build is None or build.organization_id != org_id:
        raise HTTPException(404, "Course build not found")
    materials = (
        await db.execute(
            select(CourseMaterial).where(CourseMaterial.course_build_id == build_id)
        )
    ).scalars().all()
    topic_count = int(
        (
            await db.execute(
                select(func.count())
                .select_from(Topic)
                .where(Topic.organization_id == org_id, Topic.is_active.is_(True))
            )
        ).scalar_one()
    )
    return {
        **_course_build_dict(build),
        "materials": [
            {
                "id": m.id,
                "filename": m.filename,
                "size_bytes": m.size_bytes,
                "extract_status": m.extract_status,
                "extract_error": m.extract_error,
            }
            for m in materials
        ],
        "topic_cap": curriculum_builder.org_topic_cap(org.plan_tier),
        "topic_count": topic_count,
        "node_count": len((build.builder_output or {}).get("nodes") or [])
        if build.builder_output
        else None,
    }
