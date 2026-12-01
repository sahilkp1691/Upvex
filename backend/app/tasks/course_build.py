"""Celery: extract uploaded materials and generate org skill graph."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from ..config import settings
from ..models import CourseBuild, CourseMaterial
from ..services import curriculum_builder, extract_text
from .celery_app import celery_app

logger = logging.getLogger("upvex.course_build")


async def _run(build_id: str) -> None:
    engine = create_async_engine(settings.database_url, echo=False)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with Session() as db:
            build = await db.get(CourseBuild, build_id)
            if build is None:
                return
            build.status = "extracting"
            await db.commit()

            materials = (
                await db.execute(
                    select(CourseMaterial).where(CourseMaterial.course_build_id == build_id)
                )
            ).scalars().all()

            brief = build.curation or {}
            kept = [c for c in (brief.get("concepts") or []) if isinstance(c, dict) and c.get("kept", True)]
            if kept and not materials:
                build.status = "generating"
                await db.commit()
                try:
                    proposal = await curriculum_builder.propose_from_brief(brief)
                    build.builder_output = proposal
                    await db.commit()
                    await curriculum_builder.materialize_topic(db, build, proposal)
                except Exception as exc:  # noqa: BLE001
                    logger.exception("Brief curriculum failed for %s", build_id)
                    build = await db.get(CourseBuild, build_id)
                    if build:
                        build.status = "failed"
                        build.error = str(exc)[:1000]
                        await db.commit()
                return

            for m in materials:
                try:
                    text = extract_text.extract_text(m.storage_path, filename=m.filename)
                    m.extracted_text = text
                    m.extract_status = "ready" if text else "skipped"
                    if not text:
                        m.extract_error = "No extractable text"
                except Exception as exc:  # noqa: BLE001
                    logger.exception("Extract failed for %s", m.filename)
                    m.extract_status = "failed"
                    m.extract_error = str(exc)[:500]

            await db.commit()

            corpus = curriculum_builder.combine_extracted_texts(materials)
            if not corpus.strip():
                build.status = "failed"
                build.error = "Could not extract usable text from uploaded files."
                await db.commit()
                return

            build.status = "generating"
            await db.commit()

            try:
                proposal = await curriculum_builder.propose_curriculum(
                    build.title, build.description or "", corpus
                )
                build.builder_output = proposal
                await db.commit()
                await curriculum_builder.materialize_topic(db, build, proposal)
            except Exception as exc:  # noqa: BLE001
                logger.exception("Curriculum build failed for %s", build_id)
                build = await db.get(CourseBuild, build_id)
                if build:
                    build.status = "failed"
                    build.error = str(exc)[:1000]
                    await db.commit()
    finally:
        await engine.dispose()


def _run_in_fresh_loop(build_id: str) -> None:
    """Always use a fresh event loop (needed when Celery eager runs inside FastAPI)."""
    asyncio.run(_run(build_id))


@celery_app.task(name="app.tasks.course_build.build_course_from_materials")
def build_course_from_materials(build_id: str) -> None:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        _run_in_fresh_loop(build_id)
        return
    # Eager mode invoked from the API's running loop — isolate in a thread.
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        pool.submit(_run_in_fresh_loop, build_id).result(timeout=300)
