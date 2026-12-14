from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.user import UserUpdate
from app.utils.exceptions import BadRequestError, ForbiddenError, NotFoundError
from app.utils.pagination import escape_like


def list_users(db: Session, search: str | None, limit: int) -> list[User]:
    stmt = select(User).where(User.is_active.is_(True)).order_by(User.full_name, User.id).limit(limit)
    if search:
        like = f"%{escape_like(search.lower())}%"
        stmt = stmt.where(or_(User.full_name.ilike(like, escape="\\"), User.email.ilike(like, escape="\\")))
    return list(db.execute(stmt).scalars().all())


def update_profile(db: Session, user: User, data: UserUpdate) -> User:
    updates = data.model_dump(exclude_unset=True)
    if "full_name" in updates:
        if updates["full_name"] is None or not updates["full_name"].strip():
            raise BadRequestError("Full name must not be blank")
        user.full_name = updates["full_name"].strip()
    if updates.get("password"):
        user.hashed_password = hash_password(updates["password"])
    db.commit()
    db.refresh(user)
    return user


def change_role(db: Session, actor: User, user_id: int, role: UserRole) -> User:
    if actor.id == user_id:
        raise ForbiddenError("You cannot change your own role")
    target = db.get(User, user_id)
    if target is None:
        raise NotFoundError("User not found")
    target.role = role.value
    db.commit()
    db.refresh(target)
    return target
