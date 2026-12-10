"""SmartStudy ML service (port 8001). See docs/ml-service.md."""
import logging
import os
from contextlib import asynccontextmanager
from datetime import date
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from . import scheduler
from .predictor import Predictor

log = logging.getLogger("ml")
MODEL_DIR = os.environ.get("ML_MODEL_DIR", "/app/models")
predictor: Optional[Predictor] = None


def load_model(model_dir=MODEL_DIR):
    """Load the model. If it is missing or does not fit, the service still starts and /predict answers 503."""
    global predictor
    try:
        predictor = Predictor.load(model_dir)
        log.info("model %s loaded from %s", predictor.version, model_dir)
    except Exception as exc:  # noqa: BLE001 - any failure means "no model", reported by /health
        predictor = None
        log.error("could not load model from %s: %s", model_dir, exc)


@asynccontextmanager
async def lifespan(app):
    load_model()
    yield


app = FastAPI(title="SmartStudy ML service", lifespan=lifespan)


class PredictRequest(BaseModel):
    prior_assessments: int = Field(ge=0, le=1000)
    prior_late_rate: Optional[float] = Field(default=None, ge=0, le=1)
    prior_missed_rate: Optional[float] = Field(default=None, ge=0, le=1)
    prior_mean_days_early: Optional[float] = Field(default=None, ge=-365, le=365)
    prior_mean_score: Optional[float] = Field(default=None, ge=0, le=100)
    active_days_last_14: int = Field(ge=0, le=14)
    assessment_weight: float = Field(ge=0, le=100)
    days_since_course_start: float = Field(ge=-365, le=3650)


class PredictResponse(BaseModel):
    risk: float
    level: str
    reasons: list[str]
    model_version: str


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": predictor is not None,
            "model_version": predictor.version if predictor else None}


@app.post("/predict", response_model=PredictResponse)
def predict(request: PredictRequest):
    if predictor is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    return predictor.predict(request.model_dump())


class ScheduleItem(BaseModel):
    assignment_id: int
    due_date: date
    estimated_hours: Optional[float] = Field(default=None, gt=0, le=200)
    weight: float = Field(default=10, ge=0, le=100)
    risk: Optional[float] = Field(default=None, ge=0, le=1)


class ScheduleRequest(BaseModel):
    today: date
    daily_minutes: int = Field(default=180, ge=30, le=720)
    items: list[ScheduleItem] = Field(max_length=100)


@app.post("/schedule")
def schedule(request: ScheduleRequest):
    """Rule-based study plan (docs/scheduler.md). Works without the model."""
    return scheduler.generate([item.model_dump() for item in request.items], request.today, request.daily_minutes)
