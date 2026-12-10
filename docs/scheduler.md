# Study planner (owner: Ansari)

The planner is rule-based. It does not learn from data. It uses the risk from the prediction model only to decide how much extra time to reserve and how early to start. Describe it this way in the report.

## Where it lives
`ml/service/scheduler.py` (pure Python, tested) and `POST /schedule` on the ML service (http://ml:8001/docs). It works even when the model is not loaded.

## Rules
1. **Work needed** = the student's estimate in hours (`assignments.estimated_hours`). If there is none: 2 h plus 0.1 h per percent of the grade, between 2 and 8 h. Add a buffer of up to 50 percent that grows with the risk (no prediction: 20 percent of 50). Rounded up to 15 minutes.
2. **Window**: today until one day before the deadline. Due today or overdue: today.
3. **Order**: earliest deadline first; ties go to the higher risk. An earlier deadline claims daily time before a later one.
4. **Shape**: risk below 0.45 is spread evenly over the days; risk 0.45 or more is front-loaded (more time in the first days).
5. **Limit**: a day never goes above `daily_minutes` (default 180, allowed 30 to 720). Work that does not fit is returned as `shortfall_minutes` with a warning. Nothing is hidden or squeezed in.

## POST /schedule
Request:
```json
{"today": "2026-12-10", "daily_minutes": 180,
 "items": [{"assignment_id": 7, "due_date": "2026-12-18", "estimated_hours": 6, "weight": 30, "risk": 0.62}]}
```
`estimated_hours` and `risk` may be null. Up to 100 items. 422 for values outside the allowed ranges.

Response:
```json
{"blocks": [{"assignment_id": 7, "planned_date": "2026-12-10", "minutes": 90}],
 "assignments": [{"assignment_id": 7, "needed_minutes": 540, "planned_minutes": 540, "shortfall_minutes": 0,
                  "first_day": "2026-12-10", "finish_by": "2026-12-17"}],
 "warnings": []}
```

## Backend side (Askary)
`POST /api/schedule/generate` `{daily_minutes?: 180}`:
1. Take the user's pending assignments with their course.
2. Risk: the newest row in `predictions` for each assignment, or null if there is none. Do not call `/predict` for every assignment here.
3. Call `${ML_URL}/schedule` (timeout 5 s, 503 "Planner unavailable" on failure) with `today = date.today()`.
4. Delete the user's old `schedule_blocks` rows and insert the new blocks.
5. Return the blocks joined with assignment title and course name, plus `assignments` and `warnings`.

`GET /api/schedule` returns the saved blocks the same way (empty list if none).

## Limits to state honestly
- Estimates come from the student. Default hours are a guess from the weight.
- The 50 percent buffer and the 0.45 threshold are design choices, not fitted values.
- The planner does not know about other commitments, only the daily limit.
