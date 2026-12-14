"""Study plan: the backend collects the open assignments, the ML service plans the time, the plan is stored.

POST /api/schedule/generate  ->  asks ${ML_URL}/schedule and replaces the user's stored plan
GET  /api/schedule           ->  returns the stored plan
The plan rules are in docs/scheduler.md.
"""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .. import ml_client
from ..database import get_db
from ..models import Assignment, Course, Prediction, ScheduleBlock, User, utcnow
from ..security import get_current_user

router = APIRouter(prefix="/api/schedule", tags=["schedule"])

MAX_ITEMS = 100  # the ML service accepts at most 100 assignments


class GenerateIn(BaseModel):
    daily_minutes: int = Field(default=180, ge=30, le=720)
    today: Optional[date] = None  # only for tests; the server date is used when missing


class BlockOut(BaseModel):
    assignment_id: int
    planned_date: date
    minutes: int
    title: str
    course_name: str


class PlanOut(BaseModel):
    blocks: list[BlockOut]
    warnings: list[str]


def _stored_blocks(db: Session, user: User) -> list[BlockOut]:
    rows = db.execute(
        select(ScheduleBlock, Assignment.title, Course.name)
        .join(Assignment, ScheduleBlock.assignment_id == Assignment.id)
        .join(Course, Assignment.course_id == Course.id)
        .where(ScheduleBlock.user_id == user.id)
        .order_by(ScheduleBlock.planned_date, ScheduleBlock.assignment_id)
    ).all()
    return [
        BlockOut(assignment_id=b.assignment_id, planned_date=b.planned_date, minutes=b.minutes, title=title, course_name=course)
        for b, title, course in rows
    ]


def _latest_risk(db: Session, assignment_id: int) -> Optional[float]:
    """Risk saved by GET /api/assignments/{id}/risk; None when there is no prediction yet."""
    prediction = db.scalar(
        select(Prediction)
        .where(Prediction.assignment_id == assignment_id)
        .order_by(Prediction.created_at.desc(), Prediction.id.desc())
    )
    return prediction.risk if prediction else None


@router.get("", response_model=PlanOut)
def get_schedule(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return PlanOut(blocks=_stored_blocks(db, user), warnings=[])


@router.post("/generate", response_model=PlanOut)
def generate_schedule(
    data: Optional[GenerateIn] = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    data = data or GenerateIn()
    today = data.today or utcnow().date()

    rows = db.execute(
        select(Assignment, Course.name)
        .join(Course, Assignment.course_id == Course.id)
        .where(Course.user_id == user.id, Assignment.status == "pending")
        .order_by(Assignment.due_at, Assignment.id)
    ).all()
    open_items = [(a, name) for a, name in rows if a.due_at.date() >= today][:MAX_ITEMS]  # overdue ones cannot be planned
    titles = {a.id: a.title for a, _ in open_items}

    items = [
        {
            "assignment_id": a.id,
            "due_date": a.due_at.date().isoformat(),
            "estimated_hours": a.estimated_hours,
            "weight": min(max(a.weight, 0), 100),
            "risk": _latest_risk(db, a.id),
        }
        for a, _ in open_items
    ]

    if items:
        result = ml_client.schedule(today.isoformat(), data.daily_minutes, items)  # 503 keeps the old plan
        blocks, warnings = result["blocks"], result["warnings"]
    else:
        blocks, warnings = [], []

    db.execute(delete(ScheduleBlock).where(ScheduleBlock.user_id == user.id))
    for b in blocks:
        if int(b["assignment_id"]) in titles and int(b["minutes"]) > 0:
            db.add(
                ScheduleBlock(
                    user_id=user.id,
                    assignment_id=int(b["assignment_id"]),
                    planned_date=date.fromisoformat(str(b["planned_date"])),
                    minutes=int(b["minutes"]),
                )
            )
    db.commit()

    for assignment_id, title in titles.items():  # warnings from the ML service name assignments by number
        warnings = [w.replace(f"Assignment {assignment_id}:", f'"{title}":') for w in warnings]
    return PlanOut(blocks=_stored_blocks(db, user), warnings=warnings)
