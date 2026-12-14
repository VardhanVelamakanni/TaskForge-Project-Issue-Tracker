from app.tests.conftest import auth


def test_admin_can_change_role(client, admin, dev):
    r = client.patch(f"/api/users/{dev.id}/role", json={"role": "project_manager"}, headers=auth(admin))
    assert r.status_code == 200 and r.json()["role"] == "project_manager"


def test_non_admin_cannot_change_role(client, manager, dev):
    r = client.patch(f"/api/users/{dev.id}/role", json={"role": "admin"}, headers=auth(manager))
    assert r.status_code == 403
    r = client.patch(f"/api/users/{dev.id}/role", json={"role": "admin"}, headers=auth(dev))
    assert r.status_code == 403


def test_admin_cannot_change_own_role(client, admin):
    assert client.patch(f"/api/users/{admin.id}/role", json={"role": "developer"}, headers=auth(admin)).status_code == 403


def test_role_change_unknown_user_and_invalid_role(client, admin, dev):
    assert client.patch("/api/users/9999/role", json={"role": "developer"}, headers=auth(admin)).status_code == 404
    assert client.patch(f"/api/users/{dev.id}/role", json={"role": "superuser"}, headers=auth(admin)).status_code == 422


def test_list_users_search(client, dev, manager):
    r = client.get("/api/users", params={"search": "manager"}, headers=auth(dev))
    assert r.status_code == 200
    assert [u["id"] for u in r.json()] == [manager.id]
