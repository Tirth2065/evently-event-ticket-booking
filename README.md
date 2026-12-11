# Evently — Event Ticket Booking

A full-stack event ticket booking system built as the Incubyte TDD assessment. Evently pairs a FastAPI/SQLite API with a responsive React single-page app. The booking service owns seat inventory and keeps each confirmed booking's price as a point-in-time snapshot.

## Features

- Email registration and login with PBKDF2 password hashes and signed, expiring JWTs.
- Public upcoming-event discovery and search across name, venue, category, date, and price ranges.
- Admin-only event creation, editing, deletion, and seat additions. Configure an administrator with `ADMIN_EMAIL` and `ADMIN_PASSWORD`; public registration always creates a regular user.
- Authenticated ticket booking, booking history, and owner-only cancellation before an event begins.
- Strict whole-ticket validation, unique normalized event codes, decimal currency storage, and atomic inventory updates to prevent overselling or double-restocking.
- Responsive React UI with registration, search/filter controls, event cards, ticket quantity controls, booking history, and admin forms.

## Stack

- **Backend:** Python 3.10+, FastAPI, SQLAlchemy, SQLite (a persistent file database by default).
- **Frontend:** React, Vite, Tailwind CSS, HTML5, and CSS3.
- **TDD:** pytest service and HTTP API tests, including validation, authentication, role checks, inventory, ownership, search, and price snapshots.

## Run locally

Install Python 3.11+ and Node.js 20+.

### Backend

From the project root:

```bash
uv sync --extra test
ADMIN_EMAIL=admin@example.com ADMIN_PASSWORD='choose-a-long-password' \
JWT_SECRET='replace-with-a-long-random-secret' \
uv run uvicorn app.main:app --app-dir backend --reload
```

The API creates `event_booking.db` in the current directory on first start and provisions the configured admin account. Set a distinct random `JWT_SECRET` for every deployed environment. The default signing secret is only suitable for local development. The OpenAPI page is at <http://localhost:8000/docs>.

### Frontend

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` calls to `http://localhost:8000` during development. The event calendar starts empty; add events using the configured admin account, or insert the sample events below.

### Optional demo data

With the backend environment installed, run this once from the project root:

```bash
uv run -- python scripts/seed_demo.py
```

The script adds five upcoming sample events and is safe to run more than once. The SQLite database is local runtime state and is not committed.

## Run tests and build

From the project root:

```bash
uv run --extra test pytest -q
```

Build the frontend:

```bash
cd frontend
npm run build
```

The latest verified test output is saved in [`TEST_REPORT.md`](TEST_REPORT.md).

## Screenshots

Desktop and mobile captures are saved from the running app with `cd frontend && npm run screenshots`.
This capture script uses the installed Google Chrome app; set `CHROME_PATH` if Chrome is installed elsewhere.

![Evently desktop view](screenshots/evently-desktop.png)

![Evently mobile view](screenshots/evently-mobile.png)

## API outline

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | `/api/auth/register` | Public | Register a regular account |
| POST | `/api/auth/login` | Public | Obtain a bearer token |
| GET | `/api/events` | Public | List upcoming events |
| GET | `/api/events/search?q=&category=&date_from=&date_to=&min_price=&max_price=` | Public | Search and filter upcoming events |
| POST | `/api/events` | Admin | Create an event |
| PUT | `/api/events/{id}` | Admin | Update event details |
| DELETE | `/api/events/{id}` | Admin | Delete an event with no booking history |
| POST | `/api/events/{id}/book` | Signed-in user | Book `{ "tickets": 2 }` |
| POST | `/api/events/{id}/add-seats` | Admin | Add `{ "seats": 50 }` |
| GET | `/api/bookings/me` | Signed-in user | List the caller's bookings |
| POST | `/api/bookings/{id}/cancel` | Booking owner | Cancel before the event starts |

Send protected API requests with `Authorization: Bearer <access_token>`. Invalid ticket counts, unavailable seats, duplicate event codes, wrong booking owners, and late or duplicate cancellations return clear errors without incorrectly changing inventory.

## Data and safety notes

- Ticket prices and booking totals use fixed two-decimal database fields. A booking keeps the event price at the time of purchase.
- Ticket booking performs a conditional database update, so simultaneous requests cannot reserve more seats than remain.
- Cancellation changes booking status once and restores seats in the same database transaction.
- User-controlled registration cannot set the `admin` role. Admin provisioning only grants the role when the configured credentials match an already-existing account.
- The local database contains personal account records and is excluded from source control artifacts.

## My AI Usage

**Tool used:** OpenAI Codex (ChatGPT, GPT-6).

**How it was used:** Codex helped translate the assessment rules into service and API tests, implement the FastAPI and SQLAlchemy backend, build the React interface, and prepare the run documentation. The automated checks were run against the requirements. The available user and assistant chat messages are copied to [`prompts/codex-session.md`](prompts/codex-session.md); this chat interface has no direct transcript export.

**Reflection draft (review and personalize before submission):** AI assistance helped turn the written requirements into a broad first test matrix quickly. Iterating from test failures helped catch edge cases such as invalid ticket types, keeping the booked price after an event price change, duplicate cancellation, and preventing a pre-existing user from becoming an administrator. The implementation still needed review of the flows and database update semantics, followed by API tests and a frontend build. AI was most useful for scaffolding and adversarial test ideas; requirement interpretation and final review remain the applicant’s responsibility.

## Assessment submission checklist

- [x] Fresh implementation created in the requested workspace.
- [x] Backend behavior written test-first; current test output is recorded.
- [x] React SPA and SQLite-backed REST API.
- [x] Setup and run instructions and the required AI usage section.
- [x] Save desktop and mobile application screenshots in `screenshots/` and embed them here.
- [x] Prompt-history copy in `prompts/`.
- [x] Create and verify the local Git bundle [`tirth2065.bundle`](tirth2065.bundle).
- [ ] Upload the chosen repository or bundle through the assessment's submission form by **13 December 2026, 10:00 PM IST**.

The project has a local Git history. It has not been pushed to GitHub because this session could not access Chrome or connect GitHub.
