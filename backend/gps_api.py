from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import get_db
from models import Journey, GPSLocation, Conductor
from journey_api import get_current_conductor

from geofence import detect_bus_stop
from journey_progress import calculate_journey_progress

router = APIRouter(
    prefix="/api/gps",
    tags=["GPS Tracking"]
)

STALE_AFTER_SECONDS = 60


class GPSUpdateRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


@router.post("/{journey_id}/update", status_code=201)
def update_gps(
    journey_id: int,
    request: GPSUpdateRequest,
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
            detail="You cannot update another conductor's journey"
        )

    if not journey.is_active:
        raise HTTPException(
            status_code=409,
            detail="Journey is not active"
        )

    location = GPSLocation(
        journey_id=journey.id,
        latitude=request.latitude,
        longitude=request.longitude,
        recorded_at=datetime.now(timezone.utc)
    )

    db.add(location)
    db.commit()
    db.refresh(location)

    return {
        "message": "GPS location updated successfully",
        "journey_id": journey.id,
        "bus_number": journey.bus_number,
        "latitude": location.latitude,
        "longitude": location.longitude,
        "recorded_at": location.recorded_at.replace(
            tzinfo=timezone.utc
        )
    }


@router.get("/{journey_id}/latest")
def get_latest_location(
    journey_id: int,
    db: Session = Depends(get_db)
):
    journey = db.get(Journey, journey_id)

    if not journey:
        raise HTTPException(
            status_code=404,
            detail="Journey not found"
        )

    if not journey.is_active:
        return {
            "journey_id": journey.id,
            "gps_status": "Journey ended"
        }

    location = db.query(GPSLocation).filter(
        GPSLocation.journey_id == journey_id
    ).order_by(
        GPSLocation.recorded_at.desc(),
        GPSLocation.id.desc()
    ).first()

    if not location:
        return {
            "journey_id": journey.id,
            "bus_number": journey.bus_number,
            "gps_status": "Waiting for location updates"
        }

    recorded_at = location.recorded_at

    if recorded_at.tzinfo is None:
        recorded_at = recorded_at.replace(
            tzinfo=timezone.utc
        )

    age_seconds = max(
        0,
        int(
            (
                datetime.now(timezone.utc) - recorded_at
            ).total_seconds()
        )
    )

    gps_status = (
        "Recent"
        if age_seconds <= STALE_AFTER_SECONDS
        else "Stale"
    )

    stop_information = detect_bus_stop(
        db,
        journey.route_id,
        location.latitude,
        location.longitude
    )
    journey_progress = calculate_journey_progress(
        db=db,
        journey_id=journey.id,
        route_id=journey.route_id,
        latitude=location.latitude,
        longitude=location.longitude,
        gps_status=gps_status
    )

    return {
        "journey_id": journey.id,
        "bus_number": journey.bus_number,
        "latitude": location.latitude,
        "longitude": location.longitude,
        "recorded_at": recorded_at,
        "age_seconds": age_seconds,
        "gps_status": gps_status,
        "journey_progress": journey_progress,
        "stop_information": (
            stop_information
            if gps_status == "Recent"
            else {
                "stop_status": "Location is stale",
                "current_stop": None,
                "last_known_stop_information": stop_information
            }
        )
    }
