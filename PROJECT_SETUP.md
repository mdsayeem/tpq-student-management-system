# TPQ Student Management System

A full-stack application for managing TPQ students, users, attendance, Iqra progress, Quran progress, memorization, teacher notes, and parent dashboards.

## Technology Stack

### Backend

- Python and FastAPI
- SQLAlchemy
- Alembic migrations
- JWT authentication
- Pytest
- SQLite for local development

### Frontend

- React
- Vite
- React Router
- Axios

## User Roles

- **Admin:** manages users, students, assignments, and student status
- **Teacher:** manages attendance, learning progress, memorization, and notes for assigned students
- **Parent:** views assigned children, attendance summaries, learning progress, memorization, and parent-visible notes

---

# 1. Prerequisites

Install the following before starting:

- Git
- Python
- Node.js and npm
- Visual Studio Code, optional but recommended

Check the installations:

```powershell
git --version
python --version
node --version
npm --version
```

Use a Node.js version supported by the installed Vite version.

---

# 2. Clone the Repository

Open PowerShell and run:

```powershell
git clone https://github.com/mdsayeem/tpq-student-management-system.git
cd tpq-student-management-system
```

Replace `YOUR_USERNAME` with the repository owner's GitHub username.

The project should contain:

```text
tpq-student-management-system/
├── backend/
└── frontend/
```

---

# 3. Choose the Database Setup

There are two options.

## Option A: Use the shared database with existing data

Use this option to get the same users, students, attendance, progress, and notes as the project owner.

1. Obtain `tpq_shared_copy.db` privately from the project owner.
2. Copy it into the `backend` folder.
3. Rename it to `tpq.db`.

From the project root:

```powershell
Move-Item path\to\tpq_shared_copy.db backend\tpq.db
```

Verify:

```powershell
Test-Path backend\tpq.db
```

Expected result:

```text
True
```

> Do not commit or push `tpq.db`. It may contain user, student, attendance, progress, and note data.

## Option B: Create a fresh empty database

Use this option if existing data is not needed.

After completing the backend setup, run:

```powershell
python -m alembic upgrade head
```

This creates all database tables, but no users or students. An initial administrator account must be created separately before admin-only operations can be used.

---

# 4. Backend Setup

Enter the backend folder:

```powershell
cd backend
```

## Create a virtual environment

```powershell
python -m venv venv
```

Activate it on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

The terminal prompt should now begin with:

```text
(venv)
```

## Install backend dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Create the backend environment file

Copy the example file:

```powershell
Copy-Item .env.example .env
```

Open `backend/.env` and use:

