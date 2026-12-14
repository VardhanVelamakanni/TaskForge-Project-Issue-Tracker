from app.tests.conftest import TEST_PASSWORD, auth

REG = {"email": "New.User@Example.com", "full_name": "New User", "password": "Secret123"}


def test_register_success_normalizes_email_and_hides_password(client):
    r = client.post("/api/auth/register", json=REG)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "new.user@example.com"
    assert body["role"] == "developer"
    assert "password" not in body and "hashed_password" not in body


def test_register_project_manager_allowed(client):
    r = client.post("/api/auth/register", json={**REG, "role": "project_manager"})
    assert r.status_code == 201
    assert r.json()["role"] == "project_manager"


def test_cannot_self_register_as_admin(client):
    r = client.post("/api/auth/register", json={**REG, "role": "admin"})
    assert r.status_code == 422


def test_register_duplicate_email(client):
    assert client.post("/api/auth/register", json=REG).status_code == 201
    r = client.post("/api/auth/register", json={**REG, "email": "new.user@example.com"})
    assert r.status_code == 409


def test_register_invalid_email(client):
    assert client.post("/api/auth/register", json={**REG, "email": "not-an-email"}).status_code == 422


def test_register_weak_passwords(client):
    for pw in ("short1", "alllettersonly", "123456789"):
        assert client.post("/api/auth/register", json={**REG, "password": pw}).status_code == 422


def test_login_success_returns_token_and_user(client):
    client.post("/api/auth/register", json=REG)
    r = client.post("/api/auth/login", data={"username": "new.user@example.com", "password": "Secret123"})
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer" and body["access_token"]
    assert body["user"]["email"] == "new.user@example.com"


def test_login_invalid_credentials(client, dev):
    wrong_pw = client.post("/api/auth/login", data={"username": dev.email, "password": "WrongPass1"})
    unknown = client.post("/api/auth/login", data={"username": "ghost@example.com", "password": TEST_PASSWORD})
    assert wrong_pw.status_code == 401 and unknown.status_code == 401
    assert wrong_pw.json()["detail"] == unknown.json()["detail"]  # no user enumeration


def test_login_inactive_user_forbidden(client, make_user):
    u = make_user(active=False)
    r = client.post("/api/auth/login", data={"username": u.email, "password": TEST_PASSWORD})
    assert r.status_code == 403


def test_protected_endpoints_require_token(client):
    for path in ("/api/auth/me", "/api/users/me", "/api/projects", "/api/tasks", "/api/issues", "/api/dashboard"):
        assert client.get(path).status_code == 401, path


def test_invalid_token_rejected(client):
    r = client.get("/api/auth/me", headers={"Authorization": "Bearer not.a.jwt"})
    assert r.status_code == 401


def test_me_returns_profile(client, dev):
    r = client.get("/api/auth/me", headers=auth(dev))
    assert r.status_code == 200 and r.json()["id"] == dev.id


def test_deactivated_user_token_rejected(client, make_user, db_session):
    u = make_user()
    headers = auth(u)
    u.is_active = False
    db_session.commit()
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_update_profile(client, dev):
    r = client.patch("/api/users/me", json={"full_name": "Daniel D."}, headers=auth(dev))
    assert r.status_code == 200 and r.json()["full_name"] == "Daniel D."
    assert client.patch("/api/users/me", json={"password": "weak"}, headers=auth(dev)).status_code == 422


def test_password_change_allows_new_login(client, dev):
    client.patch("/api/users/me", json={"password": "Brand9New"}, headers=auth(dev))
    assert client.post("/api/auth/login", data={"username": dev.email, "password": "Brand9New"}).status_code == 200
    assert client.post("/api/auth/login", data={"username": dev.email, "password": TEST_PASSWORD}).status_code == 401


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}
