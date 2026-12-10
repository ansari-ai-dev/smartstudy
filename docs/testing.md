# Testing guide (owner: Afzali)

What is tested, how to run each check, and where the results are written.

## 1. Checks that run on every pull request (CI)

| Check | What it does |
|---|---|
| backend-tests | Installs the backend requirements and runs pytest in backend/ (in-memory SQLite, no MySQL needed) |
| ml-tests | Installs the pinned ML requirements plus pytest and httpx, runs pytest in ml/ (synthetic data, no dataset needed) |
| frontend-build | npm ci and npm run build in frontend/. The frontend has no tests, so this is a build check only |
| compose-build | Builds the four Docker images from a clean checkout |

A pull request is merged only after a review and a green CI.

## 2. Run the ML and frontend checks on your laptop without installing Python or Node

Windows cmd, from the project folder, Docker Desktop running. Replace D:\smartstudy with your project folder. The ML command needs the image from `docker compose build` (name smartstudy-ml).

ML tests:

    docker run --rm -v "D:\smartstudy\ml:/src:ro" smartstudy-ml sh -c "cp -r /src /t && cd /t && pip install -q pytest httpx && python -m pytest -q"

Frontend build:

    docker run --rm -v "D:\smartstudy\frontend:/src:ro" node:22-alpine sh -c "cp -r /src /t && cd /t && npm ci && npm run build"

The project folder is mounted read-only, so these commands change nothing in it.

## 3. Integration test (the whole system)

Start the stack, then run the script inside the backend container:

    docker compose up -d
    docker compose exec -T backend python - < scripts\integration_test.py

On Linux and macOS use scripts/integration_test.py. The script checks that frontend, backend, ml and database work together, then runs the user story through the real API. Every step prints one result:

| Result | Meaning |
|---|---|
| PASS | The step behaves as in docs/api-contract.md |
| FAIL | The step behaves differently. This is a bug, write it in the test log with an owner |
| MISSING | The feature is in the contract but not in the backend yet |

The script uses its own throw-away users (it-...@example.com) and never touches the demo account. It exits with an error code when a step fails. MISSING must be 0 before the code freeze.

## 4. Demo data

    docker compose exec -T backend python - < scripts\seed_demo.py

It creates a synthetic demo user with courses, assignments and study sessions. It is safe to run twice. To start from zero: `docker compose down -v`.

## 5. Test log

docs/test-log.md has one row per test: date, tester, test, expected result, actual result, pass or fail.
- Write the real result. A failed test gets the owner's name.
- Do not edit old rows. After a fix, add a new row with the retest.

## 6. Known limits
- The frontend has no automated tests, only the build check.
- When the ML tests run in a container that has only the ml folder, one test is skipped because docs/feature-examples.json is not there.
- npm audit reports 2 dependency vulnerabilities (1 moderate, 1 high) in the frontend. Not fixed, because a forced fix can break the build.
- The integration test leaves its throw-away users in the database. `docker compose down -v` removes them.

## 7. Before the code freeze (Saturday 12 December, 22:00)
- CI is green on the last pull request of every member.
- The integration test shows 0 FAIL and 0 MISSING.
- A clean clone on a second laptop starts with `docker compose up --build`.
- After `docker compose down` and `docker compose up -d`, the data is still there.
- With the ml container stopped, risk answers 503 and the rest of the app works.