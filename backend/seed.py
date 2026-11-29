from database import Base, engine, SessionLocal
from models import Route, BusStop


def initialize_database():

    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:

        try:

            route = db.query(Route).filter_by(
                route_number="DEMO-101"
            ).first()

            if not route:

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

            existing_stops = {
                stop.stop_order
                for stop in db.query(BusStop).filter_by(
                    route_id=route.id
                ).all()
            }

            added = 0

            for order, (name, lat, lon) in enumerate(
                stop_data,
                start=1
            ):

                if order not in existing_stops:

                    db.add(
                        BusStop(
                            route_id=route.id,
                            name=name,
                            latitude=lat,
                            longitude=lon,
                            stop_order=order
                        )
                    )

                    added += 1

            db.commit()

            print("Database initialized successfully.")
            print("Demo route DEMO-101 is available.")
            print(f"New bus stops added: {added}")

        except Exception:

            db.rollback()
            raise


if __name__ == "__main__":
    initialize_database()