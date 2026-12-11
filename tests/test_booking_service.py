from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import User
from app.services import BookingError, BookingService


@pytest.fixture
def service():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    user = User(email="guest@example.com", password_hash="hashed", role="user")
    session.add(user)
    session.commit()
    yield BookingService(session, clock=lambda: datetime(2030, 1, 1, tzinfo=timezone.utc)), user
    session.close()


def event_data(**changes):
    result = {
        "code": "EVT-001",
        "name": "Winter Concert",
        "venue": "Central Hall",
        "category": "concert",
        "starts_at": datetime(2030, 2, 1, 19, tzinfo=timezone.utc),
        "ticket_price": 25.0,
        "seats_available": 4,
    }
    result.update(changes)
    return result


def test_booking_records_snapshot_and_decrements_inventory(service):
    booking_service, user = service
    event = booking_service.create_event(event_data())

    booking = booking_service.book(user, event.id, 2)

    assert booking.total_price == 50.0
    assert booking.tickets == 2
    assert booking.status == "confirmed"
    assert booking.booked_at is not None
    assert booking.event.seats_available == 2


@pytest.mark.parametrize("tickets", [0, -1, 1.5, True, "2", None])
def test_invalid_ticket_counts_do_not_change_inventory(service, tickets):
    booking_service, user = service
    event = booking_service.create_event(event_data())

    with pytest.raises(BookingError, match="whole number of at least 1"):
        booking_service.book(user, event.id, tickets)

    assert event.seats_available == 4


def test_overbooking_does_not_change_inventory(service):
    booking_service, user = service
    event = booking_service.create_event(event_data(seats_available=1))

    with pytest.raises(BookingError, match="Not enough seats"):
        booking_service.book(user, event.id, 2)

    assert event.seats_available == 1


def test_duplicate_event_codes_are_rejected_case_insensitively(service):
    booking_service, _ = service
    booking_service.create_event(event_data())

    with pytest.raises(BookingError, match="already exists"):
        booking_service.create_event(event_data(code="evt-001", name="Another"))


def test_past_events_cannot_be_booked(service):
    booking_service, user = service
    event = booking_service.create_event(
        event_data(starts_at=datetime(2029, 12, 31, 23, tzinfo=timezone.utc))
    )

    with pytest.raises(BookingError, match="already started"):
        booking_service.book(user, event.id, 1)


def test_cancellation_restores_inventory_and_is_idempotence_protected(service):
    booking_service, user = service
    event = booking_service.create_event(event_data())
    booking = booking_service.book(user, event.id, 3)

    cancelled = booking_service.cancel(user, booking.id)

    assert cancelled.status == "cancelled"
    assert event.seats_available == 4
    with pytest.raises(BookingError, match="already cancelled"):
        booking_service.cancel(user, booking.id)


def test_only_owner_can_cancel_booking(service):
    booking_service, user = service
    event = booking_service.create_event(event_data())
    booking = booking_service.book(user, event.id, 1)
    other_user = User(email="other@example.com", password_hash="hashed", role="user")
    booking_service.session.add(other_user)
    booking_service.session.commit()

    with pytest.raises(BookingError, match="does not belong"):
        booking_service.cancel(other_user, booking.id)

    assert event.seats_available == 3


def test_cannot_cancel_after_event_starts(service):
    booking_service, user = service
    event = booking_service.create_event(event_data())
    booking = booking_service.book(user, event.id, 1)
    booking_service.clock = lambda: event.starts_at + timedelta(seconds=1)

    with pytest.raises(BookingError, match="already started"):
        booking_service.cancel(user, booking.id)

    assert event.seats_available == 3


def test_booking_total_keeps_price_at_booking_time(service):
    booking_service, user = service
    event = booking_service.create_event(event_data(ticket_price=19.95))
    booking = booking_service.book(user, event.id, 3)
    booking_service.update_event(event.id, {"ticket_price": 30})

    assert booking.total_price == Decimal("59.85")


def test_update_cannot_claim_another_events_code(service):
    booking_service, _ = service
    booking_service.create_event(event_data())
    second = booking_service.create_event(event_data(code="EVT-002", name="Second"))

    with pytest.raises(BookingError, match="already exists"):
        booking_service.update_event(second.id, {"code": "evt-001"})

    assert second.code == "EVT-002"


@pytest.mark.parametrize("seats", [0, -2, 1.5, True, "3"])
def test_invalid_add_seats_does_not_change_inventory(service, seats):
    booking_service, _ = service
    event = booking_service.create_event(event_data())

    with pytest.raises(BookingError, match="Seats must be a whole number of at least 1"):
        booking_service.add_seats(event.id, seats)

    assert event.seats_available == 4


def test_events_with_booking_history_cannot_be_deleted(service):
    booking_service, user = service
    event = booking_service.create_event(event_data())
    booking_service.book(user, event.id, 1)

    with pytest.raises(BookingError, match="cannot be deleted"):
        booking_service.delete_event(event.id)
