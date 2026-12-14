import os

# Must be set before the application modules are imported.
# Tests run on in-memory SQLite by default; set TEST_DATABASE_URL to run them against PostgreSQL.
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "sqlite://")
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["SECRET_KEY"] = "test-only-secret-key-that-is-long-enough-123456"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.core.security import create_access_token, hash_password  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.connection import build_engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
import app.models as _models  # noqa: E402,F401
from app.models.user import User  # noqa: E402

TEST_PASSWORD = "Passw0rd!"


@pytest.fixture()
def db_session():
    """Fresh in-memory database for every test (full isolation)."""
    engine = build_engine(TEST_DATABASE_URL)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        except Exception:
            db_session.rollback()
            raise

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def make_user(db_session):
    counter = {"n": 0}

    def _make(role="developer", name=None, email=None, active=True):
        counter["n"] += 1
        user = User(
            email=email or f"user{counter['n']}@example.com",
            full_name=name or f"User {counter['n']}",
            hashed_password=hash_password(TEST_PASSWORD),
            role=role,
            is_active=active,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user

    return _make


def auth(user) -> dict:
    return {"Authorization": f"Bearer {create_access_token(user.id, user.role)}"}


@pytest.fixture()
def admin(make_user):
    return make_user("admin", "Alice Admin")


@pytest.fixture()
def manager(make_user):
    return make_user("project_manager", "Mia Manager")


@pytest.fixture()
def dev(make_user):
    return make_user("developer", "Dan Dev")


@pytest.fixture()
def project(client, manager, dev):
    """A project owned by `manager` with `dev` as a member."""
    r = client.post("/api/projects", json={"name": "Apollo", "description": "Main project"}, headers=auth(manager))
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    r = client.post(f"/api/projects/{pid}/members", json={"user_id": dev.id}, headers=auth(manager))
    assert r.status_code == 201, r.text
    return r.json()
