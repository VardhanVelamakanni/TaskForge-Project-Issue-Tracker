from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.models.enums import IssueSeverity, IssueStatus
from app.models.user import User
from app.schemas.common import Page
from app.schemas.issue import IssueCreate, IssueRead, IssueUpdate
from app.services import issue_service
from app.utils.pagination import total_pages

router = APIRouter(prefix="/issues", tags=["Issues"])


@router.post("", response_model=IssueRead, status_code=status.HTTP_201_CREATED)
def create_issue(data: IssueCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return issue_service.create_issue(db, user, data)


@router.get("", response_model=Page[IssueRead])
def list_issues(
    status_filter: IssueStatus | None = Query(None, alias="status"),
    severity: IssueSeverity | None = None,
    project_id: int | None = None,
    assigned_to_id: int | None = None,
    search: str | None = Query(None, max_length=100),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    items, total = issue_service.list_issues(
        db, user,
        status=status_filter.value if status_filter else None,
        severity=severity.value if severity else None,
        project_id=project_id, assigned_to_id=assigned_to_id, search=search,
        page=page, page_size=page_size,
    )
    return Page[IssueRead](items=items, total=total, page=page, page_size=page_size, pages=total_pages(total, page_size))


@router.get("/{issue_id}", response_model=IssueRead)
def get_issue(issue_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return issue_service.get_issue(db, user, issue_id)


@router.patch("/{issue_id}", response_model=IssueRead)
def update_issue(issue_id: int, data: IssueUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return issue_service.update_issue(db, user, issue_id, data)


@router.delete("/{issue_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_issue(issue_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    issue_service.delete_issue(db, user, issue_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
