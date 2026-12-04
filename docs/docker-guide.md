# Docker basics for this project (Ansari and Afzali)
- Image: a packaged app. Container: a running image.
- Dockerfile: how to build one image (Afzali).
- docker-compose.yml: how the four services run together (Ansari).
- Services reach each other by service name (backend uses db and ml, not localhost).
- A volume keeps database data after containers stop.

Run these from the project root:

    copy .env.example .env      create settings (once)
    docker compose up --build   build and start
    docker compose ps           status of each service
    docker compose logs backend read one service's messages
    docker compose down         stop, keep data
    docker compose down -v      stop and DELETE the database

database/init.sql and the MySQL passwords apply only when the volume is first created.

Be ready to explain: why four services, what depends_on with a health check does,
why the frontend proxies /api, where data is stored.
