import { useEffect } from "react";
import { label } from "../utils";

export function Loading({ full }) {
  return (
    <div className={full ? "center-screen" : "loading"} role="status">
      <span className="spinner" aria-hidden="true" /> Loading…
    </div>
  );
}

export function ErrorMsg({ error, onClose }) {
  if (!error) return null;
  return (
    <div className="alert" role="alert">
      <span>{error}</span>
      {onClose && (
        <button className="link-btn" onClick={onClose} aria-label="Dismiss error">
          Dismiss
        </button>
      )}
    </div>
  );
}

export function Empty({ title, hint, children }) {
  return (
    <div className="empty">
      <strong>{title}</strong>
      {hint && <p>{hint}</p>}
      {children}
    </div>
  );
}

const BADGE_LEVEL = {
  critical: "filled", completed: "filled", resolved: "filled", closed: "filled",
  high: "brown", in_progress: "brown", in_review: "brown", on_hold: "brown",
  medium: "sand", active: "sand",
  low: "outline", open: "outline", archived: "outline",
};
export function Badge({ value }) {
  return <span className={`badge badge-${BADGE_LEVEL[value] || "outline"}`}>{label(value)}</span>;
}

export function Modal({ title, onClose, children }) {
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={title}>
        <div className="modal-head">
          <h2>{title}</h2>
          <button className="icon-btn" onClick={onClose} aria-label="Close dialog">×</button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function ConfirmDialog({ title, message, confirmText = "Delete", onConfirm, onCancel, busy }) {
  return (
    <Modal title={title} onClose={onCancel}>
      <p>{message}</p>
      <div className="form-actions">
        <button className="btn btn-secondary" onClick={onCancel} disabled={busy}>Cancel</button>
        <button className="btn btn-primary" onClick={onConfirm} disabled={busy}>
          {busy ? "Working…" : confirmText}
        </button>
      </div>
    </Modal>
  );
}

export function Pagination({ page, pages, total, onChange }) {
  if (!total) return null;
  return (
    <div className="pagination">
      <span>{total} result{total === 1 ? "" : "s"}</span>
      <div>
        <button className="btn btn-secondary btn-sm" disabled={page <= 1} onClick={() => onChange(page - 1)}>Previous</button>
        <span className="page-info">Page {page} of {pages}</span>
        <button className="btn btn-secondary btn-sm" disabled={page >= pages} onClick={() => onChange(page + 1)}>Next</button>
      </div>
    </div>
  );
}

export function Field({ label: text, children }) {
  return (
    <label className="field">
      <span>{text}</span>
      {children}
    </label>
  );
}
