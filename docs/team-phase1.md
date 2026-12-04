# Phase 1: what each teammate does (Saturday 5 December, about 3 hours)

## Everyone
1. Accept the GitHub invitation.
2. Install Git, VS Code and Docker Desktop.
3. In the VS Code terminal:

       git clone <repository-url> smartstudy
       cd smartstudy
       git config user.name "Your Name"
       git config user.email "the email on your GitHub account"
       copy .env.example .env
       docker compose up --build

   Edit the passwords in `.env` first (letters and numbers only).
   If images fail to download: use a permitted VPN or proxy in Docker Desktop (Settings, Proxies). Ask Ansari for the alternative.
4. Open http://localhost:3000. It should show "Backend: ok".
5. Create your branch (below), commit, push, open a Pull Request into main.
6. Review one teammate's Pull Request.

## Your branch and first task
| Member | Branch | First Pull Request |
|---|---|---|
| Haidari | feature/frontend | `docs/wireframes.md` with sketches (images) of Login, Dashboard, Courses, Assignments, Schedule, Analytics, Profile. Also commit `frontend/package-lock.json` (run npm install in frontend). |
| Askary | feature/backend | Check `docs/database-design.md`, make your decisions, write the schema, comment on `docs/api-contract.md`. |
| Afzali | feature/devops | Read the Dockerfiles and `docs/docker-guide.md`; add a health check for backend and ml in docker-compose.yml (tell Ansari, who owns that file) and check the CI run on GitHub. |

    git switch -c feature/your-area
    git add <your files>
    git commit -m "area: what changed"
    git push -u origin feature/your-area

Send Ansari: your Pull Request link and a screenshot of "Backend: ok".
