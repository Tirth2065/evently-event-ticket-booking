# Test report

**Run date:** 11 December 2026 (IST)  
**Backend command:** `uv run --extra test pytest -q`  
**Result:** **32 passed** in 1.55 seconds; no warnings.

The suite covers password registration and login, malformed and tampered tokens, regular-user and administrator authorization, duplicate event codes, event search by text and price, strict ticket counts, booking totals and price snapshots, atomic seat decrement, seat additions, booking ownership, duplicate and late cancellation, inventory restoration, and protection against elevating an existing account during administrator provisioning.

**Frontend command:** `cd frontend && npm run build`  
**Result:** passed with Vite 8.4.2; 1,566 modules transformed.

**Screenshots:** desktop and mobile captures were saved from the local React app after seeding five sample events. Both show the event listings and booking controls.
