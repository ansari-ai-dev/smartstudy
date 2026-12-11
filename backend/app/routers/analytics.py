"""Dashboard numbers for the signed-in user. Only the user's own data is counted.

GET /api/analytics/summary. Definitions are in docs/analytics.md.
"""
from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Assignment, Course, Prediction, StudySession, User, utcnow
from ..security import get_current_user

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

WEEKS = 8  # how many weeks of study minutes to return


class RiskDistribution(BaseModel):
    low: int
    medium: int
    high: int


class WeekMinutes(BaseModel):
    week_start: date  # a Monday
    minutes: int


class CourseSummary(BaseModel):
    course_id: int
    name: str
    submitted: int
    total: int
    average_score: Optional[float]


class AnalyticsSummary(BaseModel):
    pending: int
    submitted: int
    due_this_week: int
    high_risk: int
    late_rate: Optional[float]
    average_score: Optional[float]
    risk_distribution: RiskDistribution
    study_minutes_per_week: list[WeekMinutes]
    per_course: list[CourseSummary]


def _average(scores: list[float]) -> Optional[float]:
    return round(sum(scores) / len(scores), 1) if scores else None


def _scores(assignments: list[Assignment]) -> list[float]:
    return [a.score for a in assignments if a.score is not None]


@router.get("/summary", response_model=AnalyticsSummary)
def summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    now = utcnow()

    # 1. the user's courses and assignments (ownership goes through the course)
    courses = db.scalars(select(Course).where(Course.user_id == user.id).order_by(Course.id)).all()
    assignments = db.scalars(
        select(Assignment).join(Course, Assignment.course_id == Course.id).where(Course.user_id == user.id)
    ).all()
    pending = [a for a in assignments if a.status == "pending"]
    submitted = [a for a in assignments if a.status == "submitted"]

    # 2. simple counts and rates
    due_this_week = [a for a in pending if now <= a.due_at <= now + timedelta(days=7)]
    late = [a for a in submitted if a.submitted_at is not None and a.submitted_at > a.due_at]
    late_rate = round(len(late) / len(submitted), 2) if submitted else None

    # 3. risk: the newest prediction of each pending assignment (none yet = left out)
    distribution = {"low": 0, "medium": 0, "high": 0}
    if pending:
        predictions = db.scalars(
            select(Prediction)
            .where(Prediction.assignment_id.in_([a.id for a in pending]))
            .order_by(Prediction.created_at.desc(), Prediction.id.desc())
        ).all()
        seen = set()
        for prediction in predictions:
            if prediction.assignment_id in seen:
                continue
            seen.add(prediction.assignment_id)
            if prediction.level in distribution:
                distribution[prediction.level] += 1

    # 4. study minutes for the last 8 weeks, Monday as the first day of a week
    today = date.today()
    first_monday = today - timedelta(days=today.weekday()) - timedelta(weeks=WEEKS - 1)
    minutes_by_week = {first_monday + timedelta(weeks=i): 0 for i in range(WEEKS)}
    sessions = db.scalars(
        select(StudySession).where(StudySession.user_id == user.id, StudySession.studied_on >= first_monday)
    ).all()
    for session in sessions:
        monday = session.studied_on - timedelta(days=session.studied_on.weekday())
        if monday in minutes_by_week:
            minutes_by_week[monday] += session.minutes

    # 5. one row per course
    per_course = []
    for course in courses:
        mine = [a for a in assignments if a.course_id == course.id]
        done = [a for a in mine if a.status == "submitted"]
        per_course.append(
            {
                "course_id": course.id,
                "name": course.name,
                "submitted": len(done),
                "total": len(mine),
                "average_score": _average(_scores(done)),
            }
        )

    return {
        "pending": len(pending),
        "submitted": len(submitted),
        "due_this_week": len(due_this_week),
        "high_risk": distribution["high"],
        "late_rate": late_rate,
        "average_score": _average(_scores(submitted)),
        "risk_distribution": distribution,
        "study_minutes_per_week": [{"week_start": d, "minutes": m} for d, m in minutes_by_week.items()],
        "per_course": per_course,
    }