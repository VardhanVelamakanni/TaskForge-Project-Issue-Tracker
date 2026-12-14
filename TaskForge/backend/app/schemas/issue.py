from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import IssueSeverity, IssueStatus
from app.schemas.user import UserBrief


def _no_blank(v: str | None) -> str | None:
    if v is not None and not v.strip():
        raise ValueError("Title must not be blank")
    return v.strip() if v else v


class IssueCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    project_id: int
    assigned_to_id: int | None = None
    severity: IssueSeverity = IssueSeverity.MEDIUM

    _title = field_validator("title")(_no_blank)


class IssueUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    assigned_to_id: int | None = None
    severity: IssueSeverity | None = None
    status: IssueStatus | None = None

    _title = field_validator("title")(_no_blank)


class IssueRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    project_id: int
    project_name: str | None = None
    reporter_id: int | None
    reporter: UserBrief | None = None
    assigned_to_id: int | None
    assignee: UserBrief | None = None
    severity: IssueSeverity
    status: IssueStatus
    created_at: datetime
    updated_at: datetime
