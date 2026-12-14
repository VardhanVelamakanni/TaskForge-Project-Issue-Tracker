from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.models.enums import TaskPriority, TaskStatus
from app.models.user import User
from app.schemas.common import Page
from app.schemas.task import SortOrder, TaskCreate, TaskRead, TaskSortField, TaskUpdate
from app.services import task_service
from app.utils.pagination import total_pages

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(data: TaskCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return task_service.create_task(db, user, data)


@router.get("", response_model=Page[TaskRead])
def list_tasks(
    status_filter: TaskStatus | None = Query(None, alias="status"),
    priority: TaskPriority | None = None,
    project_id: int | None = None,
    assigned_to_id: int | None = None,
    search: str | None = Query(None, max_length=100, description="Search by title"),
    sort_by: TaskSortField = "created_at",
    order: SortOrder = "desc",
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    items, total = task_service.list_tasks(
        db, user,
        status=status_filter.value if status_filter else None,
        priority=priority.value if priority else None,
        project_id=project_id, assigned_to_id=assigned_to_id, search=search,
        sort_by=sort_by, order=order, page=page, page_size=page_size,
    )
    return Page[TaskRead](items=items, total=total, page=page, page_size=page_size, pages=total_pages(total, page_size))


@router.get("/{task_id}", response_model=TaskRead)
def get_task(task_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return task_service.get_task(db, user, task_id)


@router.patch("/{task_id}", response_model=TaskRead)
def update_task(task_id: int, data: TaskUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return task_service.update_task(db, user, task_id, data)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task_service.delete_task(db, user, task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
