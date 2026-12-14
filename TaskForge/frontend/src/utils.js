export const label = (v) => (v ? v.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase()) : "—");
export const fmtDate = (v) => (v ? new Date(v).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" }) : "—");

export const TASK_STATUSES = ["open", "in_progress", "in_review", "completed"];
export const PRIORITIES = ["low", "medium", "high", "critical"];
export const ISSUE_STATUSES = ["open", "in_progress", "resolved", "closed"];
export const PROJECT_STATUSES = ["active", "on_hold", "completed", "archived"];

export const isAdmin = (u) => u?.role === "admin";
export const canCreateProject = (u) => u?.role === "admin" || u?.role === "project_manager";
