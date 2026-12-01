"""Org course creation from uploaded materials → AI skill graph."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..auth import get_current_user
from ..config import settings
from ..database import get_db
from ..models import Category, CourseBuild, CourseMaterial, Topic, User, new_id
from ..services import curriculum_builder, orgs as org_service
from ..services.extract_text import ALLOWED_EXTENSIONS
from ..tasks.course_build import build_course_from_materials

# Mounted under the orgs router (same /api/orgs prefix) — do not set prefix here.
router = APIRouter()


def _safe_name(name: str) -> str:
    base = Path(name).name
    return re.sub(r"[^\w.\-]+", "_", base)[:180] or "file"


def _build_dict(b: CourseBuild) -> dict:
    return {
        "id": b.id,
        "organization_id": b.organization_id,
        "title": b.title,
        "description": b.description,
        "status": b.status,
        "topic_id": b.topic_id,
        "error": b.error,
        "created_at": b.created_at.isoformat() if b.created_at else None,
        "updated_at": b.updated_at.isoformat() if b.updated_at else None,
    }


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
            raise HTTPException(422, f"{raw_name} exceeds {settings.max_upload_bytes // (1024 * 1024)} MB limit")
        if not data:
            continue
        fname = f"{new_id()}_{_safe_name(raw_name)}"
        dest = root / fname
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
    return _build_dict(build)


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
    return [_build_dict(b) for b in rows]


@router.get("/{org_id}/courses/{build_id}")
async def get_course(
    org_id: str,
    build_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await org_service.require_membership(db, user, org_id, manager=True)
    build = await db.get(CourseBuild, build_id)
    if build is None or build.organization_id != org_id:
        raise HTTPException(404, "Course build not found")
    materials = (
        await db.execute(
            select(CourseMaterial).where(CourseMaterial.course_build_id == build_id)
        )
    ).scalars().all()
    org, _ = await org_service.require_membership(db, user, org_id)
    cap = curriculum_builder.org_topic_cap(org.plan_tier)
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
        **_build_dict(build),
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
        "topic_cap": cap,
        "topic_count": topic_count,
        "node_count": len((build.builder_output or {}).get("nodes") or [])
        if build.builder_output
        else None,
    }
