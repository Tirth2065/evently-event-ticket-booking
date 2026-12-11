from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field, StrictInt


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class PublicUser(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    role: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: PublicUser


class EventInput(BaseModel):
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=160)
    venue: str = Field(min_length=1, max_length=160)
    category: str = Field(min_length=1, max_length=40)
    starts_at: datetime
    ticket_price: float = Field(ge=0, allow_inf_nan=False, strict=True)
    seats_available: StrictInt = Field(ge=0)


class EventUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=40)
    name: str | None = Field(default=None, min_length=1, max_length=160)
    venue: str | None = Field(default=None, min_length=1, max_length=160)
    category: str | None = Field(default=None, min_length=1, max_length=40)
    starts_at: datetime | None = None
    ticket_price: float | None = Field(default=None, ge=0, allow_inf_nan=False, strict=True)
    seats_available: StrictInt | None = Field(default=None, ge=0)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    venue: str
    category: str
    starts_at: datetime
    ticket_price: float
    seats_available: int


class TicketRequest(BaseModel):
    tickets: StrictInt = Field(ge=1)


class SeatRequest(BaseModel):
    seats: StrictInt = Field(ge=1)


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    event_id: int
    tickets: int
    total_price: float
    booked_at: datetime
    status: str
    event: EventOut
