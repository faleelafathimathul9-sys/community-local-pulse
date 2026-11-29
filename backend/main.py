import os

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi import _rate_limit_exceeded_handler

from database import SessionLocal

from route_api import router as route_router
from auth_api import router as auth_router
from journey_api import router as journey_router
from gps_api import router as gps_router
from passenger_api import router as passenger_router
from voice_api import router as voice_router


app = FastAPI(
    title="Community Local Pulse",
    description=(
        "Intelligent multilingual voice-first "
        "public transport assistant"
    ),
    version="1.0.0"
)


# Rate limiting

def request_limit_key(request: Request):

    path = request.url.path

    if path in {
        "/api/voice/audio",
        "/api/voice/query",
        "/api/voice/speak"
    }:
        category = "voice"

    elif path.startswith("/api/auth/"):
        category = "auth"

    else:
        category = "general"

    return f"{get_remote_address(request)}:{category}"


limiter = Limiter(
    key_func=request_limit_key,
    default_limits=["120/minute"],
    application_limits=["300/minute"]
)

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

app.add_middleware(SlowAPIMiddleware)


# Additional protection for expensive endpoints

from collections import defaultdict, deque
from threading import Lock
from time import monotonic

request_history = defaultdict(deque)
request_lock = Lock()


@app.middleware("http")
async def protect_sensitive_endpoints(
    request: Request,
    call_next
):

    path = request.url.path

    limits = {
        "/api/voice/audio": 15,
        "/api/voice/query": 15,
        "/api/voice/speak": 15,
        "/api/auth/login": 10
    }

    if request.method == "POST" and path in limits:

        now = monotonic()

        category = (
            "voice"
            if path.startswith("/api/voice/")
            else "login"
        )

        key = (
            get_remote_address(request),
            category
        )

        with request_lock:

            expired_keys = [
                k for k, values in request_history.items()
                if not values or now - values[-1] >= 60
            ]

            for k in expired_keys:
                request_history.pop(k, None)

            if (
                key not in request_history
                and len(request_history) >= 10000
            ):
                return JSONResponse(
                    status_code=503,
                    content={
                        "detail": "Server busy. Try again shortly."
                    }
                )

            history = request_history[key]

            while history and now - history[0] >= 60:
                history.popleft()

            if len(history) >= limits[path]:

                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": (
                            "Too many requests. "
                            "Please try again shortly."
                        )
                    },
                    headers={"Retry-After": "60"}
                )

            history.append(now)

    response = await call_next(request)

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"

    if path.startswith((
        "/api/auth/",
        "/api/voice/"
    )):
        response.headers["Cache-Control"] = "no-store"

    return response


# Frontend connectivity

default_origins = (
    "http://localhost:5173,"
    "http://127.0.0.1:5173,"
    "http://localhost:3000,"
    "http://127.0.0.1:3000,"
    "http://localhost:8080,"
    "http://127.0.0.1:8080"
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        default_origins
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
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


# Register API routers

app.include_router(route_router)
app.include_router(auth_router)
app.include_router(journey_router)
app.include_router(gps_router)
app.include_router(passenger_router)
app.include_router(voice_router)


# Application information

@app.get("/")
def home():

    return {
        "project": "Community Local Pulse",
        "version": "1.0.0",
        "message": "Backend is running successfully",
        "description": (
            "Intelligent multilingual public "
            "transport voice agent"
        ),
        "supported_languages": [
            "English",
            "Kannada",
            "Hindi",
            "Malayalam"
        ],
        "documentation": "/docs",
        "health": "/health",
        "voice_status": "/api/voice/status"
    }


# Health monitoring

@app.get("/health")
def health_check():

    database_status = "online"

    try:

        with SessionLocal() as db:
            db.execute(text("SELECT 1"))

    except Exception:
        database_status = "unavailable"

    healthy = database_status == "online"

    return JSONResponse(
        status_code=200 if healthy else 503,
        content={
            "status": (
                "healthy" if healthy else "degraded"
            ),
            "backend": "online",
            "database": database_status
        }
    )


# Configuration monitoring

@app.get("/api/status")
def application_status():

    gemini_configured = bool(
        os.getenv("GEMINI_API_KEY", "").strip()
    )

    jwt_configured = len(
        os.getenv("JWT_SECRET_KEY", "")
    ) >= 32

    moss_configured = all([
        os.getenv("MOSS_PROJECT_ID", "").strip(),
        os.getenv("MOSS_PROJECT_KEY", "").strip(),
        os.getenv("MOSS_INDEX_NAME", "").strip()
    ])

    return {
        "project": "Community Local Pulse",
        "version": "1.0.0",
        "backend": "online",

        "voice_agent": {
            "provider": "Gemini",
            "model": os.getenv(
                "GEMINI_MODEL",
                "gemini-2.5-flash"
            ),
            "status": (
                "configured"
                if gemini_configured
                else "API key not set"
            ),
            "speech_engine": "Edge TTS"
        },

        "semantic_retrieval": {
            "provider": "Moss",
            "status": (
                "configured"
                if moss_configured
                else "Not configured"
            )
        },

        "authentication": {
            "status": (
                "configured"
                if jwt_configured
                else "Authentication key not set"
            )
        },

        "security": {
            "rate_limiting": True,
            "restricted_cors": True,
            "security_headers": True
        },

        "implemented_features": {
            "multilingual_voice": True,
            "conversation_memory": True,
            "intelligent_tool_calling": True,
            "semantic_retrieval": True,
            "gps_tracking": True,
            "geofencing": True,
            "dynamic_eta": True,
            "offline_gps_sync": True,
            "authentication_renewal": True
        }
    }