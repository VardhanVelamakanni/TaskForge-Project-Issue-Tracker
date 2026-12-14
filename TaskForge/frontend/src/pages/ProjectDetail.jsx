import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import { useAuth } from "../auth.jsx";
import IssueSection from "../components/IssueSection.jsx";
import TaskSection from "../components/TaskSection.jsx";
import { Badge, ConfirmDialog, Empty, ErrorMsg, Loading } from "../components/ui.jsx";
import { fmtDate, isAdmin, label } from "../utils";
import { ProjectForm } from "./Projects.jsx";

export default function ProjectDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [project, setProject] = useState(null);
  const [users, setUsers] = useState([]);
  const [activity, setActivity] = useState([]);
  const [newMember, setNewMember] = useState("");
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [removing, setRemoving] = useState(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    api(`/projects/${id}`).then(setProject).catch((e) => setError(e.message));
    api(`/projects/${id}/activity`, { params: { page_size: 8 } }).then((d) => setActivity(d.items)).catch(() => {});
  }, [id]);
  useEffect(load, [load]);
  useEffect(() => { api("/users", { params: { limit: 200 } }).then(setUsers).catch(() => {}); }, []);

  if (!project) {
    return error ? (
      <>
        <ErrorMsg error={error} />
        <Link to="/projects">Back to projects</Link>
      </>
    ) : <Loading />;
  }

  const canManage = isAdmin(user) || project.owner.id === user.id;
  const memberIds = new Set(project.members.map((m) => m.id));
  const candidates = users.filter((u) => !memberIds.has(u.id));

  const addMember = async (e) => {
    e.preventDefault();
    if (!newMember) return;
    try {
      setProject(await api(`/projects/${id}/members`, { method: "POST", body: { user_id: Number(newMember) } }));
      setNewMember("");
      setError("");
      load();
    } catch (err) { setError(err.message); }
  };

  const removeMember = async () => {
    setBusy(true);
    try {
      setProject(await api(`/projects/${id}/members/${removing.id}`, { method: "DELETE" }));
      setError("");
      load();
    } catch (err) { setError(err.message); }
    setRemoving(null);
    setBusy(false);
  };

  const deleteProject = async () => {
    setBusy(true);
    try {
      await api(`/projects/${id}`, { method: "DELETE" });
      navigate("/projects");
    } catch (err) {
      setError(err.message);
      setDeleting(false);
      setBusy(false);
    }
  };

  return (
    <>
      <p><Link to="/projects">← All projects</Link></p>
      <div className="page-head">
        <div><h1>{project.name}</h1><p>{project.description || "No description yet."}</p></div>
        {canManage && (
          <div className="actions">
            <button className="btn btn-secondary" onClick={() => setEditing(true)}>Edit project</button>
            <button className="btn btn-ghost" onClick={() => setDeleting(true)}>Delete project</button>
          </div>
        )}
      </div>
      <ErrorMsg error={error} onClose={() => setError("")} />
      <div className="meta">
        <div><b>Status</b><Badge value={project.status} /></div>
        <div><b>Owner</b>{project.owner.full_name}</div>
        <div><b>Created</b>{fmtDate(project.created_at)}</div>
        <div><b>Tasks</b>{project.task_count}</div>
        <div><b>Open issues</b>{project.open_issue_count}</div>
      </div>

      <div className="card">
        <h2>Members ({project.members.length})</h2>
        <ul className="list">
          {project.members.map((m) => (
            <li key={m.id}>
              <span>{m.full_name} <small>{m.email} · {label(m.role)}{m.id === project.owner.id ? " · Owner" : ""}</small></span>
              {canManage && m.id !== project.owner.id && (
                <button className="btn btn-ghost btn-sm" onClick={() => setRemoving(m)}>Remove</button>
              )}
            </li>
          ))}
        </ul>
        {canManage && (
          <form className="add-member" onSubmit={addMember}>
            <select value={newMember} onChange={(e) => setNewMember(e.target.value)} aria-label="Select user to add">
              <option value="">Select a user to add…</option>
              {candidates.map((u) => <option key={u.id} value={u.id}>{u.full_name} ({u.email})</option>)}
            </select>
            <button className="btn btn-primary" disabled={!newMember}>Add member</button>
          </form>
        )}
      </div>

      <div className="card"><TaskSection projectId={Number(id)} compact /></div>
      <div className="card"><IssueSection projectId={Number(id)} compact /></div>

      <div className="card">
        <h2>Recent activity</h2>
        {activity.length === 0 ? <Empty title="No activity yet" /> : (
          <ul className="list">
            {activity.map((a) => <li key={a.id}><span>{a.message}</span><small>{fmtDate(a.created_at)}</small></li>)}
          </ul>
        )}
      </div>

      {editing && <ProjectForm initial={project} onClose={() => setEditing(false)} onSaved={() => { setEditing(false); load(); }} />}
      {deleting && (
        <ConfirmDialog title="Delete project" busy={busy} onCancel={() => setDeleting(false)} onConfirm={deleteProject}
          message={`Delete "${project.name}"? All of its tasks and issues will be permanently removed.`} />
      )}
      {removing && (
        <ConfirmDialog title="Remove member" confirmText="Remove" busy={busy} onCancel={() => setRemoving(null)} onConfirm={removeMember}
          message={`Remove ${removing.full_name} from this project? Their tasks and issues here will become unassigned.`} />
      )}
    </>
  );
}
