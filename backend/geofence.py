from math import radians, sin, cos, sqrt, atan2

from sqlalchemy.orm import Session

from models import BusStop


EARTH_RADIUS_METERS = 6371000
GEOFENCE_RADIUS_METERS = 100


def calculate_distance(lat1, lon1, lat2, lon2):
    lat1 = radians(lat1)
    lon1 = radians(lon1)
    lat2 = radians(lat2)
    lon2 = radians(lon2)

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        sin(delta_lat / 2) ** 2
        + cos(lat1)
        * cos(lat2)
        * sin(delta_lon / 2) ** 2
    )

    a = max(0.0, min(1.0, a))

    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return EARTH_RADIUS_METERS * c


def detect_bus_stop(
    db: Session,
    route_id: int,
    latitude: float,
    longitude: float
):
    stops = db.query(BusStop).filter(
        BusStop.route_id == route_id
    ).order_by(
        BusStop.stop_order
    ).all()

    if not stops:
        return {
            "stop_status": "No stops available",
            "current_stop": None,
            "nearest_stop": None,
            "distance_meters": None
        }

    nearest_stop = None
    nearest_distance = float("inf")

    for stop in stops:
        distance = calculate_distance(
            latitude,
            longitude,
            stop.latitude,
            stop.longitude
        )

        if distance < nearest_distance:
            nearest_distance = distance
            nearest_stop = stop

    inside_geofence = (
        nearest_distance <= GEOFENCE_RADIUS_METERS
    )

    return {
        "stop_status": (
            "Near bus stop"
            if inside_geofence
            else "Outside stop geofence"
        ),
        "current_stop": (
            nearest_stop.name
            if inside_geofence
            else None
        ),
        "nearest_stop": nearest_stop.name,
        "distance_meters": round(nearest_distance, 2),
        "geofence_radius_meters": GEOFENCE_RADIUS_METERS
    }