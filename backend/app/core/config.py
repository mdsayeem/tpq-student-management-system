import os

from dotenv import load_dotenv


load_dotenv()


SECRET_KEY = os.getenv("SECRET_KEY")

ALGORITHM = os.getenv(
    "ALGORITHM",
    "HS256"
)

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv(
        "ACCESS_TOKEN_EXPIRE_MINUTES",
        "60"
    )
)


cors_origins_value = os.getenv(
    "CORS_ORIGINS",
    (
        "http://localhost:5173,"
        "http://127.0.0.1:5173"
    )
)


CORS_ORIGINS = [
    origin.strip()
    for origin in cors_origins_value.split(",")
    if origin.strip()
]


if not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY is missing. "
        "Add SECRET_KEY to the backend .env file."
    )
