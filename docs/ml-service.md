# ML service (owner: Ansari)

Port 8001, inside Docker at `http://ml:8001`. Swagger page: http://localhost:8001/docs

## Start-up
Loads `ml/models/model.joblib`, `model_meta.json` and `reference.json` (folder from `ML_MODEL_DIR`, default `/app/models`, baked into the image).
If they are missing or do not fit, the service still starts: `/health` shows `"model_loaded": false` and `/predict` answers 503. No made-up predictions.

## GET /health
```json
{"status": "ok", "model_loaded": true, "model_version": "v1"}
```

## POST /predict
Request: the eight features of `ml/src/features.py`.
`prior_assessments`, `active_days_last_14`, `assessment_weight` and `days_since_course_start` are required. The history values may be `null` (new student).

| Field | Allowed |
|---|---|
| prior_assessments | integer 0 to 1000 |
| prior_late_rate, prior_missed_rate | 0 to 1 or null |
| prior_mean_days_early | -365 to 365 or null |
| prior_mean_score | 0 to 100 or null |
| active_days_last_14 | integer 0 to 14 |
| assessment_weight | 0 to 100 |
| days_since_course_start | -365 to 3650 |

Response 200:
```json
{"risk": 0.42, "level": "medium", "reasons": ["Only 2 active study days in the last 14 days"], "model_version": "v1"}
```
Errors: 422 invalid input (a value outside the table), 503 model not loaded.

## How levels and reasons are made
- `level`: `high` if risk is at least `high_threshold` in `model_meta.json`, `medium` if at least `medium_threshold`, else `low`.
- `reasons`: each feature is replaced in turn by the typical-student value (training median, `reference.json`). If the risk drops by at least 3 percentage points, the feature is a reason. At most three, strongest first, written as a sentence. `prior_assessments` and `days_since_course_start` are never shown.
- This is an explanation of the model's output, not proof of cause. Features that move together (missed rate and late rate) can share the credit.
- If no feature qualifies: "No clear risk factors found" (low) or "Mixed signals, no single clear cause".

## Backend rules (Askary)
- Call with a 5 second timeout. On timeout, connection error or any non-200: answer your own client 503 "Prediction service unavailable".
- Never invent a risk when the service is down.
