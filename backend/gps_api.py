from datetime import datetime, timezone, timedelta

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
    captured_at: datetime | None = None


class GPSBatchRequest(BaseModel):
    locations: list[GPSUpdateRequest] = Field(
        min_length=1,
        max_length=500
    )


def normalize_capture_time(captured_at):
    now = datetime.now(timezone.utc)

    if captured_at is None:
        return now

    if captured_at.tzinfo is None:
        raise HTTPException(
            status_code=422,
            detail="GPS timestamp must include timezone"
        )

    captured_at = captured_at.astimezone(timezone.utc)

    if captured_at > now + timedelta(seconds=5):
        raise HTTPException(
            status_code=422,
            detail="GPS timestamp cannot be in the future"
        )

    return captured_at


def validate_journey(db, journey_id, conductor):
    journey = db.get(Journey, journey_id)

    if not journey:
        raise HTTPException(
            status_code=404,
            detail="Journey not found"
        )

    if journey.conductor_id != conductor.id:
        raise HTTPException(
            status_code=403,
            detail="Unauthorized journey access"
        )

    if not journey.is_active:
        raise HTTPException(
            status_code=409,
            detail="Journey is not active"
        )

    return journey


def validate_capture_time(journey, recorded_at):
    started_at = journey.started_at

    if started_at.tzinfo is None:
        started_at = started_at.replace(
            tzinfo=timezone.utc
        )

    if recorded_at < started_at - timedelta(seconds=30):
        raise HTTPException(
            status_code=422,
            detail="GPS timestamp predates journey"
        )


def find_duplicate(db, journey_id, item, recorded_at):
    return db.query(GPSLocation).filter(
        GPSLocation.journey_id == journey_id,
        GPSLocation.latitude == item.latitude,
        GPSLocation.longitude == item.longitude,
        GPSLocation.recorded_at == recorded_at
    ).first()


@router.post("/{journey_id}/update", status_code=201)
def update_gps(
    journey_id: int,
    request: GPSUpdateRequest,
    conductor: Conductor = Depends(get_current_conductor),
    db: Session = Depends(get_db)
):
    journey = validate_journey(
        db, journey_id, conductor
    )

    recorded_at = normalize_capture_time(
        request.captured_at
    )

    validate_capture_time(journey, recorded_at)

    location = find_duplicate(
        db, journey_id, request, recorded_at
    )

    if location is None:
        location = GPSLocation(
            journey_id=journey.id,
            latitude=request.latitude,
            longitude=request.longitude,
            recorded_at=recorded_at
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
                "last_known_stop_information": (
                    stop_information
                )
            }
        )
    }


@router.post("/{journey_id}/sync")
def synchronize_gps(
    journey_id: int,
    request: GPSBatchRequest,
    conductor: Conductor = Depends(get_current_conductor),
    db: Session = Depends(get_db)
):
    journey = validate_journey(
        db, journey_id, conductor
    )

    saved = 0
    duplicates = 0

    try:
        for item in request.locations:

            if item.captured_at is None:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Offline GPS requires capture timestamp"
                    )
                )

            recorded_at = normalize_capture_time(
                item.captured_at
            )

            validate_capture_time(
                journey, recorded_at
            )

            existing = find_duplicate(
                db,
                journey_id,
                item,
                recorded_at
            )

            if existing:
                duplicates += 1
                continue

            location = GPSLocation(
                journey_id=journey_id,
                latitude=item.latitude,
                longitude=item.longitude,
                recorded_at=recorded_at
            )

            db.add(location)
            db.flush()

            saved += 1

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "message": "GPS synchronization completed",
        "journey_id": journey_id,
        "received": len(request.locations),
        "saved": saved,
        "duplicates": duplicates
    }