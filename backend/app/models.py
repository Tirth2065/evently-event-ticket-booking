from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import relationship

from .database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String(320), nullable=False, unique=True, index=True)
    password_hash = Column(String(256), nullable=False)
    role = Column(String(16), nullable=False, default="user")
    bookings = relationship("Booking", back_populates="user")


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        UniqueConstraint("code", name="uq_events_code"),
        CheckConstraint("ticket_price >= 0", name="ck_events_price_nonnegative"),
        CheckConstraint("seats_available >= 0", name="ck_events_seats_nonnegative"),
    )
    id = Column(Integer, primary_key=True)
    code = Column(String(40), nullable=False, unique=True, index=True)
    name = Column(String(160), nullable=False)
    venue = Column(String(160), nullable=False)
    category = Column(String(40), nullable=False)
    starts_at = Column(DateTime(timezone=True), nullable=False, index=True)
    ticket_price = Column(Numeric(10, 2), nullable=False)
    seats_available = Column(Integer, nullable=False)
    bookings = relationship("Booking", back_populates="event")


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("tickets >= 1", name="ck_bookings_tickets_positive"),
        CheckConstraint("total_price >= 0", name="ck_bookings_total_nonnegative"),
    )
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="RESTRICT"), nullable=False, index=True)
    tickets = Column(Integer, nullable=False)
    total_price = Column(Numeric(10, 2), nullable=False)
    booked_at = Column(DateTime(timezone=True), nullable=False)
    status = Column(String(16), nullable=False, default="confirmed")
    user = relationship("User", back_populates="bookings")
    event = relationship("Event", back_populates="bookings")
