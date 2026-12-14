from app.tests.conftest import auth


def mk(client, headers, project_id, **kw):
    r = client.post("/api/tasks", json={"title": "Task", "project_id": project_id, **kw}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def test_create_task_defaults_and_fields(client, manager, dev, project):
    t = mk(client, auth(manager), project["id"], title="Build API", assigned_to_id=dev.id,
           priority="high", due_date="2030-01-15")
    assert t["status"] == "open" and t["priority"] == "high"
    assert t["assignee"]["id"] == dev.id and t["project_name"] == "Apollo"
    assert t["due_date"] == "2030-01-15" and t["created_at"] and t["updated_at"]


def test_member_developer_can_create_task(client, dev, project):
    assert client.post("/api/tasks", json={"title": "Mine", "project_id": project["id"]}, headers=auth(dev)).status_code == 201


def test_create_task_validation(client, manager, project):
    h, pid = auth(manager), project["id"]
    assert client.post("/api/tasks", json={"title": "", "project_id": pid}, headers=h).status_code == 422
    assert client.post("/api/tasks", json={"title": "   ", "project_id": pid}, headers=h).status_code == 422
    assert client.post("/api/tasks", json={"title": "x", "project_id": pid, "priority": "urgent"}, headers=h).status_code == 422
    assert client.post("/api/tasks", json={"title": "x", "project_id": pid, "status": "done"}, headers=h).status_code == 422
    assert client.post("/api/tasks", json={"title": "x", "project_id": pid, "due_date": "not-a-date"}, headers=h).status_code == 422
    assert client.post("/api/tasks", json={"title": "x"}, headers=h).status_code == 422
    assert client.post("/api/tasks", json={"title": "x", "project_id": 9999}, headers=h).status_code == 404


def test_assignee_must_be_project_member(client, manager, make_user, project):
    outsider = make_user("developer")
    r = client.post("/api/tasks", json={"title": "x", "project_id": project["id"], "assigned_to_id": outsider.id},
                    headers=auth(manager))
    assert r.status_code == 400
    r = client.post("/api/tasks", json={"title": "x", "project_id": project["id"], "assigned_to_id": 9999},
                    headers=auth(manager))
    assert r.status_code == 400


def test_cannot_create_task_in_foreign_project(client, make_user, project):
    outsider = make_user("project_manager")
    assert client.post("/api/tasks", json={"title": "x", "project_id": project["id"]}, headers=auth(outsider)).status_code == 404


def test_unauthorized_access_to_other_projects_tasks(client, manager, make_user, project):
    t = mk(client, auth(manager), project["id"])
    outsider = make_user("developer")
    h = auth(outsider)
    assert client.get(f"/api/tasks/{t['id']}", headers=h).status_code == 404
    assert client.patch(f"/api/tasks/{t['id']}", json={"title": "pwn"}, headers=h).status_code == 404
    assert client.delete(f"/api/tasks/{t['id']}", headers=h).status_code == 404
    assert client.get("/api/tasks", headers=h).json()["total"] == 0
    assert client.get("/api/tasks", params={"project_id": project["id"]}, headers=h).json()["total"] == 0


def test_update_task_and_updated_timestamp(client, manager, dev, project):
    h = auth(manager)
    t = mk(client, h, project["id"])
    r = client.patch(f"/api/tasks/{t['id']}", json={"status": "in_progress", "priority": "critical",
                                                    "assigned_to_id": dev.id}, headers=h)
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "in_progress" and body["priority"] == "critical" and body["assignee"]["id"] == dev.id
    # unassign using explicit null
    r = client.patch(f"/api/tasks/{t['id']}", json={"assigned_to_id": None}, headers=h)
    assert r.json()["assigned_to_id"] is None
    assert client.patch(f"/api/tasks/{t['id']}", json={"status": None}, headers=h).status_code == 400
    assert client.patch(f"/api/tasks/{t['id']}", json={"status": "bad"}, headers=h).status_code == 422


def test_developer_edit_permissions(client, manager, dev, make_user, project):
    """Developers may edit only tasks they created or are assigned to."""
    other = make_user("developer")
    client.post(f"/api/projects/{project['id']}/members", json={"user_id": other.id}, headers=auth(manager))
    t = mk(client, auth(manager), project["id"], assigned_to_id=dev.id)
    assert client.patch(f"/api/tasks/{t['id']}", json={"status": "in_review"}, headers=auth(dev)).status_code == 200
    assert client.patch(f"/api/tasks/{t['id']}", json={"status": "completed"}, headers=auth(other)).status_code == 403
    assert client.delete(f"/api/tasks/{t['id']}", headers=auth(dev)).status_code == 403
    assert client.delete(f"/api/tasks/{t['id']}", headers=auth(other)).status_code == 403
    assert client.delete(f"/api/tasks/{t['id']}", headers=auth(manager)).status_code == 204


def test_delete_task(client, manager, project):
    h = auth(manager)
    t = mk(client, h, project["id"])
    assert client.delete(f"/api/tasks/{t['id']}", headers=h).status_code == 204
    assert client.get(f"/api/tasks/{t['id']}", headers=h).status_code == 404
    assert client.delete(f"/api/tasks/{t['id']}", headers=h).status_code == 404


def test_filters_search_and_pagination(client, manager, dev, project):
    h, pid = auth(manager), project["id"]
    mk(client, h, pid, title="Design login page", priority="low", assigned_to_id=dev.id)
    mk(client, h, pid, title="Fix login bug", priority="high", status="in_progress")
    mk(client, h, pid, title="Write docs", priority="high", status="completed", assigned_to_id=dev.id)
    q = lambda **p: client.get("/api/tasks", params=p, headers=h).json()
    assert q()["total"] == 3
    assert q(status="completed")["total"] == 1
    assert q(priority="high")["total"] == 2
    assert q(priority="high", status="in_progress")["total"] == 1
    assert q(assigned_to_id=dev.id)["total"] == 2
    assert q(project_id=pid)["total"] == 3 and q(project_id=9999)["total"] == 0
    assert q(search="LOGIN")["total"] == 2  # case-insensitive
    assert q(search="100%")["total"] == 0
    p1 = q(page=1, page_size=2)
    assert len(p1["items"]) == 2 and p1["pages"] == 2 and p1["total"] == 3
    assert len(q(page=2, page_size=2)["items"]) == 1
    assert client.get("/api/tasks", params={"status": "nope"}, headers=h).status_code == 422
    assert client.get("/api/tasks", params={"page": 0}, headers=h).status_code == 422


def test_sorting_by_due_date_and_created(client, manager, project):
    h, pid = auth(manager), project["id"]
    a = mk(client, h, pid, title="A", due_date="2030-03-01")
    b = mk(client, h, pid, title="B", due_date="2030-01-01")
    c = mk(client, h, pid, title="C")  # no due date -> always last
    ids = lambda **p: [t["id"] for t in client.get("/api/tasks", params=p, headers=h).json()["items"]]
    assert ids(sort_by="due_date", order="asc") == [b["id"], a["id"], c["id"]]
    assert ids(sort_by="due_date", order="desc") == [a["id"], b["id"], c["id"]]
    assert ids(sort_by="created_at", order="asc") == [a["id"], b["id"], c["id"]]
    assert ids(sort_by="created_at", order="desc") == [c["id"], b["id"], a["id"]]
    assert client.get("/api/tasks", params={"sort_by": "title"}, headers=h).status_code == 422
