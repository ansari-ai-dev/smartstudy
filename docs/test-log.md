# Integration test log
| Date | Tester | Test | Expected | Actual | Pass? |
|---|---|---|---|---|---|
| 2026-12-06 | Afzali | docker compose up --build from my clone | 4 services start | All 4 started, db/ml/backend/frontend healthy | Pass |
| 2026-12-06 | Afzali | Proxy variables inside backend container | None set | Nothing printed | Pass |
| 2026-12-06 | Afzali | Docker image download through proxy | Images download | Failed first (DNS error on auth.docker.io), fixed by pre-pulling images with proxy | Pass after fix |
| 2026-12-07 | Afzali | Startup order with health checks (down -v, up --build -d) | frontend starts only after backend is healthy | db healthy 16s, backend healthy 22s, frontend started 22s | Pass |
| 2026-12-07 | Afzali | Register and login with test account | 201 then 200 with token | Register 201, login 200 | Pass |
| 2026-12-07 | Afzali | Account survives restart (down, up -d) | User still in users table, login works | users table has id 1 test@example.com, login 200, register again gives 409 | Pass |
| 2026-12-07 | Afzali | Create course, restart, course still in database | Course saved and still present after down and up -d | SELECT shows 1 Databases DB101 before and after restart | Pass |
| 2026-12-07 | Afzali | Compare real tables and API bodies with api-contract.md | Same fields as contract | courses has no start_date or end_date, assignments has no estimated_hours, study sessions use studied_on and notes instead of started_at | Fail (contract mismatch, owner Askary and Ansari) |
| 2026-12-07 | Afzali | Run scripts/seed_demo.py on a running stack | Demo user, 3 courses, 13 assignments, 11 study sessions created | Seed finished, database counts match | Pass |
| 2026-12-07 | Afzali | Run seed script a second time | No duplicate data, script stops safely | Printed that demo user already has courses, counts unchanged | Pass |
| 2026-12-09 | Afzali | Look for GET /api/assignments/{id}/risk in the backend | Endpoint exists as in the contract | Not in /docs yet | Fail (not built yet, owner Askary) |
| 2026-12-09 | Afzali | Check that backend code calls the ml service (grep ML_URL in /app) | Backend uses ML_URL to call ml | No code uses ML_URL, risk, schedule and analytics endpoints are missing | Fail (not built yet, owner Askary) |
| 2026-12-09 | Afzali | Run scripts/integration_test.py on the running stack | All steps pass, no missing features | 24 PASS, 0 FAIL, 3 MISSING (risk, schedule and analytics not built) | Partial (3 missing, owner Askary) |
| 2026-12-09 | Afzali | Service communication (frontend to backend through nginx, ml health and predict) | All connections answer | 8 of 8 checks PASS in the integration test, ml model loaded v1 | Pass |
| 2026-12-09 | Afzali | Rebuild with down -v and check the new columns after backend PR 9 | courses has start_date and end_date, assignments has estimated_hours | DESCRIBE shows all three columns | Pass |
| 2026-12-09 | Afzali | Rerun integration test after the course dates change | New optional fields break nothing | 24 PASS, 0 FAIL, 3 MISSING (risk, schedule, analytics) | Partial (3 missing, owner Askary) |
| 2026-12-09 | Afzali | Retest backend fields against api-contract.md after backend PR 9 | Same fields as contract | Course dates, estimated_hours and studied_on are now in both the contract and the backend, seed and integration test use them | Pass |
| 2026-12-09 | Afzali | Restart the whole PC, then docker compose up -d | All 4 services healthy and demo data still in the database | 4 services healthy, 3 demo courses with dates still present | Pass |
| 2026-12-10 | Afzali | Run upgraded integration test (course dates, estimated hours, status) | All steps pass except features not built | 30 PASS, 0 FAIL, 3 MISSING (risk, schedule, analytics not built) | Partial (3 missing, owner Askary) |
| 2026-12-10 | Afzali | Run the ML test suite in a clean container (pinned versions plus pytest and httpx) | All tests pass | 17 passed, 1 skipped in 7 seconds (skipped: docs/feature-examples.json not present in the test container) | Pass |
| 2026-12-10 | Afzali | Run npm ci and npm run build for the frontend in a clean node 22 container | Build succeeds | 31 modules transformed, built in under 1 second, npm audit reports 2 dependency vulnerabilities (1 moderate, 1 high) | Pass (audit warning, owner Haidari) |
| 2026-12-10 | Afzali | CI on the pull request that added ml-tests and frontend-build | All four checks pass on GitHub | backend-tests, ml-tests, frontend-build and compose-build all green | Pass |
| 2026-12-11 | Afzali | Rebuild from main with the ML planner and CI changes, run integration test | No step broken by the new code | 4 services healthy, 30 PASS, 0 FAIL, 3 MISSING (risk, schedule, analytics) | Partial (3 missing, risk and schedule owner Askary, analytics owner to be agreed) |
| 2026-12-11 | Afzali | Run the backend tests in a clean container after adding the analytics endpoint | All tests pass | 25 passed (18 earlier tests plus 7 new analytics tests) | Pass |
| 2026-12-11 | Afzali | GET /api/analytics/summary with the demo account | submitted 6, pending 7, late_rate 0.33, average_score 78.5, 550 study minutes in 8 weeks | Same values, per course Databases 3 of 5, Web 2 of 4, ML 1 of 4, risk numbers 0 because no predictions are saved yet | Pass |
| 2026-12-11 | Afzali | Run integration test after adding the analytics endpoint | Analytics check passes, only risk and schedule missing | 31 PASS, 0 FAIL, 2 MISSING (risk, schedule) | Partial (2 missing, owner Askary) |
