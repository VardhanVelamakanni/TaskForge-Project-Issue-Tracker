import logging
from datetime import date
from enum import Enum

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.enums import UserRole
from app.models.task import Task
from app.models.user import User
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.activity_service import log_activity
from app.services.project_service import ensure_assignable, get_accessible_project, visible_project_ids
from app.utils.exceptions import BadRequestError, ForbiddenError, NotFoundError
from app.utils.pagination import count_rows, escape_like

logger = logging.getLogger(__name__)

_EAGER = (joinedload(Task.assignee), joinedload(Task.project))
_NOT_NULL_FIELDS = ("title", "priority", "status")


def _can_edit(user: User, task: Task) -> bool:
    return (
        user.role in (UserRole.ADMIN.value, UserRole.PROJECT_MANAGER.value)
        or task.project.owner_id == user.id
        or task.created_by_id == user.id
        or task.assigned_to_id == user.id
    )


def _can_delete(user: User, task: Task) -> bool:
    return user.role == UserRole.ADMIN.value or task.project.owner_id == user.id or task.created_by_id == user.id


def create_task(db: Session, user: User, data: TaskCreate) -> Task:
    project = get_accessible_project(db, user, data.project_id)
    ensure_assignable(db, project.id, data.assigned_to_id)
    task = Task(
        title=data.title,
        description=data.description,
        project_id=project.id,
        assigned_to_id=data.assigned_to_id,
        created_by_id=user.id,
        priority=data.priority.value,
        status=data.status.value,
        due_date=data.due_date,
    )
    db.add(task)
    db.flush()
    log_activity(
        db, project_id=project.id, user_id=user.id, entity_type="task", entity_id=task.id,
        action="created", message=f"{user.full_name} created task '{task.title}'",
    )
    db.commit()
    logger.info("Task %s created in project %s by user %s", task.id, project.id, user.id)
    return get_task(db, user, task.id)


def get_task(db: Session, user: User, task_id: int) -> Task:
    task = db.execute(
        select(Task).where(Task.id == task_id).options(*_EAGER).execution_options(populate_existing=True)
    ).scalar_one_or_none()
    if task is None:
        raise NotFoundError("Task not found")
    get_accessible_project(db, user, task.project_id)  # 404 when the user cannot see the project
    return task


def list_tasks(
    db: Session,
    user: User,
    *,
    status: str | None,
    priority: str | None,
    project_id: int | None,
    assigned_to_id: int | None,
    search: str | None,
    sort_by: str,
    order: str,
    page: int,
    page_size: int,
):
    conditions = []
    visible = visible_project_ids(user)
    if visible is not None:
        conditions.append(Task.project_id.in_(visible))
    if status:
        conditions.append(Task.status == status)
    if priority:
        conditions.append(Task.priority == priority)
    if project_id is not None:
        conditions.append(Task.project_id == project_id)
    if assigned_to_id is not None:
        conditions.append(Task.assigned_to_id == assigned_to_id)
    if search:
        conditions.append(Task.title.ilike(f"%{escape_like(search)}%", escape="\\"))

    column = getattr(Task, sort_by)
    desc = order == "desc"
    ordering = column.desc().nulls_last() if desc else column.asc().nulls_last()
    tie_break = Task.id.desc() if desc else Task.id.asc()
    total = count_rows(db, select(Task.id).where(*conditions))
    stmt = (
        select(Task)
        .where(*conditions)
        .options(*_EAGER)
        .order_by(ordering, tie_break)
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    return list(db.execute(stmt).scalars().all()), total


def update_task(db: Session, user: User, task_id: int, data: TaskUpdate) -> Task:
    task = get_task(db, user, task_id)
    if not _can_edit(user, task):
        raise ForbiddenError("You can only edit tasks you created or are assigned to")
    updates = data.model_dump(exclude_unset=True)
    for field in _NOT_NULL_FIELDS:
        if field in updates and updates[field] is None:
            raise BadRequestError(f"{field} must not be null")
    if updates.get("assigned_to_id") is not None:
        ensure_assignable(db, task.project_id, updates["assigned_to_id"])
    for key, value in updates.items():
        setattr(task, key, value.value if isinstance(value, Enum) else value)
    log_activity(
        db, project_id=task.project_id, user_id=user.id, entity_type="task", entity_id=task.id,
        action="updated", message=f"{user.full_name} updated task '{task.title}'",
    )
    db.commit()
    return get_task(db, user, task_id)


def delete_task(db: Session, user: User, task_id: int) -> None:
    task = get_task(db, user, task_id)
    if not _can_delete(user, task):
        raise ForbiddenError("Only the task creator, project owner or an admin can delete this task")
    log_activity(
        db, project_id=task.project_id, user_id=user.id, entity_type="task", entity_id=None,
        action="deleted", message=f"{user.full_name} deleted task '{task.title}'",
    )
    db.delete(task)
    db.commit()
