"""Insert tasteful sample events for local screenshots and demos."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models import Event  # noqa: E402


def main():
    Base.metadata.create_all(engine)
    today = datetime.now(timezone.utc)
    samples = [
        ("AFTER-06", "After Hours at the Museum", "Modern Art Museum", "theatre", 4, 850.00, 36),
        ("SUNDAY-SOUL", "Sunday Soul Sessions", "The Green Room", "concert", 7, 1200.00, 18),
        ("CITY-OPEN", "The City Open", "Riverside Courts", "sports", 10, 650.00, 82),
        ("TABLE-FOR-8", "A Table for Eight", "Casa Limon", "food", 14, 1750.00, 12),
        ("FUTURE-FEST", "Future, Together", "The Foundry", "conference", 19, 2100.00, 65),
    ]
    session = SessionLocal()
    try:
        existing = {code for (code,) in session.query(Event.code).all()}
        for code, name, venue, category, days, price, seats in samples:
            if code not in existing:
                session.add(Event(code=code, name=name, venue=venue, category=category,
                                  starts_at=today + timedelta(days=days, hours=19),
                                  ticket_price=price, seats_available=seats))
        session.commit()
        print(f"Demo data ready. Added {sum(1 for row in samples if row[0] not in existing)} events.")
    finally:
        session.close()


if __name__ == "__main__":
    main()
