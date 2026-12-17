from app.models.account_request import RegistrationRequest, PasswordResetToken
from logging.config import fileConfig

from alembic import context

from app.database.database import Base
from app.database.database import DATABASE_URL
from app.database.database import engine

from app.models.attendance import Attendance
from app.models.iqra_progress import IqraProgress
from app.models.memorization import Memorization
from app.models.quran_progress import QuranProgress
from app.models.student import Student
from app.models.teacher_note import TeacherNote
from app.models.user import User


config = context.config


if config.config_file_name is not None:
    fileConfig(
        config.config_file_name
    )


target_metadata = Base.metadata


def is_sqlite_database() -> bool:
    """
    Return True when the configured database
    is SQLite.
    """

    return DATABASE_URL.startswith("sqlite")


def run_migrations_offline() -> None:
    """
    Run migrations without opening a database
    connection.
    """

    context.configure(
        url=DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={
            "paramstyle": "named"
        },
        compare_type=True,
        render_as_batch=is_sqlite_database()
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Run migrations using the application's
    SQLAlchemy engine.
    """

    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            render_as_batch=(
                connection.dialect.name == "sqlite"
            )
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
