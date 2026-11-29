from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from database import get_db
from models import Conductor
from auth import (
    verify_password,
    create_access_token,
    get_secret_key
)

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


class LoginRequest(BaseModel):
    employee_id: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=128)


@router.post("/login")
def conductor_login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    try:
        get_secret_key()
    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="Authentication key not configured"
        )

    conductor = db.query(Conductor).filter(
        Conductor.employee_id == request.employee_id
    ).first()

    if not conductor or not verify_password(
        request.password,
        conductor.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid employee ID or password"
        )

    if not conductor.is_authorized:
        raise HTTPException(
            status_code=403,
            detail="Conductor is not authorized"
        )

    token = create_access_token(conductor.id)

    return {
        "message": "Login successful",
        "access_token": token,
        "token_type": "bearer",
        "conductor": {
            "id": conductor.id,
            "name": conductor.name,
            "employee_id": conductor.employee_id
        }
    }