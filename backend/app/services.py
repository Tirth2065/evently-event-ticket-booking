from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import func, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import Booking, Event, User


class BookingError(ValueError):
    """A business rule rejected the requested operation."""


def utc_now():
    return datetime.now(timezone.utc)


def as_utc(value):
    # SQLite returns naive datetimes; persisted timestamps are always UTC.
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


class BookingService:
    def __init__(self, session: Session, clock=utc_now):
        self.session = session
        self.clock = clock

    def create_event(self, data):
        self._validate_event(data)
        normalized = dict(data)
        normalized["code"] = data["code"].strip().upper()
        normalized["starts_at"] = as_utc(data["starts_at"])
        normalized["ticket_price"] = Decimal(str(data["ticket_price"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        event = Event(**normalized)
        self.session.add(event)
        try:
            self.session.commit()
        except IntegrityError as error:
            self.session.rollback()
            if "code" in str(error).lower():
                raise BookingError("Event code already exists") from error
            raise
        self.session.refresh(event)
        return event

    def update_event(self, event_id, data):
        event = self.session.get(Event, event_id)
        if event is None:
            raise BookingError("Event not found")
        merged = {key: getattr(event, key) for key in ("name", "venue", "category", "starts_at", "ticket_price", "seats_available", "code")}
        merged.update(data)
        self._validate_event(merged)
        if "code" in data:
            merged["code"] = data["code"].strip().upper()
        if "starts_at" in data:
            merged["starts_at"] = as_utc(data["starts_at"])
        if "ticket_price" in data:
            merged["ticket_price"] = Decimal(str(data["ticket_price"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        for key, value in merged.items():
            setattr(event, key, value)
        try:
            self.session.commit()
        except IntegrityError as error:
            self.session.rollback()
            if "code" in str(error).lower():
                raise BookingError("Event code already exists") from error
            raise
        self.session.refresh(event)
        return event

    def delete_event(self, event_id):
        event = self.session.get(Event, event_id)
        if event is None:
            raise BookingError("Event not found")
        if self.session.query(Booking).filter_by(event_id=event_id).first():
            raise BookingError("An event with bookings cannot be deleted")
        self.session.delete(event)
        self.session.commit()

    def add_seats(self, event_id, seats):
        if type(seats) is not int or seats < 1:
            raise BookingError("Seats must be a whole number of at least 1")
        event = self.session.get(Event, event_id)
        if event is None:
            raise BookingError("Event not found")
        event.seats_available += seats
        self.session.commit()
        self.session.refresh(event)
        return event

    def book(self, user: User, event_id, tickets):
        if type(tickets) is not int or tickets < 1:
            raise BookingError("Tickets must be a whole number of at least 1")
        event = self.session.get(Event, event_id)
        if event is None:
            raise BookingError("Event not found")
        if as_utc(event.starts_at) <= as_utc(self.clock()):
            raise BookingError("Event has already started")
        # One conditional UPDATE prevents concurrent requests overselling the same inventory.
        booking_time = as_utc(self.clock())
        priced_event = self.session.execute(
            update(Event).where(
                Event.id == event_id,
                Event.seats_available >= tickets,
                Event.starts_at > booking_time.replace(tzinfo=None),
            ).values(seats_available=Event.seats_available - tickets)
            .returning(Event.ticket_price)
        ).scalar_one_or_none()
        if priced_event is None:
            self.session.rollback()
            event = self.session.get(Event, event_id)
            if event is not None and as_utc(event.starts_at) <= booking_time:
                raise BookingError("Event has already started")
            raise BookingError("Not enough seats available")
        total = (Decimal(str(priced_event)) * tickets).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        booking = Booking(user_id=user.id, event_id=event.id, tickets=tickets,
                          total_price=total,
                          booked_at=booking_time, status="confirmed")
        self.session.add(booking)
        self.session.commit()
        self.session.refresh(booking)
        self.session.refresh(event)
        return booking

    def cancel(self, user: User, booking_id):
        booking = self.session.get(Booking, booking_id)
        if booking is None:
            raise BookingError("Booking not found")
        if booking.user_id != user.id:
            raise BookingError("Booking does not belong to this user")
        if booking.status == "cancelled":
            raise BookingError("Booking is already cancelled")
        if as_utc(booking.event.starts_at) <= as_utc(self.clock()):
            raise BookingError("Event has already started")
        # A conditional status transition ensures concurrent duplicate cancels
        # restore inventory only once.
        cancellation_time = as_utc(self.clock())
        changed = self.session.execute(
            update(Booking).where(Booking.id == booking_id, Booking.user_id == user.id,
                                  Booking.status == "confirmed",
                                  Booking.event.has(Event.starts_at > cancellation_time.replace(tzinfo=None)))
            .values(status="cancelled")
        ).rowcount
        if not changed:
            self.session.rollback()
            if booking.status == "cancelled":
                raise BookingError("Booking is already cancelled")
            raise BookingError("Booking cannot be cancelled")
        self.session.execute(
            update(Event).where(Event.id == booking.event_id)
            .values(seats_available=Event.seats_available + booking.tickets)
        )
        self.session.refresh(booking)
        self.session.refresh(booking.event)
        self.session.commit()
        return booking

    @staticmethod
    def _validate_event(data):
        required = ("code", "name", "venue", "category", "starts_at", "ticket_price", "seats_available")
        if any(key not in data or data[key] is None for key in required):
            raise BookingError("All event fields are required")
        if not data["code"].strip() or not data["name"].strip() or not data["venue"].strip():
            raise BookingError("Event code, name, and venue cannot be blank")
        if isinstance(data["ticket_price"], bool) or not isinstance(data["ticket_price"], (int, float, Decimal)) or not Decimal(str(data["ticket_price"])).is_finite() or data["ticket_price"] < 0:
            raise BookingError("Ticket price must be a non-negative number")
        if type(data["seats_available"]) is not int or data["seats_available"] < 0:
            raise BookingError("Seats must be a whole number of zero or more")
