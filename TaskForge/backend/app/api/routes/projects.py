from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_roles
from app.database.connection import get_db
from app.models.enums import ProjectStatus, UserRole
from app.models.user import User
from app.schemas.common import Page
from app.schemas.project import ActivityRead, MemberAdd, ProjectCreate, ProjectDetail, ProjectRead, ProjectUpdate
from app.services import activity_service, project_service
from app.utils.pagination import total_pages

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post("", response_model=ProjectDetail, status_code=status.HTTP_201_CREATED)
def create_project(
    data: ProjectCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.ADMIN, UserRole.PROJECT_MANAGER)),
):
    return project_service.create_project(db, user, data)


@router.get("", response_model=Page[ProjectRead])
def list_projects(
    search: str | None = Query(None, max_length=100),
    status_filter: ProjectStatus | None = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    items, total = project_service.list_projects(
        db, user, search, status_filter.value if status_filter else None, page, page_size
    )
    return Page[ProjectRead](items=items, total=total, page=page, page_size=page_size, pages=total_pages(total, page_size))


@router.get("/{project_id}", response_model=ProjectDetail)
def get_project(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return project_service.get_project_detail(db, user, project_id)


@router.patch("/{project_id}", response_model=ProjectDetail)
def update_project(
    project_id: int, data: ProjectUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return project_service.update_project(db, user, project_id, data)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project_service.delete_project(db, user, project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{project_id}/members", response_model=ProjectDetail, status_code=status.HTTP_201_CREATED)
def add_member(project_id: int, data: MemberAdd, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return project_service.add_member(db, user, project_id, data.user_id)


@router.delete("/{project_id}/members/{member_id}", response_model=ProjectDetail)
def remove_member(project_id: int, member_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return project_service.remove_member(db, user, project_id, member_id)


@router.get("/{project_id}/activity", response_model=Page[ActivityRead])
def project_activity(
    project_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project_service.get_accessible_project(db, user, project_id)
    items, total, pages = activity_service.list_project_activity(db, project_id, page, page_size)
    return Page[ActivityRead](items=items, total=total, page=page, page_size=page_size, pages=pages)
