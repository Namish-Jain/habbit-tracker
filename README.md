# Habit Tracker

## 1. Project Overview

Habit Tracker is a full stack application for creating habits, recording completions and monitoring progress over time. It helps users turn recurring goals into trackable daily, weekly, or monthly routines with streak and completion statistics.

This project was built as a way for me to learn FastAPI, PostgreSQL, SQLAlchemy, Alembic migrations, REST API design 

## 2. Features

- Create habits with a name, optional description, frequency and target count.
- View all active habits and a dashboard summary of today's progress.
- Mark a habit complete for a specific date.
- Prevent duplicate completion records for the same habit and date.
- Remove a completion when a habit was logged incorrectly.
- Edit habit details, including frequency, target count and active status.
- Soft delete habits while preserving their historical completion data.
- View completion history for each habit.
- Track current streak, longest streak, 30 day completion rate and period progress.
- Use the browser frontend to manage habits through the REST API.

## 3. Tech Stack

### Backend

- **Python 3.12**: Backend programming language.
- **FastAPI**: Web framework for defining typed REST endpoints and generating OpenAPI documentation.
- **Uvicorn**: ASGI server used to run the FastAPI application.
- **SQLAlchemy**: ORM used for database models, relationships, and queries.
- **PostgreSQL**: Primary relational database for application data.
- **Alembic**: Database migration tool used to version and apply schema changes.
- **Pydantic and pydantic-settings**: Request/response validation and environment configuration.
- **psycopg2-binary**: PostgreSQL database driver.

### Frontend

- **HTML**: Page structure and application controls.
- **CSS**: Layout, styling, progress rings, and responsive presentation.
- **Vanilla JavaScript**: Frontend state, API requests, rendering, and user interactions.
- **Bootstrap 5**: Modal and utility components loaded from the CDN.

### Testing

- **Pytest**: Test runner.
- **FastAPI TestClient and HTTPX**: Exercise API endpoints without starting a separate server.
- **SQLite in-memory database**: Isolated test database that avoids changing PostgreSQL data.

## 4. Architecture and API Documentation

### Database Relationships

ER diagram: to be added.

### REST API

Interactive OpenAPI documentation is available at:

```text
http://localhost:8000/docs
```

| Method | Endpoint | Purpose | Success |
|---|---|---|---|
| `POST` | `/habits` | Create a habit | `201 Created` |
| `GET` | `/habits` | List active habits | `200 OK` |
| `GET` | `/habits/summary` | Get dashboard summaries with today's status and progress ring percentage | `200 OK` |
| `GET` | `/habits/{habit_id}` | Get one habit by UUID | `200 OK` |
| `PATCH` | `/habits/{habit_id}` | Update habit fields | `200 OK` |
| `DELETE` | `/habits/{habit_id}` | Soft-delete a habit | `204 No Content` |
| `POST` | `/habits/{habit_id}/complete` | Record a completion for a date | `201 Created` |
| `DELETE` | `/habits/{habit_id}/complete?date=YYYY-MM-DD` | Remove a completion for a date | `204 No Content` |
| `GET` | `/habits/{habit_id}/completions` | List completion history | `200 OK` |
| `GET` | `/habits/{habit_id}/progress` | Get streaks, completion rate, and period progress | `200 OK` |

#### Example: Create a Habit

```http
POST /api/v1/habits
Content-Type: application/json

{
  "name": "Read",
  "description": "Read for at least 20 minutes",
  "frequency": "daily",
  "target_count": 1
}
```

Supported frequency values are `daily`, `weekly`, and `monthly`. Habit names are limited to 100 characters, and target counts must be at least 1.


## 5. Project Structure

```text
habit-tracker/
├── backend/
│   ├── app/
│   │   ├── api/routes/habits.py  # Habit and completion REST endpoints
│   │   ├── core/config.py        # Loads backend/.env configuration
│   │   ├── db/base.py            # SQLAlchemy declarative base
│   │   ├── db/session.py          # Database engine and request sessions
│   │   ├── models/habit.py        # Habit and HabitCompletion ORM models
│   │   ├── schemas/habit.py       # Pydantic request and response schemas
│   │   ├── services/habit_service.py # Habit CRUD and progress calculations
│   │   └── main.py                # FastAPI application and CORS setup
│   ├── alembic/
│   │   ├── env.py                 # Alembic environment configuration
│   │   └── versions/              # Checked-in database migrations
│   ├── tests/test_habits.py       # API tests using in-memory SQLite
│   ├── .env                       # Local database URL; do not commit
│   ├── .env.example               # Safe configuration template
│   ├── alembic.ini                # Alembic configuration
│   └── requirements.txt           # Backend Python dependencies
├── frontend/
│   ├── index.html                 # Application page and modals
│   ├── app.js                     # Frontend state and API integration
│   └── style.css                  # Application styling
├── run-dev.sh                     # Starts backend and frontend together
└── .gitignore                     # Ignores secrets and generated files
```

## 6. Installation and Setup

### Prerequisites

- Python 3.12
- PostgreSQL running locally
- `psql` available on your PATH

### Create The Environment

From the repository root:

```bash
python3.12 -m venv backend/.venv
source backend/.venv/bin/activate
pip install -r backend/requirements.txt
pip install pytest httpx
```

Copy the safe environment template:

```bash
cp backend/.env.example backend/.env
```

Edit `backend/.env` and set your own PostgreSQL username, password, host, port, and database name. Example format:

```env
DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/habit_tracker
```

Create the database if it does not already exist:

```bash
psql -U postgres -c "CREATE DATABASE habit_tracker;"
```

Apply the checked-in migrations:

```bash
cd backend
source .venv/bin/activate
alembic upgrade head
cd ..
```

### Run Both Services From One Terminal

From the repository root:

```bash
./run-dev.sh
```

Open the following URLs:

- Frontend: http://localhost:5500
- Swagger UI: http://localhost:8000/docs


### Run Services Separately

Backend:

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload
```

Frontend, in another terminal:

```bash
python3 -m http.server 5500 --directory frontend
```

### Create A New Migration

After changing a SQLAlchemy model, run from `backend/`:

```bash
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
```

## 7. Screenshots

Screenshots can be added later. Useful screenshots to include are:

- The empty dashboard before any habits have been created.
- The new habit form with frequency and target count fields.
- The dashboard showing several habits and their progress rings.
- A habit detail view showing current streak, longest streak, completion rate, and total logged completions.
- The completion history table for a habit.
- The edit habit form.
- The Swagger UI showing the available REST endpoints.
- A terminal showing both services running with `run-dev.sh`.

## 8. Testing

The project includes 7 automated API tests covering:

- Habit creation.
- Listing habits.
- Updating a habit.
- Soft deleting a habit.
- Marking and unmarking completions.
- Rejecting duplicate completions for the same habit and date.
- Progress and summary endpoints.

Tests replace the production database dependency with an in memory SQLite database. The database schema is created before each test and removed afterward so tests do not require a running PostgreSQL instance and do not modify development data.

Run the tests from the backend directory:

```bash
cd backend
source .venv/bin/activate
pytest -v
```

## 9. Limitations and Future Improvements

### Current Limitations

- There is no user authentication or separate user ownership of habits.
- CORS is currently permissive for local development.

### Future Improvements

- Add user registration, login and per user habit ownership.
- Add reminders, notifications and calendar based progress views.
- Add richer analytics and configurable streak rules.