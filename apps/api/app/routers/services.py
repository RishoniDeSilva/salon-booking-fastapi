from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from psycopg.errors import UniqueViolation
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.availability import find_free_times
from app.config import Settings, get_settings
from app.database import get_db
from app.models import Service
from app.schemas import FreeTimesRead, ServiceCreate, ServiceRead

router = APIRouter(prefix="/services", tags=["services"])

# FastAPI calls get_db / get_settings for every request and passes the result in.
Db = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]


@router.post("", response_model=ServiceRead, status_code=status.HTTP_201_CREATED)
def create_service(payload: ServiceCreate, db: Db) -> Service:
    service = Service(**payload.model_dump())
    db.add(service)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if isinstance(exc.orig, UniqueViolation):
            raise HTTPException(status.HTTP_409_CONFLICT, "A service with this name already exists") from exc
        raise
    db.refresh(service)
    return service


@router.get("", response_model=list[ServiceRead])
def list_services(db: Db) -> list[Service]:
    return list(db.scalars(select(Service).order_by(Service.name)))


@router.get("/{service_id}", response_model=ServiceRead)
def get_service(service_id: int, db: Db) -> Service:
    service = db.get(Service, service_id)
    if service is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Service not found")
    return service


@router.get("/{service_id}/free-times", response_model=FreeTimesRead)
def get_free_times(service_id: int, day: date, db: Db, settings: AppSettings) -> FreeTimesRead:
    service = db.get(Service, service_id)
    if service is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Service not found")
    return FreeTimesRead(
        service_id=service.id,
        day=day,
        timezone=settings.salon_timezone,
        free_times=find_free_times(db, service, day, settings),
    )
