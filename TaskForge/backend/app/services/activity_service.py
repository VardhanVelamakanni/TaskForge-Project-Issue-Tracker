from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.activity import ActivityLog
from app.utils.pagination import count_rows, total_pages


def log_activity(
    db: Session, *, project_id: int, user_id: int | None, entity_type: str, entity_id: int | None, action: str, message: str
) -> None:
    """Adds an activity row to the current transaction (the caller commits)."""
    db.add(
        ActivityLog(
            project_id=project_id,
            user_id=user_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            message=message[:300],
        )
    )


def list_project_activity(db: Session, project_id: int, page: int, page_size: int):
    stmt = (
        select(ActivityLog)
        .where(ActivityLog.project_id == project_id)
        .options(joinedload(ActivityLog.user))
        .order_by(ActivityLog.created_at.desc(), ActivityLog.id.desc())
    )
    total = count_rows(db, stmt)
    items = db.execute(stmt.limit(page_size).offset((page - 1) * page_size)).scalars().all()
    return items, total, total_pages(total, page_size)
