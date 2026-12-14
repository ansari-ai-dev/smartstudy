from contextlib import asynccontextmanager

from fastapi import FastAPI

from .database import Base, engine
from .routers import analytics, assignments, auth, courses, study
from app.routers import risk, schedule


@asynccontextmanager
async def lifespan(app: FastAPI):
    # database/init.sql creates the tables in Docker; this is a safety net and
    # lets the API run on its own with SQLite for local development.
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="SmartStudy API", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(courses.router)
app.include_router(assignments.router)
app.include_router(study.router)
app.include_router(risk.router)
app.include_router(schedule.router)
app.include_router(analytics.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
