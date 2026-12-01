"""XP, streaks, and badge awarding — the gamification engine."""

from datetime import date, datetime, timedelta, timezone
from math import floor, sqrt

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Badge, Streak, User, UserBadge, UserGoal, XPLedger

XP_LESSON_BASE = 50
XP_QUIZ_MAX_BONUS = 50  # scaled by quiz score
XP_DIFFICULTY_MULT = {"beginner": 1.0, "intermediate": 1.25, "advanced": 1.5}
XP_STREAK_BONUS = 20
XP_MILESTONE = 100

# Quadratic XP curve: cumulative XP to reach level L is ~100 * (L-1)^2.
# Level 1 @ 0, Level 2 @ 100, Level 3 @ 400, Level 4 @ 900, …
_LEVEL_XP_BASE = 100


def xp_for_level(level: int) -> int:
    """Cumulative XP required to *reach* this level (level 1 = 0)."""
    if level <= 1:
        return 0
    return _LEVEL_XP_BASE * (level - 1) ** 2


def level_from_xp(total: int) -> dict:
    """Derive level progress from total lifetime XP."""
    total = max(0, int(total))
    # Invert: level = floor(sqrt(total / base)) + 1
    level = floor(sqrt(total / _LEVEL_XP_BASE)) + 1
    floor_xp = xp_for_level(level)
    next_at = xp_for_level(level + 1)
    into = total - floor_xp
    to_next = next_at - total
    return {
        "level": level,
        "xp_into_level": into,
        "xp_to_next_level": to_next,
        "next_level_at": next_at,
        "level_floor_xp": floor_xp,
    }


async def award_xp(db: AsyncSession, user_id: str, amount: int, reason: str, related_id: str | None = None) -> XPLedger:
    entry = XPLedger(user_id=user_id, amount=amount, reason=reason, related_id=related_id)
    db.add(entry)
    return entry


def lesson_xp(difficulty_tag: str, quiz_score: float) -> int:
    mult = XP_DIFFICULTY_MULT.get(difficulty_tag, 1.0)
    return int((XP_LESSON_BASE + XP_QUIZ_MAX_BONUS * (quiz_score / 100)) * mult)


def _today() -> date:
    return datetime.now(timezone.utc).date()


def streak_payload(streak: Streak | None, *, today: date | None = None) -> dict:
    """Serialize streak state for API responses, including at-risk warnings."""
    today = today or _today()
    yesterday = today - timedelta(days=1)
    if streak is None:
        return {
            "current": 0,
            "longest": 0,
            "last_active_date": None,
            "status": "inactive",
            "warning": None,
        }

    current = int(streak.current_streak or 0)
    last = streak.last_active_date
    if current <= 0:
        status = "inactive"
        warning = None
    elif last == today:
        status = "active_today"
        warning = None
    elif last == yesterday:
        status = "at_risk"
        warning = f"Practice today or you'll lose your {current}-day streak."
    else:
        # Should have been synced to 0; treat as inactive if somehow stale
        status = "inactive"
        warning = None
        current = 0

    return {
        "current": current,
        "longest": int(streak.longest_streak or 0),
        "last_active_date": last.isoformat() if last else None,
        "status": status,
        "warning": warning,
    }


async def sync_streak(
    db: AsyncSession,
    user_id: str,
    *,
    today: date | None = None,
) -> tuple[Streak | None, int]:
    """Reset a broken streak (missed a full calendar day).

    Returns ``(streak, broken_from)`` where ``broken_from`` is the previous
    current_streak when a reset happened, else 0.

    Safe to call on every gamification summary load so breakage does not depend
    solely on the Celery beat job.
    """
    today = today or _today()
    yesterday = today - timedelta(days=1)
    streak = await db.get(Streak, user_id)
    if streak is None:
        return None, 0
    if streak.current_streak > 0 and (
        streak.last_active_date is None or streak.last_active_date < yesterday
    ):
        broken_from = int(streak.current_streak)
        streak.current_streak = 0
        return streak, broken_from
    return streak, 0


async def touch_streak(
    db: AsyncSession,
    user_id: str,
    *,
    today: date | None = None,
) -> tuple[Streak, bool, bool, int]:
    """Record activity today.

    Returns ``(streak, extended, broken, previous_streak)``:
    - ``extended``: counter grew (or started) today — used for streak bonus XP
    - ``broken``: a prior streak was lost and a new one started at 1
    - ``previous_streak``: length that was lost when ``broken`` is True
    """
    today = today or _today()
    yesterday = today - timedelta(days=1)

    # Ensure missed days are zeroed before we decide how to continue
    streak, broken_from_sync = await sync_streak(db, user_id, today=today)
    if streak is None:
        streak = Streak(user_id=user_id, current_streak=1, longest_streak=1, last_active_date=today)
        db.add(streak)
        return streak, True, False, 0

    if streak.last_active_date == today and streak.current_streak > 0:
        return streak, False, False, 0

    previous = broken_from_sync
    broken = broken_from_sync > 0

    if streak.last_active_date == yesterday and streak.current_streak > 0:
        streak.current_streak += 1
        extended = True
    else:
        # New day after a break (or first activity after sync zeroed the streak)
        if streak.current_streak > 0 and streak.last_active_date not in (None, today, yesterday):
            previous = int(streak.current_streak)
            broken = True
        streak.current_streak = 1
        extended = True

    streak.last_active_date = today
    streak.longest_streak = max(streak.longest_streak or 0, streak.current_streak)
    return streak, extended, broken, previous


