from app.tests.conftest import auth


def test_manager_creates_project_and_becomes_owner_member(client, manager):
    r = client.post("/api/projects", json={"name": "  Atlas ", "description": "d"}, headers=auth(manager))
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "Atlas" and body["status"] == "active"
    assert body["owner"]["id"] == manager.id
    assert [m["id"] for m in body["members"]] == [manager.id]


def test_developer_cannot_create_project(client, dev):
    assert client.post("/api/projects", json={"name": "X"}, headers=auth(dev)).status_code == 403


def test_create_project_validation(client, manager):
    h = auth(manager)
    assert client.post("/api/projects", json={"name": ""}, headers=h).status_code == 422
    assert client.post("/api/projects", json={}, headers=h).status_code == 422
    assert client.post("/api/projects", json={"name": "x" * 121}, headers=h).status_code == 422
    assert client.post("/api/projects", json={"name": "ok", "status": "bogus"}, headers=h).status_code == 422


def test_list_shows_only_accessible_projects(client, manager, dev, make_user, project):
    outsider = make_user("developer")
    assert [p["id"] for p in client.get("/api/projects", headers=auth(dev)).json()["items"]] == [project["id"]]
    assert client.get("/api/projects", headers=auth(outsider)).json()["total"] == 0


def test_admin_sees_all_projects(client, admin, project):
    assert client.get("/api/projects", headers=auth(admin)).json()["total"] == 1


def test_non_member_cannot_view_update_or_delete(client, make_user, project):
    outsider = make_user("project_manager")
    pid = project["id"]
    h = auth(outsider)
    assert client.get(f"/api/projects/{pid}", headers=h).status_code == 404
    assert client.patch(f"/api/projects/{pid}", json={"name": "Hack"}, headers=h).status_code == 404
    assert client.delete(f"/api/projects/{pid}", headers=h).status_code == 404


def test_member_cannot_update_delete_or_manage_members(client, dev, make_user, project):
    pid = project["id"]
    other = make_user("developer")
    h = auth(dev)
    assert client.patch(f"/api/projects/{pid}", json={"name": "Hack"}, headers=h).status_code == 403
    assert client.delete(f"/api/projects/{pid}", headers=h).status_code == 403
    assert client.post(f"/api/projects/{pid}/members", json={"user_id": other.id}, headers=h).status_code == 403


def test_owner_updates_project(client, manager, project):
    r = client.patch(
        f"/api/projects/{project['id']}", json={"name": "Apollo II", "status": "on_hold"}, headers=auth(manager)
    )
    assert r.status_code == 200
    assert r.json()["name"] == "Apollo II" and r.json()["status"] == "on_hold"
    assert client.patch(f"/api/projects/{project['id']}", json={"name": None}, headers=auth(manager)).status_code == 400


def test_delete_project_cascades_tasks_and_issues(client, manager, project):
    h = auth(manager)
    t = client.post("/api/tasks", json={"title": "T", "project_id": project["id"]}, headers=h).json()
    i = client.post("/api/issues", json={"title": "I", "project_id": project["id"]}, headers=h).json()
    assert client.delete(f"/api/projects/{project['id']}", headers=h).status_code == 204
    assert client.get(f"/api/projects/{project['id']}", headers=h).status_code == 404
    assert client.get(f"/api/tasks/{t['id']}", headers=h).status_code == 404
    assert client.get(f"/api/issues/{i['id']}", headers=h).status_code == 404


def test_project_not_found(client, manager):
    assert client.get("/api/projects/9999", headers=auth(manager)).status_code == 404
    assert client.get("/api/projects/abc", headers=auth(manager)).status_code == 422


def test_member_management(client, manager, dev, make_user, project):
    pid, h = project["id"], auth(manager)
    newbie = make_user("developer")
    r = client.post(f"/api/projects/{pid}/members", json={"user_id": newbie.id}, headers=h)
    assert r.status_code == 201 and r.json()["member_count"] == 3
    assert client.post(f"/api/projects/{pid}/members", json={"user_id": newbie.id}, headers=h).status_code == 409
    assert client.post(f"/api/projects/{pid}/members", json={"user_id": 9999}, headers=h).status_code == 404
    r = client.delete(f"/api/projects/{pid}/members/{newbie.id}", headers=h)
    assert r.status_code == 200 and r.json()["member_count"] == 2
    assert client.delete(f"/api/projects/{pid}/members/{newbie.id}", headers=h).status_code == 404


def test_cannot_remove_owner(client, manager, project):
    r = client.delete(f"/api/projects/{project['id']}/members/{manager.id}", headers=auth(manager))
    assert r.status_code == 400


def test_removed_member_loses_access_and_assignments(client, manager, dev, project):
    pid, h = project["id"], auth(manager)
    t = client.post("/api/tasks", json={"title": "T", "project_id": pid, "assigned_to_id": dev.id}, headers=h).json()
    client.delete(f"/api/projects/{pid}/members/{dev.id}", headers=h)
    assert client.get(f"/api/projects/{pid}", headers=auth(dev)).status_code == 404
    assert client.get(f"/api/tasks/{t['id']}", headers=h).json()["assigned_to_id"] is None


def test_project_list_pagination_search_and_counts(client, manager):
    h = auth(manager)
    for n in range(5):
        client.post("/api/projects", json={"name": f"Proj {n}"}, headers=h)
    client.post("/api/projects", json={"name": "Special_100%"}, headers=h)
    page = client.get("/api/projects", params={"page": 1, "page_size": 4}, headers=h).json()
    assert page["total"] == 6 and page["pages"] == 2 and len(page["items"]) == 4
    assert len(client.get("/api/projects", params={"page": 2, "page_size": 4}, headers=h).json()["items"]) == 2
    found = client.get("/api/projects", params={"search": "100%"}, headers=h).json()
    assert found["total"] == 1  # wildcard characters are escaped
    assert client.get("/api/projects", params={"page_size": 1000}, headers=h).status_code == 422


def test_activity_log_records_changes(client, manager, project):
    h = auth(manager)
    client.post("/api/tasks", json={"title": "Logged", "project_id": project["id"]}, headers=h)
    r = client.get(f"/api/projects/{project['id']}/activity", headers=h)
    assert r.status_code == 200
    messages = " | ".join(i["message"] for i in r.json()["items"])
    assert "Logged" in messages and "created project" in messages
