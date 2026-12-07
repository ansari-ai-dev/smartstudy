# Integration test log
| Date | Tester | Test | Expected | Actual | Pass? |
|---|---|---|---|---|---|
| 2026-12-06 | Afzali | docker compose up --build from my clone | 4 services start | All 4 started, db/ml/backend/frontend healthy | Pass |
| 2026-12-06 | Afzali | Proxy variables inside backend container | None set | Nothing printed | Pass |
| 2026-12-06 | Afzali | Docker image download through proxy | Images download | Failed first (DNS error on auth.docker.io), fixed by pre-pulling images with proxy | Pass after fix |
| 2026-12-07 | Afzali | Startup order with health checks (down -v, up --build -d) | frontend starts only after backend is healthy | db healthy 16s, backend healthy 22s, frontend started 22s | Pass |
