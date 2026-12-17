from getpass import getpass

from app.core.security import hash_password
from app.database.database import SessionLocal
from app.models.user import User


def create_admin():
    db = SessionLocal()

    try:
        name = input("New Admin name: ").strip()
        email = input("New Admin email: ").strip().lower()
        password = getpass("New Admin password: ")
        confirm = getpass("Confirm password: ")

        if not name or not email:
            print("Name and email are required.")
            return

        if password != confirm:
            print("Passwords do not match.")
            return

        if len(password) < 8:
            print("Password must contain at least 8 characters.")
            return

        existing = db.query(User).filter(User.email == email).first()

        if existing:
            print("An account with this email already exists.")
            return

        admin = User(
            name=name,
            email=email,
            password=hash_password(password),
            role="admin",
            status="active",
            must_change_password=False,
            photo_data=None,
        )

        db.add(admin)
        db.commit()
        db.refresh(admin)

        print("Second Admin created successfully!")
        print(f"Admin ID: {admin.id}")
        print(f"Admin name: {admin.name}")
        print(f"Admin email: {admin.email}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()
