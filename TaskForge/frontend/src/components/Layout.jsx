import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import { label } from "../utils";

const NAV = [
  ["/", "Dashboard", true],
  ["/projects", "Projects"],
  ["/tasks", "Tasks"],
  ["/issues", "Issues"],
  ["/profile", "Profile"],
];

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);

  const signOut = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="shell">
      <aside className={`sidebar ${open ? "open" : ""}`}>
        <div className="brand">TaskForge</div>
        <nav>
          {NAV.map(([to, text, end]) => (
            <NavLink key={to} to={to} end={end} onClick={() => setOpen(false)}>
              {text}
            </NavLink>
          ))}
        </nav>
      </aside>
      {open && <div className="scrim" onClick={() => setOpen(false)} />}
      <div className="main">
        <header className="topbar">
          <button className="icon-btn menu-btn" onClick={() => setOpen(!open)} aria-label="Toggle navigation">☰</button>
          <div className="spacer" />
          <div className="who">
            <strong>{user.full_name}</strong>
            <small>{label(user.role)}</small>
          </div>
          <button className="btn btn-secondary btn-sm" onClick={signOut}>Sign out</button>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
