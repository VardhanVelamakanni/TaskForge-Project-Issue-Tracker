import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Badge, ConfirmDialog, Empty, ErrorMsg, Field, Loading, Modal, Pagination } from "./ui.jsx";
import { PRIORITIES, TASK_STATUSES, fmtDate, label } from "../utils";

function TaskForm({ task, fixedProjectId, projects, onSaved, onClose }) {
  const editing = !!task?.id;
  const [form, setForm] = useState({
    title: task?.title || "",
    description: task?.description || "",
    project_id: task?.project_id || fixedProjectId || projects[0]?.id || "",
    assigned_to_id: task?.assigned_to_id || "",
    priority: task?.priority || "medium",
    status: task?.status || "open",
    due_date: task?.due_date || "",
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
      priority: form.priority,
      status: form.status,
      due_date: form.due_date || null,
    };
    try {
      if (editing) await api(`/tasks/${task.id}`, { method: "PATCH", body });
      else await api("/tasks", { method: "POST", body: { ...body, project_id: Number(form.project_id) } });
      onSaved();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <Modal title={editing ? "Edit task" : "New task"} onClose={onClose}>
      <form onSubmit={submit}>
        <ErrorMsg error={error} />
        <Field label="Title"><input value={form.title} onChange={set("title")} required maxLength={200} autoFocus /></Field>
        <Field label="Description"><textarea value={form.description} onChange={set("description")} maxLength={5000} /></Field>
        <div className="form-grid">
          <Field label="Project">
            <select value={form.project_id} onChange={set("project_id")} required disabled={editing || !!fixedProjectId}>
              {projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          </Field>
          <Field label="Assignee">
            <select value={form.assigned_to_id} onChange={set("assigned_to_id")}>
              <option value="">Unassigned</option>
              {members.map((m) => <option key={m.id} value={m.id}>{m.full_name}</option>)}
            </select>
          </Field>
          <Field label="Priority">
            <select value={form.priority} onChange={set("priority")}>{PRIORITIES.map((p) => <option key={p} value={p}>{label(p)}</option>)}</select>
          </Field>
          <Field label="Status">
            <select value={form.status} onChange={set("status")}>{TASK_STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}</select>
          </Field>
          <Field label="Due date"><input type="date" value={form.due_date} onChange={set("due_date")} /></Field>
        </div>
        <div className="form-actions">
          <button type="button" className="btn btn-secondary" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" disabled={busy || !form.project_id}>{busy ? "Saving…" : "Save task"}</button>
        </div>
      </form>
    </Modal>
  );
}

export default function TaskSection({ projectId, compact }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [projects, setProjects] = useState([]);
  const [users, setUsers] = useState([]);
  const [f, setF] = useState({ search: "", status: "", priority: "", project_id: "", assigned_to_id: "" });
  const [debounced, setDebounced] = useState("");
  const [sort, setSort] = useState("created_at:desc");
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState(null);
  const [deleting, setDeleting] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api("/projects", { params: { page_size: 100 } }).then((d) => setProjects(d.items)).catch((e) => setError(e.message));
    api("/users", { params: { limit: 200 } }).then(setUsers).catch(() => {});
  }, []);

  useEffect(() => {
    const t = setTimeout(() => { setDebounced(f.search); setPage(1); }, 300);
    return () => clearTimeout(t);
  }, [f.search]);

  const load = useCallback(() => {
    const [sort_by, order] = sort.split(":");
    api("/tasks", {
      params: {
        search: debounced, status: f.status, priority: f.priority, assigned_to_id: f.assigned_to_id,
        project_id: projectId || f.project_id, sort_by, order, page, page_size: compact ? 5 : 10,
      },
    }).then((d) => { setData(d); setError(""); }).catch((e) => setError(e.message));
  }, [debounced, f.status, f.priority, f.assigned_to_id, f.project_id, projectId, sort, page, compact]);
  useEffect(load, [load]);

  const setFilter = (k) => (e) => { setF({ ...f, [k]: e.target.value }); setPage(1); };

  const remove = async () => {
    setBusy(true);
    try {
      await api(`/tasks/${deleting.id}`, { method: "DELETE" });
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
        {compact ? <h2>Tasks</h2> : <div><h1>Tasks</h1><p>Search, filter and sort tasks across your projects.</p></div>}
        <button className="btn btn-primary" onClick={() => setEditing({})} disabled={!projects.length}>New task</button>
      </div>
      <ErrorMsg error={error} onClose={() => setError("")} />
      <div className="filters">
        <input className="grow" placeholder="Search by title…" value={f.search} onChange={(e) => setF({ ...f, search: e.target.value })} aria-label="Search tasks" />
        <select value={f.status} onChange={setFilter("status")} aria-label="Filter by status">
          <option value="">All statuses</option>{TASK_STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}
        </select>
        <select value={f.priority} onChange={setFilter("priority")} aria-label="Filter by priority">
          <option value="">All priorities</option>{PRIORITIES.map((p) => <option key={p} value={p}>{label(p)}</option>)}
        </select>
        {!projectId && (
          <select value={f.project_id} onChange={setFilter("project_id")} aria-label="Filter by project">
            <option value="">All projects</option>{projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        )}
        <select value={f.assigned_to_id} onChange={setFilter("assigned_to_id")} aria-label="Filter by assignee">
          <option value="">Any assignee</option>{users.map((u) => <option key={u.id} value={u.id}>{u.full_name}</option>)}
        </select>
        <select value={sort} onChange={(e) => { setSort(e.target.value); setPage(1); }} aria-label="Sort tasks">
          <option value="created_at:desc">Newest first</option>
          <option value="created_at:asc">Oldest first</option>
          <option value="due_date:asc">Due date (soonest)</option>
          <option value="due_date:desc">Due date (latest)</option>
        </select>
      </div>

      {!data ? <Loading /> : data.items.length === 0 ? (
        <Empty title="No tasks found" hint="Adjust the filters or create a new task." />
      ) : (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Title</th>{!projectId && <th>Project</th>}<th>Assignee</th><th>Priority</th><th>Status</th><th>Due</th><th>Actions</th></tr></thead>
            <tbody>
              {data.items.map((t) => (
                <tr key={t.id}>
                  <td>{t.title}{t.description && <span className="sub">{t.description.slice(0, 70)}</span>}</td>
                  {!projectId && <td><Link to={`/projects/${t.project_id}`}>{t.project_name}</Link></td>}
                  <td>{t.assignee?.full_name || "Unassigned"}</td>
                  <td><Badge value={t.priority} /></td>
                  <td><Badge value={t.status} /></td>
                  <td>{fmtDate(t.due_date)}</td>
                  <td>
                    <div className="actions">
                      <button className="btn btn-secondary btn-sm" onClick={() => setEditing(t)}>Edit</button>
                      <button className="btn btn-ghost btn-sm" onClick={() => setDeleting(t)}>Delete</button>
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
        <TaskForm task={editing} fixedProjectId={projectId} projects={projects}
          onClose={() => setEditing(null)} onSaved={() => { setEditing(null); load(); }} />
      )}
      {deleting && (
        <ConfirmDialog title="Delete task" busy={busy} onCancel={() => setDeleting(null)} onConfirm={remove}
          message={`Delete task "${deleting.title}"? This cannot be undone.`} />
      )}
    </section>
  );
}
