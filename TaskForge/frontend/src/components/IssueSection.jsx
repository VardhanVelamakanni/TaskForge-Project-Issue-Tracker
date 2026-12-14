import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Badge, ConfirmDialog, Empty, ErrorMsg, Field, Loading, Modal, Pagination } from "./ui.jsx";
import { ISSUE_STATUSES, PRIORITIES, fmtDate, label } from "../utils";

function IssueForm({ issue, fixedProjectId, projects, onSaved, onClose }) {
  const editing = !!issue?.id;
  const [form, setForm] = useState({
    title: issue?.title || "",
    description: issue?.description || "",
    project_id: issue?.project_id || fixedProjectId || projects[0]?.id || "",
    assigned_to_id: issue?.assigned_to_id || "",
    severity: issue?.severity || "medium",
    status: issue?.status || "open",
  });
  const [members, setMembers] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  useEffect(() => {
    if (!form.project_id) return;
    api(`/projects/${form.project_id}`).then((p) => setMembers(p.members)).catch((e) => setError(e.message));
  }, [form.project_id]);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    const body = {
      title: form.title,
      description: form.description || null,
      assigned_to_id: form.assigned_to_id ? Number(form.assigned_to_id) : null,
      severity: form.severity,
    };
    try {
      if (editing) await api(`/issues/${issue.id}`, { method: "PATCH", body: { ...body, status: form.status } });
      else await api("/issues", { method: "POST", body: { ...body, project_id: Number(form.project_id) } });
      onSaved();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <Modal title={editing ? "Edit issue" : "Report a bug"} onClose={onClose}>
      <form onSubmit={submit}>
        <ErrorMsg error={error} />
        <Field label="Title"><input value={form.title} onChange={set("title")} required maxLength={200} autoFocus /></Field>
        <Field label="Description"><textarea value={form.description} onChange={set("description")} maxLength={5000} placeholder="What happened? What did you expect?" /></Field>
        <div className="form-grid">
          <Field label="Project">
            <select value={form.project_id} onChange={set("project_id")} required disabled={editing || !!fixedProjectId}>
              {projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          </Field>
          <Field label="Assign to">
            <select value={form.assigned_to_id} onChange={set("assigned_to_id")}>
              <option value="">Unassigned</option>
              {members.map((m) => <option key={m.id} value={m.id}>{m.full_name}</option>)}
            </select>
          </Field>
          <Field label="Severity">
            <select value={form.severity} onChange={set("severity")}>{PRIORITIES.map((s) => <option key={s} value={s}>{label(s)}</option>)}</select>
          </Field>
          {editing && (
            <Field label="Status">
              <select value={form.status} onChange={set("status")}>{ISSUE_STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}</select>
            </Field>
          )}
        </div>
        <div className="form-actions">
          <button type="button" className="btn btn-secondary" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" disabled={busy || !form.project_id}>{busy ? "Saving…" : "Save issue"}</button>
        </div>
      </form>
    </Modal>
  );
}

export default function IssueSection({ projectId, compact }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [projects, setProjects] = useState([]);
  const [f, setF] = useState({ search: "", status: "", severity: "", project_id: "" });
  const [debounced, setDebounced] = useState("");
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState(null);
  const [deleting, setDeleting] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api("/projects", { params: { page_size: 100 } }).then((d) => setProjects(d.items)).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    const t = setTimeout(() => { setDebounced(f.search); setPage(1); }, 300);
    return () => clearTimeout(t);
  }, [f.search]);

  const load = useCallback(() => {
    api("/issues", {
      params: { search: debounced, status: f.status, severity: f.severity, project_id: projectId || f.project_id, page, page_size: compact ? 5 : 10 },
    }).then((d) => { setData(d); setError(""); }).catch((e) => setError(e.message));
  }, [debounced, f.status, f.severity, f.project_id, projectId, page, compact]);
  useEffect(load, [load]);

  const setFilter = (k) => (e) => { setF({ ...f, [k]: e.target.value }); setPage(1); };

  const changeStatus = async (issue, status) => {
    try {
      await api(`/issues/${issue.id}`, { method: "PATCH", body: { status } });
      load();
    } catch (e) {
      setError(e.message);
    }
  };

  const remove = async () => {
    setBusy(true);
    try {
      await api(`/issues/${deleting.id}`, { method: "DELETE" });
      setDeleting(null);
      load();
    } catch (e) {
      setError(e.message);
      setDeleting(null);
    }
    setBusy(false);
  };

  return (
    <section>
      <div className="page-head">
        {compact ? <h2>Issues</h2> : <div><h1>Issues</h1><p>Report bugs, assign them and track them to closure.</p></div>}
        <button className="btn btn-primary" onClick={() => setEditing({})} disabled={!projects.length}>Report bug</button>
      </div>
      <ErrorMsg error={error} onClose={() => setError("")} />
      <div className="filters">
        <input className="grow" placeholder="Search by title…" value={f.search} onChange={(e) => setF({ ...f, search: e.target.value })} aria-label="Search issues" />
        <select value={f.status} onChange={setFilter("status")} aria-label="Filter by status">
          <option value="">All statuses</option>{ISSUE_STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}
        </select>
        <select value={f.severity} onChange={setFilter("severity")} aria-label="Filter by severity">
          <option value="">All severities</option>{PRIORITIES.map((s) => <option key={s} value={s}>{label(s)}</option>)}
        </select>
        {!projectId && (
          <select value={f.project_id} onChange={setFilter("project_id")} aria-label="Filter by project">
            <option value="">All projects</option>{projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        )}
      </div>

      {!data ? <Loading /> : data.items.length === 0 ? (
        <Empty title="No issues found" hint="Nothing matches these filters. Report a bug when you find one." />
      ) : (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Title</th>{!projectId && <th>Project</th>}<th>Reporter</th><th>Assignee</th><th>Severity</th><th>Status</th><th>Reported</th><th>Actions</th></tr></thead>
            <tbody>
              {data.items.map((i) => (
                <tr key={i.id}>
                  <td>{i.title}{i.description && <span className="sub">{i.description.slice(0, 70)}</span>}</td>
                  {!projectId && <td><Link to={`/projects/${i.project_id}`}>{i.project_name}</Link></td>}
                  <td>{i.reporter?.full_name || "—"}</td>
                  <td>{i.assignee?.full_name || "Unassigned"}</td>
                  <td><Badge value={i.severity} /></td>
                  <td><Badge value={i.status} /></td>
                  <td>{fmtDate(i.created_at)}</td>
                  <td>
                    <div className="actions">
                      {(i.status === "open" || i.status === "in_progress") && (
                        <button className="btn btn-ghost btn-sm" onClick={() => changeStatus(i, "resolved")}>Resolve</button>
                      )}
                      {i.status === "resolved" && (
                        <button className="btn btn-ghost btn-sm" onClick={() => changeStatus(i, "closed")}>Close</button>
                      )}
                      <button className="btn btn-secondary btn-sm" onClick={() => setEditing(i)}>Edit</button>
                      <button className="btn btn-ghost btn-sm" onClick={() => setDeleting(i)}>Delete</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data && <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />}

      {editing && (
        <IssueForm issue={editing} fixedProjectId={projectId} projects={projects}
          onClose={() => setEditing(null)} onSaved={() => { setEditing(null); load(); }} />
      )}
      {deleting && (
        <ConfirmDialog title="Delete issue" busy={busy} onCancel={() => setDeleting(null)} onConfirm={remove}
          message={`Delete issue "${deleting.title}"? This cannot be undone.`} />
      )}
    </section>
  );
}
