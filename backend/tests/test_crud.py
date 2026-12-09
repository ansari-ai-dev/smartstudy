from datetime import date, timedelta

from .conftest import register_and_login


def make_course(client, auth, name="Databases"):
    r = client.post("/api/courses", json={"name": name, "code": "DB101"}, headers=auth)
    assert r.status_code == 201, r.text
    return r.json()


def test_course_crud(client, auth):
    course = make_course(client, auth)
    assert client.get("/api/courses", headers=auth).json()[0]["id"] == course["id"]
    r = client.put(f"/api/courses/{course['id']}", json={"name": "Advanced DB", "code": None}, headers=auth)
    assert r.json()["name"] == "Advanced DB"
    assert client.delete(f"/api/courses/{course['id']}", headers=auth).status_code == 204
    assert client.get(f"/api/courses/{course['id']}", headers=auth).status_code == 404


def test_blank_course_name_rejected(client, auth):
    assert client.post("/api/courses", json={"name": "   "}, headers=auth).status_code == 422


def test_users_cannot_see_each_others_data(client, auth):
    course = make_course(client, auth)
    other = register_and_login(client, email="other@example.com")
    assert client.get(f"/api/courses/{course['id']}", headers=other).status_code == 404
    assert client.get("/api/courses", headers=other).json() == []
    r = client.post(
        "/api/assignments",
        json={"course_id": course["id"], "title": "HW", "due_at": "2026-12-20T12:00:00"},
        headers=other,
    )
    assert r.status_code == 404


def test_assignment_crud_and_validation(client, auth):
    course = make_course(client, auth)
    body = {"course_id": course["id"], "title": "Homework 1", "due_at": "2026-12-20T12:00:00", "weight": 20}
    r = client.post("/api/assignments", json=body, headers=auth)
    assert r.status_code == 201, r.text
    a = r.json()
    assert a["status"] == "pending" and a["score"] is None

    assert client.post("/api/assignments", json={**body, "weight": 150}, headers=auth).status_code == 422
    assert client.post("/api/assignments", json={**body, "title": ""}, headers=auth).status_code == 422
    assert client.post("/api/assignments", json={**body, "due_at": "tomorrow"}, headers=auth).status_code == 422

    r = client.put(f"/api/assignments/{a['id']}", json={**body, "title": "Homework 1 (v2)"}, headers=auth)
    assert r.json()["title"] == "Homework 1 (v2)"
    assert len(client.get("/api/assignments", params={"course_id": course["id"]}, headers=auth).json()) == 1
    assert client.get("/api/assignments", params={"status": "bogus"}, headers=auth).status_code == 422
    assert client.delete(f"/api/assignments/{a['id']}", headers=auth).status_code == 204


def test_submit_assignment(client, auth):
    course = make_course(client, auth)
    r = client.post(
        "/api/assignments",
        json={"course_id": course["id"], "title": "Lab", "due_at": "2026-12-20T12:00:00"},
        headers=auth,
    )
    aid = r.json()["id"]
    r = client.post(f"/api/assignments/{aid}/submit", json={"score": 82.5}, headers=auth)
    assert r.status_code == 200
    assert r.json()["status"] == "submitted" and r.json()["score"] == 82.5 and r.json()["submitted_at"]
    assert client.post(f"/api/assignments/{aid}/submit", json={}, headers=auth).status_code == 409
    assert client.get("/api/assignments", params={"status": "pending"}, headers=auth).json() == []


def test_submit_rejects_bad_score(client, auth):
    course = make_course(client, auth)
    aid = client.post(
        "/api/assignments",
        json={"course_id": course["id"], "title": "Lab", "due_at": "2026-12-20T12:00:00"},
        headers=auth,
    ).json()["id"]
    assert client.post(f"/api/assignments/{aid}/submit", json={"score": 101}, headers=auth).status_code == 422


def test_study_sessions(client, auth):
    course = make_course(client, auth)
    today = date.today().isoformat()
    r = client.post(
        "/api/study-sessions", json={"course_id": course["id"], "studied_on": today, "minutes": 90}, headers=auth
    )
    assert r.status_code == 201, r.text
    assert len(client.get("/api/study-sessions", headers=auth).json()) == 1

    bad_minutes = {"course_id": course["id"], "studied_on": today, "minutes": 0}
    assert client.post("/api/study-sessions", json=bad_minutes, headers=auth).status_code == 422
    future = (date.today() + timedelta(days=10)).isoformat()
    bad_date = {"course_id": course["id"], "studied_on": future, "minutes": 30}
    assert client.post("/api/study-sessions", json=bad_date, headers=auth).status_code == 422

    assert client.delete(f"/api/study-sessions/{r.json()['id']}", headers=auth).status_code == 204


def test_deleting_course_removes_its_assignments(client, auth):
    course = make_course(client, auth)
    client.post(
        "/api/assignments",
        json={"course_id": course["id"], "title": "Lab", "due_at": "2026-12-20T12:00:00"},
        headers=auth,
    )
    client.delete(f"/api/courses/{course['id']}", headers=auth)
    assert client.get("/api/assignments", headers=auth).json() == []


def test_course_dates(client, auth):
    body = {"name": "Networks", "code": "N1", "start_date": "2026-09-01", "end_date": "2027-01-10"}
    r = client.post("/api/courses", json=body, headers=auth)
    assert r.status_code == 201, r.text
    assert r.json()["start_date"] == "2026-09-01" and r.json()["end_date"] == "2027-01-10"

    # dates are optional
    r2 = client.post("/api/courses", json={"name": "No dates"}, headers=auth)
    assert r2.status_code == 201 and r2.json()["start_date"] is None

    # end before start is rejected on create and on update
    bad = {"name": "Bad", "start_date": "2027-01-10", "end_date": "2026-09-01"}
    assert client.post("/api/courses", json=bad, headers=auth).status_code == 422
    assert client.put(f"/api/courses/{r.json()['id']}", json=bad, headers=auth).status_code == 422

    # update can change the dates
    upd = client.put(f"/api/courses/{r.json()['id']}", json={**body, "end_date": "2027-02-01"}, headers=auth)
    assert upd.status_code == 200 and upd.json()["end_date"] == "2027-02-01"


def test_assignment_estimated_hours(client, auth):
    course = make_course(client, auth)
    body = {"course_id": course["id"], "title": "Report", "due_at": "2026-12-20T12:00:00", "estimated_hours": 6.5}
    r = client.post("/api/assignments", json=body, headers=auth)
    assert r.status_code == 201, r.text
    assert r.json()["estimated_hours"] == 6.5

    # optional
    r2 = client.post("/api/assignments", json={**body, "estimated_hours": None}, headers=auth)
    assert r2.status_code == 201 and r2.json()["estimated_hours"] is None

    # must be positive and realistic
    assert client.post("/api/assignments", json={**body, "estimated_hours": 0}, headers=auth).status_code == 422
    assert client.post("/api/assignments", json={**body, "estimated_hours": -2}, headers=auth).status_code == 422
    assert client.post("/api/assignments", json={**body, "estimated_hours": 500}, headers=auth).status_code == 422

    upd = client.put(f"/api/assignments/{r.json()['id']}", json={**body, "estimated_hours": 8}, headers=auth)
    assert upd.status_code == 200 and upd.json()["estimated_hours"] == 8
