"""Integration test for SmartStudy: runs the main user story through the real services.

It checks that frontend, backend, ml and database work TOGETHER, not one by one.
Each step prints PASS or FAIL. Features from docs/api-contract.md that are not
built yet print MISSING (and start passing by themselves once they are built).

Run (from the project folder, no Python needed on Windows):
    docker compose exec -T backend python - < scripts\\integration_test.py

The test creates its own throw-away users (it-<time>@example.com), so it never
touches the demo account. All data is synthetic. Reset everything with:
    docker compose down -v
"""
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

BACKEND = os.environ.get("BACKEND_URL", "http://localhost:8000")
ML = os.environ.get("ML_URL", "http://ml:8001")
FRONTEND = os.environ.get("FRONTEND_URL", "http://frontend")
PASSWORD = "Test12345"

results = {"PASS": 0, "FAIL": 0, "MISSING": 0}


def parse(raw):
    text = raw.decode("utf-8", "replace")
    try:
        return json.loads(text)
    except ValueError:
        return text


def call(method, url, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, parse(resp.read())
    except urllib.error.HTTPError as err:
        return err.code, parse(err.read())
    except Exception as err:
        return 0, "connection error: %s" % err


def step(name, ok, detail=""):
    word = "PASS" if ok else "FAIL"
    results[word] += 1
    if ok:
        print("PASS     %s" % name)
    else:
        print("FAIL     %s  -> %s" % (name, str(detail)[:200]))


def missing(name, why):
    results["MISSING"] += 1
    print("MISSING  %s  -> %s" % (name, why))


def finish():
    print("")
    print("Result: %d PASS, %d FAIL, %d MISSING"
          % (results["PASS"], results["FAIL"], results["MISSING"]))
    if results["MISSING"]:
        print("MISSING = contract feature not built yet. It must be 0 before the code freeze.")
    sys.exit(1 if results["FAIL"] else 0)


def section(title):
    print("")
    print("== %s ==" % title)


def is_dict(value):
    return isinstance(value, dict)


def register(email, name):
    return call("POST", BACKEND + "/api/auth/register",
                {"name": name, "email": email, "password": PASSWORD})


def login(email, password=PASSWORD):
    return call("POST", BACKEND + "/api/auth/login",
                {"email": email, "password": password})


def token_of(status, data):
    if status == 200 and is_dict(data):
        return data.get("access_token")
    return None


ANALYTICS_FIELDS = (
    "pending", "submitted", "due_this_week", "high_risk", "late_rate", "average_score",
    "risk_distribution", "study_minutes_per_week", "per_course",
)

WITH_HISTORY = {
    "prior_assessments": 5, "prior_late_rate": 0.4, "prior_missed_rate": 0.2,
    "prior_mean_days_early": -1.5, "prior_mean_score": 65,
    "active_days_last_14": 2, "assessment_weight": 30, "days_since_course_start": 80,
}
NO_HISTORY = {
    "prior_assessments": 0, "prior_late_rate": None, "prior_missed_rate": None,
    "prior_mean_days_early": None, "prior_mean_score": None,
    "active_days_last_14": 0, "assessment_weight": 20, "days_since_course_start": 10,
}


def part_a_communication():
    section("A. Service communication")
    s, d = call("GET", BACKEND + "/api/health")
    step("backend health answers 200 ok", s == 200 and is_dict(d) and d.get("status") == "ok", (s, d))

    s, d = call("GET", FRONTEND + "/")
    step("frontend serves the home page", s == 200, (s, d))

    s, d = call("GET", FRONTEND + "/api/health")
    step("frontend forwards /api to the backend (nginx)",
         s == 200 and is_dict(d) and d.get("status") == "ok", (s, d))

    s, d = call("GET", ML + "/health")
    step("ml health answers 200 ok", s == 200 and is_dict(d) and d.get("status") == "ok", (s, d))
    step("ml model is loaded", is_dict(d) and d.get("model_loaded") is True, d)

    s, d = call("POST", ML + "/predict", WITH_HISTORY)
    good = (s == 200 and is_dict(d) and isinstance(d.get("risk"), (int, float))
            and 0 <= d["risk"] <= 1 and "level" in d and isinstance(d.get("reasons"), list))
    step("ml predict with history returns risk, level and reasons", good, (s, d))

    s, d = call("POST", ML + "/predict", NO_HISTORY)
    step("ml predict with no history (null values) returns 200", s == 200, (s, d))

    bad = dict(WITH_HISTORY)
    del bad["assessment_weight"]
    s, d = call("POST", ML + "/predict", bad)
    step("ml predict with a missing field returns 422", s == 422, (s, d))


def find_path(paths, prefix, suffix, method):
    for path, methods in paths.items():
        if path.startswith(prefix) and path.endswith(suffix) and method in methods:
            return path
    return None


def part_b_story():
    section("B. User story through the real API")
    stamp = "%d%04d" % (int(time.time()), random.randint(0, 9999))
    email_a = "it-%s-a@example.com" % stamp
    email_b = "it-%s-b@example.com" % stamp

    s, d = register(email_a, "Integration Test A (synthetic)")
    step("register a new user returns 201", s == 201, (s, d))
    s, d = register(email_a, "Integration Test A (synthetic)")
    step("register the same email again returns 409", s == 409, (s, d))
    s, d = login(email_a, "WrongPass999")
    step("login with a wrong password returns 401", s == 401, (s, d))
    s, d = login(email_a)
    token = token_of(s, d)
    step("login returns 200 and an access token", bool(token), (s, d))
    if not token:
        print("Cannot continue the user story without a token.")
        finish()

    s, d = call("GET", BACKEND + "/api/me")
    step("GET /api/me without a token returns 401", s == 401, (s, d))
    s, d = call("GET", BACKEND + "/api/me", token=token)
    step("GET /api/me with a token returns the same email",
         s == 200 and is_dict(d) and d.get("email") == email_a, (s, d))

    s, d = call("POST", BACKEND + "/api/courses",
                {"name": "Integration Course", "code": "IT100",
                 "start_date": "2026-09-01", "end_date": "2027-01-10"}, token)
    course_id = d.get("id") if s == 201 and is_dict(d) else None
    step("create a course with dates returns 201", course_id is not None, (s, d))
    step("the course keeps start_date and end_date",
         is_dict(d) and d.get("start_date") == "2026-09-01" and d.get("end_date") == "2027-01-10", d)
    if course_id is None:
        print("Cannot continue the user story without a course.")
        finish()

    s, d = call("POST", BACKEND + "/api/courses",
                {"name": "Bad dates", "start_date": "2027-01-10", "end_date": "2026-09-01"}, token)
    step("a course that ends before it starts returns 422", s == 422, (s, d))
    s, d = call("POST", BACKEND + "/api/courses", {"name": "No dates", "code": "IT101"}, token)
    step("a course without dates still works and the dates are null",
         s == 201 and is_dict(d) and d.get("start_date") is None and d.get("end_date") is None, (s, d))
    if s == 201 and is_dict(d):
        call("DELETE", BACKEND + "/api/courses/%s" % d.get("id"), token=token)

    due = (datetime.now(timezone.utc) + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    s, d = call("POST", BACKEND + "/api/assignments",
                {"course_id": course_id, "title": "Integration Lab", "due_at": due,
                 "weight": 20, "estimated_hours": 4.5}, token)
    assignment_id = d.get("id") if s == 201 and is_dict(d) else None
    step("create an assignment returns 201", assignment_id is not None, (s, d))
    step("the assignment keeps estimated_hours", is_dict(d) and d.get("estimated_hours") == 4.5, d)
    if assignment_id is None:
        print("Cannot continue the user story without an assignment.")
        finish()

    s, d = call("POST", BACKEND + "/api/assignments",
                {"course_id": course_id, "due_at": due, "weight": 20}, token)
    step("create an assignment without a title returns 422", s == 422, (s, d))
    s, d = call("POST", BACKEND + "/api/assignments",
                {"course_id": course_id, "title": "Zero hours", "due_at": due,
                 "weight": 20, "estimated_hours": 0}, token)
    step("an assignment with estimated_hours 0 returns 422", s == 422, (s, d))

    s, d = call("GET", BACKEND + "/api/assignments", token=token)
    step("list assignments contains the new one",
         s == 200 and isinstance(d, list) and any(a.get("id") == assignment_id for a in d), (s, d))

    s, d = call("POST", BACKEND + "/api/assignments",
                {"course_id": course_id, "title": "Pending lab", "due_at": due,
                 "weight": 10, "estimated_hours": 2}, token)
    pending_id = d.get("id") if s == 201 and is_dict(d) else None
    step("create a second assignment that stays pending", pending_id is not None, (s, d))

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    s, d = call("POST", BACKEND + "/api/assignments/%s/submit" % assignment_id,
                {"submitted_at": now, "score": 85}, token)
    step("submit the assignment returns 200 with submitted_at set",
         s == 200 and is_dict(d) and d.get("submitted_at") not in (None, ""), (s, d))
    step("the submitted assignment has status submitted",
         is_dict(d) and d.get("status") == "submitted", d)

    today = datetime.now(timezone.utc).date().isoformat()
    s, d = call("POST", BACKEND + "/api/study-sessions",
                {"course_id": course_id, "studied_on": today, "minutes": 45,
                 "notes": "integration test"}, token)
    session_id = d.get("id") if s == 201 and is_dict(d) else None
    step("log a study session returns 201", session_id is not None, (s, d))
    s, d = call("GET", BACKEND + "/api/study-sessions", token=token)
    step("list study sessions contains the new one",
         s == 200 and isinstance(d, list) and any(x.get("id") == session_id for x in d), (s, d))

    s, d = register(email_b, "Integration Test B (synthetic)")
    s, d = login(email_b)
    token_b = token_of(s, d)
    if token_b:
        s, d = call("GET", BACKEND + "/api/courses/%s" % course_id, token=token_b)
        step("another user cannot read this course (404)", s == 404, (s, d))
    else:
        step("second user can log in (needed for the ownership check)", False, (s, d))

    part_c_features(token, pending_id, assignment_id)

    s, d = call("DELETE", BACKEND + "/api/courses/%s" % course_id, token=token)
    step("delete the course returns 204", s == 204, (s, d))
    s, d = call("GET", BACKEND + "/api/courses/%s" % course_id, token=token)
    step("the deleted course returns 404", s == 404, (s, d))


def part_c_features(token, pending_id, submitted_id):
    section("C. Contract features that depend on ml (risk, schedule, analytics)")
    s, spec = call("GET", BACKEND + "/openapi.json")
    paths = spec.get("paths", {}) if s == 200 and is_dict(spec) else {}

    risk_path = find_path(paths, "/api/assignments", "/risk", "get")
    if not risk_path:
        missing("risk of an assignment", "not in the backend yet (contract: GET /api/assignments/{id}/risk)")
    else:
        url = BACKEND + re.sub(r"\{[^}]+\}", str(pending_id), risk_path)
        s, d = call("GET", url, token=token)
        good = (s == 200 and is_dict(d) and isinstance(d.get("risk"), (int, float))
                and "level" in d and isinstance(d.get("reasons"), list))
        step("risk of a pending assignment returns risk, level and reasons", good, (s, d))
        url = BACKEND + re.sub(r"\{[^}]+\}", str(submitted_id), risk_path)
        s, d = call("GET", url, token=token)
        step("risk of an already submitted assignment returns 409", s == 409, (s, d))

    schedule_path = find_path(paths, "/api/schedule", "/generate", "post")
    if not schedule_path:
        missing("generate a study plan", "not in the backend yet (contract: POST /api/schedule/generate)")
    else:
        s, d = call("POST", BACKEND + schedule_path, {"daily_minutes": 180}, token)
        step("generate a study plan returns blocks and warnings",
             s == 200 and isinstance(d, dict) and isinstance(d.get("blocks"), list) and isinstance(d.get("warnings"), list),
             (s, d))

    analytics_path = find_path(paths, "/api/analytics", "/summary", "get")
    if not analytics_path:
        missing("analytics summary", "not in the backend yet (contract: GET /api/analytics/summary)")
    else:
        s, d = call("GET", BACKEND + analytics_path, token=token)
        good = s == 200 and is_dict(d) and all(k in d for k in ANALYTICS_FIELDS)
        step("analytics summary returns all the documented fields", good, (s, d))


def main():
    print("SmartStudy integration test (all data is synthetic)")
    print("backend=%s  ml=%s  frontend=%s" % (BACKEND, ML, FRONTEND))
    part_a_communication()
    part_b_story()
    finish()


main()