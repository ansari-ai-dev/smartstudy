# Phase 2: what each teammate does (Monday 7 and Tuesday 8 December)

Goal of this phase: every member has a branch with real work, the ML model exists, and the backend can build the model inputs.
Work on your own branch, open a Pull Request into main, and ask a teammate to review it. Do not delete branches.

Update your branch first:

    git switch feature/your-area
    git pull origin main        # or: git merge origin/main
    docker compose up --build   # still shows "Backend: ok"?

## Ansari – ML (`feature/ml`)
Feature builder, training code and tests (done in `ml/`), three Colab notebooks, trained model in `ml/models/`.

## Askary – backend (`feature/backend`)
1. Schema: add `courses.start_date DATE NULL` and `assignments.estimated_hours DOUBLE NOT NULL DEFAULT 4` (models, schemas, `database/init.sql`, `docs/database.md`, `docs/api-contract.md`). Courses and assignments accept and return them.
2. New file `backend/app/risk_features.py` with `build_features(assignment, db, now)` that returns the eight features of `ml/src/features.py`. Same rules as `compute_features()` in `ml/src/features.py` (read it, it is short):
   - prior = the user's other assignments with `due_at` before `now`; submitted counts only if `submitted_at <= now`;
   - days are measured in days (decimals allowed) relative to `now`; activity days = distinct `study_sessions.studied_on` dates in the 14 days up to today;
   - course start = `courses.start_date`, else `created_at`.
3. Test `backend/tests/test_risk_features.py`: read `docs/feature-examples.json` and check that your function gives the same numbers (convert each example's days to dates). Add two tests of your own, one with no history.
4. Pull Request, reviewed by Afzali.

## Haidari – frontend (`feature/frontend`) – your first Pull Request
1. `docs/wireframes.md` with sketches of Login, Dashboard, Courses, Assignments, Schedule, Analytics, Profile (photos or drawings are fine).
2. Login and Register pages calling `/api/auth/...` (see `docs/api-contract.md`), token kept in memory/localStorage, a protected route that sends you to Login.
3. Courses page: list, add, edit, delete (`/api/courses`).
4. Commit `frontend/package-lock.json`.
5. Send Ansari a screenshot of each page working. Small commits (one per page) are better than one big commit.

## Afzali – testing and CI (`feature/devops`)
1. In `.github/workflows/ci.yml` add two jobs (copy the style of `backend-tests`):
   - `ml-tests`: python 3.11, `pip install -r requirements-dev.txt`, `python -m pytest` in the `ml` folder;
   - `frontend-build`: node 20, `npm ci` and `npm run build` in `frontend` (after Haidari has committed the lock file).
2. Create `docs/testing.md`: a table of test cases (id, what is tested, how, expected result, pass/fail) – start with the 16 backend tests and the 10 ML tests; add the manual checks "login", "add course", "add assignment", "risk shown".
3. Pull Request, reviewed by Askary.

## What everyone sends Ansari
Pull Request link + one screenshot that your branch's CI run is green (or the error if not).
