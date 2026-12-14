import logging

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.enums import ACTIVE_ISSUE_STATUSES, UserRole
from app.models.issue import Issue
from app.models.project import Project, ProjectMember
from app.models.task import Task
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectDetail, ProjectRead, ProjectUpdate
from app.schemas.user import UserBrief
from app.services.activity_service import log_activity
from app.utils.exceptions import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.utils.pagination import count_rows, escape_like

logger = logging.getLogger(__name__)


# ---------- access helpers (shared by task / issue / dashboard services) ----------
def visible_project_ids(user: User):
    """Sub-select of project ids the user can see, or None when the user can see everything."""
    if user.role == UserRole.ADMIN.value:
        return None
    return select(ProjectMember.project_id).where(ProjectMember.user_id == user.id)


def get_accessible_project(db: Session, user: User, project_id: int) -> Project:
    """Returns the project, or 404 when it does not exist OR the user may not see it (no information leak)."""
    project = db.get(Project, project_id)
    if project is None:
        raise NotFoundError("Project not found")
    if user.role != UserRole.ADMIN.value and not is_member(db, project_id, user.id):
        raise NotFoundError("Project not found")
    return project


def is_member(db: Session, project_id: int, user_id: int) -> bool:
    return (
        db.execute(
            select(ProjectMember.id).where(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id)
        ).first()
        is not None
    )


def require_manage(user: User, project: Project) -> None:
    if user.role != UserRole.ADMIN.value and project.owner_id != user.id:
        raise ForbiddenError("Only the project owner or an admin can do this")


def ensure_assignable(db: Session, project_id: int, assignee_id: int | None) -> None:
    if assignee_id is None:
        return
    if db.get(User, assignee_id) is None:
        raise BadRequestError("Assigned user does not exist")
    if not is_member(db, project_id, assignee_id):
        raise BadRequestError("Assigned user must be a member of the project")


# ---------- read models ----------
def _counts_columns():
    member_ct = (
        select(func.count(ProjectMember.id)).where(ProjectMember.project_id == Project.id).correlate(Project).scalar_subquery()
    )
    task_ct = select(func.count(Task.id)).where(Task.project_id == Project.id).correlate(Project).scalar_subquery()
    return member_ct.label("member_count"), task_ct.label("task_count")


def _to_read(project: Project, member_count: int, task_count: int) -> ProjectRead:
    base = ProjectRead.model_validate(project)
    base.member_count, base.task_count = member_count, task_count
    return base


def list_projects(db: Session, user: User, search: str | None, status: str | None, page: int, page_size: int):
    conditions = []
    visible = visible_project_ids(user)
    if visible is not None:
        conditions.append(Project.id.in_(visible))
    if search:
        like = f"%{escape_like(search)}%"
        conditions.append(Project.name.ilike(like, escape="\\"))
    if status:
        conditions.append(Project.status == status)

    member_ct, task_ct = _counts_columns()
    stmt = (
        select(Project, member_ct, task_ct)
        .where(*conditions)
        .options(joinedload(Project.owner))
        .order_by(Project.created_at.desc(), Project.id.desc())
    )
    total = count_rows(db, select(Project.id).where(*conditions))
    rows = db.execute(stmt.limit(page_size).offset((page - 1) * page_size)).all()
    return [_to_read(p, m, t) for p, m, t in rows], total


def get_project_detail(db: Session, user: User, project_id: int) -> ProjectDetail:
    get_accessible_project(db, user, project_id)
    member_ct, task_ct = _counts_columns()
    open_issues = (
        select(func.count(Issue.id))
        .where(Issue.project_id == Project.id, Issue.status.in_(ACTIVE_ISSUE_STATUSES))
        .correlate(Project)
        .scalar_subquery()
    )
    project, m, t, oi = db.execute(
        select(Project, member_ct, task_ct, open_issues.label("open_issue_count"))
        .where(Project.id == project_id)
        .options(
            joinedload(Project.owner),
            selectinload(Project.memberships).joinedload(ProjectMember.user),
        )
    ).one()
    base = ProjectRead.model_validate(project)
    return ProjectDetail(
        **{**base.model_dump(), "member_count": m, "task_count": t},
        members=[UserBrief.model_validate(u) for u in project.members],
        open_issue_count=oi,
    )


