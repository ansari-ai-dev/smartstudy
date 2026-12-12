from datetime import date, datetime

import httpx
import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app import ml_client
from app.database import get_db
from app.main import app
from app.models import Assignment, Course, Prediction, StudySession, User
from app.risk_features import FEATURES, build_features

from .conftest import register_and_login

FAKE_RESULT = {
    "risk": 0.42,
    "level": "medium",
    "reasons": ["Only 2 active study days in the last 14 days"],
    "model_version": "v1",
}


def db_session():
    """A session on the same in-memory database the API uses in tests."""
    return next(app.dependency_overrides[get_db]())


@pytest.fixture()
def fake_ml(monkeypatch):
    calls = []

    def fake_predict(features):
        calls.append(features)
        return dict(FAKE_RESULT)

    monkeypatch.setattr(ml_client, "predict", fake_predict)
    return calls


def make_assignment(client, headers, due="2026-12-20T12:00:00", weight=20):
    course = client.post("/api/courses", json={"name": "Databases"}, headers=headers).json()
    r = client.post(
        "/api/assignments",
        json={"course_id": course["id"], "title": "Report", "due_at": due, "weight": weight},
        headers=headers,
    )
    assert r.status_code == 201, r.text
    return r.json()


# ---------- endpoint ----------
def test_risk_success_and_saved(client, auth, fake_ml):
    a = make_assignment(client, auth)
    r = client.get(f"/api/assignments/{a['id']}/risk", headers=auth)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["assignment_id"] == a["id"]
    assert body["risk"] == 0.42 and body["level"] == "medium" and body["model_version"] == "v1"
    assert body["reasons"] == FAKE_RESULT["reasons"]
    assert body["computed_at"]

    assert list(fake_ml[0].keys()) == FEATURES  # exactly the eight model inputs, in order

    rows = db_session().scalars(select(Prediction)).all()
    assert len(rows) == 1 and rows[0].assignment_id == a["id"] and rows[0].level == "medium"
    assert rows[0].reasons == FAKE_RESULT["reasons"]


def test_new_student_without_history_works(client, auth, fake_ml):
    a = make_assignment(client, auth, weight=20)
    assert client.get(f"/api/assignments/{a['id']}/risk", headers=auth).status_code == 200
    f = fake_ml[0]
    assert f["prior_assessments"] == 0
    assert f["prior_late_rate"] is None and f["prior_missed_rate"] is None
    assert f["prior_mean_days_early"] is None and f["prior_mean_score"] is None
    assert f["active_days_last_14"] == 0 and f["assessment_weight"] == 20.0


def test_risk_other_users_assignment_is_404(client, auth, fake_ml):
    a = make_assignment(client, auth)
    other = register_and_login(client, email="other@example.com")
    assert client.get(f"/api/assignments/{a['id']}/risk", headers=other).status_code == 404
    assert client.get("/api/assignments/9999/risk", headers=auth).status_code == 404
    assert fake_ml == []  # the ML service was never called


def test_risk_submitted_assignment_is_409(client, auth, fake_ml):
    a = make_assignment(client, auth)
    client.post(f"/api/assignments/{a['id']}/submit", json={"score": 90}, headers=auth)
    assert client.get(f"/api/assignments/{a['id']}/risk", headers=auth).status_code == 409
    assert fake_ml == []


def test_risk_requires_login(client):
    assert client.get("/api/assignments/1/risk").status_code == 401


def test_ml_service_down_gives_503_and_saves_nothing(client, auth, monkeypatch):
    monkeypatch.setenv("ML_URL", "http://127.0.0.1:1")  # nothing listens here
    a = make_assignment(client, auth)
    r = client.get(f"/api/assignments/{a['id']}/risk", headers=auth)
    assert r.status_code == 503
    assert r.json()["detail"] == "Prediction service unavailable"
    assert db_session().scalars(select(Prediction)).all() == []


# ---------- ml_client ----------
class FakeResponse:
    def __init__(self, status_code=200, body=None, bad_json=False):
        self.status_code = status_code
        self._body = body
        self._bad_json = bad_json

    def json(self):
        if self._bad_json:
            raise ValueError("not json")
        return self._body


