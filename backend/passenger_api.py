from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Route, Journey
from gps_api import get_latest_location


router = APIRouter(
    prefix="/api/passenger",
    tags=["Passenger Information"]
)


@router.get("/route/{route_number}")
def get_passenger_information(
    route_number: str,
    db: Session = Depends(get_db)
):
    route = db.query(Route).filter(
        Route.route_number == route_number.strip().upper()
    ).first()

    if not route:
        raise HTTPException(
            status_code=404,
            detail="Route not found"
        )

    journeys = db.query(Journey).filter_by(
        route_id=route.id,
        is_active=True
    ).all()

    buses = []

    for journey in journeys:
        location = get_latest_location(
            journey_id=journey.id,
            db=db
        )

        gps_status = location.get("gps_status")

        stop_information = location.get(
            "stop_information", {}
        )

        current_stop = stop_information.get(
            "current_stop"
        )

        if gps_status == "Stale":
            message = (
                f"Bus {journey.bus_number} is active, "
                "but its location is outdated."
            )

        elif gps_status == "Recent":
            if current_stop:
                message = (
                    f"Bus {journey.bus_number} "
                    f"was recently located near "
                    f"{current_stop}."
                )
            else:
                message = (
                    f"Bus {journey.bus_number} has "
                    "a recent location update but "
                    "is outside the bus stop geofences."
                )

        else:
            message = (
                f"Bus {journey.bus_number} is active "
                "and waiting for GPS updates."
            )

        buses.append({
            "journey_id": journey.id,
            "bus_number": journey.bus_number,
            "gps_status": gps_status,
            "location": location,
            "message": message
        })

    return {
        "route_number": route.route_number,
        "source": route.source,
        "destination": route.destination,
        "total_active_buses": len(buses),
        "buses": buses,
        "message": (
            f"{len(buses)} active bus journeys found."
            if buses
            else "No active bus journeys found."
        )
    }