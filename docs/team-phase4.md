# Phase 4: planner, analytics and the pages that show them (Thursday 10 to Friday 11 December)

Code freeze: Saturday 12 December, 22:00. Sunday 13 and Monday 14: reports, slides, rehearsal, fixes only.
Merged so far (thank you): course dates and estimated hours (Askary), seed script and test log (Afzali), wireframes (Haidari).
Missing for the demo: login and pages, the `/risk` endpoint, schedule, analytics.

Start with `git switch your-branch` and `git pull origin main`.
Specs: `docs/ml-service.md` (risk), `docs/scheduler.md` (planner).

## Ansari – planner, deployment, report support
`/schedule` on the ML service with tests; deployment guide and README; sample data checks; then slides and report outline for the group.

## Askary – backend (`feature/backend`)
Priority order, one Pull Request each, small ones are fine:
1. `risk_features.py`, `ml_client.py` and `GET /api/assignments/{id}/risk` (see `docs/team-phase3.md`). Everything else waits for this.
2. `POST /api/schedule/generate` and `GET /api/schedule` (see `docs/scheduler.md`, "Backend side").
3. Tests with the ML client replaced by a fake: ok, ML down gives 503, other user's assignment gives 404.

## Afzali – analytics endpoint and integration (`feature/devops`)
Proposed because Askary has the longest list. Askary and Afzali please agree between yourselves; if Askary prefers to do it, tell Ansari.
1. `GET /api/analytics/summary` (backend/app/routers/analytics.py), only the user's own data, answer:
```json
{"pending": 5, "submitted": 8, "due_this_week": 2, "high_risk": 1,
 "late_rate": 0.25, "average_score": 74.5,
 "risk_distribution": {"low": 3, "medium": 1, "high": 1},
 "study_minutes_per_week": [{"week_start": "2026-11-30", "minutes": 420}],
 "per_course": [{"course_id": 1, "name": "Databases", "submitted": 3, "total": 5, "average_score": 76.0}]}
```
`late_rate` = share of submitted assignments with `submitted_at` after `due_at`. `risk_distribution` and `high_risk` use the newest prediction of each pending assignment (nothing predicted yet: left out). `study_minutes_per_week`: last 8 weeks, Monday as week start. Tests with the demo data idea from `scripts/seed_demo.py`.
2. Update `scripts/seed_demo.py` (the comment still says the new fields are not stored) and send `estimated_hours`.
3. CI jobs `ml-tests` (now 28 tests) and `frontend-build`; `docs/testing.md`.
4. Re-run the smoke test when Askary's endpoints are merged and log it in `docs/test-log.md`.

## Haidari – frontend (`feature/frontend`)
The wireframes are merged, the pages are what is missing. In this order, a Pull Request after each:
1. Login and Register, token storage, protected routes (react-router is already in package.json).
2. Courses page (list, add with dates, edit, delete).
3. Assignments page with the risk badge and the reasons list (`GET /api/assignments/{id}/risk`; show a friendly message on 503).
4. Dashboard with summary cards and the upcoming list; then Schedule and Analytics pages using the endpoints above. If an endpoint is not ready, build the page against a small mock and say so.
5. Screenshots of every page into `docs/screenshots/haidari/`.
Tell Ansari today which of these you can finish by Friday night, so the rest can be cut or shared.

## Everyone, by Saturday 20:00
- Individual report draft (outline comes from Ansari), screenshots in `docs/screenshots/<name>/`.
- A green CI run on your last Pull Request.
