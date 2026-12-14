# TaskForge

Team project, task and bug-tracking platform. Users create projects, invite members, manage tasks, report and
triage bugs, and follow progress on a live dashboard.

The emphasis is on backend engineering: a layered FastAPI service, a relational PostgreSQL schema managed with
Alembic, JWT authentication, server-side role-based authorization, an automated test suite and a containerised setup.
The React frontend is deliberately small and functional.

## Features

- **Auth** – registration, login (JWT bearer), bcrypt password hashing, profile read/update, protected routes.
- **Roles** – `admin`, `project_manager`, `developer`, enforced on the backend (see the permission matrix).
- **Projects** – CRUD, status, owner, members (add/remove), per-project activity log.
- **Tasks** – CRUD, priority (low/medium/high/critical), status (open/in progress/in review/completed), due date,
  assignee; filtering by status, priority, project and assignee; title search; sorting by created/due date; pagination.
- **Issues / bugs** – report, severity, assign to a project member, status flow (open → in progress → resolved →
  closed); only *resolved* issues can be closed.
- **Dashboard** – totals, completed/pending tasks, open issues, "my tasks", recently updated tasks. Every number comes
  from SQL aggregate queries scoped to the projects the user can see.
- **Frontend** – login/registration, dashboard, projects, project details, tasks, issues, profile; loading, empty and
  error states; confirmation before destructive actions; responsive layout (sidebar collapses on mobile).

## Technology stack

| Layer | Tools |
|---|---|
| Backend | Python 3.11+, FastAPI, SQLAlchemy 2.0, Pydantic v2, Alembic, PyJWT, bcrypt |
| Database | PostgreSQL 16 |
| Frontend | React 18, Vite, React Router, plain CSS (4-colour palette) |
| Quality / DevOps | Pytest, Docker, Docker Compose, GitHub Actions, Swagger/OpenAPI |

All dependencies are pinned (`backend/requirements*.txt`, `frontend/package.json` + lockfile).

## Architecture

```
HTTP request
   │
   ▼
api/routes/*      thin handlers: parse + validate input (Pydantic), declare dependencies, shape the response
   │
   ▼
services/*        business rules, authorization checks, transactions, activity logging
   │
   ▼
models/* (SQLAlchemy ORM) ──► PostgreSQL (schema owned by Alembic migrations)
```

- `core/` – configuration (env-based, no hardcoded secrets), password/JWT helpers, auth dependencies
  (`get_current_user`, `require_roles`).
- `utils/exceptions.py` – domain exceptions (`NotFoundError`, `ForbiddenError`, ...) and **centralised handlers** that
  turn them – plus integrity errors and unexpected crashes – into consistent JSON (`{"detail": "..."}`).
- Services commit once per use case, so each operation (e.g. "remove member" = unassign tasks + unassign issues +
  delete membership + log activity) is a single atomic transaction. `get_db` rolls back on any error.
- **Resource hiding:** a project you are not a member of answers `404`, not `403`, so ids cannot be probed. Tasks and
  issues inherit the visibility of their project.

### Folder structure

```
TaskForge/
├── backend/
│   ├── app/
│   │   ├── main.py                 app factory, CORS, routers, health check
│   │   ├── seed.py                 idempotent demo data  (python -m app.seed)
│   │   ├── core/                   config, security, dependencies, logging
│   │   ├── database/               engine/session, declarative base
│   │   ├── models/                 user, project (+members), task, issue, activity, enums
│   │   ├── schemas/                Pydantic request/response models
│   │   ├── api/routes/             auth, users, projects, tasks, issues, dashboard
│   │   ├── services/               auth, user, project, task, issue, dashboard, activity
│   │   ├── utils/                  exceptions, pagination helpers
│   │   └── tests/                  pytest suite (57 tests)
│   ├── alembic/                    env.py + versions/0001_initial_schema.py
│   ├── Dockerfile, docker-entrypoint.sh, requirements*.txt, pytest.ini
├── frontend/
│   ├── src/ (api.js, auth.jsx, pages/, components/, styles.css)
│   ├── Dockerfile, nginx.conf, package.json, vite.config.js
├── docker-compose.yml
├── .env.example
├── .github/workflows/ci.yml
└── README.md
```

