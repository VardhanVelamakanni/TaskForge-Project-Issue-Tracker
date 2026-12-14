import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Badge, Empty, ErrorMsg, Loading } from "../components/ui.jsx";
import { useAuth } from "../auth.jsx";
import { fmtDate } from "../utils";

function MiniTable({ rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead><tr><th>Task</th><th>Project</th><th>Priority</th><th>Status</th><th>Due</th></tr></thead>
        <tbody>
          {rows.map((t) => (
            <tr key={t.id}>
              <td>{t.title}</td>
              <td><Link to={`/projects/${t.project_id}`}>{t.project_name}</Link></td>
              <td><Badge value={t.priority} /></td>
              <td><Badge value={t.status} /></td>
              <td>{fmtDate(t.due_date)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/dashboard").then(setData).catch((e) => setError(e.message));
  }, []);

  if (error) return <ErrorMsg error={error} />;
  if (!data) return <Loading />;

  const stats = [
    ["Projects", data.total_projects],
    ["Total tasks", data.total_tasks],
    ["Completed", data.completed_tasks],
    ["Pending", data.pending_tasks],
    ["Open issues", data.open_issues],
    ["Assigned to me", data.my_tasks_count, true],
  ];

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Dashboard</h1>
          <p>Welcome back, {user.full_name}.</p>
        </div>
      </div>
      <div className="cards">
        {stats.map(([cap, num, accent]) => (
          <div key={cap} className={`stat ${accent ? "accent" : ""}`}>
            <div className="num">{num}</div>
            <div className="cap">{cap}</div>
          </div>
        ))}
      </div>

      <h2>My open tasks</h2>
      {data.my_tasks.length ? <MiniTable rows={data.my_tasks} /> : <Empty title="Nothing assigned to you" hint="Tasks assigned to you will show up here." />}

      <h2 style={{ marginTop: "1.5rem" }}>Recently updated tasks</h2>
      {data.recent_tasks.length ? (
        <MiniTable rows={data.recent_tasks} />
      ) : (
        <Empty title="No tasks yet" hint="Create a project, then add your first task.">
          <Link className="btn btn-primary" to="/projects">Go to projects</Link>
        </Empty>
      )}
    </>
  );
}
