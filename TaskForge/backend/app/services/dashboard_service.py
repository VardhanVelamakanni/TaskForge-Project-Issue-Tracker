from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.enums import ACTIVE_ISSUE_STATUSES, IssueSeverity, TaskStatus
from app.models.issue import Issue
from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from app.schemas.dashboard import DashboardStats
from app.schemas.task import TaskRead
from app.services.project_service import visible_project_ids


def get_dashboard(db: Session, user: User) -> DashboardStats:
    visible = visible_project_ids(user)
    task_scope = [] if visible is None else [Task.project_id.in_(visible)]
    issue_scope = [] if visible is None else [Issue.project_id.in_(visible)]
    project_scope = [] if visible is None else [Project.id.in_(visible)]

    total_projects = db.execute(select(func.count(Project.id)).where(*project_scope)).scalar_one()

    status_rows = db.execute(select(Task.status, func.count(Task.id)).where(*task_scope).group_by(Task.status)).all()
    tasks_by_status = {s.value: 0 for s in TaskStatus} | {s: c for s, c in status_rows}
    total_tasks = sum(tasks_by_status.values())
    completed = tasks_by_status[TaskStatus.COMPLETED.value]

    severity_rows = db.execute(
        select(Issue.severity, func.count(Issue.id))
        .where(*issue_scope, Issue.status.in_(ACTIVE_ISSUE_STATUSES))
        .group_by(Issue.severity)
    ).all()
    issues_by_severity = {s.value: 0 for s in IssueSeverity} | {s: c for s, c in severity_rows}

    my_open = [Task.assigned_to_id == user.id, Task.status != TaskStatus.COMPLETED.value, *task_scope]
    my_count = db.execute(select(func.count(Task.id)).where(*my_open)).scalar_one()
    eager = (joinedload(Task.assignee), joinedload(Task.project))
    my_tasks = db.execute(
        select(Task).where(*my_open).options(*eager).order_by(Task.due_date.asc().nulls_last(), Task.id.desc()).limit(5)
    ).scalars().all()
    recent = db.execute(
        select(Task).where(*task_scope).options(*eager).order_by(Task.updated_at.desc(), Task.id.desc()).limit(5)
    ).scalars().all()

    return DashboardStats(
        total_projects=total_projects,
        total_tasks=total_tasks,
        completed_tasks=completed,
        pending_tasks=total_tasks - completed,
        open_issues=sum(issues_by_severity.values()),
        my_tasks_count=my_count,
        tasks_by_status=tasks_by_status,
        issues_by_severity=issues_by_severity,
        my_tasks=[TaskRead.model_validate(t) for t in my_tasks],
        recent_tasks=[TaskRead.model_validate(t) for t in recent],
    )
