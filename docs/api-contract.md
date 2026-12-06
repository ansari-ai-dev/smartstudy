# API contract v1 (proposal: all four members review it in a Pull Request)

Owners: Askary (backend), Haidari (consumer), Ansari (ML part).

## Rules
- Base path `/api`. JSON in and out.
- Times are ISO 8601 with offset, for example `2026-12-10T23:59:00+08:00`. The backend stores UTC.
- Login returns a token. All other requests send `Authorization: Bearer <token>`, except health, register and login.
- A user can only read and change their own records.
- Errors: `{"detail": "message"}` (FastAPI validation errors send a list in `detail`).
- Status codes: 200 ok, 201 created, 204 deleted, 401 not logged in, 404 not found or not yours, 409 duplicate, 422 invalid input, 503 ML unavailable.

## Endpoints
| Method and path | Request body | Response |
|---|---|---|
| GET /api/health | - | `{"status":"ok"}` |
| POST /api/auth/register | name, email, password (8+ characters) | 201 User |
| POST /api/auth/login | email, password | `{"access_token":"...","token_type":"bearer"}` |
| GET /api/me | - | User |
| PUT /api/me | name, weekly_study_hours | User |
| GET /api/courses | - | list of Course |
| POST /api/courses | name, code, start_date, end_date | 201 Course |
| PUT /api/courses/{id} | same as POST | Course |
| DELETE /api/courses/{id} | - | 204 |
| GET /api/assignments?course_id= | - | list of Assignment |
| POST /api/assignments | course_id, title, due_at, weight, estimated_hours | 201 Assignment |
| PUT /api/assignments/{id} | same as POST | Assignment |
| DELETE /api/assignments/{id} | - | 204 |
| POST /api/assignments/{id}/submit | submitted_at, score (may be null) | Assignment |
| GET /api/study-sessions | - | list of StudySession |
| POST /api/study-sessions | course_id, started_at, minutes | 201 StudySession |
| DELETE /api/study-sessions/{id} | - | 204 |
| GET /api/assignments/{id}/risk | - | Risk |
| POST /api/schedule/generate | days (1 to 14) | list of ScheduleBlock |
| GET /api/analytics/summary | - | Summary |

## Objects
```json
User         {"id":1,"name":"Demo","email":"demo@example.com","weekly_study_hours":14}
Course       {"id":1,"name":"Databases","code":"DB101","start_date":"2026-09-01","end_date":"2027-01-10"}
Assignment   {"id":5,"course_id":1,"title":"Lab 3","due_at":"2026-12-10T23:59:00+08:00","weight":20,"estimated_hours":4,"submitted_at":null,"score":null}
StudySession {"id":9,"course_id":1,"started_at":"2026-12-04T19:00:00+08:00","minutes":45}
Risk         {"assignment_id":5,"risk":0.42,"level":"medium","reasons":["Few active study days recently"],"model_version":"v1"}
ScheduleBlock{"date":"2026-12-06","assignment_id":5,"hours":1.5}
Summary      {"completed":4,"pending":3,"overdue":1,"study_hours_by_day":[{"date":"2026-12-04","hours":0.75}]}
```
All numbers above are made-up examples.

## Backend to ML service (internal): POST http://ml:8001/predict
Request: the eight fields in `docs/ml-design.md`. Fields with no history are `null`.
Response: `{"risk":0.42,"level":"medium","reasons":["..."],"model_version":"v1"}`
If the ML service fails or takes more than 5 seconds, the backend returns 503 and the rest of the app keeps working.
