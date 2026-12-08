"""Seed the SmartStudy database with DEMO data through the real API.

ALL DATA HERE IS SYNTHETIC (made up). It is not real student data.

How it works: it registers a demo user, logs in, then creates courses,
assignments, submissions and study sessions by calling the backend API.
So every run is also a small integration test of the backend.

Run (from the project folder, no Python needed on Windows):
    docker compose exec -T backend python - < scripts\\seed_demo.py

Safe to run twice: if the demo user already has courses, it stops.
To start again from zero:  docker compose down -v
"""
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, timedelta

BASE = os.environ.get("SEED_BASE", "http://localhost:8000")
EMAIL = "demo@example.com"
PASSWORD = "Demo12345"
NAME = "Demo Student (synthetic)"

# Real backend fields (checked with DESCRIBE and /docs on 7 Dec 2026):
#   course:        name, code
#   assignment:    course_id, title, due_at, weight
#   submit:        submitted_at, score
#   study session: course_id, studied_on, minutes, notes
# NOTE: the contract also lists course start_date/end_date and assignment
# estimated_hours, but the backend does not store them yet.

# (title, due_at, weight, submitted_at or None, score or None)
COURSES = [
    {
        "name": "Databases",
        "code": "DB101",
        "assignments": [
            ("Lab 1", "2026-11-02T23:59:00+08:00", 10, "2026-11-02T20:00:00+08:00", 82),
            ("Lab 2", "2026-11-16T23:59:00+08:00", 10, "2026-11-18T09:00:00+08:00", 70),
            ("Midterm project", "2026-11-30T23:59:00+08:00", 25, "2026-11-29T18:00:00+08:00", 76),
            ("Lab 3", "2026-12-10T23:59:00+08:00", 20, None, None),
            ("Final project", "2026-12-20T23:59:00+08:00", 30, None, None),
        ],
    },
    {
        "name": "Web Development",
        "code": "WD201",
        "assignments": [
            ("Quiz 1", "2026-11-05T23:59:00+08:00", 5, "2026-11-05T21:30:00+08:00", 90),
            ("Assignment 1", "2026-11-19T23:59:00+08:00", 15, "2026-11-22T10:00:00+08:00", 65),
            ("Assignment 2", "2026-12-05T23:59:00+08:00", 15, None, None),
            ("Project", "2026-12-18T23:59:00+08:00", 30, None, None),
        ],
    },
    {
        "name": "Machine Learning",
        "code": "ML301",
        "assignments": [
            ("Homework 1", "2026-11-10T23:59:00+08:00", 10, "2026-11-09T19:00:00+08:00", 88),
            ("Homework 2", "2026-11-24T23:59:00+08:00", 10, None, None),
            ("Homework 3", "2026-12-09T23:59:00+08:00", 10, None, None),
            ("Report", "2026-12-22T23:59:00+08:00", 35, None, None),
        ],
    },
]

# (days ago, course index, minutes)
SESSIONS = [
    (1, 0, 45), (2, 1, 60), (3, 0, 30), (4, 2, 90), (6, 1, 40), (7, 0, 50),
    (8, 2, 35), (9, 1, 70), (11, 0, 25), (12, 2, 60), (13, 1, 45),
]


def call(method, path, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            text = resp.read().decode()
            return resp.status, (json.loads(text) if text else None)
    except urllib.error.HTTPError as err:
        text = err.read().decode()
        try:
            return err.code, json.loads(text)
        except ValueError:
            return err.code, text


def check(status, wanted, what, data):
    if status not in wanted:
        print("FAILED:", what, "-> HTTP", status, data)
        sys.exit(1)


def main():
    status, data = call("POST", "/api/auth/register",
                        {"name": NAME, "email": EMAIL, "password": PASSWORD})
    check(status, (201, 409), "register", data)
    print("Demo user created." if status == 201 else "Demo user already exists.")

    status, data = call("POST", "/api/auth/login",
                        {"email": EMAIL, "password": PASSWORD})
    check(status, (200,), "login", data)
    token = data["access_token"]
    print("Logged in.")

    status, data = call("GET", "/api/courses", token=token)
    check(status, (200,), "list courses", data)
    if data:
        print("Demo user already has courses. Nothing to do.")
        print("To start from zero: docker compose down -v")
        return

    n_assignments = 0
    n_submitted = 0
    course_ids = []
    for course in COURSES:
        status, data = call("POST", "/api/courses",
                            {"name": course["name"], "code": course["code"]}, token)
        check(status, (201,), "create course " + course["name"], data)
        course_id = data["id"]
        course_ids.append(course_id)
        print("Created course:", course["name"], "(id %s)" % course_id)

        for title, due_at, weight, submitted_at, score in course["assignments"]:
            status, data = call("POST", "/api/assignments",
                                {"course_id": course_id, "title": title,
                                 "due_at": due_at, "weight": weight}, token)
            check(status, (201,), "create assignment " + title, data)
            n_assignments += 1
            if submitted_at:
                status, data = call("POST", "/api/assignments/%s/submit" % data["id"],
                                    {"submitted_at": submitted_at, "score": score}, token)
                check(status, (200,), "submit assignment " + title, data)
                n_submitted += 1

    today = date.today()
    for days_ago, course_index, minutes in SESSIONS:
        status, data = call("POST", "/api/study-sessions",
                            {"course_id": course_ids[course_index],
                             "studied_on": (today - timedelta(days=days_ago)).isoformat(),
                             "minutes": minutes,
                             "notes": "synthetic demo data"}, token)
        check(status, (201,), "create study session", data)

    print("Seed finished: %d courses, %d assignments (%d submitted), %d study sessions."
          % (len(COURSES), n_assignments, n_submitted, len(SESSIONS)))
    print("Demo login: %s / %s  (all data is synthetic)" % (EMAIL, PASSWORD))


main()