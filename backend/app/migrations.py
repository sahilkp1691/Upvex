"""Hand-rolled idempotent migration + seed runner, invoked on FastAPI startup.

Steps are named and recorded in schema_migrations; each runs at most once.
Table creation itself uses SQLAlchemy metadata (create_all is already idempotent).
"""

import logging

from sqlalchemy import inspect, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from .database import Base, async_session_factory, engine
from .models import (
    Badge,
    Category,
    ConceptEdge,
    ConceptNode,
    DiagnosticQuestion,
    GenerationContract,
    SchemaMigration,
    Topic,
)
from .seed import seed_data

logger = logging.getLogger("upvex.migrations")


async def _seed_catalog(session: AsyncSession) -> None:
    for cat in seed_data.CATEGORIES:
        session.add(Category(**cat, is_active=True))
    for t in seed_data.TOPICS:
        session.add(Topic(**t, is_active=True))
    await session.flush()
    for node in seed_data.CONCEPT_NODES:
        (nid, topic_id, title, objective, difficulty, bloom, duration, is_root) = node
        session.add(ConceptNode(
            id=nid, topic_id=topic_id, title=title, learning_objective=objective,
            difficulty_tag=difficulty, bloom_level=bloom,
            estimated_duration_mins=duration, is_root=is_root,
        ))
    # flush so edge FKs resolve — without relationships, the unit of work won't
    # order these inserts for us
    await session.flush()
    node_topic = {n[0]: n[1] for n in seed_data.CONCEPT_NODES}
    for from_id, to_id, edge_type in seed_data.CONCEPT_EDGES:
        session.add(ConceptEdge(
            from_concept_id=from_id, to_concept_id=to_id,
            edge_type=edge_type, topic_id=node_topic[to_id],
        ))


async def _seed_questions(session: AsyncSession) -> None:
    for q in seed_data.DIAGNOSTIC_QUESTIONS:
        (topic_id, concept_id, difficulty, qtype, text, options, correct, expected) = q
        session.add(DiagnosticQuestion(
            topic_id=topic_id, concept_node_id=concept_id, difficulty=difficulty,
            type=qtype, question_text=text, options=options,
            correct_option=correct, expected_concepts=expected,
        ))


async def _seed_contract(session: AsyncSession) -> None:
    session.add(GenerationContract(**seed_data.GENERATION_CONTRACT_V1, is_active=True))


async def _seed_contract_v2(session: AsyncSession) -> None:
    """Activate GenerationContract v2 (lesson visuals). Deactivate older contracts."""
    existing = (
        await session.execute(
            select(GenerationContract).where(GenerationContract.version == 2)
        )
    ).scalar_one_or_none()
    for row in (await session.execute(select(GenerationContract))).scalars().all():
        row.is_active = False
    if existing:
        existing.persona_text = seed_data.GENERATION_CONTRACT_V2["persona_text"]
        existing.structural_template = seed_data.GENERATION_CONTRACT_V2["structural_template"]
        existing.constraints_text = seed_data.GENERATION_CONTRACT_V2["constraints_text"]
        existing.is_active = True
    else:
        session.add(GenerationContract(**seed_data.GENERATION_CONTRACT_V2, is_active=True))


async def _seed_badges(session: AsyncSession) -> None:
    for b in seed_data.BADGES:
        session.add(Badge(**b))


async def _seed_contract_v3(session: AsyncSession) -> None:
    """Activate GenerationContract v3 (interactive lessons + SQL sandbox)."""
    existing = (
        await session.execute(
            select(GenerationContract).where(GenerationContract.version == 3)
        )
    ).scalar_one_or_none()
    for row in (await session.execute(select(GenerationContract))).scalars().all():
        row.is_active = False
    if existing:
        existing.persona_text = seed_data.GENERATION_CONTRACT_V3["persona_text"]
        existing.structural_template = seed_data.GENERATION_CONTRACT_V3["structural_template"]
        existing.constraints_text = seed_data.GENERATION_CONTRACT_V3["constraints_text"]
        existing.is_active = True
    else:
        session.add(GenerationContract(**seed_data.GENERATION_CONTRACT_V3, is_active=True))


async def _seed_badges_v2(session: AsyncSession) -> None:
    """Insert any badges added after the initial seed (idempotent by id)."""
    existing = set((await session.execute(select(Badge.id))).scalars().all())
    for b in seed_data.BADGES:
        if b["id"] not in existing:
            session.add(Badge(**b))


