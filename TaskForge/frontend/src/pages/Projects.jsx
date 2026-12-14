import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { useAuth } from "../auth.jsx";
import { Badge, ConfirmDialog, Empty, ErrorMsg, Field, Loading, Modal, Pagination } from "../components/ui.jsx";
import { PROJECT_STATUSES, canCreateProject, fmtDate, isAdmin, label } from "../utils";

export function ProjectForm({ initial, onSaved, onClose }) {
  const [form, setForm] = useState({ name: "", description: "", status: "active", ...initial });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const body = { name: form.name, description: form.description || null, status: form.status };
      await api(initial?.id ? `/projects/${initial.id}` : "/projects", { method: initial?.id ? "PATCH" : "POST", body });
      onSaved();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <Modal title={initial?.id ? "Edit project" : "New project"} onClose={onClose}>
      <form onSubmit={submit}>
        <ErrorMsg error={error} />
        <Field label="Name"><input value={form.name} onChange={set("name")} required maxLength={120} autoFocus /></Field>
        <Field label="Description"><textarea value={form.description || ""} onChange={set("description")} maxLength={5000} /></Field>
        <Field label="Status">
          <select value={form.status} onChange={set("status")}>
            {PROJECT_STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}
          </select>
        </Field>
        <div className="form-actions">
          <button type="button" className="btn btn-secondary" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" disabled={busy}>{busy ? "Saving…" : "Save project"}</button>
        </div>
      </form>
    </Modal>
  );
}

export default function Projects() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [debounced, setDebounced] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState(null); // {} for new, project for edit
  const [deleting, setDeleting] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const t = setTimeout(() => { setDebounced(search); setPage(1); }, 300);
    return () => clearTimeout(t);
  }, [search]);

  const load = useCallback(() => {
    setError("");
    api("/projects", { params: { search: debounced, status, page, page_size: 10 } })
      .then(setData)
      .catch((e) => setError(e.message));
  }, [debounced, status, page]);
  useEffect(load, [load]);

  const remove = async () => {
    setBusy(true);
    try {
      await api(`/projects/${deleting.id}`, { method: "DELETE" });
      setDeleting(null);
      load();
    } catch (e) {
      setError(e.message);
      setDeleting(null);
    }
    setBusy(false);
  };

  const canManage = (p) => isAdmin(user) || p.owner.id === user.id;

  return (
    <>
      <div className="page-head">
        <div><h1>Projects</h1><p>Projects you own or are a member of.</p></div>
        {canCreateProject(user) && <button className="btn btn-primary" onClick={() => setEditing({})}>New project</button>}
      </div>
      <ErrorMsg error={error} onClose={() => setError("")} />
      <div className="filters">
        <input className="grow" placeholder="Search by name…" value={search} onChange={(e) => setSearch(e.target.value)} aria-label="Search projects" />
        <select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} aria-label="Filter by status">
          <option value="">All statuses</option>
          {PROJECT_STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}
        </select>
      </div>

      {!data ? <Loading /> : data.items.length === 0 ? (
        <Empty title="No projects found" hint={canCreateProject(user) ? "Create your first project to get started." : "Ask a project manager to add you to a project."} />
      ) : (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Name</th><th>Owner</th><th>Status</th><th>Members</th><th>Tasks</th><th>Created</th><th>Actions</th></tr></thead>
            <tbody>
              {data.items.map((p) => (
                <tr key={p.id}>
                  <td><Link to={`/projects/${p.id}`}>{p.name}</Link>{p.description && <span className="sub">{p.description.slice(0, 80)}</span>}</td>
                  <td>{p.owner.full_name}</td>
                  <td><Badge value={p.status} /></td>
                  <td>{p.member_count}</td>
                  <td>{p.task_count}</td>
                  <td>{fmtDate(p.created_at)}</td>
                  <td>
                    <div className="actions">
                      <Link className="btn btn-ghost btn-sm" to={`/projects/${p.id}`}>Open</Link>
                      {canManage(p) && <button className="btn btn-secondary btn-sm" onClick={() => setEditing(p)}>Edit</button>}
                      {canManage(p) && <button className="btn btn-ghost btn-sm" onClick={() => setDeleting(p)}>Delete</button>}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data && <Pagination page={data.page} pages={data.pages} total={data.total} onChange={setPage} />}

      {editing && <ProjectForm initial={editing} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); load(); }} />}
      {deleting && (
        <ConfirmDialog title="Delete project" busy={busy} onCancel={() => setDeleting(null)} onConfirm={remove}
          message={`Delete "${deleting.name}"? All of its tasks and issues will be permanently removed.`} />
      )}
    </>
  );
}
