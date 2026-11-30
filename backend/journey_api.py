from datetime import datetime, timezone

import jwt

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import get_db
from models import Conductor, Journey, Route
from auth import decode_access_token

router = APIRouter(
    prefix="/api/journeys",
    tags=["Bus Journeys"]
)

security = HTTPBearer(auto_error=False)


def get_current_conductor(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    try:
        payload = decode_access_token(credentials.credentials)
        conductor_id = int(payload["sub"])

    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="Authentication key not configured"
        )

    except (jwt.InvalidTokenError, ValueError, KeyError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token"
        )

    conductor = db.get(Conductor, conductor_id)

    if not conductor or not conductor.is_authorized:
        raise HTTPException(
            status_code=403,
            detail="Conductor is not authorized"
        )

    return conductor


class StartJourneyRequest(BaseModel):
    route_id: int = Field(gt=0)
    bus_number: str = Field(min_length=1, max_length=30)


@router.post("/start", status_code=201)
def start_journey(
    request: StartJourneyRequest,
    conductor: Conductor = Depends(get_current_conductor),
    db: Session = Depends(get_db)
):
    route = db.get(Route, request.route_id)

    if not route:
        raise HTTPException(
            status_code=404,
            detail="Route not found"
        )

    bus_number = request.bus_number.strip().upper()

    if not bus_number:
        raise HTTPException(
            status_code=400,
            detail="Bus number is required"
        )

    active_conductor = db.query(Journey).filter_by(
        conductor_id=conductor.id,
        is_active=True
    ).first()

    if active_conductor:
        raise HTTPException(
            status_code=409,
            detail="Conductor already has an active journey"
        )

    active_bus = db.query(Journey).filter_by(
        bus_number=bus_number,
        is_active=True
    ).first()

    if active_bus:
        raise HTTPException(
            status_code=409,
            detail="Bus already has an active journey"
        )

    journey = Journey(
        route_id=route.id,
        conductor_id=conductor.id,
        bus_number=bus_number,
        is_active=True,
        started_at=datetime.now(timezone.utc)
    )

    db.add(journey)
    db.commit()
    db.refresh(journey)

    return {
        "message": "Journey started successfully",
        "journey_id": journey.id,
        "bus_number": journey.bus_number,
        "route_number": route.route_number,
        "source": route.source,
        "destination": route.destination,
        "is_active": journey.is_active,
        "started_at": journey.started_at,
        "gps_status": "Waiting for location updates"
    }


@router.get("/mine")
def get_my_journey(conductor: Conductor = Depends(get_current_conductor), db: Session = Depends(get_db)):
    journey = db.query(Journey).filter_by(conductor_id=conductor.id, is_active=True).first()
    if journey is None:
        return {"journey": None}
    return {"journey": {"journey_id": journey.id, "route_id": journey.route_id, "bus_number": journey.bus_number}}


@router.get("/active")
def get_active_journeys(
    db: Session = Depends(get_db)
):
    journeys = db.query(Journey).filter_by(
        is_active=True
    ).all()

    result = []

    for journey in journeys:
        route = db.get(Route, journey.route_id)

        if route is None:
            continue

        result.append({
            "journey_id": journey.id,
            "bus_number": journey.bus_number,
            "route_number": route.route_number,
            "source": route.source,
            "destination": route.destination,
            "started_at": journey.started_at,
            "is_active": journey.is_active
        })

    return {
        "total_active_buses": len(result),
        "journeys": result
    }


@router.post("/{journey_id}/end")
def end_journey(
    journey_id: int,
    conductor: Conductor = Depends(get_current_conductor),
    db: Session = Depends(get_db)
):
    journey = db.get(Journey, journey_id)

    if not journey:
        raise HTTPException(
            status_code=404,
            detail="Journey not found"
        )

    if journey.conductor_id != conductor.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot end another conductor's journey"
        )

    if not journey.is_active:
        raise HTTPException(
            status_code=409,
            detail="Journey has already ended"
        )

    journey.is_active = False
    journey.ended_at = datetime.now(timezone.utc)

    db.commit()

    return {
        "message": "Journey ended successfully",
        "journey_id": journey.id,
        "bus_number": journey.bus_number,
        "is_active": False
    }