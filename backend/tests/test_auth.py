from .conftest import register_and_login


def test_register_and_login(client):
    headers = register_and_login(client)
    me = client.get("/api/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "a@example.com"
    assert "password" not in me.json() and "password_hash" not in me.json()


def test_duplicate_email_rejected(client):
    register_and_login(client)
    r = client.post("/api/auth/register", json={"email": "A@example.com", "password": "password123", "name": "Dup"})
    assert r.status_code == 409


def test_short_password_rejected(client):
    r = client.post("/api/auth/register", json={"email": "b@example.com", "password": "short", "name": "B"})
    assert r.status_code == 422


def test_bad_email_rejected(client):
    r = client.post("/api/auth/register", json={"email": "not-an-email", "password": "password123", "name": "B"})
    assert r.status_code == 422


def test_wrong_password(client):
    register_and_login(client)
    r = client.post("/api/auth/login", json={"email": "a@example.com", "password": "wrongpassword"})
    assert r.status_code == 401


def test_protected_route_needs_token(client):
    assert client.get("/api/courses").status_code == 401
    assert client.get("/api/courses", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_update_profile(client, auth):
    r = client.put("/api/me", json={"name": "New Name", "program": "Software Engineering"}, headers=auth)
    assert r.status_code == 200
    assert r.json()["program"] == "Software Engineering"
