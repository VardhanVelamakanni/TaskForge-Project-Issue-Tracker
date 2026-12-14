import { useState } from "react";
import { useAuth } from "../auth.jsx";
import { ErrorMsg, Field } from "../components/ui.jsx";

export default function Login() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ full_name: "", email: "", password: "", role: "developer" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "login") await login(form.email, form.password);
      else await register(form);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <div className="auth-wrap">
      <form className="auth-card" onSubmit={submit}>
        <div className="brand-title">TaskForge</div>
        <small>Projects, tasks and bugs for your team.</small>
        <div className="tabs">
          <button type="button" className={`btn btn-ghost ${mode === "login" ? "on" : ""}`} onClick={() => setMode("login")}>Sign in</button>
          <button type="button" className={`btn btn-ghost ${mode === "register" ? "on" : ""}`} onClick={() => setMode("register")}>Create account</button>
        </div>
        <ErrorMsg error={error} />
        {mode === "register" && (
          <Field label="Full name">
            <input value={form.full_name} onChange={set("full_name")} required maxLength={120} autoComplete="name" />
          </Field>
        )}
        <Field label="Email">
          <input type="email" value={form.email} onChange={set("email")} required autoComplete="email" />
        </Field>
        <Field label="Password">
          <input type="password" value={form.password} onChange={set("password")} required
                 minLength={mode === "register" ? 8 : undefined} autoComplete={mode === "login" ? "current-password" : "new-password"} />
        </Field>
        {mode === "register" && (
          <>
            <small>At least 8 characters, with a letter and a digit.</small>
            <Field label="Role">
              <select value={form.role} onChange={set("role")}>
                <option value="developer">Developer</option>
                <option value="project_manager">Project Manager</option>
              </select>
            </Field>
          </>
        )}
        <button className="btn btn-primary" style={{ width: "100%", marginTop: "0.5rem" }} disabled={busy}>
          {busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}
        </button>
      </form>
    </div>
  );
}
