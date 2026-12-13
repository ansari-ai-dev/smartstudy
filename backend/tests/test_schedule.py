"""Study plan endpoints. The ML service is replaced by a fake; its own rules are tested in ml/tests/test_scheduler.py."""
import httpx
import pytest
from fastapi import HTTPException

from app import ml_client
from app.database import get_db
from app.main import app
from app.models import Prediction

from .conftest import register_and_login

TODAY = "2026-12-14"


def db_session():
    return next(app.dependency_overrides[get_db]())


@pytest.fixture()
def fake_ml(monkeypatch):
    """Plans one 60-minute block on TODAY for every assignment it receives."""
    calls = []

    def fake_schedule(today, daily_minutes, items):
        calls.append({"today": today, "daily_minutes": daily_minutes, "items": items})
        blocks = [{"assignment_id": i["assignment_id"], "planned_date": today, "minutes": 60} for i in items]
        return {"blocks": blocks, "warnings": []}

    monkeypatch.setattr(ml_client, "schedule", fake_schedule)
    return calls


def make_assignment(client, headers, title="Report", due="2026-12-20T12:00:00", weight=20, hours=None, course_id=None):
    if course_id is None:
        course_id = client.post("/api/courses", json={"name": "Databases"}, headers=headers).json()["id"]
    body = {"course_id": course_id, "title": title, "due_at": due, "weight": weight}
    if hours is not None:
        body["estimated_hours"] = hours
    r = client.post("/api/assignments", json=body, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def generate(client, headers, **extra):
    return client.post("/api/schedule/generate", json={"today": TODAY, **extra}, headers=headers)


def test_generate_stores_and_returns_the_plan(client, auth, fake_ml):
    a = make_assignment(client, auth, title="Report")
    b = make_assignment(client, auth, title="Essay", due="2026-12-25T12:00:00")
    r = generate(client, auth, daily_minutes=120)
    assert r.status_code == 200, r.text
    blocks = r.json()["blocks"]
    assert {x["assignment_id"] for x in blocks} == {a["id"], b["id"]}
    assert {x["title"] for x in blocks} == {"Report", "Essay"}
    assert all(x["course_name"] == "Databases" and x["minutes"] == 60 and x["planned_date"] == TODAY for x in blocks)
    assert client.get("/api/schedule", headers=auth).json()["blocks"] == blocks


def test_ml_service_receives_the_assignment_data(client, auth, fake_ml):
    a = make_assignment(client, auth, weight=35, hours=4.5)
    generate(client, auth, daily_minutes=200)
    call = fake_ml[0]
    assert call["today"] == TODAY and call["daily_minutes"] == 200
    assert call["items"] == [
        {"assignment_id": a["id"], "due_date": "2026-12-20", "estimated_hours": 4.5, "weight": 35, "risk": None}
    ]


def test_latest_saved_risk_is_used(client, auth, fake_ml):
    a = make_assignment(client, auth)
    db = db_session()
    db.add(Prediction(assignment_id=a["id"], risk=0.3, level="medium", reasons=[], model_version="v1"))
    db.commit()
    db.add(Prediction(assignment_id=a["id"], risk=0.7, level="high", reasons=[], model_version="v1"))
    db.commit()
    generate(client, auth)
    assert fake_ml[0]["items"][0]["risk"] == 0.7


def test_submitted_and_overdue_assignments_are_not_planned(client, auth, fake_ml):
    open_one = make_assignment(client, auth, title="Open")
    done = make_assignment(client, auth, title="Done")
    make_assignment(client, auth, title="Overdue", due="2026-12-10T12:00:00")
    assert client.post(f"/api/assignments/{done['id']}/submit", json={}, headers=auth).status_code == 200
    r = generate(client, auth)
    assert [i["assignment_id"] for i in fake_ml[0]["items"]] == [open_one["id"]]
    assert [x["title"] for x in r.json()["blocks"]] == ["Open"]


def test_nothing_to_plan_clears_the_plan_without_calling_ml(client, auth, fake_ml):
    make_assignment(client, auth, due="2026-12-10T12:00:00")  # overdue
    r = generate(client, auth)
    assert r.status_code == 200 and r.json() == {"blocks": [], "warnings": []}
    assert fake_ml == []


def test_new_plan_replaces_the_old_one(client, auth, fake_ml):
    make_assignment(client, auth)
    generate(client, auth)
    generate(client, auth)
    assert len(client.get("/api/schedule", headers=auth).json()["blocks"]) == 1


def test_users_only_get_their_own_plan(client, auth, fake_ml):
    make_assignment(client, auth, title="Mine")
    other = register_and_login(client, email="b@example.com")
    make_assignment(client, other, title="Theirs")
    generate(client, auth)
    assert [x["title"] for x in client.get("/api/schedule", headers=auth).json()["blocks"]] == ["Mine"]
    assert client.get("/api/schedule", headers=other).json()["blocks"] == []
    assert len(fake_ml[0]["items"]) == 1


def test_warnings_name_the_assignment(client, auth, monkeypatch):
    a = make_assignment(client, auth, title="Report")

    def fake_schedule(today, daily_minutes, items):
        return {"blocks": [], "warnings": [f"Assignment {a['id']}: 30 minutes do not fit before the deadline"]}

    monkeypatch.setattr(ml_client, "schedule", fake_schedule)
    warnings = generate(client, auth).json()["warnings"]
    assert warnings == ['"Report": 30 minutes do not fit before the deadline']


def test_ml_down_gives_503_and_keeps_the_old_plan(client, auth, fake_ml, monkeypatch):
    make_assignment(client, auth)
    generate(client, auth)

    def broken(today, daily_minutes, items):
        raise HTTPException(status_code=503, detail="Prediction service unavailable")

    monkeypatch.setattr(ml_client, "schedule", broken)
    assert generate(client, auth).status_code == 503
    assert len(client.get("/api/schedule", headers=auth).json()["blocks"]) == 1


@pytest.mark.parametrize("minutes", [0, 29, 721])
def test_daily_minutes_out_of_range_is_422(client, auth, fake_ml, minutes):
    assert generate(client, auth, daily_minutes=minutes).status_code == 422


def test_login_is_required(client):
    assert client.get("/api/schedule").status_code == 401
    assert client.post("/api/schedule/generate", json={}).status_code == 401


# ---------- ml_client.schedule ----------
class FakeResponse:
    def __init__(self, status_code=200, body=None, bad_json=False):
        self.status_code = status_code
        self._body = body
        self._bad_json = bad_json

    def json(self):
        if self._bad_json:
            raise ValueError("not json")
        return self._body


GOOD = {"blocks": [{"assignment_id": 1, "planned_date": TODAY, "minutes": 45}], "assignments": [], "warnings": ["w"]}


@pytest.mark.parametrize(
    "outcome",
    [
        httpx.ReadTimeout("slow"),
        httpx.ConnectError("refused"),
        FakeResponse(status_code=500),
        FakeResponse(status_code=422, body={"detail": "bad"}),
        FakeResponse(bad_json=True),
        FakeResponse(body={"blocks": []}),  # no warnings
        FakeResponse(body={"blocks": "x", "warnings": []}),
        FakeResponse(body={"blocks": [{"assignment_id": 1}], "warnings": []}),
    ],
    ids=lambda o: type(o).__name__ + str(getattr(o, "status_code", "")),
)
def test_ml_client_schedule_problems_become_503(monkeypatch, outcome):
    def fake_post(url, json, timeout):
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(ml_client.httpx, "post", fake_post)
    with pytest.raises(HTTPException) as exc:
        ml_client.schedule(TODAY, 180, [])
    assert exc.value.status_code == 503


def test_ml_client_schedule_success(monkeypatch):
    seen = {}

    def fake_post(url, json, timeout):
        seen["url"], seen["json"] = url, json
        return FakeResponse(body=GOOD)

    monkeypatch.setenv("ML_URL", "http://ml:8001/")
    monkeypatch.setattr(ml_client.httpx, "post", fake_post)
    result = ml_client.schedule(TODAY, 150, [{"assignment_id": 1}])
    assert result == {"blocks": GOOD["blocks"], "warnings": ["w"]}
    assert seen["url"] == "http://ml:8001/schedule"
    assert seen["json"] == {"today": TODAY, "daily_minutes": 150, "items": [{"assignment_id": 1}]}
