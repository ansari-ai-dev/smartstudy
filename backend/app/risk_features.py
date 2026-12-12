"""Model inputs for the risk prediction (owner: Askary).

compute_features() is a pure function on plain numbers (days on one common time axis). It must
reproduce docs/feature-examples.json exactly; tests/test_risk_features.py checks that.
build_features() reads the database and feeds compute_features().

Rule: a feature may only use information that was known at prediction time T.
"""
import math
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Assignment, Course, StudySession

EPOCH = datetime(1970, 1, 1)
EPOCH_DATE = date(1970, 1, 1)

# Same order as ml/src/features.py FEATURES
FEATURES = [
    "prior_assessments",
    "prior_late_rate",
    "prior_missed_rate",
    "prior_mean_days_early",
    "prior_mean_score",
    "active_days_last_14",
    "assessment_weight",
    "days_since_course_start",
]


def _r(x):
    return round(x, 6)


def compute_features(prior, activity_days, T, weight, course_start):
    """prior: list of [deadline, submitted_day_or_None, score_or_None]; all days are numbers.

    - Only assessments with deadline <= T count as history.
    - A submission after T is unknown at time T, so it counts as not submitted (missed).
    - late = submitted after the deadline (and by T); missed = not submitted by T.
    - days early = deadline - submitted, averaged over work submitted by T.
    - active days = distinct days d with T - 14 < d <= T.
    """
    history = [p for p in prior if p[0] <= T]
    n = len(history)
    late = missed = 0
    days_early, scores = [], []
    for deadline, submitted, score in history:
        if submitted is None or submitted > T:
            missed += 1
            continue
        if submitted > deadline:
            late += 1
        days_early.append(deadline - submitted)
        if score is not None:
            scores.append(score)

    active = len({d for d in activity_days if T - 14 < d <= T})
    return {
        "prior_assessments": n,
        "prior_late_rate": _r(late / n) if n else None,
        "prior_missed_rate": _r(missed / n) if n else None,
        "prior_mean_days_early": _r(sum(days_early) / len(days_early)) if days_early else None,
        "prior_mean_score": _r(sum(scores) / len(scores)) if scores else None,
        "active_days_last_14": active,
        "assessment_weight": float(weight),
        "days_since_course_start": T - course_start,
    }


def _day(dt: datetime) -> float:
    return (dt - EPOCH).total_seconds() / 86400


def _date_day(d: date) -> int:
    return (d - EPOCH_DATE).days


def _clamp(value, low, high):
    return max(low, min(high, value))


def build_features(assignment: Assignment, db: Session, now: datetime) -> dict:
    """Features for one assignment, using only data from before `now` (naive UTC).

    History and activity are taken from the same course, like the course-level data the model
    was trained on.
    """
    course = db.get(Course, assignment.course_id)
    T = _day(now)

    others = db.scalars(
        select(Assignment).where(
            Assignment.course_id == course.id,
            Assignment.id != assignment.id,
            Assignment.due_at <= now,
        )
    ).all()
    prior = []
    for a in others:
        submitted = a.submitted_at if a.status == "submitted" else None
        prior.append([_day(a.due_at), _day(submitted) if submitted else None, a.score if submitted else None])

    # Study log dates are whole days. The API allows one day of slack for time zones, so a date
    # one day ahead of UTC "today" is treated as today instead of being dropped.
    today = math.floor(T)
    dates = db.scalars(
        select(StudySession.studied_on).where(
            StudySession.user_id == course.user_id,
            StudySession.course_id == course.id,
            StudySession.studied_on >= _clamp_date(now, -16),
        )
    ).all()
    activity = [min(_date_day(d), today) for d in dates]

    start = course.start_date or course.created_at.date()
    f = compute_features(prior, activity, T, assignment.weight, _date_day(start))

    # Keep every value inside the range the ML service accepts (see docs/ml-service.md).
    f["prior_assessments"] = min(f["prior_assessments"], 1000)
    if f["prior_mean_days_early"] is not None:
        f["prior_mean_days_early"] = _clamp(f["prior_mean_days_early"], -365, 365)
    f["assessment_weight"] = _clamp(f["assessment_weight"], 0.0, 100.0)
    f["days_since_course_start"] = int(_clamp(math.floor(f["days_since_course_start"]), -365, 3650))
    return {name: f[name] for name in FEATURES}


def _clamp_date(now: datetime, days: int) -> date:
    from datetime import timedelta

    return (now + timedelta(days=days)).date()
