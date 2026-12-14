 <div align="center">

# TaskForge

### Project & Issue Management Platform

**A Full-Stack Team Collaboration System Built with FastAPI, React, and PostgreSQL**

</div>

---

## Project Overview

Managing projects across multiple team members requires a structured way to organise tasks, track progress, assign responsibilities, and resolve issues.

**TaskForge** is a full-stack project and task management platform designed to simplify team collaboration through centralised project management, task assignment, and issue tracking.

The platform provides role-based access control, project-level permissions, and RESTful APIs to manage the complete workflow — from user registration and project creation to task execution and issue resolution.

Built with a modular backend architecture, TaskForge separates API routing, business logic, database operations, and request validation to maintain a scalable and maintainable codebase.

---

## Key Features

- **User Authentication:** Secure registration and login using JWT-based authentication.
- **Role-Based Access Control:** Separate permissions for Admins, Project Managers, and Developers.
- **Project Management:** Create and manage projects with controlled team membership.
- **Task Management:** Create, assign, update, and track tasks across projects.
- **Issue Tracking:** Report, prioritise, resolve, and close project-related issues.
- **Project-Level Validation:** Ensure task assignments are restricted to members of the corresponding project.
- **Dashboard:** Centralised overview of project activity, tasks, and issues.
- **Database Migrations:** Version-controlled database schema management using Alembic.
- **Automated Testing:** Backend test coverage using Pytest.
- **Containerisation:** Run the frontend, backend, and database together using Docker Compose.

---

## System Architecture

TaskForge follows a modular full-stack architecture with clearly separated frontend, backend, and database layers.

<p align="center">
  

  <img width="612" height="514" alt="image" src="https://github.com/user-attachments/assets/bb331415-0d6b-4e22-893a-ddbe43fdebb2" />
</p>

### Architecture Components

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | React, JavaScript | User interface and interactions |
| API Layer | FastAPI | REST API endpoints and request handling |
| Business Logic | Python Services | Application rules and workflow processing |
| ORM | SQLAlchemy | Database interactions |
| Database | PostgreSQL | Persistent application data |
| Authentication | JWT, OAuth2 | Authentication and access control |
| Migrations | Alembic | Database schema versioning |
| Testing | Pytest | Automated backend testing |
| Deployment | Docker, Docker Compose | Containerised application execution |

---

## Application Modules

### 1. Authentication & User Management

- User registration and login.
- Password hashing and verification.
- JWT access token generation.
- Protected API endpoints.
- Role-based access permissions.

### 2. Project Management

- Create and manage projects.
- Add team members to projects.
- Control project visibility based on membership.
- Restrict project creation based on user roles.

### 3. Task Management

- Create and update project tasks.
- Assign tasks to eligible project members.
- Manage task priorities and statuses.
- Track task progress through the project lifecycle.

### 4. Issue Tracking

- Create project-related issues.
- Assign issue priorities.
- Track issue resolution.
- Enforce issue lifecycle transitions.

### 5. Dashboard & Activity Tracking

- View project and task summaries.
- Monitor issue activity.
- Maintain activity records for application operations.

---

## Role-Based Access Control

TaskForge implements three application roles with different levels of access.

| Feature | Admin | Project Manager | Developer |
|---|---|---|---|
| Manage users | Yes | Restricted | No |
| Create projects | Yes | Yes | No |
| Access projects | All |
