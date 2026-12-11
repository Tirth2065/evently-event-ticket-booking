from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Response, status
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import Base, SessionLocal, engine, get_db
from .models import Booking, Event, User
from .schemas import AuthResponse, BookingOut, Credentials, EventInput, EventOut, EventUpdate, PublicUser, SeatRequest, TicketRequest
from .security import create_access_token, decode_access_token, hash_password, verify_password
from .services import BookingError, BookingService, as_utc

Base.metadata.create_all(bind=engine)
def bootstrap_admin(session_factory=SessionLocal):
    """Create the configured administrator; regular registration never grants admin rights."""
    import os
    email, password = os.getenv("ADMIN_EMAIL"), os.getenv("ADMIN_PASSWORD")
    if not email or not password:
        return
    session = session_factory()
    try:
        existing = session.query(User).filter(func.lower(User.email) == email.lower()).first()
        if existing:
            if existing.role != "admin":
                if not verify_password(password, existing.password_hash):
                    raise RuntimeError("Configured administrator email already belongs to an account with a different password")
                existing.role = "admin"
                session.commit()
            return
        session.add(User(email=email.lower(), password_hash=hash_password(password), role="admin"))
        session.commit()
    finally:
        session.close()


@asynccontextmanager
async def lifespan(_application):
    bootstrap_admin()
    yield


app = FastAPI(title="Evently API", version="1.0.0", description="Secure event and ticket booking API", lifespan=lifespan)


def current_user(authorization: Optional[str] = Header(default=None), db: Session = Depends(get_db)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Authentication required", headers={"WWW-Authenticate": "Bearer"})
    claims = decode_access_token(authorization.split(" ", 1)[1].strip())
    if not claims:
        raise HTTPException(status_code=401, detail="Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
    user = db.get(User, int(claims["sub"]))
    if not user:
        raise HTTPException(status_code=401, detail="User no longer exists")
    return user


def admin_user(user: User = Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required")
    return user


def business_call(operation, *args, **kwargs):
    try:
        return operation(*args, **kwargs)
    except BookingError as error:
        status_code = 404 if "not found" in str(error).lower() else 409
        raise HTTPException(status_code=status_code, detail=str(error)) from error


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: Credentials, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.query(User).filter(func.lower(User.email) == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(email=email, password_hash=hash_password(payload.password), role="user")
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    db.refresh(user)
    return AuthResponse(access_token=create_access_token(user), user=user)


@app.post("/api/auth/login", response_model=AuthResponse)
def login(payload: Credentials, db: Session = Depends(get_db)):
    user = db.query(User).filter(func.lower(User.email) == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect")
    return AuthResponse(access_token=create_access_token(user), user=user)


@app.get("/api/events", response_model=list[EventOut])
def list_events(db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    events = db.query(Event).order_by(Event.starts_at.asc()).all()
    return [event for event in events if as_utc(event.starts_at) > now]


@app.get("/api/events/search", response_model=list[EventOut])
def search_events(q: Optional[str] = None, category: Optional[str] = None,
                  date_from: Optional[datetime] = None, date_to: Optional[datetime] = None,
                  min_price: Optional[float] = Query(default=None, ge=0),
                  max_price: Optional[float] = Query(default=None, ge=0), db: Session = Depends(get_db)):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=422, detail="min_price cannot exceed max_price")
    now = datetime.now(timezone.utc)
    query = db.query(Event)
    if q:
        pattern = "%" + q.strip().replace("%", "\\%").replace("_", "\\_") + "%"
        query = query.filter(or_(Event.name.ilike(pattern), Event.venue.ilike(pattern), Event.category.ilike(pattern)))
    if category:
        query = query.filter(func.lower(Event.category) == category.lower())
    if date_from:
        query = query.filter(Event.starts_at >= date_from)
    if date_to:
        query = query.filter(Event.starts_at <= date_to)
    if min_price is not None:
        query = query.filter(Event.ticket_price >= min_price)
    if max_price is not None:
        query = query.filter(Event.ticket_price <= max_price)
    events = query.order_by(Event.starts_at.asc()).all()
    return [event for event in events if as_utc(event.starts_at) > now]


@app.post("/api/events", response_model=EventOut, status_code=201)
def create_event(payload: EventInput, db: Session = Depends(get_db), _: User = Depends(admin_user)):
    return business_call(BookingService(db).create_event, payload.model_dump())


@app.put("/api/events/{event_id}", response_model=EventOut)
def update_event(event_id: int, payload: EventUpdate, db: Session = Depends(get_db), _: User = Depends(admin_user)):
    data = payload.model_dump(exclude_unset=True)
    if any(value is None for value in data.values()):
        raise HTTPException(status_code=422, detail="Event fields cannot be null")
    return business_call(BookingService(db).update_event, event_id, data)


@app.delete("/api/events/{event_id}", status_code=204)
def delete_event(event_id: int, db: Session = Depends(get_db), _: User = Depends(admin_user)):
    business_call(BookingService(db).delete_event, event_id)
    return Response(status_code=204)


@app.post("/api/events/{event_id}/book", response_model=BookingOut, status_code=201)
def book(event_id: int, payload: TicketRequest, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return business_call(BookingService(db).book, user, event_id, payload.tickets)


@app.post("/api/events/{event_id}/add-seats", response_model=EventOut)
def add_seats(event_id: int, payload: SeatRequest, db: Session = Depends(get_db), _: User = Depends(admin_user)):
    return business_call(BookingService(db).add_seats, event_id, payload.seats)


@app.get("/api/bookings/me", response_model=list[BookingOut])
def my_bookings(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.query(Booking).filter_by(user_id=user.id).order_by(Booking.booked_at.desc()).all()


@app.post("/api/bookings/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(booking_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return business_call(BookingService(db).cancel, user, booking_id)
