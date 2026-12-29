from datetime import date, datetime, time
from decimal import Decimal
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

# Request bodies ("...Create") say what a client may send.
# Responses ("...Read") say what the API sends back. from_attributes lets
# Pydantic read a SQLAlchemy object (booking.id) instead of only a dict.


class SalonRead(BaseModel):
    timezone: str
    opening_time: time
    closing_time: time
    closed_weekdays: list[int]  # Monday is 0, Sunday is 6
    slot_minutes: int


class ServiceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    duration_minutes: int = Field(gt=0, le=480)
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)


class ServiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    duration_minutes: int
    price: Decimal


class FreeTimesRead(BaseModel):
    service_id: int
    day: date
    timezone: str
    free_times: list[datetime]


class BookingCreate(BaseModel):
    service_id: int
    customer_name: str = Field(min_length=1, max_length=100)
    customer_phone: str = Field(min_length=6, max_length=30)
    # AwareDatetime rejects a time with no offset: "10:00" alone is ambiguous.
    starts_at: AwareDatetime


class BookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    service_id: int
    customer_name: str
    customer_phone: str
    starts_at: datetime
    ends_at: datetime
    status: Literal["booked", "cancelled"]
