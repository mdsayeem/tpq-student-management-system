TPQ Student Management System - Complete Frontend Source

INSTALLATION
1. Keep frontend/.env with:
   VITE_API_BASE_URL=http://127.0.0.1:8000
2. Delete or rename the existing frontend/src folder.
3. Copy this ZIP's src folder into frontend/.
4. From frontend run:
   npm install axios react-router-dom
   npm run dev
5. Keep FastAPI running at http://127.0.0.1:8000.

INCLUDED
- JWT login, session restore, logout, protected role routes
- Admin overview, create/list users, create/edit/activate/deactivate students
- Teacher assigned students and forms for attendance, Iqra, Quran, memorization, notes
- Parent dashboard with attendance summary, latest progress, and parent-visible notes

NOTES
- Student creation requires at least one teacher and one parent account.
- Backend role permissions remain the source of truth.
- Existing backend data is shown automatically after login.
