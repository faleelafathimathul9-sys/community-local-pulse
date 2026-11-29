from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    DateTime,
    ForeignKey
)

from database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Route(Base):
    __tablename__ = "routes"

    id = Column(Integer, primary_key=True)
    route_number = Column(String, unique=True, nullable=False)
    source = Column(String, nullable=False)
    destination = Column(String, nullable=False)


class BusStop(Base):
    __tablename__ = "bus_stops"

    id = Column(Integer, primary_key=True)
    route_id = Column(Integer, ForeignKey("routes.id"), nullable=False)
    name = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    stop_order = Column(Integer, nullable=False)


class Conductor(Base):
    __tablename__ = "conductors"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    employee_id = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    is_authorized = Column(Boolean, default=False)


class Journey(Base):
    __tablename__ = "journeys"

    id = Column(Integer, primary_key=True)
    route_id = Column(Integer, ForeignKey("routes.id"), nullable=False)
    conductor_id = Column(Integer, ForeignKey("conductors.id"), nullable=False)
    bus_number = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    started_at = Column(DateTime, default=utc_now)
    ended_at = Column(DateTime, nullable=True)


class GPSLocation(Base):
    __tablename__ = "gps_locations"

    id = Column(Integer, primary_key=True)
    journey_id = Column(Integer, ForeignKey("journeys.id"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    recorded_at = Column(DateTime, default=utc_now)