@pytest.mark.parametrize(
    "outcome",
    [
        httpx.ReadTimeout("slow"),
        httpx.ConnectError("refused"),
        FakeResponse(status_code=500),
        FakeResponse(status_code=422, body={"detail": "bad"}),
        FakeResponse(status_code=503, body={"detail": "Model not loaded"}),
        FakeResponse(bad_json=True),
        FakeResponse(body={"risk": 0.3}),  # missing keys
        FakeResponse(body={**FAKE_RESULT, "risk": 1.7}),  # out of range
        FakeResponse(body={**FAKE_RESULT, "level": "extreme"}),
    ],
    ids=lambda o: type(o).__name__ + str(getattr(o, "status_code", "")),
)
def test_ml_client_problems_become_503(monkeypatch, outcome):
    def fake_post(url, json, timeout):
        assert timeout == 5.0
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(ml_client.httpx, "post", fake_post)
    with pytest.raises(HTTPException) as exc:
        ml_client.predict({"prior_assessments": 0})
    assert exc.value.status_code == 503 and exc.value.detail == "Prediction service unavailable"


def test_ml_client_success(monkeypatch):
    seen = {}

    def fake_post(url, json, timeout):
        seen["url"], seen["json"] = url, json
        return FakeResponse(body=FAKE_RESULT)

    monkeypatch.setenv("ML_URL", "http://ml:8001/")
    monkeypatch.setattr(ml_client.httpx, "post", fake_post)
    assert ml_client.predict({"a": 1}) == FAKE_RESULT
    assert seen["url"] == "http://ml:8001/predict" and seen["json"] == {"a": 1}


# ---------- build_features from the database ----------
def test_build_features_from_database(client):
    db = db_session()
    user = User(email="f@example.com", password_hash="x", name="F")
    db.add(user)
    db.commit()
    course = Course(user_id=user.id, name="DB", start_date=date(2026, 10, 1))
    other_course = Course(user_id=user.id, name="Other")
    db.add_all([course, other_course])
    db.commit()

    def add(title, due, status="pending", submitted=None, score=None, weight=10.0):
        a = Assignment(
            course_id=course.id, title=title, due_at=due, weight=weight,
            status=status, submitted_at=submitted, score=score,
        )
        db.add(a)
        db.commit()
        return a

    add("early", datetime(2026, 11, 10, 12), "submitted", datetime(2026, 11, 8, 12), 80.0)  # 2 days early
    add("late", datetime(2026, 11, 20, 12), "submitted", datetime(2026, 11, 25, 12), 60.0)  # 5 days late
    add("missed", datetime(2026, 12, 1, 12))  # never submitted
    add("future", datetime(2026, 12, 30, 12))  # due after now: not history
    target = add("target", datetime(2026, 12, 20, 12), weight=20.0)

    for d, c in [
        (date(2026, 12, 9), course), (date(2026, 12, 9), course),  # same day twice counts once
        (date(2026, 12, 5), course),
        (date(2026, 11, 20), course),  # older than 14 days
        (date(2026, 12, 11), course),  # one day ahead (time-zone slack) counts as today
        (date(2026, 12, 8), other_course),  # other course: not counted
    ]:
        db.add(StudySession(user_id=user.id, course_id=c.id, studied_on=d, minutes=30))
    db.commit()

    f = build_features(target, db, datetime(2026, 12, 10, 12, 0))
    assert list(f.keys()) == FEATURES
    assert f["prior_assessments"] == 3
    assert f["prior_late_rate"] == pytest.approx(1 / 3, abs=1e-6)
    assert f["prior_missed_rate"] == pytest.approx(1 / 3, abs=1e-6)
    assert f["prior_mean_days_early"] == pytest.approx(-1.5)
    assert f["prior_mean_score"] == pytest.approx(70.0)
    assert f["active_days_last_14"] == 3
    assert f["assessment_weight"] == 20.0
    assert f["days_since_course_start"] == 70
    assert isinstance(f["days_since_course_start"], int)


def test_build_features_ignores_future_submission(client):
    """Work submitted after the prediction time must not leak into the features."""
    db = db_session()
    user = User(email="g@example.com", password_hash="x", name="G")
    db.add(user)
    db.commit()
    course = Course(user_id=user.id, name="DB", start_date=date(2026, 10, 1))
    db.add(course)
    db.commit()
    old = Assignment(
        course_id=course.id, title="old", due_at=datetime(2026, 11, 10, 12), weight=10.0,
        status="submitted", submitted_at=datetime(2026, 12, 20, 12), score=90.0,
    )
    target = Assignment(course_id=course.id, title="t", due_at=datetime(2026, 12, 25, 12), weight=10.0)
    db.add_all([old, target])
    db.commit()

    f = build_features(target, db, datetime(2026, 12, 10, 12, 0))
    assert f["prior_assessments"] == 1
    assert f["prior_missed_rate"] == 1.0 and f["prior_late_rate"] == 0.0
    assert f["prior_mean_score"] is None and f["prior_mean_days_early"] is None
