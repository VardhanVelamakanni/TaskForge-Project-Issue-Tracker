from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_roles
from app.database.connection import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.user import RoleUpdate, UserBrief, UserRead, UserUpdate
from app.services import user_service

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserRead)
def get_profile(user: User = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserRead)
def update_profile(data: UserUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return user_service.update_profile(db, user, data)


@router.get("", response_model=list[UserBrief])
def list_users(
    search: str | None = Query(None, max_length=100),
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Active users, used to pick assignees and project members."""
    return user_service.list_users(db, search, limit)


@router.patch("/{user_id}/role", response_model=UserRead)
def change_role(
    user_id: int,
    data: RoleUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
):
    return user_service.change_role(db, admin, user_id, data.role)
