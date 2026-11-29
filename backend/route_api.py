from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Route, BusStop

router = APIRouter(
    prefix="/api/routes",
    tags=["Bus Routes"]
)


@router.get("")
def get_routes(db: Session = Depends(get_db)):
    routes = db.query(Route).all()

    return {
        "city": "Mangalore",
        "data_type": "demo",
        "total_routes": len(routes),
        "routes": [
            {
                "id": route.id,
                "route_number": route.route_number,
                "source": route.source,
                "destination": route.destination
            }
            for route in routes
        ]
    }


@router.get("/{route_id}/stops")
def get_route_stops(
    route_id: int,
    db: Session = Depends(get_db)
):
    route = db.query(Route).filter(
        Route.id == route_id
    ).first()

    if not route:
        raise HTTPException(
            status_code=404,
            detail="Route not found"
        )

    stops = db.query(BusStop).filter(
        BusStop.route_id == route_id
    ).order_by(BusStop.stop_order).all()

    return {
        "route_number": route.route_number,
        "city": "Mangalore",
        "data_type": "demo",
        "total_stops": len(stops),
        "stops": [
            {
                "id": stop.id,
                "name": stop.name,
                "latitude": stop.latitude,
                "longitude": stop.longitude,
                "stop_order": stop.stop_order
            }
            for stop in stops
        ]
    }