async def total_xp(db: AsyncSession, user_id: str) -> int:
    result = await db.execute(
        select(func.coalesce(func.sum(XPLedger.amount), 0)).where(XPLedger.user_id == user_id)
    )
    return int(result.scalar_one())


async def weekly_xp(db: AsyncSession, user_id: str, *, days: int = 7) -> int:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    result = await db.execute(
        select(func.coalesce(func.sum(XPLedger.amount), 0)).where(
            XPLedger.user_id == user_id,
            XPLedger.created_at >= since,
        )
    )
    return int(result.scalar_one())


async def leaderboard(
    db: AsyncSession,
    *,
    days: int = 7,
    limit: int = 20,
    user_ids: list[str] | None = None,
) -> list[dict]:
    """Weekly XP ranking. Optionally scoped to an org membership set."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    query = (
        select(
            User.id,
            User.display_name,
            func.coalesce(func.sum(XPLedger.amount), 0).label("xp"),
        )
        .join(XPLedger, XPLedger.user_id == User.id)
        .where(XPLedger.created_at >= since)
    )
    if user_ids is not None:
        if not user_ids:
            return []
        query = query.where(User.id.in_(user_ids))
    query = (
        query.group_by(User.id, User.display_name)
        .order_by(func.sum(XPLedger.amount).desc())
        .limit(limit)
    )
    rows = await db.execute(query)
    return [
        {"rank": i + 1, "user_id": uid, "display_name": name or "Learner", "xp": int(xp)}
        for i, (uid, name, xp) in enumerate(rows.all())
    ]


async def user_weekly_rank(
    db: AsyncSession,
    user_id: str,
    *,
    days: int = 7,
    user_ids: list[str] | None = None,
) -> tuple[int | None, int]:
    """Return (rank, weekly_xp). Rank is None only if the user has 0 weekly XP."""
    my_xp = await weekly_xp(db, user_id, days=days)
    if my_xp <= 0:
        return None, 0
    if user_ids is not None and user_id not in user_ids:
        return None, my_xp
    since = datetime.now(timezone.utc) - timedelta(days=days)
    # Count distinct users with strictly more weekly XP
    filters = [XPLedger.created_at >= since]
    if user_ids is not None:
        filters.append(XPLedger.user_id.in_(user_ids))
    subq = (
        select(XPLedger.user_id, func.sum(XPLedger.amount).label("xp"))
        .where(*filters)
        .group_by(XPLedger.user_id)
        .having(func.sum(XPLedger.amount) > my_xp)
        .subquery()
    )
    result = await db.execute(select(func.count()).select_from(subq))
    higher = int(result.scalar_one())
    return higher + 1, my_xp


async def _has_badge(db: AsyncSession, user_id: str, badge_id: str) -> bool:
    row = await db.execute(
        select(UserBadge.id).where(UserBadge.user_id == user_id, UserBadge.badge_id == badge_id)
    )
    return row.scalar_one_or_none() is not None


async def check_and_award_badges(
    db: AsyncSession,
    user_id: str,
    *,
    goal: UserGoal | None = None,
    root_gap_resolved: bool = False,
    lessons_completed_total: int | None = None,
    quiz_score: float | None = None,
) -> list[Badge]:
    """Evaluate badge criteria against the current event context. Awards + XP."""
    badges = (await db.execute(select(Badge))).scalars().all()
    streak = await db.get(Streak, user_id)
    awarded: list[Badge] = []

    for badge in badges:
        criteria = badge.criteria or {}
        ctype = criteria.get("type")
        earned = False
        if ctype == "first_lesson":
            earned = (lessons_completed_total or 0) >= 1
        elif ctype == "root_gap_resolved":
            earned = root_gap_resolved
        elif ctype == "concepts_completed" and goal is not None:
            earned = len(goal.completed_concepts or []) >= int(criteria.get("count", 0))
        elif ctype == "streak_days" and streak is not None:
            earned = streak.current_streak >= int(criteria.get("days", 0))
        elif ctype == "perfect_quiz":
            earned = quiz_score is not None and quiz_score >= 100

        if earned and not await _has_badge(db, user_id, badge.id):
            db.add(UserBadge(user_id=user_id, badge_id=badge.id))
            await award_xp(db, user_id, XP_MILESTONE, "milestone", badge.id)
            awarded.append(badge)

    return awarded
