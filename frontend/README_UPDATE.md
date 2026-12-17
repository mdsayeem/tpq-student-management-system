# TPQ Darussalam Frontend Update

This is a complete frontend source folder reconstructed from the supplied `frontend_source.txt`, with an admin dashboard styled after the supplied screenshot, a landing page, and informational registration and password recovery routes.

## Test locally

```powershell
cd frontend
npm install
Set-Content .env.local 'VITE_API_BASE_URL=http://127.0.0.1:8000'
npm run dev
```

Backend should run separately with SQLite. Open `http://localhost:5173/` and sign in via `/login`.

## What is not implemented

- `/forgot-password` is a guidance page, **not** an email-reset form. A secure reset flow requires FastAPI endpoints, token storage, expiry, email delivery and rate limiting.
- `/register` is a guidance page, **not** public account creation. Self-registration needs backend request/approval endpoints and controlled student assignment.
- Class/group, worship practice, notification and academic-year functionality in the reference image are not supported by the supplied API, so no fake data or inactive controls were added.
- The dashboard shows real student, teacher, parent and active student counts from existing `/students` and `/users` APIs, not the screenshot's sample counts. The donut shows the actual active/inactive student ratio, not recording completion.
- User-uploaded binary assets and package-lock were not included in the text export. Existing backend, Neon and Render are unchanged.

Keep your existing Vercel `VITE_API_BASE_URL` setting for production. Do not commit `.env.local`, credentials or local databases.
