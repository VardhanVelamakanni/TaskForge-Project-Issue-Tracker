from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import TaskPriority, TaskStatus
from app.schemas.user import UserBrief


def _no_blank(v: str | None) -> str | None:
    if v is not None and not v.strip():
        raise ValueError("Title must not be blank")
    return v.strip() if v else v


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    project_id: int
    assigned_to_id: int | None = None
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.OPEN
    due_date: date | None = None

    _title = field_validator("title")(_no_blank)


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    assigned_to_id: int | None = None
    priority: TaskPriority | None = None
    status: TaskStatus | None = None
    due_date: date | None = None

    _title = field_validator("title")(_no_blank)


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    project_id: int
    project_name: str | None = None
    assigned_to_id: int | None
    assignee: UserBrief | None = None
    created_by_id: int | None
    priority: TaskPriority
    status: TaskStatus
    due_date: date | None
    created_at: datetime
    updated_at: datetime


TaskSortField = Literal["created_at", "due_date", "updated_at"]
SortOrder = Literal["asc", "desc"]
