from datetime import date, datetime, timedelta, timezone

from app.database import get_db
from app.main import app
from app.models import Prediction, utcnow

from .conftest import register_and_login


def iso(delta):
    return (datetime.now(timezone.utc) + delta).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_course(client, auth, name="Databases"):
    r = client.post("/api/courses", json={"name": name, "code": "DB101"}, headers=auth)
    assert r.status_code == 201, r.text
    return r.json()


def make_assignment(client, auth, course_id, title, due_delta, submitted_delta=None, score=None):
    body = {"course_id": course_id, "title": title, "due_at": iso(due_delta), "weight": 10}
    r = client.post("/api/assignments", json=body, headers=auth)
    assert r.status_code == 201, r.text
    assignment = r.json()
    if submitted_delta is not None:
        submit = {"submitted_at": iso(submitted_delta)}
        if score is not None:
            submit["score"] = score
        r = client.post(f"/api/assignments/{assignment['id']}/submit", json=submit, headers=auth)
        assert r.status_code == 200, r.text
        assignment = r.json()
    return assignment


def add_prediction(assignment_id, level, risk, age_days=0):
    """There is no endpoint that saves predictions yet, so the test writes the row itself."""
    db = next(app.dependency_overrides[get_db]())
    try:
        db.add(
            Prediction(
                assignment_id=assignment_id,
                risk=risk,
                level=level,
                reasons=[],
                model_version="v1",
                created_at=utcnow() - timedelta(days=age_days),
            )
        )
        db.commit()
    finally:
        db.close()


def get_summary(client, auth):
    r = client.get("/api/analytics/summary", headers=auth)
    assert r.status_code == 200, r.text
    return r.json()


def test_summary_requires_login(client):
    assert client.get("/api/analytics/summary").status_code == 401


def test_summary_for_a_new_user(client, auth):
    s = get_summary(client, auth)
    assert s["pending"] == 0 and s["submitted"] == 0 and s["due_this_week"] == 0 and s["high_risk"] == 0
    assert s["late_rate"] is None and s["average_score"] is None
    assert s["risk_distribution"] == {"low": 0, "medium": 0, "high": 0}
    assert len(s["study_minutes_per_week"]) == 8
    assert s["per_course"] == []


def test_summary_counts_and_rates(client, auth):
    course = make_course(client, auth)
    make_assignment(client, auth, course["id"], "On time", timedelta(days=-10), timedelta(days=-11), score=80)
    make_assignment(client, auth, course["id"], "Late", timedelta(days=-10), timedelta(days=-9), score=60)
    make_assignment(client, auth, course["id"], "Due soon", timedelta(days=3))
    make_assignment(client, auth, course["id"], "Due later", timedelta(days=30))
    make_assignment(client, auth, course["id"], "Overdue", timedelta(days=-2))

    s = get_summary(client, auth)
    assert s["submitted"] == 2 and s["pending"] == 3
    assert s["due_this_week"] == 1  # only "Due soon"; "Overdue" is already past
    assert s["late_rate"] == 0.5
    assert s["average_score"] == 70.0


def test_risk_distribution_uses_newest_prediction(client, auth):
    course = make_course(client, auth)
    a1 = make_assignment(client, auth, course["id"], "A1", timedelta(days=5))
    a2 = make_assignment(client, auth, course["id"], "A2", timedelta(days=6))
    make_assignment(client, auth, course["id"], "A3 without prediction", timedelta(days=7))
    done = make_assignment(client, auth, course["id"], "Done", timedelta(days=-3), timedelta(days=-4), score=70)

    add_prediction(a1["id"], "high", 0.9, age_days=2)  # old, must be ignored
    add_prediction(a1["id"], "low", 0.1, age_days=0)  # newest wins
    add_prediction(a2["id"], "high", 0.8)
    add_prediction(done["id"], "high", 0.7)  # already submitted, must be ignored

    s = get_summary(client, auth)
    assert s["risk_distribution"] == {"low": 1, "medium": 0, "high": 1}
    assert s["high_risk"] == 1


def test_study_minutes_per_week(client, auth):
    course = make_course(client, auth)
    today = date.today()

    def log(day, minutes):
        body = {"course_id": course["id"], "studied_on": day.isoformat(), "minutes": minutes}
        assert client.post("/api/study-sessions", json=body, headers=auth).status_code == 201

    log(today, 30)
    log(today, 45)
    log(today - timedelta(days=10), 60)
    log(today - timedelta(days=100), 90)  # older than 8 weeks, not counted

    weeks = get_summary(client, auth)["study_minutes_per_week"]
    assert len(weeks) == 8
    starts = [date.fromisoformat(w["week_start"]) for w in weeks]
    assert all(d.weekday() == 0 for d in starts)  # every week starts on a Monday
    assert starts == sorted(starts)  # oldest first
    this_monday = today - timedelta(days=today.weekday())
    assert starts[-1] == this_monday

    by_week = {date.fromisoformat(w["week_start"]): w["minutes"] for w in weeks}
    assert by_week[this_monday] == 75
    earlier = today - timedelta(days=10)
    assert by_week[earlier - timedelta(days=earlier.weekday())] == 60
    assert sum(by_week.values()) == 135


def test_per_course_summary(client, auth):
    databases = make_course(client, auth, "Databases")
    web = make_course(client, auth, "Web")
    make_assignment(client, auth, databases["id"], "Lab 1", timedelta(days=-5), timedelta(days=-6), score=90)
    make_assignment(client, auth, databases["id"], "Lab 2", timedelta(days=5))

    rows = {c["course_id"]: c for c in get_summary(client, auth)["per_course"]}
    assert rows[databases["id"]] == {
        "course_id": databases["id"], "name": "Databases", "submitted": 1, "total": 2, "average_score": 90.0,
    }
    assert rows[web["id"]] == {
        "course_id": web["id"], "name": "Web", "submitted": 0, "total": 0, "average_score": None,
    }


def test_summary_only_counts_own_data(client, auth):
    other = register_and_login(client, email="other@example.com")
    course = make_course(client, other)
    make_assignment(client, other, course["id"], "Theirs", timedelta(days=2))
    body = {"course_id": course["id"], "studied_on": date.today().isoformat(), "minutes": 50}
    assert client.post("/api/study-sessions", json=body, headers=other).status_code == 201

    mine = get_summary(client, auth)
    assert mine["pending"] == 0 and mine["per_course"] == []
    assert sum(w["minutes"] for w in mine["study_minutes_per_week"]) == 0