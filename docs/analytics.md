# Analytics summary (owner: Afzali)

`GET /api/analytics/summary` returns the dashboard numbers of the signed-in user. Only the user's own courses, assignments and study sessions are counted. It needs the Bearer token.

| Field | Meaning |
|---|---|
| pending | assignments not submitted yet (overdue ones included) |
| submitted | assignments already submitted |
| due_this_week | pending assignments due from now until 7 days from now |
| high_risk | pending assignments whose newest prediction has level high |
| late_rate | share of submitted assignments with submitted_at after due_at, 2 decimals. null when nothing is submitted |
| average_score | mean score of submitted assignments that have a score, 1 decimal. null when there is none |
| risk_distribution | {low, medium, high}: pending assignments per level of their newest prediction. Pending assignments without a prediction are not counted |
| study_minutes_per_week | the last 8 weeks, oldest first, always 8 entries (0 minutes when nothing was logged). week_start is a Monday |
| per_course | one entry per course: course_id, name, submitted, total, average_score (null when no score) |

Example (shortened):

    {"pending": 7, "submitted": 6, "due_this_week": 1, "high_risk": 0, "late_rate": 0.33,
     "average_score": 78.5, "risk_distribution": {"low": 0, "medium": 0, "high": 0},
     "study_minutes_per_week": [{"week_start": "2026-12-07", "minutes": 150}],
     "per_course": [{"course_id": 3, "name": "Databases", "submitted": 3, "total": 5, "average_score": 76.0}]}

The risk numbers stay 0 until the backend saves predictions (GET /api/assignments/{id}/risk, owner Askary).
Tests: backend/tests/test_analytics.py.