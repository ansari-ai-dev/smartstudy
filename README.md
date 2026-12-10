# SmartStudy - AI-Powered Student Management Platform

Course: Professional Training (YN3012170034), Yunnan University, Fall 2026.

## Team
| Member | GitHub | Role | Folder |
|---|---|---|---|
| Ansari Mohammad Esa | [ansari-ai-dev](https://github.com/ansari-ai-dev) | Machine Learning and Deployment | ml/, docker-compose.yml |
| Haidari Ali Hussain | [haidarialihussain6-star](https://github.com/haidarialihussain6-star) | Frontend | frontend/ |
| Askary Baqir | [baqir-askary-se](https://github.com/baqir-askary-se) | Backend | backend/, database/ |
| Afzali Sajad | [sajadafzali](https://github.com/sajadafzali) | DevOps and Integration | Dockerfiles, .github/, integration tests |

## What it does
Students add courses and assignments with deadlines and log their study time. SmartStudy predicts the chance that an assignment will be handed in late or not at all, explains the main reasons, builds a daily study plan and shows progress charts.

## Run
    copy .env.example .env      (Windows; cp on Linux/macOS) then edit the passwords
    docker compose up --build -d
    docker compose ps
Full guide with ports, demo data, backup and troubleshooting: [docs/deployment.md](docs/deployment.md).

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| Backend API docs | http://localhost:8000/docs |
| ML service docs | http://localhost:8001/docs |

## Architecture
Browser -> frontend (React, nginx, port 3000) -> backend (FastAPI, port 8000, MySQL) -> ml service (FastAPI, port 8001, scikit-learn model and study planner). See [docs/architecture.md](docs/architecture.md).

## Machine learning
Question: at 7 days before a deadline, will this student hand in late or not at all? Trained on OULAD with a split by course presentation (train 2013, validate 2014B, test 2014J). On the test presentation a random forest reaches PR-AUC 0.88 (baseline 0.68, share of late-or-missed 0.39); without the two assessment-context features 0.81. Design, limits and plots: [docs/ml-design.md](docs/ml-design.md), [docs/ml-service.md](docs/ml-service.md), `ml/notebooks`, `ml/models`. The study planner is rule-based: [docs/scheduler.md](docs/scheduler.md).

## Tests
    cd ml && pip install -r requirements-dev.txt && python -m pytest        (ML)
    cd backend && python -m pytest                                          (backend)
Manual and integration tests: [docs/test-log.md](docs/test-log.md). Every Pull Request runs CI on GitHub Actions.

## Status
Done: accounts, courses, assignments, study log, trained model, prediction service, Docker deployment. In progress: risk endpoint in the backend, planner and analytics endpoints, frontend pages. See the pull request list for the current state.

## Dataset
Open University Learning Analytics Dataset (OULAD), CC BY 4.0.
Kuzilek J., Hlosta M., Zdrahal Z. Sci. Data 4:170171 (2017). doi:10.1038/sdata.2017.171

## AI assistance
An AI assistant (Claude) helped with planning and the starter skeleton.
Keep this section up to date with any further significant assistance (course rule).
