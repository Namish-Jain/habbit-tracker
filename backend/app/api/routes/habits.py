import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.habit import (
    CompletionCreate,
    CompletionResponse,
    HabitCreate,
    HabitResponse,
    HabitSummary,
    HabitUpdate,
    ProgressResponse,
)
from app.services import habit_service

router = APIRouter(prefix="/habits", tags=["habits"])


# ── Habits ────────────────────────────────────────────────────────────────────

@router.post("", response_model=HabitResponse, status_code=201)
def create_habit(data: HabitCreate, db: Session = Depends(get_db)):
    return habit_service.create_habit(db, data)


@router.get("/summary", response_model=list[HabitSummary])
def get_summary(db: Session = Depends(get_db)):
    """Dashboard endpoint — all active habits with today's status and ring %."""
    return habit_service.get_summary(db)


@router.get("", response_model=list[HabitResponse])
def list_habits(db: Session = Depends(get_db)):
    return habit_service.list_habits(db)


@router.get("/{habit_id}", response_model=HabitResponse)
def get_habit(habit_id: uuid.UUID, db: Session = Depends(get_db)):
    return habit_service.get_habit(db, habit_id)


@router.patch("/{habit_id}", response_model=HabitResponse)
def update_habit(habit_id: uuid.UUID, data: HabitUpdate, db: Session = Depends(get_db)):
    return habit_service.update_habit(db, habit_id, data)


@router.delete("/{habit_id}", status_code=204)
def delete_habit(habit_id: uuid.UUID, db: Session = Depends(get_db)):
    habit_service.delete_habit(db, habit_id)


# ── Completions ───────────────────────────────────────────────────────────────

@router.post("/{habit_id}/complete", response_model=CompletionResponse, status_code=201)
def mark_complete(habit_id: uuid.UUID, data: CompletionCreate, db: Session = Depends(get_db)):
    return habit_service.mark_complete(db, habit_id, data)


@router.delete("/{habit_id}/complete", status_code=204)
def unmark_complete(
    habit_id: uuid.UUID,
    date: date = Query(..., description="Date to unmark (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
):
    habit_service.unmark_complete(db, habit_id, date)


@router.get("/{habit_id}/completions", response_model=list[CompletionResponse])
def list_completions(habit_id: uuid.UUID, db: Session = Depends(get_db)):
    return habit_service.list_completions(db, habit_id)


# ── Progress ──────────────────────────────────────────────────────────────────

@router.get("/{habit_id}/progress", response_model=ProgressResponse)
def get_progress(habit_id: uuid.UUID, db: Session = Depends(get_db)):
    return habit_service.get_progress(db, habit_id)
