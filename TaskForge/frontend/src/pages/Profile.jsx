import { useState } from "react";
import { api } from "../api";
import { useAuth } from "../auth.jsx";
import { Badge, ErrorMsg, Field } from "../components/ui.jsx";
import { fmtDate } from "../utils";

export default function Profile() {
  const { user, setUser } = useAuth();
  const [name, setName] = useState(user.full_name);
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [saved, setSaved] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    setSaved("");
    try {
      const body = { full_name: name };
      if (password) body.password = password;
      setUser(await api("/users/me", { method: "PATCH", body }));
      setPassword("");
      setSaved("Profile updated.");
    } catch (err) {
      setError(err.message);
    }
    setBusy(false);
  };

  return (
    <>
      <div className="page-head"><div><h1>Profile</h1><p>Your account details.</p></div></div>
      <div className="card" style={{ maxWidth: 560 }}>
        <div className="meta">
          <div><b>Email</b>{user.email}</div>
          <div><b>Role</b><Badge value={user.role} /></div>
          <div><b>Member since</b>{fmtDate(user.created_at)}</div>
        </div>
        <form onSubmit={submit}>
          <ErrorMsg error={error} />
          {saved && <div className="alert" role="status">{saved}</div>}
          <Field label="Full name"><input value={name} onChange={(e) => setName(e.target.value)} required maxLength={120} /></Field>
          <Field label="New password (leave blank to keep current)">
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} minLength={8} autoComplete="new-password" />
          </Field>
          <button className="btn btn-primary" disabled={busy}>{busy ? "Saving…" : "Save changes"}</button>
        </form>
      </div>
    </>
  );
}
