# Deployment guide (owner: Ansari)

SmartStudy runs as four containers started by one command. The same files work on any machine with Docker.

## Requirements
- Docker Desktop (Windows, macOS) or Docker Engine with the Compose plugin (Linux), about 3 GB of free disk space.
- Internet for the first build (images and Python/npm packages). If Docker Hub is blocked, set a proxy in Docker Desktop, Settings, Resources, Proxies.

## First start
    git clone https://github.com/ansari-ai-dev/smartstudy.git
    cd smartstudy
    copy .env.example .env        (Windows)   |   cp .env.example .env   (Linux, macOS)

Open `.env` and change the passwords and `JWT_SECRET` (letters and numbers only; JWT_SECRET a long random value).

    docker compose up --build -d
    docker compose ps             all four services should say healthy / running

| Service | Port | What it is | Health check |
|---|---|---|---|
| frontend | 3000 | React app served by nginx, forwards `/api` to the backend | nginx answers |
| backend | 8000 | FastAPI (accounts, courses, assignments, study log, risk, plan) | `/api/health` |
| ml | 8001 | FastAPI with the trained model, `/predict` and `/schedule` | `/health` |
| db | not published | MySQL 8.4, data in the `db_data` volume | `mysqladmin ping` |

Order: db healthy, then ml healthy, then backend healthy, then frontend starts. `restart: unless-stopped` brings services back after a crash or reboot.

## Demo data
    PowerShell:  Get-Content scripts\seed_demo.py | docker compose exec -T backend python -
    cmd, Linux, macOS:  docker compose exec -T backend python - < scripts/seed_demo.py
Creates `demo@example.com` / `Demo12345` with synthetic courses and assignments. Safe to run twice.

## Everyday commands
| Task | Command |
|---|---|
| Logs of one service | `docker compose logs -f backend` |
| Stop, keep data | `docker compose down` |
| Stop and delete the database | `docker compose down -v` |
| Rebuild after code changes | `docker compose up --build -d` |
| Backup the database | `docker compose exec -T db sh -c 'mysqldump -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' > backup.sql` |

`database/init.sql` and the database passwords apply only when the `db_data` volume is created. Changing them later needs `docker compose down -v`.

## Updating the model
1. Train (`cd ml && python -m src.train --features data/features.csv.gz --out models`, then `python -m src.make_reference ...`).
2. Commit `ml/models/model.joblib`, `model_meta.json`, `reference.json`.
3. `docker compose up --build -d ml`. The model is part of the image, so there is nothing to copy by hand. `/health` shows the new `model_version`.
The model and the service must use the same library versions (pinned in `ml/requirements.txt`), otherwise loading fails and `/predict` answers 503.

## Security notes
- `.env` is never committed (it is in `.gitignore`); only `.env.example` is.
- The database port is not published to the host.
- Passwords are stored as bcrypt hashes; the API uses signed tokens (JWT) with the secret from `.env`.
- This is a course project: no HTTPS, no rate limiting. For a public server, put a reverse proxy with HTTPS in front of port 3000.

## Troubleshooting
| Symptom | Cause and fix |
|---|---|
| `failed to connect to the docker API` | Docker Desktop is not running. Start it and wait for the whale icon. |
| `auth.docker.io` timeout | Docker Hub blocked. Use the proxy setting above, pre-pull `docker pull python:3.11-slim` etc. |
| Port already in use | Another program uses 3000, 8000 or 8001. Stop it or change the left number in `ports:` of `docker-compose.yml`. |
| Backend unhealthy | `docker compose logs backend`; usually a wrong password in `.env` after the volume existed: `docker compose down -v`. |
| `/predict` answers 503 | Model files missing or wrong library versions: `docker compose logs ml`. |
