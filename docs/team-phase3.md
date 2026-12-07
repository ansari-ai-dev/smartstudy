# Phase 3: prediction end to end (Tuesday 8 to Wednesday 9 December)

Goal: a student opens an assignment in the app and sees a risk level with reasons, coming from the ML service.
Same rules as before: your own branch, Pull Request into main, one teammate reviews, never delete branches.
Start with `git switch your-branch` and `git pull origin main`.

Read first: `docs/ml-service.md` (what the ML service accepts and returns).

## Ansari – ML service and Compose
ML service loads the trained model, `/predict` with reasons, tests, Compose waits for a healthy ml service.

## Askary – backend (`feature/backend`)
1. Finish Phase 2 items if open (`risk_features.py`, `start_date`, `estimated_hours`, golden test).
2. `backend/app/ml_client.py`: `predict(features) -> dict` using httpx to `${ML_URL}/predict`, timeout 5 s. Timeout, connection error or non-200 raise `HTTPException(503, "Prediction service unavailable")`.
3. `GET /api/assignments/{id}/risk`:
   - 404 if the assignment is not the user's, 409 if it is already submitted;
   - features from `build_features(assignment, db, now)`; call the ML client;
   - save a row in `predictions` (risk, level, reasons, model_version);
   - return `{assignment_id, risk, level, reasons, model_version, computed_at}`.
4. Tests with the ML client replaced by a fake (monkeypatch): success, ML down gives 503, other user's assignment gives 404, submitted gives 409, new student without history works.
5. Update `docs/api-contract.md` with the new response. Pull Request, reviewed by Afzali.

## Haidari – frontend (`feature/frontend`)
1. Assignments page: list (filter by course and status), add, edit, delete, "mark submitted" with optional score.
2. A `RiskBadge` component: calls `/api/assignments/{id}/risk` for pending assignments, shows low (green), medium (amber), high (red); the reasons appear as a short list when clicked. Show a friendly message when the call fails (503).
3. Dashboard page: three summary cards (pending assignments, due this week, high-risk count) and the next five deadlines with their badges.
4. Screenshots of each page for the report. Pull Request, reviewed by Askary.
If you have not opened your first Pull Request yet (login, courses), do that first; it comes before this list.

## Afzali – integration tests (`feature/devops`)
1. `scripts/smoke_test.py` (only the standard library or httpx): against `http://localhost:8000` register a user, log in, create a course and an assignment due in 5 days, call `/risk`, and check that the answer has `risk` between 0 and 1, a `level` and at least one reason. Print PASS or FAIL for each step.
2. Run it after `docker compose up --build -d` and add the result to `docs/test-log.md`. Also log: stop the ml service (`docker compose stop ml`) and check that `/risk` answers 503, then start it again.
3. The CI jobs `ml-tests` and `frontend-build` from Phase 2, if not finished. Pull Request, reviewed by Haidari.

## What everyone sends Ansari
Pull Request link + a screenshot that CI is green.
