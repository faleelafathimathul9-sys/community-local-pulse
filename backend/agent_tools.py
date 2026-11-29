from database import SessionLocal

from models import Route, BusStop, Journey

from gps_api import get_latest_location

from fastapi.encoders import jsonable_encoder

from moss_service import search_transport_knowledge


def get_available_routes() -> dict:
    """Retrieve all available public bus routes."""

    with SessionLocal() as db:

        routes = db.query(Route).all()

        return {
            "routes": [
                {
                    "route_number": route.route_number,
                    "source": route.source,
                    "destination": route.destination
                }
                for route in routes
            ]
        }


def get_route_stops(route_number: str) -> dict:
    """Retrieve the ordered stops for a bus route."""

    with SessionLocal() as db:

        route = db.query(Route).filter(
            Route.route_number ==
            route_number.strip().upper()
        ).first()

        if not route:
            return {"error": "Route not found"}

        stops = db.query(BusStop).filter(
            BusStop.route_id == route.id
        ).order_by(BusStop.stop_order).all()

        return {
            "route_number": route.route_number,
            "source": route.source,
            "destination": route.destination,
            "stops": [
                {
                    "name": stop.name,
                    "order": stop.stop_order,
                    "latitude": stop.latitude,
                    "longitude": stop.longitude
                }
                for stop in stops
            ]
        }


def get_live_bus_information(route_number: str) -> dict:
    """
    Retrieve active buses, GPS freshness,
    current stop, next stop, speed and
    approximate arrival time for a route.
    """

    with SessionLocal() as db:

        route = db.query(Route).filter(
            Route.route_number ==
            route_number.strip().upper()
        ).first()

        if not route:
            return {"error": "Route not found"}

        journeys = db.query(Journey).filter(
            Journey.route_id == route.id,
            Journey.is_active == True
        ).all()

        buses = []

        for journey in journeys:

            location = get_latest_location(
                journey_id=journey.id,
                db=db
            )

            buses.append(location)

        return jsonable_encoder({
            "route_number": route.route_number,
            "source": route.source,
            "destination": route.destination,
            "active_bus_count": len(buses),
            "buses": buses
        })


def get_transport_network() -> dict:
    """
    Retrieve routes and ordered stops to identify
    suitable buses between origins and destinations.
    """

    with SessionLocal() as db:

        routes = db.query(Route).all()

        network = []

        for route in routes:

            stops = db.query(BusStop).filter(
                BusStop.route_id == route.id
            ).order_by(BusStop.stop_order).all()

            network.append({
                "route_number": route.route_number,
                "source": route.source,
                "destination": route.destination,
                "stops": [
                    stop.name for stop in stops
                ]
            })

        return {"network": network}


AGENT_TOOLS = [
    get_available_routes,
    get_route_stops,
    get_live_bus_information,
    get_transport_network,
    search_transport_knowledge
]