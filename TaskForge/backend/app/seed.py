"""Idempotent demo data. Run with:  python -m app.seed"""
import logging
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database.connection import SessionLocal
from app.models.issue import Issue
from app.models.project import Project, ProjectMember
from app.models.task import Task
from app.models.user import User
from app.services.activity_service import log_activity

logger = logging.getLogger(__name__)

DEMO_PASSWORD = "Demo@12345"  # demo accounts only - documented in the README

DEMO_USERS = [
    ("admin@taskforge.dev", "Alice Admin", "admin"),
    ("manager@taskforge.dev", "Marcus Manager", "project_manager"),
    ("dev1@taskforge.dev", "Priya Developer", "developer"),
    ("dev2@taskforge.dev", "Diego Developer", "developer"),
]


def seed(db: Session) -> bool:
    if db.execute(select(func.count(User.id))).scalar_one() > 0:
        logger.info("Database already contains users - skipping demo seed")
        return False

    users = {}
    for email, name, role in DEMO_USERS:
        u = User(email=email, full_name=name, hashed_password=hash_password(DEMO_PASSWORD), role=role)
        db.add(u)
        users[email] = u
    db.flush()
    admin, manager = users["admin@taskforge.dev"], users["manager@taskforge.dev"]
    dev1, dev2 = users["dev1@taskforge.dev"], users["dev2@taskforge.dev"]
    today = date.today()

    def make_project(name, description, owner, members, status="active"):
        p = Project(name=name, description=description, owner_id=owner.id, status=status)
        for m in {owner.id, *[x.id for x in members]}:
            p.memberships.append(ProjectMember(user_id=m))
        db.add(p)
        db.flush()
        log_activity(db, project_id=p.id, user_id=owner.id, entity_type="project", entity_id=p.id,
                     action="created", message=f"{owner.full_name} created project '{name}'")
        return p

    web = make_project("Website Redesign", "Refresh the marketing site and improve performance.", manager, [dev1, dev2])
    api = make_project("Mobile API v2", "Versioned REST API for the mobile apps.", manager, [dev1])
    make_project("Internal Tooling", "Admin-only utilities and scripts.", admin, [manager], status="on_hold")

    tasks = [
        (web, "Design new landing page", "Wireframes and final layout.", dev1, "high", "in_progress", 5),
        (web, "Optimise image loading", "Lazy-load and compress hero images.", dev2, "medium", "open", 10),
        (web, "Set up analytics", "Privacy-friendly page analytics.", dev2, "low", "completed", -2),
        (web, "Accessibility audit", "Check contrast and keyboard navigation.", dev1, "critical", "in_review", 2),
        (api, "Define OpenAPI contract", "Agree endpoints with the mobile team.", dev1, "high", "completed", -5),
        (api, "Implement auth endpoints", "Login, refresh and logout.", dev1, "critical", "in_progress", 7),
        (api, "Rate limiting", "Protect public endpoints.", None, "medium", "open", 14),
        (api, "Write integration tests", "Cover the happy path and failures.", dev1, "medium", "open", None),
    ]
    for project, title, desc, assignee, prio, status, due in tasks:
        db.add(Task(title=title, description=desc, project_id=project.id, assigned_to_id=assignee.id if assignee else None,
                    created_by_id=manager.id, priority=prio, status=status,
                    due_date=today + timedelta(days=due) if due is not None else None))

    issues = [
        (web, "Hero image overflows on small phones", "Layout breaks under 360px width.", dev1, dev2, "medium", "open"),
        (web, "Contact form sends duplicate emails", "Double submit on slow connections.", dev2, dev2, "high", "in_progress"),
        (api, "500 error when token is expired", "Should return 401 with a clear message.", dev1, dev1, "critical", "open"),
        (api, "Typo in error message", "'Unathorized' in the login response.", dev1, dev1, "low", "resolved"),
    ]
    for project, title, desc, reporter, assignee, sev, status in issues:
        db.add(Issue(title=title, description=desc, project_id=project.id, reporter_id=reporter.id,
                     assigned_to_id=assignee.id, severity=sev, status=status))
    db.commit()
    logger.info("Demo data created (4 users, 3 projects, %d tasks, %d issues)", len(tasks), len(issues))
    return True


if __name__ == "__main__":
    from app.core.config import get_settings
    from app.core.logging import configure_logging

    configure_logging(get_settings().log_level)
    with SessionLocal() as session:
        seed(session)
