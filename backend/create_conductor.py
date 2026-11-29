from getpass import getpass

from database import SessionLocal
from models import Conductor
from auth import hash_password


def create_conductor():
    name = input("Conductor name: ").strip()
    employee_id = input("Employee ID: ").strip()
    password = getpass("Password: ")
    confirm_password = getpass("Confirm password: ")

    if not name or not employee_id:
        print("Name and employee ID are required.")
        return

    if len(password) < 12 or len(password) > 128:
        print("Password must be 12-128 characters.")
        return

    if password != confirm_password:
        print("Passwords do not match.")
        return

    db = SessionLocal()

    try:
        existing = db.query(Conductor).filter(
            Conductor.employee_id == employee_id
        ).first()

        if existing:
            print("Employee ID already exists.")
            return

        conductor = Conductor(
            name=name,
            employee_id=employee_id,
            password_hash=hash_password(password),
            is_authorized=True
        )

        db.add(conductor)
        db.commit()

        print("Conductor account created successfully.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    create_conductor()