async def _seed_contract_v4(session: AsyncSession) -> None:
    """Activate GenerationContract v4 (fixed SQL sandbox schema, no invented tables).

    Bumping the active version also invalidates cached GeneratedContent, since lookups
    are keyed by contract version — lessons carrying an invented schema get regenerated.
    """
    existing = (
        await session.execute(
            select(GenerationContract).where(GenerationContract.version == 4)
        )
    ).scalar_one_or_none()
    for row in (await session.execute(select(GenerationContract))).scalars().all():
        row.is_active = False
    if existing:
        existing.persona_text = seed_data.GENERATION_CONTRACT_V4["persona_text"]
        existing.structural_template = seed_data.GENERATION_CONTRACT_V4["structural_template"]
        existing.constraints_text = seed_data.GENERATION_CONTRACT_V4["constraints_text"]
        existing.is_active = True
    else:
        session.add(GenerationContract(**seed_data.GENERATION_CONTRACT_V4, is_active=True))


async def _add_user_email_verified(session: AsyncSession) -> None:
    """Add users.email_verified / email_verified_at to pre-existing databases.

    Fresh databases already get these via create_all, so we only ALTER when the
    columns are missing. Dialect-aware so tests (SQLite) stay happy too.
    """
    conn = await session.connection()
    existing = await conn.run_sync(lambda c: {col["name"] for col in inspect(c).get_columns("users")})
    ts_type = "TIMESTAMPTZ" if conn.dialect.name == "postgresql" else "TIMESTAMP"
    if "email_verified" not in existing:
        await session.execute(
            text("ALTER TABLE users ADD COLUMN email_verified BOOLEAN NOT NULL DEFAULT FALSE")
        )
    if "email_verified_at" not in existing:
        await session.execute(text(f"ALTER TABLE users ADD COLUMN email_verified_at {ts_type}"))


async def _add_column_if_missing(
    session: AsyncSession, table: str, column: str, ddl: str
) -> None:
    conn = await session.connection()
    existing = await conn.run_sync(
        lambda c: {col["name"] for col in inspect(c).get_columns(table)}
    )
    if column not in existing:
        await session.execute(text(f"ALTER TABLE {table} ADD COLUMN {ddl}"))


async def _add_b2b_columns(session: AsyncSession) -> None:
    """Org/topic/profile columns for existing DBs (create_all covers fresh installs)."""
    await _add_column_if_missing(
        session, "topics", "organization_id", "organization_id VARCHAR(32)"
    )
    await _add_column_if_missing(
        session, "topics", "cloned_from_topic_id", "cloned_from_topic_id VARCHAR(32)"
    )
    await _add_column_if_missing(
        session, "user_goals", "organization_id", "organization_id VARCHAR(32)"
    )
    await _add_column_if_missing(
        session, "user_profiles", "role_title", "role_title VARCHAR(120)"
    )
    await _add_column_if_missing(
        session, "user_profiles", "industry", "industry VARCHAR(120)"
    )
    await _add_column_if_missing(
        session, "user_profiles", "daily_tools", "daily_tools VARCHAR(255)"
    )
    await _add_column_if_missing(
        session, "user_profiles", "years_experience", "years_experience VARCHAR(20)"
    )


async def _add_course_curation(session: AsyncSession) -> None:
    """Guided course interview. create_all covers fresh databases."""
    conn = await session.connection()
    kind = "JSONB" if conn.dialect.name == "postgresql" else "TEXT"
    await _add_column_if_missing(session, "course_builds", "curation", f"curation {kind}")


MIGRATION_STEPS = [
    ("0001_seed_catalog", _seed_catalog),
    ("0002_seed_diagnostic_questions", _seed_questions),
    ("0003_seed_generation_contract_v1", _seed_contract),
    ("0004_seed_badges", _seed_badges),
    ("0005_add_user_email_verified", _add_user_email_verified),
    ("0006_seed_badges_v2", _seed_badges_v2),
    ("0007_seed_generation_contract_v2", _seed_contract_v2),
    ("0008_seed_generation_contract_v3", _seed_contract_v3),
    ("0009_seed_generation_contract_v4", _seed_contract_v4),
    ("0010_add_b2b_columns", _add_b2b_columns),
    ("0011_add_course_curation", _add_course_curation),
]


async def run_migrations() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_factory() as session:
        applied = set(
            (await session.execute(select(SchemaMigration.name))).scalars().all()
        )
        for name, step in MIGRATION_STEPS:
            if name in applied:
                continue
            logger.info("Applying migration step: %s", name)
            await step(session)
            session.add(SchemaMigration(name=name))
            await session.commit()
