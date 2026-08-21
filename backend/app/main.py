from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.habits import router as habits_router

app = FastAPI(
    title="Habit Tracker",
    description="Track habits with progress rings and streak stats.",
    version="1.0.0",
)

# Allow requests from the local frontend (file:// or localhost)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(habits_router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "ok"}