```env
SECRET_KEY=replace-with-a-long-random-secret
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
DATABASE_URL=sqlite:///./tpq.db
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Generate a secure JWT secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Copy the generated value into `SECRET_KEY`.

> Never commit or share the real `.env` file. Never place database passwords or JWT secrets in source code.

## Confirm the active database

```powershell
python -c "from app.database.database import engine; print(engine.url)"
```

Expected for local SQLite:

```text
sqlite:///./tpq.db
```

## Check Alembic migration status

When using the shared database:

```powershell
python -m alembic current
```

Expected output should include:

```text
(head)
```

For a fresh database, apply migrations:

```powershell
python -m alembic upgrade head
```

## Run backend tests

```powershell
python -m pytest
```

All tests should pass before starting the application.

## Start FastAPI

```powershell
uvicorn app.main:app --reload
```

Keep this terminal running.

Backend endpoints:

```text
API:     http://127.0.0.1:8000
Health:  http://127.0.0.1:8000/health
Swagger: http://127.0.0.1:8000/docs
```

The health endpoint should return:

```json
{
  "status": "healthy"
}
```

---

# 5. Frontend Setup

Open a second PowerShell terminal and enter the frontend folder:

```powershell
cd path\to\tpq-student-management-system\frontend
```

## Install frontend dependencies

If `package-lock.json` is present, use:

```powershell
npm ci
```

If `npm ci` reports that `package.json` and `package-lock.json` are not synchronized, use:

```powershell
npm install
```

## Create the frontend environment file

```powershell
Copy-Item .env.example .env
```

Confirm `frontend/.env` contains:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

## Test the frontend build

```powershell
npm run build
```

## Start Vite

```powershell
npm run dev
```

Keep this terminal running and open:

```text
http://localhost:5173
```

---

# 6. Sign In

When using the shared database, use an account provided privately by the project owner.

Example development administrator credentials, only if they exist in the shared database:

```text
Email: admin@tpq.com
Password: admin123
```

Change shared development passwords before using the system with real or sensitive data.

After login, users are redirected according to role:

```text
Admin   -> /admin
Teacher -> /teacher
Parent  -> /parent
```

---

# 7. Recommended End-to-End Verification

## Admin verification

1. Sign in as an administrator.
2. Create one teacher account.
3. Create one parent account.
4. Create a student.
5. Assign the teacher and parent.
6. Edit the student.
7. Deactivate and reactivate the student.

## Teacher verification

1. Sign in as the assigned teacher.
2. Confirm only assigned students appear.
3. Record attendance.
4. Add Iqra progress.
5. Add Quran progress.
6. Add memorization progress.
7. Add one `parent_visible` note.
8. Add one `internal` note.

## Parent verification

1. Sign in as the assigned parent.
2. Confirm only assigned children appear.
3. Confirm attendance and progress are visible.
4. Confirm the parent-visible note appears.
5. Confirm the internal note does not appear.

---

# 8. Daily Startup

## Backend terminal

```powershell
cd path\to\tpq-student-management-system\backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

## Frontend terminal

```powershell
cd path\to\tpq-student-management-system\frontend
npm run dev
```

Open:

```text
Frontend: http://localhost:5173
Swagger:  http://127.0.0.1:8000/docs
```

---

# 9. Getting Code Updates

Pull the latest source code:

```powershell
git pull
```

If backend dependencies changed:

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If database models or migrations changed:

```powershell
python -m alembic upgrade head
```

If frontend dependencies changed:

```powershell
cd ..\frontend
npm install
```

---

# 10. Source Code vs Application Data

GitHub synchronizes source code, not local SQLite data.

```text
Source code changes -> shared through GitHub
Local application data -> stored in backend/tpq.db
```

If two developers each have a local `tpq.db`, their data changes do not automatically synchronize.

To share live data between multiple computers, configure both backends to use the same hosted PostgreSQL database. Keep the PostgreSQL connection string in each developer's private `backend/.env`, never in GitHub.

---

# 11. Troubleshooting

## Backend cannot find a module

Confirm the virtual environment is active and reinstall dependencies:

```powershell
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Login fails for every account

Confirm:

- `backend/tpq.db` is the intended shared database
- `DATABASE_URL=sqlite:///./tpq.db`
- FastAPI was restarted after changing `.env`
- The account exists in the database

## Frontend reports a network or CORS error

Confirm both servers are running:

```text
Frontend: http://localhost:5173
Backend:  http://127.0.0.1:8000
```

Confirm backend `.env` contains:

```env
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Restart FastAPI after changing CORS settings.

## Frontend cannot connect to the backend

Confirm frontend `.env` contains:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Restart Vite after changing `.env`:

```powershell
Ctrl + C
npm run dev
```

## Alembic reports that a table already exists

If using the shared database, do not recreate its schema. First check:

```powershell
python -m alembic current
```

The shared database should already be stamped at `head`.

## Port already in use

Stop the existing server or start Vite on another port:

```powershell
npm run dev -- --port 5174
```

If using port `5174`, add it to backend CORS settings:

```env
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174
```

---

# 12. Security Notes

Never commit or share publicly:

```text
backend/.env
frontend/.env
backend/tpq.db
Database passwords
JWT secret keys
Real student or family information
```

Before making the repository public:

- Remove development credentials from documentation
- Use synthetic demonstration data
- Rotate any previously exposed passwords or keys
- Review the entire Git history for secrets
- Confirm `.gitignore` excludes environment files and databases