# ---------- commands ----------
def create_project(db: Session, user: User, data: ProjectCreate) -> ProjectDetail:
    project = Project(name=data.name.strip(), description=data.description, status=data.status.value, owner_id=user.id)
    project.memberships.append(ProjectMember(user_id=user.id))  # the owner is always a member
    db.add(project)
    db.flush()
    log_activity(
        db, project_id=project.id, user_id=user.id, entity_type="project", entity_id=project.id,
        action="created", message=f"{user.full_name} created project '{project.name}'",
    )
    db.commit()
    logger.info("Project %s created by user %s", project.id, user.id)
    return get_project_detail(db, user, project.id)


def update_project(db: Session, user: User, project_id: int, data: ProjectUpdate) -> ProjectDetail:
    project = get_accessible_project(db, user, project_id)
    require_manage(user, project)
    updates = data.model_dump(exclude_unset=True)
    if "name" in updates:
        if updates["name"] is None or not updates["name"].strip():
            raise BadRequestError("Project name must not be blank")
        project.name = updates["name"].strip()
    if "description" in updates:
        project.description = updates["description"]
    if updates.get("status") is not None:
        project.status = updates["status"].value
    elif "status" in updates:
        raise BadRequestError("Status must not be null")
    log_activity(
        db, project_id=project.id, user_id=user.id, entity_type="project", entity_id=project.id,
        action="updated", message=f"{user.full_name} updated project '{project.name}'",
    )
    db.commit()
    return get_project_detail(db, user, project_id)


def delete_project(db: Session, user: User, project_id: int) -> None:
    project = get_accessible_project(db, user, project_id)
    require_manage(user, project)
    db.delete(project)
    db.commit()
    logger.info("Project %s deleted by user %s", project_id, user.id)


def add_member(db: Session, user: User, project_id: int, new_user_id: int) -> ProjectDetail:
    project = get_accessible_project(db, user, project_id)
    require_manage(user, project)
    new_user = db.get(User, new_user_id)
    if new_user is None or not new_user.is_active:
        raise NotFoundError("User not found")
    if is_member(db, project_id, new_user_id):
        raise ConflictError("User is already a member of this project")
    db.add(ProjectMember(project_id=project_id, user_id=new_user_id))
    log_activity(
        db, project_id=project_id, user_id=user.id, entity_type="member", entity_id=new_user_id,
        action="member_added", message=f"{user.full_name} added {new_user.full_name} to the project",
    )
    db.commit()
    return get_project_detail(db, user, project_id)


def remove_member(db: Session, user: User, project_id: int, member_id: int) -> ProjectDetail:
    project = get_accessible_project(db, user, project_id)
    require_manage(user, project)
    if member_id == project.owner_id:
        raise BadRequestError("The project owner cannot be removed")
    membership = db.execute(
        select(ProjectMember).where(ProjectMember.project_id == project_id, ProjectMember.user_id == member_id)
    ).scalar_one_or_none()
    if membership is None:
        raise NotFoundError("User is not a member of this project")
    # One transaction: unassign their work, then drop the membership.
    db.execute(update(Task).where(Task.project_id == project_id, Task.assigned_to_id == member_id).values(assigned_to_id=None))
    db.execute(update(Issue).where(Issue.project_id == project_id, Issue.assigned_to_id == member_id).values(assigned_to_id=None))
    removed = db.get(User, member_id)
    db.delete(membership)
    log_activity(
        db, project_id=project_id, user_id=user.id, entity_type="member", entity_id=member_id,
        action="member_removed", message=f"{user.full_name} removed {removed.full_name if removed else 'a user'} from the project",
    )
    db.commit()
    return get_project_detail(db, user, project_id)
