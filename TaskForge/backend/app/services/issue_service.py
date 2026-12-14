import logging
from enum import Enum

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.enums import IssueStatus, UserRole
from app.models.issue import Issue
from app.models.user import User
from app.schemas.issue import IssueCreate, IssueUpdate
from app.services.activity_service import log_activity
from app.services.project_service import ensure_assignable, get_accessible_project, visible_project_ids
from app.utils.exceptions import BadRequestError, ForbiddenError, NotFoundError
from app.utils.pagination import count_rows, escape_like

logger = logging.getLogger(__name__)

_EAGER = (joinedload(Issue.assignee), joinedload(Issue.reporter), joinedload(Issue.project))
_NOT_NULL_FIELDS = ("title", "severity", "status")


def _can_edit(user: User, issue: Issue) -> bool:
    return (
        user.role in (UserRole.ADMIN.value, UserRole.PROJECT_MANAGER.value)
        or issue.project.owner_id == user.id
        or issue.reporter_id == user.id
        or issue.assigned_to_id == user.id
    )


def _can_delete(user: User, issue: Issue) -> bool:
    return user.role == UserRole.ADMIN.value or issue.project.owner_id == user.id or issue.reporter_id == user.id


def create_issue(db: Session, user: User, data: IssueCreate) -> Issue:
    project = get_accessible_project(db, user, data.project_id)
    ensure_assignable(db, project.id, data.assigned_to_id)
    issue = Issue(
        title=data.title,
        description=data.description,
        project_id=project.id,
        reporter_id=user.id,
        assigned_to_id=data.assigned_to_id,
        severity=data.severity.value,
        status=IssueStatus.OPEN.value,
    )
    db.add(issue)
    db.flush()
    log_activity(
        db, project_id=project.id, user_id=user.id, entity_type="issue", entity_id=issue.id,
        action="created", message=f"{user.full_name} reported issue '{issue.title}'",
    )
    db.commit()
    logger.info("Issue %s reported in project %s by user %s", issue.id, project.id, user.id)
    return get_issue(db, user, issue.id)


def get_issue(db: Session, user: User, issue_id: int) -> Issue:
    issue = db.execute(
        select(Issue).where(Issue.id == issue_id).options(*_EAGER).execution_options(populate_existing=True)
    ).scalar_one_or_none()
    if issue is None:
        raise NotFoundError("Issue not found")
    get_accessible_project(db, user, issue.project_id)
    return issue


def list_issues(
    db: Session,
    user: User,
    *,
    status: str | None,
    severity: str | None,
    project_id: int | None,
    assigned_to_id: int | None,
    search: str | None,
    page: int,
    page_size: int,
):
    conditions = []
    visible = visible_project_ids(user)
    if visible is not None:
        conditions.append(Issue.project_id.in_(visible))
    if status:
        conditions.append(Issue.status == status)
    if severity:
        conditions.append(Issue.severity == severity)
    if project_id is not None:
        conditions.append(Issue.project_id == project_id)
    if assigned_to_id is not None:
        conditions.append(Issue.assigned_to_id == assigned_to_id)
    if search:
        conditions.append(Issue.title.ilike(f"%{escape_like(search)}%", escape="\\"))

    total = count_rows(db, select(Issue.id).where(*conditions))
    stmt = (
        select(Issue)
        .where(*conditions)
        .options(*_EAGER)
        .order_by(Issue.created_at.desc(), Issue.id.desc())
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    return list(db.execute(stmt).scalars().all()), total


def update_issue(db: Session, user: User, issue_id: int, data: IssueUpdate) -> Issue:
    issue = get_issue(db, user, issue_id)
    if not _can_edit(user, issue):
        raise ForbiddenError("You can only edit issues you reported or are assigned to")
    updates = data.model_dump(exclude_unset=True)
    for field in _NOT_NULL_FIELDS:
        if field in updates and updates[field] is None:
            raise BadRequestError(f"{field} must not be null")
    if updates.get("assigned_to_id") is not None:
        ensure_assignable(db, issue.project_id, updates["assigned_to_id"])
    new_status = updates.get("status")
    if new_status == IssueStatus.CLOSED and issue.status != IssueStatus.RESOLVED.value:
        raise BadRequestError("Only resolved issues can be closed")
    for key, value in updates.items():
        setattr(issue, key, value.value if isinstance(value, Enum) else value)
    action = "closed" if new_status == IssueStatus.CLOSED else "updated"
    log_activity(
        db, project_id=issue.project_id, user_id=user.id, entity_type="issue", entity_id=issue.id,
        action=action, message=f"{user.full_name} {action} issue '{issue.title}'",
    )
    db.commit()
    return get_issue(db, user, issue_id)


def delete_issue(db: Session, user: User, issue_id: int) -> None:
    issue = get_issue(db, user, issue_id)
    if not _can_delete(user, issue):
        raise ForbiddenError("Only the reporter, project owner or an admin can delete this issue")
    log_activity(
        db, project_id=issue.project_id, user_id=user.id, entity_type="issue", entity_id=None,
        action="deleted", message=f"{user.full_name} deleted issue '{issue.title}'",
    )
    db.delete(issue)
    db.commit()
