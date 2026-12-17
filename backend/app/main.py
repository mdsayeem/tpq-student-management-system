from app.api.routes.account_access import router as account_access_router
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.attendance import router as attendance_router
from app.api.routes.auth import router as auth_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.iqra_progress import router as iqra_progress_router
from app.api.routes.memorization import router as memorization_router
from app.api.routes.quran_progress import router as quran_progress_router
from app.api.routes.student import router as student_router
from app.api.routes.teacher_note import router as teacher_note_router
from app.api.routes.user import router as user_router
from app.core.config import CORS_ORIGINS


app = FastAPI(
    title="TPQ Student Management System",
    description=(
        "Backend API for managing students, users, "
        "attendance, learning progress, memorization, "
        "teacher notes, authentication, and dashboards "
        "at TPQ Darussalam."
    ),
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS"
    ],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "Accept"
    ]
)


app.include_router(auth_router)
app.include_router(account_access_router)
app.include_router(user_router)
app.include_router(student_router)
app.include_router(attendance_router)
app.include_router(iqra_progress_router)
app.include_router(quran_progress_router)
app.include_router(memorization_router)
app.include_router(teacher_note_router)
app.include_router(dashboard_router)


@app.get(
    "/",
    tags=["Home"]
)
def home():
    return {
        "message": (
            "Welcome to TPQ Student Management System"
        )
    }


@app.get(
    "/health",
    tags=["Health"]
)
def health_check():
    return {
        "status": "healthy"
    }
