"""
Basic API tests using an in-memory SQLite database so no Postgres is needed to run tests.
Run with: pytest
"""
import pytest
from datetime import date
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.base import Base
from app.db.session import get_db

# Use SQLite in-memory for tests (avoids needing a running Postgres)
SQLITE_URL = "sqlite://"
engine = create_engine(
    SQLITE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


# ── Habit CRUD ────────────────────────────────────────────────────────────────

def test_create_habit():
    res = client.post("/api/v1/habits", json={"name": "Drink water", "frequency": "daily"})
    assert res.status_code == 201
    body = res.json()
    assert body["name"] == "Drink water"
    assert body["frequency"] == "daily"
    assert body["is_active"] is True


def test_list_habits():
    client.post("/api/v1/habits", json={"name": "Run", "frequency": "daily"})
    client.post("/api/v1/habits", json={"name": "Read", "frequency": "weekly"})
    res = client.get("/api/v1/habits")
    assert res.status_code == 200
    assert len(res.json()) == 2


def test_update_habit():
    habit_id = client.post("/api/v1/habits", json={"name": "Sleep early"}).json()["id"]
    res = client.patch(f"/api/v1/habits/{habit_id}", json={"name": "Sleep by 10pm"})
    assert res.status_code == 200
    assert res.json()["name"] == "Sleep by 10pm"


def test_delete_habit_soft():
    habit_id = client.post("/api/v1/habits", json={"name": "Meditate"}).json()["id"]
    res = client.delete(f"/api/v1/habits/{habit_id}")
    assert res.status_code == 204
    # Should no longer appear in list
    habits = client.get("/api/v1/habits").json()
    assert all(h["id"] != habit_id for h in habits)


# ── Completions ───────────────────────────────────────────────────────────────

def test_mark_and_unmark_complete():
    habit_id = client.post("/api/v1/habits", json={"name": "Journal"}).json()["id"]
    today = date.today().isoformat()

    res = client.post(f"/api/v1/habits/{habit_id}/complete", json={"date": today, "count": 1})
    assert res.status_code == 201

    # Duplicate should conflict
    res2 = client.post(f"/api/v1/habits/{habit_id}/complete", json={"date": today, "count": 1})
    assert res2.status_code == 409

    # Unmark
    res3 = client.delete(f"/api/v1/habits/{habit_id}/complete", params={"date": today})
    assert res3.status_code == 204


# ── Progress & Summary ────────────────────────────────────────────────────────

def test_progress_endpoint():
    habit_id = client.post("/api/v1/habits", json={"name": "Exercise"}).json()["id"]
    today = date.today().isoformat()
    client.post(f"/api/v1/habits/{habit_id}/complete", json={"date": today, "count": 1})

    res = client.get(f"/api/v1/habits/{habit_id}/progress")
    assert res.status_code == 200
    body = res.json()
    assert body["ring_pct"] == 1.0
    assert body["current_streak"] == 1


def test_summary_endpoint():
    client.post("/api/v1/habits", json={"name": "Walk"}).json()
    res = client.get("/api/v1/habits/summary")
    assert res.status_code == 200
    habits = res.json()
    assert len(habits) == 1
    assert habits[0]["today_done"] is False
    assert habits[0]["ring_pct"] == 0.0
