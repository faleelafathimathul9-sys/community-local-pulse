import os
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash
from dotenv import load_dotenv

load_dotenv()

password_hasher = PasswordHash.recommended()

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
REFRESH_TOKEN_EXPIRE_HOURS = 24


def get_secret_key():
    secret = os.getenv("JWT_SECRET_KEY")

    if not secret or len(secret) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY is missing or too short"
        )

    return secret


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    return password_hasher.verify(
        plain_password,
        hashed_password
    )


def create_access_token(conductor_id: int) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(conductor_id),
        "iat": now,
        "exp": now + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        ),
        "token_type": "access"
    }

    return jwt.encode(
        payload,
        get_secret_key(),
        algorithm=ALGORITHM
    )


def create_refresh_token(conductor_id: int) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(conductor_id),
        "iat": now,
        "exp": now + timedelta(
            hours=REFRESH_TOKEN_EXPIRE_HOURS
        ),
        "token_type": "refresh"
    }

    return jwt.encode(
        payload,
        get_secret_key(),
        algorithm=ALGORITHM
    )


def decode_access_token(token: str) -> dict:
    payload = jwt.decode(
        token,
        get_secret_key(),
        algorithms=[ALGORITHM],
        options={
            "require": [
                "sub", "iat", "exp", "token_type"
            ]
        }
    )

    if payload.get("token_type") != "access":
        raise jwt.InvalidTokenError(
            "Invalid access token type"
        )

    return payload


def decode_refresh_token(token: str) -> dict:
    payload = jwt.decode(
        token,
        get_secret_key(),
        algorithms=[ALGORITHM],
        options={
            "require": [
                "sub", "iat", "exp", "token_type"
            ]
        }
    )

    if payload.get("token_type") != "refresh":
        raise jwt.InvalidTokenError(
            "Invalid refresh token type"
        )

    return payload