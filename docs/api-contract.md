# API contract (backend part implemented in Phase 2; team to confirm)

All endpoints except register, login and health need the header `Authorization: Bearer <token>`.
Errors are JSON `{"detail": ...}`: 401 not signed in, 404 not found (or not yours), 409 conflict, 422 invalid input.

## Backend
| Method | Path | Purpose |
|---|---|---|
| POST | /api/auth/register, /api/auth/login | accounts |
| GET, PUT | /api/me | profile |
| GET, POST, PUT, DELETE | /api/courses | course CRUD |
| GET, POST, PUT, DELETE | /api/assignments | assignment and deadline CRUD |
| POST | /api/assignments/{id}/submit | record submission time and score |
| GET, POST | /api/study-sessions | study log (also DELETE /api/study-sessions/{id}) |
| GET | /api/assignments/{id}/risk | prediction and reasons |
| POST | /api/schedule/generate | ask the ML service for a study plan and store it |
| GET | /api/schedule | the stored study plan |
| GET | /api/analytics/summary | dashboard numbers |
| GET | /api/health | health check |

## Request and response shapes (implemented)
- `POST /api/auth/register` `{email, password (8-72 chars), name}` -> 201 user; 409 if the email exists
- `POST /api/auth/login` `{email, password}` -> `{access_token, token_type: "bearer"}`
- `PUT /api/me` `{name, program?}`
- `POST/PUT /api/courses` `{name, code?, start_date? (YYYY-MM-DD), end_date? (YYYY-MM-DD)}`; 422 if end_date is before start_date
- `POST/PUT /api/assignments` `{course_id, title, due_at (ISO 8601), weight (0-100), estimated_hours? (>0, up to 200)}`; `GET` accepts `?course_id=` and `?status=pending|submitted`
- `POST /api/assignments/{id}/submit` `{submitted_at?, score? (0-100)}` -> assignment with `status: "submitted"`; 409 if already submitted
- `POST /api/study-sessions` `{course_id, studied_on (date), minutes (1-1440), notes?}`

- `POST /api/schedule/generate` `{daily_minutes? (30-720, default 180)}` -> `{blocks: [{assignment_id, planned_date, minutes, title, course_name}], warnings: [string]}`; replaces the user's stored plan; 503 if the ML service is unavailable (the old plan is kept)
- `GET /api/schedule` -> same shape, from the database

## ML service: POST /predict
Request fields = ml/src/features.py. Values with no history are null.
```json
{"prior_assessments": 3, "prior_late_rate": 0.33, "prior_missed_rate": 0.0,
 "prior_mean_days_early": 1.5, "prior_mean_score": 68.0, "active_days_last_14": 5,
 "assessment_weight": 20, "days_since_course_start": 60}
```
Response (illustrative values):
```json
{"risk": 0.42, "level": "medium", "reasons": ["Few active study days recently"], "model_version": "v1"}
```

## Risk of one assignment (implemented in Phase 3)
`GET /api/assignments/{id}/risk` (needs login)

Response 200:
```json
{"assignment_id": 7, "risk": 0.42, "level": "medium",
 "reasons": ["Only 2 active study days in the last 14 days"],
 "model_version": "v1", "computed_at": "2026-12-09T08:30:00"}
```
- 404: the assignment does not exist or belongs to another user
- 409: the assignment is already submitted (nothing left to predict)
- 503 `{"detail": "Prediction service unavailable"}`: the ML service timed out (5 s), is down, or answered
  with an error. The backend never makes up a risk value.
- Every successful call is saved in the `predictions` table.
- Features are built from the same course: earlier assignments (late rate, missed rate, days early, mean
  score) and study sessions (active days in the last 14 days). `days_since_course_start` uses the
  course `start_date`, or the day the course was created if it has none.
