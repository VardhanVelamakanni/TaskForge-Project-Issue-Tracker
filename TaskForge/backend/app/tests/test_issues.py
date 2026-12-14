from app.tests.conftest import auth


def mk(client, headers, project_id, **kw):
    r = client.post("/api/issues", json={"title": "Bug", "project_id": project_id, **kw}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def test_report_issue(client, dev, project):
    i = mk(client, auth(dev), project["id"], title="Crash on save", description="Stack trace...", severity="critical")
    assert i["status"] == "open" and i["severity"] == "critical"
    assert i["reporter"]["id"] == dev.id and i["project_name"] == "Apollo"


def test_issue_validation(client, dev, project):
    h, pid = auth(dev), project["id"]
    assert client.post("/api/issues", json={"title": "", "project_id": pid}, headers=h).status_code == 422
    assert client.post("/api/issues", json={"title": "x", "project_id": pid, "severity": "huge"}, headers=h).status_code == 422
    assert client.post("/api/issues", json={"title": "x", "project_id": 9999}, headers=h).status_code == 404


def test_assign_issue_must_be_member(client, manager, make_user, dev, project):
    outsider = make_user("developer")
    h = auth(manager)
    assert client.post("/api/issues", json={"title": "x", "project_id": project["id"],
                                            "assigned_to_id": outsider.id}, headers=h).status_code == 400
    i = mk(client, h, project["id"], assigned_to_id=dev.id)
    assert i["assignee"]["id"] == dev.id


def test_status_flow_and_close_only_when_resolved(client, manager, project):
    h = auth(manager)
    i = mk(client, h, project["id"])
    url = f"/api/issues/{i['id']}"
    assert client.patch(url, json={"status": "closed"}, headers=h).status_code == 400
    assert client.patch(url, json={"status": "in_progress"}, headers=h).json()["status"] == "in_progress"
    assert client.patch(url, json={"status": "resolved"}, headers=h).json()["status"] == "resolved"
    assert client.patch(url, json={"status": "closed"}, headers=h).json()["status"] == "closed"
    assert client.patch(url, json={"status": "open"}, headers=h).json()["status"] == "open"  # re-open


def test_issue_filters(client, manager, project):
    h, pid = auth(manager), project["id"]
    mk(client, h, pid, title="Login fails", severity="high")
    i2 = mk(client, h, pid, title="Typo", severity="low")
    client.patch(f"/api/issues/{i2['id']}", json={"status": "resolved"}, headers=h)
    q = lambda **p: client.get("/api/issues", params=p, headers=h).json()
    assert q()["total"] == 2
    assert q(severity="high")["total"] == 1
    assert q(status="resolved")["total"] == 1
    assert q(search="login")["total"] == 1
    assert q(project_id=pid, page_size=1)["pages"] == 2


def test_issue_permissions(client, manager, dev, make_user, project):
    other = make_user("developer")
    client.post(f"/api/projects/{project['id']}/members", json={"user_id": other.id}, headers=auth(manager))
    i = mk(client, auth(dev), project["id"])
    url = f"/api/issues/{i['id']}"
    assert client.patch(url, json={"title": "Edited"}, headers=auth(other)).status_code == 403
    assert client.delete(url, headers=auth(other)).status_code == 403
    assert client.patch(url, json={"title": "Edited"}, headers=auth(dev)).status_code == 200
    outsider = make_user("developer")
    assert client.get(url, headers=auth(outsider)).status_code == 404
    assert client.delete(url, headers=auth(dev)).status_code == 204
    assert client.get(url, headers=auth(manager)).status_code == 404


def test_admin_has_full_access(client, admin, dev, project):
    i = mk(client, auth(dev), project["id"])
    assert client.patch(f"/api/issues/{i['id']}", json={"severity": "low"}, headers=auth(admin)).status_code == 200
    assert client.delete(f"/api/issues/{i['id']}", headers=auth(admin)).status_code == 204