## Database schema

```
users ──< projects (owner_id, RESTRICT)
users ──< project_members >── projects         UNIQUE(project_id, user_id)
projects ──< tasks     (project_id CASCADE; assigned_to_id / created_by_id → users SET NULL)
projects ──< issues    (project_id CASCADE; reporter_id / assigned_to_id → users SET NULL)
projects ──< activity_logs (project_id CASCADE; user_id → users SET NULL)
```

| Table | Key columns |
|---|---|
| `users` | id, email (unique), full_name, hashed_password, role, is_active, timestamps |
| `projects` | id, name, description, status, owner_id, timestamps |
| `project_members` | id, project_id, user_id – unique pair (join table) |
| `tasks` | id, title, description, project_id, assigned_to_id, created_by_id, priority, status, due_date, timestamps |
| `issues` | id, title, description, project_id, reporter_id, assigned_to_id, severity, status, timestamps |
| `activity_logs` | id, project_id, user_id, entity_type, entity_id, action, message, created_at |

Indexes: unique `users.email`; single-column indexes on the foreign keys and on the filtered/sorted columns
(`status`, `priority`, `severity`, `due_date`, `title`, ...); composite `(project_id, status)` on tasks and issues;
`(project_id, created_at)` on activity logs. Roles/statuses are validated at the API boundary with enums and stored
as short strings (no JSON blobs for relational data).

## Permission matrix

| Action | Admin | Project Manager | Developer |
|---|---|---|---|
| Register themselves | – (seeded / promoted by an admin) | ✔ | ✔ |
| Create a project | ✔ | ✔ | ✘ |
| See projects, tasks, issues | all | member of | member of |
| Edit/delete project, manage members | ✔ | only if owner | ✘ |
| Create tasks / issues | ✔ (any project) | in projects they belong to | in projects they belong to |
| Edit a task / issue | ✔ | ✔ (as member) | only if creator/reporter or assignee |
| Delete a task / issue | ✔ | if project owner or creator | only if creator/reporter |
| Change a user's role | ✔ (not their own) | ✘ | ✘ |

Assignees must be members of the task's/issue's project. Removing a member unassigns their work in that project.

## API documentation

Interactive Swagger UI: **http://localhost:8000/docs** (ReDoc at `/redoc`, schema at `/openapi.json`).

All endpoints are under `/api`. Authenticate with `Authorization: Bearer <token>`.
`POST /api/auth/login` takes **form data** (`username` = email, `password`), the standard OAuth2 password flow, so the
"Authorize" button in Swagger works.

| Method & path | Description |
|---|---|
| `POST /auth/register` · `POST /auth/login` · `GET /auth/me` | Authentication |
| `GET /users/me` · `PATCH /users/me` | Own profile (name, password) |
| `GET /users?search=&limit=` | Active users (for pickers) |
| `PATCH /users/{id}/role` | Admin: change role |
| `GET /projects?search=&status=&page=&page_size=` · `POST /projects` | List / create |
| `GET·PATCH·DELETE /projects/{id}` | Detail (members, counts) / update / delete |
| `POST /projects/{id}/members` · `DELETE /projects/{id}/members/{user_id}` | Membership |
| `GET /projects/{id}/activity` | Activity log |
| `GET /tasks?status=&priority=&project_id=&assigned_to_id=&search=&sort_by=&order=&page=&page_size=` · `POST /tasks` | List / create. `sort_by`: `created_at`, `due_date`, `updated_at` |
| `GET·PATCH·DELETE /tasks/{id}` | Task detail / update / delete |
| `GET /issues?status=&severity=&project_id=&assigned_to_id=&search=&page=&page_size=` · `POST /issues` | List / report |
| `GET·PATCH·DELETE /issues/{id}` | Issue detail / update (incl. status) / delete |
| `GET /dashboard` | Aggregated statistics |
| `GET /health` | Liveness + DB check |

