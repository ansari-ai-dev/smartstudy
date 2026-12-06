# Backend (owner: Askary)
FastAPI + SQLAlchemy + MySQL. See ../docs/api-contract.md and ../docs/database.md.

    app/main.py          app and routers
    app/models.py        tables
    app/schemas.py       validation rules
    app/security.py      bcrypt, JWT, current user
    app/routers/         auth, courses, assignments, study
    tests/               pytest, in-memory SQLite

Run tests: `python -m pytest` from this folder.
Run alone (SQLite, no Docker): `uvicorn app.main:app --reload`, then open http://localhost:8000/docs
