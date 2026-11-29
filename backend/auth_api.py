import jwt

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from database import get_db
from models import Conductor

from auth import (
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    get_secret_key,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    REFRESH_TOKEN_EXPIRE_HOURS
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


class LoginRequest(BaseModel):
    employee_id: str = Field(
        min_length=1,
        max_length=100
    )

    password: str = Field(
        min_length=1,
        max_length=128
    )


class RefreshRequest(BaseModel):
    refresh_token: str = Field(
        min_length=1,
        max_length=4096
    )


def check_auth_configuration():
    try:
        get_secret_key()

    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="Authentication key not configured"
        )


@router.post("/login")
def conductor_login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    check_auth_configuration()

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

    return {
        "message": "Login successful",
        "access_token": create_access_token(
            conductor.id
        ),
        "refresh_token": create_refresh_token(
            conductor.id
        ),
        "token_type": "bearer",
        "expires_in": (
            ACCESS_TOKEN_EXPIRE_MINUTES * 60
        ),
        "refresh_expires_in": (
            REFRESH_TOKEN_EXPIRE_HOURS * 3600
        ),
        "conductor": {
            "id": conductor.id,
            "name": conductor.name,
            "employee_id": conductor.employee_id
        }
    }


@router.post("/refresh")
def refresh_authentication(
    request: RefreshRequest,
    db: Session = Depends(get_db)
):
    check_auth_configuration()

    try:
        payload = decode_refresh_token(
            request.refresh_token
        )

        conductor_id = int(payload["sub"])

    except (
        jwt.InvalidTokenError,
        ValueError,
        TypeError,
        KeyError
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token"
        )

    conductor = db.get(
        Conductor,
        conductor_id
    )

    if not conductor:
        raise HTTPException(
            status_code=401,
            detail="Conductor not found"
        )

    if not conductor.is_authorized:
        raise HTTPException(
            status_code=403,
            detail="Conductor is not authorized"
        )

    return {
        "message": "Authentication renewed",
        "access_token": create_access_token(
            conductor.id
        ),
        "token_type": "bearer",
        "expires_in": (
            ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
    }