List endpoints return `{items, total, page, page_size, pages}`. Errors are `{"detail": "..."}` with `400` bad request,
`401` unauthenticated, `403` forbidden, `404` not found / not visible, `409` conflict, `422` validation failure.

## Running with Docker (recommended)

```bash
cp .env.example .env          # then edit: set POSTGRES_PASSWORD and a real SECRET_KEY
docker compose up --build
```

Migrations run automatically when the backend container starts (`alembic upgrade head`), and with
`SEED_DEMO_DATA=true` (the default in `.env.example`) the demo records are inserted on the first start only.
No other command is needed.

| Service | URL |
|---|---|
| Web app | http://localhost:3000 |
| API + Swagger | http://localhost:8000/docs |

If you change `POSTGRES_PASSWORD`, avoid characters that need URL-encoding (`@ : / ? #`) because it is embedded in the
database URL.

## Running locally (without Docker)

Backend (needs a running PostgreSQL):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp ../.env.example .env        # set DATABASE_URL (localhost) and SECRET_KEY
alembic upgrade head           # create the schema
python -m app.seed             # optional demo data
uvicorn app.main:app --reload  # http://localhost:8000/docs
```

Frontend:

```bash
cd frontend
npm install
npm run dev                    # http://localhost:5173  (proxies /api to localhost:8000)
npm run build                  # production build
```

## Environment configuration

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy URL (`postgresql+psycopg2://user:pass@host:5432/db`) | **required** |
| `SECRET_KEY` | JWT signing key, ≥ 32 chars | **required** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime | 60 |
| `CORS_ORIGINS` | Comma-separated allowed origins | `http://localhost:5173,http://localhost:3000` |
| `ENVIRONMENT` | `development` / `production` (production rejects the placeholder secret) | development |
| `LOG_LEVEL` | Python log level | INFO |
| `SEED_DEMO_DATA` | Docker entrypoint only: seed demo data when the DB is empty | false (true in `.env.example`) |
| `POSTGRES_USER/PASSWORD/DB` | Used by the `db` service and compose | from `.env` |

## Migrations

```bash
cd backend
alembic upgrade head                          # apply
alembic downgrade -1                          # roll back one revision
alembic revision --autogenerate -m "message"  # after changing models
alembic check                                 # fails if models and migrations have drifted
```

## Running tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest                                        # in-memory SQLite: fast, fully isolated per test
TEST_DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/taskforge_test pytest   # against PostgreSQL
```

57 tests cover registration, login, invalid credentials, protected endpoints, role-based authorization, project /
task / issue CRUD, filtering, sorting, pagination, input validation, cross-project access and dashboard aggregates.
Every test gets a freshly created schema. **Use a dedicated database for `TEST_DATABASE_URL`: the tables are dropped.**
CI runs the suite against a PostgreSQL service container.

## Demo credentials

Created by the seed (`SEED_DEMO_DATA=true`). Password for all accounts: **`Demo@12345`** – demo data only.

| Role | Email |
|---|---|
| Admin | `admin@taskforge.dev` |
| Project Manager | `manager@taskforge.dev` |
| Developer | `dev1@taskforge.dev` |
| Developer | `dev2@taskforge.dev` |

Seed data: 4 users, 3 projects (*Website Redesign*, *Mobile API v2*, *Internal Tooling*), 8 tasks and 4 issues in
a mix of statuses and priorities. `dev1`/`dev2` only see the projects they are members of; `admin@taskforge.dev`
sees all projects.

## Design system

The UI uses exactly four colours – Deep Teal `#1A4C59`, Warm Brown `#C18652`, Sand `#E9C5A2`, Warm Ivory `#FFFEED` –
plus opacity variants of them. Status and priority badges are told apart by fill style (solid / brown / sand /
outline) and always carry a text label, so meaning never depends on colour alone.
