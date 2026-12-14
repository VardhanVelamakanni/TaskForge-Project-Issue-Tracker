import logging

from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.routes import auth, dashboard, issues, projects, tasks, users
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.connection import get_db
from app.utils.exceptions import register_exception_handlers

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(
        title=f"{settings.app_name} API",
        description="Team task and issue management platform.",
        version="1.0.0",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)

    api = APIRouter(prefix="/api")
    for module in (auth, users, projects, tasks, issues, dashboard):
        api.include_router(module.router)

    @api.get("/health", tags=["Health"])
    def health(db: Session = Depends(get_db)):
        db.execute(text("SELECT 1"))
        return {"status": "ok"}

    app.include_router(api)
    logger.info("%s API started (environment=%s)", settings.app_name, settings.environment)
    return app


app = create_app()
