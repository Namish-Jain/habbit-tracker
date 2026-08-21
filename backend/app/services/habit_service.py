import uuid
from datetime import date, timedelta
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.habit import Habit, HabitCompletion
from app.schemas.habit import CompletionCreate, HabitCreate, HabitUpdate


# ── Habits ────────────────────────────────────────────────────────────────────

def create_habit(db: Session, data: HabitCreate) -> Habit:
    habit = Habit(**data.model_dump())
    db.add(habit)
    db.commit()
    db.refresh(habit)
    return habit


def get_habit(db: Session, habit_id: uuid.UUID) -> Habit:
    habit = db.query(Habit).filter(Habit.id == habit_id, Habit.is_active == True).first()
    if not habit:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Habit not found")
    return habit


def list_habits(db: Session) -> list[Habit]:
    return db.query(Habit).filter(Habit.is_active == True).order_by(Habit.created_at).all()


def update_habit(db: Session, habit_id: uuid.UUID, data: HabitUpdate) -> Habit:
    habit = get_habit(db, habit_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(habit, field, value)
    db.commit()
    db.refresh(habit)
    return habit


def delete_habit(db: Session, habit_id: uuid.UUID) -> None:
    """Soft delete — sets is_active=False, preserves completion history."""
    habit = get_habit(db, habit_id)
    habit.is_active = False
    db.commit()


# ── Completions ───────────────────────────────────────────────────────────────

def mark_complete(db: Session, habit_id: uuid.UUID, data: CompletionCreate) -> HabitCompletion:
    get_habit(db, habit_id)  # ensures habit exists and is active

    existing = (
        db.query(HabitCompletion)
        .filter(HabitCompletion.habit_id == habit_id, HabitCompletion.completion_date == data.date)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Completion already recorded for {data.date}. Use DELETE to unmark first.",
        )

    completion = HabitCompletion(habit_id=habit_id, completion_date=data.date, count=data.count)
    db.add(completion)
    db.commit()
    db.refresh(completion)
    return completion


def unmark_complete(db: Session, habit_id: uuid.UUID, target_date: date) -> None:
    get_habit(db, habit_id)

    completion = (
        db.query(HabitCompletion)
        .filter(HabitCompletion.habit_id == habit_id, HabitCompletion.completion_date == target_date)
        .first()
    )
    if not completion:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No completion found for that date")

    db.delete(completion)
    db.commit()


def list_completions(db: Session, habit_id: uuid.UUID) -> list[HabitCompletion]:
    get_habit(db, habit_id)
    return (
        db.query(HabitCompletion)
        .filter(HabitCompletion.habit_id == habit_id)
        .order_by(HabitCompletion.completion_date.desc())
        .all()
    )


# ── Progress ──────────────────────────────────────────────────────────────────

def _period_start(frequency: str, ref: date) -> date:
    """Return the start of the current period for a given frequency."""
    if frequency == "daily":
        return ref
    if frequency == "weekly":
        return ref - timedelta(days=ref.weekday())  # Monday
    # monthly
    return ref.replace(day=1)


def get_progress(db: Session, habit_id: uuid.UUID) -> dict:
    habit = get_habit(db, habit_id)
    today = date.today()

    # All completion dates, ascending
    rows = (
        db.query(HabitCompletion.completion_date, HabitCompletion.count)
        .filter(HabitCompletion.habit_id == habit_id)
        .order_by(HabitCompletion.completion_date)
        .all()
    )
    completion_map: dict[date, int] = {r.completion_date: r.count for r in rows}

    # ── Streak (counts consecutive periods where count >= target_count) ──
    def period_done(d: date) -> bool:
        return completion_map.get(d, 0) >= habit.target_count

    current_streak = 0
    longest_streak = 0
    streak = 0

    if habit.frequency == "daily":
        check = today
        while period_done(check):
            streak += 1
            check -= timedelta(days=1)
        current_streak = streak

        # Walk all dates for longest streak
        if completion_map:
            all_dates = sorted(completion_map.keys())
            streak = 1
            best = 1
            for i in range(1, len(all_dates)):
                if (all_dates[i] - all_dates[i - 1]).days == 1 and completion_map[all_dates[i]] >= habit.target_count:
                    streak += 1
                    best = max(best, streak)
                else:
                    streak = 1
            longest_streak = best if completion_map.get(all_dates[0], 0) >= habit.target_count else 0
    else:
        # For weekly/monthly just count consecutive periods (simplified)
        current_streak = streak
        longest_streak = streak

    # ── Completion rate (last 30 days, daily only — periods for others) ──
    thirty_ago = today - timedelta(days=29)
    recent = {d: c for d, c in completion_map.items() if d >= thirty_ago}
    if habit.frequency == "daily":
        done_days = sum(1 for c in recent.values() if c >= habit.target_count)
        completion_rate = round(done_days / 30, 4)
    else:
        completion_rate = round(len(recent) / 30, 4)

    # ── Ring % (progress in the current period) ──
    period_start = _period_start(habit.frequency, today)
    period_count = sum(c for d, c in completion_map.items() if d >= period_start)
    ring_pct = round(min(period_count / habit.target_count, 1.0), 4)

    return {
        "habit_id": habit.id,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "completion_rate": completion_rate,
        "ring_pct": ring_pct,
    }


# ── Summary (dashboard) ───────────────────────────────────────────────────────

def get_summary(db: Session) -> list[dict]:
    habits = list_habits(db)
    today = date.today()
    result = []

    for habit in habits:
        today_completion = (
            db.query(HabitCompletion)
            .filter(HabitCompletion.habit_id == habit.id, HabitCompletion.completion_date == today)
            .first()
        )
        today_count = today_completion.count if today_completion else 0
        ring_pct = round(min(today_count / habit.target_count, 1.0), 4)

        result.append({
            "id": habit.id,
            "name": habit.name,
            "frequency": habit.frequency,
            "target_count": habit.target_count,
            "is_active": habit.is_active,
            "today_count": today_count,
            "today_done": today_count >= habit.target_count,
            "ring_pct": ring_pct,
        })

    return result
