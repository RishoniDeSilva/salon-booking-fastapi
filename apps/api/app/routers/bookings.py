from datetime import date, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, status
from psycopg.errors import ExclusionViolation
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.availability import find_free_times
from app.config import Settings, get_settings
from app.database import get_db
from app.models import Booking, Service
from app.scheduling import salon_day
from app.schemas import BookingCreate, BookingRead

router = APIRouter(prefix="/bookings", tags=["bookings"])

Db = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]


@router.post("", response_model=BookingRead, status_code=status.HTTP_201_CREATED)
def create_booking(payload: BookingCreate, db: Db, settings: AppSettings) -> Booking:
    service = db.get(Service, payload.service_id)
    if service is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Service not found")

    # Same rule as GET /services/{id}/free-times: only a listed free time can be booked.
    day = payload.starts_at.astimezone(ZoneInfo(settings.salon_timezone)).date()
    if payload.starts_at not in find_free_times(db, service, day, settings):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "This time is not free. GET /services/{service_id}/free-times lists the free times.",
        )

    booking = Booking(
        service_id=service.id,
        customer_name=payload.customer_name,
        customer_phone=payload.customer_phone,
        starts_at=payload.starts_at,
        ends_at=payload.starts_at + timedelta(minutes=service.duration_minutes),
    )
    db.add(booking)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        # Two requests can pass the check above at the same moment.
        # The database constraint lets only one of them in.
        if isinstance(exc.orig, ExclusionViolation):
            raise HTTPException(status.HTTP_409_CONFLICT, "This time was just booked by someone else.") from exc
        raise
    db.refresh(booking)
    return booking


@router.get("", response_model=list[BookingRead])
def list_bookings(db: Db, settings: AppSettings, day: date | None = None) -> list[Booking]:
    query = select(Booking).order_by(Booking.starts_at)
    if day is not None:
        day_start, day_end = salon_day(day, settings)
        query = query.where(Booking.starts_at >= day_start, Booking.starts_at < day_end)
    return list(db.scalars(query))


@router.get("/{booking_id}", response_model=BookingRead)
def get_booking(booking_id: int, db: Db) -> Booking:
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    return booking


@router.post("/{booking_id}/cancel", response_model=BookingRead)
def cancel_booking(booking_id: int, db: Db) -> Booking:
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    booking.status = "cancelled"
    db.commit()
    db.refresh(booking)
    return booking
