import uuid
from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


# ── Habit ────────────────────────────────────────────────────────────────────

class HabitCreate(BaseModel):
    name: str = Field(..., max_length=100)
    description: Optional[str] = Field(None, max_length=255)
    frequency: Literal["daily", "weekly", "monthly"] = "daily"
    target_count: int = Field(1, ge=1)


class HabitUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, max_length=255)
    frequency: Optional[Literal["daily", "weekly", "monthly"]] = None
    target_count: Optional[int] = Field(None, ge=1)
    is_active: Optional[bool] = None


class HabitResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str]
    frequency: str
    target_count: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── Completion ────────────────────────────────────────────────────────────────

class CompletionCreate(BaseModel):
    date: date
    count: int = Field(1, ge=1)


class CompletionResponse(BaseModel):
    id: uuid.UUID
    habit_id: uuid.UUID
    completion_date: date
    count: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Progress ──────────────────────────────────────────────────────────────────

class ProgressResponse(BaseModel):
    habit_id: uuid.UUID
    current_streak: int
    longest_streak: int
    completion_rate: float = Field(..., description="0.0 – 1.0 over the last 30 days")
    ring_pct: float = Field(..., description="0.0 – 1.0 progress toward target this period")


# ── Summary (dashboard) ───────────────────────────────────────────────────────

class HabitSummary(BaseModel):
    id: uuid.UUID
    name: str
    frequency: str
    target_count: int
    is_active: bool
    today_count: int           # completions recorded today
    today_done: bool           # today_count >= target_count
    ring_pct: float            # today_count / target_count capped at 1.0

    model_config = {"from_attributes": True}
