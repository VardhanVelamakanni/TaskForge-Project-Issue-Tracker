from pydantic import BaseModel

from app.schemas.task import TaskRead


class DashboardStats(BaseModel):
    total_projects: int
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    open_issues: int
    my_tasks_count: int
    tasks_by_status: dict[str, int]
    issues_by_severity: dict[str, int]
    my_tasks: list[TaskRead]
    recent_tasks: list[TaskRead]
