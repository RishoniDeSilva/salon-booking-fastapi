from typing import Annotated

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.schemas import SalonRead

router = APIRouter(tags=["salon"])

AppSettings = Annotated[Settings, Depends(get_settings)]


@router.get("/salon", response_model=SalonRead)
def get_salon(settings: AppSettings) -> SalonRead:
    """Opening hours and time zone, so clients don't need their own copy."""
    return SalonRead(
        timezone=settings.salon_timezone,
        opening_time=settings.opening_time,
        closing_time=settings.closing_time,
        closed_weekdays=settings.closed_weekdays,
        slot_minutes=settings.slot_minutes,
    )
