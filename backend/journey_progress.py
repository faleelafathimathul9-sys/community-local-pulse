from math import radians, sin, cos, sqrt, atan2

from sqlalchemy.orm import Session

from models import BusStop, GPSLocation


GEOFENCE_RADIUS_METERS = 100
MAX_REASONABLE_SPEED_KMH = 100
MIN_MOVING_SPEED_KMH = 3
MAX_SAMPLE_INTERVAL_SECONDS = 120


def calculate_distance(lat1, lon1, lat2, lon2):
    radius = 6371000

    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)

    a = (
        sin(dlat / 2) ** 2
        + cos(radians(lat1))
        * cos(radians(lat2))
        * sin(dlon / 2) ** 2
    )

    a = min(1, max(0, a))

    return radius * 2 * atan2(
        sqrt(a), sqrt(1 - a)
    )


def calculate_bus_speed(db, journey_id):
    locations = db.query(GPSLocation).filter(
        GPSLocation.journey_id == journey_id
    ).order_by(
        GPSLocation.recorded_at.desc()
    ).limit(5).all()

    if len(locations) < 2:
        return None

    speeds = []

    for i in range(len(locations) - 1):
        latest = locations[i]
        previous = locations[i + 1]

        seconds = (
            latest.recorded_at
            - previous.recorded_at
        ).total_seconds()

        if seconds < 5 or seconds > MAX_SAMPLE_INTERVAL_SECONDS:
            continue

        distance = calculate_distance(
            previous.latitude,
            previous.longitude,
            latest.latitude,
            latest.longitude
        )

        speed = (distance / seconds) * 3.6

        if 0 <= speed <= MAX_REASONABLE_SPEED_KMH:
            speeds.append(speed)

    if not speeds:
        return None

    return round(sum(speeds) / len(speeds), 2)


def calculate_journey_progress(
    db: Session,
    journey_id: int,
    route_id: int,
    latitude: float,
    longitude: float,
    gps_status: str
):
    result = {
        "status": "Unavailable",
        "current_stop": None,
        "next_stop": None,
        "speed_kmh": None,
        "remaining_stops": None,
        "estimated_arrival_minutes": None,
        "eta_type": None
    }

    if gps_status != "Recent":
        result["message"] = "GPS location is outdated."
        return result

    stops = db.query(BusStop).filter(
        BusStop.route_id == route_id
    ).order_by(
        BusStop.stop_order
    ).all()

    if not stops:
        result["message"] = "No route stops found."
        return result

    speed = calculate_bus_speed(db, journey_id)

    result["speed_kmh"] = speed

    nearest_index = min(
        range(len(stops)),
        key=lambda i: calculate_distance(
            latitude,
            longitude,
            stops[i].latitude,
            stops[i].longitude
        )
    )

    nearest_stop = stops[nearest_index]

    distance = calculate_distance(
        latitude,
        longitude,
        nearest_stop.latitude,
        nearest_stop.longitude
    )

    result["nearest_stop"] = nearest_stop.name
    result["distance_to_nearest_stop_meters"] = round(
        distance, 2
    )

    if distance > GEOFENCE_RADIUS_METERS:
        result["status"] = "Outside stop geofence"
        result["message"] = (
            "Next stop cannot yet be confirmed."
        )
        return result

    result["current_stop"] = nearest_stop.name
    result["status"] = "Near bus stop"

    if nearest_index == len(stops) - 1:
        result["status"] = "Near destination"
        result["remaining_stops"] = 0
        return result

    next_stop = stops[nearest_index + 1]

    result["next_stop"] = next_stop.name
    result["remaining_stops"] = (
        len(stops) - nearest_index - 1
    )

    next_distance = calculate_distance(
        latitude,
        longitude,
        next_stop.latitude,
        next_stop.longitude
    )

    result["distance_to_next_stop_meters"] = round(
        next_distance, 2
    )

    if speed is None:
        result["message"] = (
            "Waiting for sufficient GPS readings."
        )
        return result

    if speed < MIN_MOVING_SPEED_KMH:
        result["message"] = (
            "Bus appears stationary or moving slowly."
        )
        return result

    eta = (next_distance / 1000) / speed * 60

    result["estimated_arrival_minutes"] = round(
        eta, 1
    )

    result["eta_type"] = (
        "Approximate GPS-based estimate"
    )

    return result