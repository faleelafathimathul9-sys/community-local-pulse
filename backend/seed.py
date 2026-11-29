from database import Base, engine, SessionLocal
from models import Route, BusStop

Base.metadata.create_all(bind=engine)

db = SessionLocal()

try:
    route = db.query(Route).filter_by(
        route_number="DEMO-101"
    ).first()

    if route:
        db.query(BusStop).filter_by(
            route_id=route.id
        ).delete()

        route.source = "State Bank"
        route.destination = "KSRTC Bus Stand"

    else:
        route = Route(
            route_number="DEMO-101",
            source="State Bank",
            destination="KSRTC Bus Stand"
        )

        db.add(route)
        db.flush()

    stop_data = [
        ("State Bank", 12.8630, 74.8350),
        ("Hampankatta", 12.8700, 74.8420),
        ("PVS Circle", 12.8790, 74.8430),
        ("Lalbagh", 12.8890, 74.8420),
        ("KSRTC Bus Stand", 12.8910, 74.8450)
    ]

    for order, (name, lat, lon) in enumerate(
        stop_data, start=1
    ):
        db.add(
            BusStop(
                route_id=route.id,
                name=name,
                latitude=lat,
                longitude=lon,
                stop_order=order
            )
        )

    db.commit()

    print("Mangalore demo route updated successfully.")
    print("5 bus stops added successfully.")

except Exception:
    db.rollback()
    raise

finally:
    db.close()