from app.tests.conftest import auth


def test_dashboard_empty(client, dev):
    d = client.get("/api/dashboard", headers=auth(dev)).json()
    assert d["total_projects"] == 0 and d["total_tasks"] == 0 and d["open_issues"] == 0
    assert d["my_tasks"] == [] and d["recent_tasks"] == []


def test_dashboard_counts_come_from_database(client, manager, dev, make_user, project):
    h, pid = auth(manager), project["id"]
    for title, status, assignee in [
        ("a", "open", dev.id), ("b", "completed", dev.id), ("c", "in_progress", dev.id), ("d", "completed", None),
    ]:
        r = client.post("/api/tasks", json={"title": title, "project_id": pid, "status": status,
                                            "assigned_to_id": assignee}, headers=h)
        assert r.status_code == 201
    client.post("/api/issues", json={"title": "i1", "project_id": pid, "severity": "high"}, headers=h)
    i2 = client.post("/api/issues", json={"title": "i2", "project_id": pid}, headers=h).json()
    client.patch(f"/api/issues/{i2['id']}", json={"status": "resolved"}, headers=h)

    # a second project the developer cannot see must not leak into their numbers
    other = client.post("/api/projects", json={"name": "Secret"}, headers=h).json()
    client.post("/api/tasks", json={"title": "hidden", "project_id": other["id"]}, headers=h)

    d = client.get("/api/dashboard", headers=auth(dev)).json()
    assert d["total_projects"] == 1
    assert d["total_tasks"] == 4 and d["completed_tasks"] == 2 and d["pending_tasks"] == 2
    assert d["open_issues"] == 1 and d["issues_by_severity"]["high"] == 1
    assert d["my_tasks_count"] == 2  # assigned and not completed
    assert {t["title"] for t in d["my_tasks"]} == {"a", "c"}
    assert len(d["recent_tasks"]) == 4
    assert d["tasks_by_status"] == {"open": 1, "in_progress": 1, "in_review": 0, "completed": 2}

    admin_view = client.get("/api/dashboard", headers=auth(manager)).json()
    assert admin_view["total_projects"] == 2 and admin_view["total_tasks"] == 5


def test_admin_dashboard_sees_everything(client, admin, manager, project):
    client.post("/api/tasks", json={"title": "t", "project_id": project["id"]}, headers=auth(manager))
    d = client.get("/api/dashboard", headers=auth(admin)).json()
    assert d["total_projects"] == 1 and d["total_tasks"] == 1
