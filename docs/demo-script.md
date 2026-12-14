# Live demo script (about 3 minutes)

Before the presentation: `docker compose down -v`, then `docker compose up --build -d`, wait until `docker compose ps` shows four healthy services, then load the demo data (see docs/deployment.md). Open http://localhost:3000 in a clean browser window. Keep a 1-minute screen recording as a backup.

| Step | Who | Action | Say |
| --- | --- | --- | --- |
| 1 | Haidari | Log in as demo@example.com / Demo12345 | Pages are protected; the token is checked by the backend |
| 2 | Haidari | Dashboard: risk distribution and study minutes | Numbers come from GET /api/analytics/summary |
| 3 | Askary | Assignments: add one with a near deadline and a high weight | Validation in the form and in the API; the row gets a risk badge |
| 4 | Ansari | Open the reasons of the high-risk assignment | The ML service returned the level and up to three reasons; stored in the predictions table |
| 5 | Afzali | Schedule: set 180 minutes per day, press Generate plan | The backend asks the ML service for a plan and stores it in schedule_blocks |
| 6 | Afzali | `docker compose ps` in a terminal | Four containers, all healthy |

If the plan shows a "demo mode" note, the frontend is still on mock data: `USE_MOCK_RISK` and `USE_MOCK_SCHEDULE` in frontend/src/api.js must be false.
