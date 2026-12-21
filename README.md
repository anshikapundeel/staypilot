# StayPilot
Hotel booking demo: search → map → room → simulated payment → confirmation → staff record. All hotels are fictional.

## Run
`docker compose up --build`, then open http://localhost:3000. Startup migrates and seeds. Reseed from scratch: `docker compose down -v`.
Staff view: `/staff`, user `staff`, password `demo-staff`. Local demo only.

## Walkthrough
Search Lisbon, click a map pin, open Rooms, Select, Hold room, Simulate success, then find the reference in the staff view. Repeat with failure. Try the planner: "quiet hotel in Lisbon for two adults under $180".

## Architecture and API
Next.js (proxies `/api`) → Django REST → PostgreSQL.

| Endpoint | Purpose |
|---|---|
| `GET /api/hotels` | checkin, checkout, guests, city, max_price, amenity, sort |
| `POST /api/bookings` | 10-minute hold, server price, idempotency key |
| `POST /api/bookings/{ref}/pay` | simulated success or failure |
| `GET /api/staff/bookings` | Basic auth |
| `POST /api/plan` | local rule-based planner over the same search |

Environment: `DB_HOST` (otherwise SQLite), `SECRET_KEY`, `BACKEND` (frontend proxy target, read at build time).

## Checks
`cd backend && python manage.py test stay` and `cd frontend && npm run build && npm run typecheck`.

## Not implemented
Stripe test mode and webhooks, external AI, photos, screenshots, browser end-to-end test, a concurrent PostgreSQL booking test, frontend lint, and a separate hotel detail URL (rooms expand in the list). Prices are a flat nightly rate. Availability is the seeded room count minus live bookings. The payment endpoint relies on the unguessable reference.

## AWS plan (nothing deployed)
Frontend on Amplify or ECS; Django on ECS Fargate with Gunicorn, `DEBUG` off and restricted hosts; RDS PostgreSQL; Secrets Manager; static assets through CloudFront. A future Stripe webhook needs a public HTTPS route on the load balancer with signature verification and stored event IDs.

## Later launch scope
Supplier inventory and booking APIs (supplier contracts), customer accounts (identity provider), languages and currencies (translation and exchange rates), email and WhatsApp (messaging providers), and production operations (monitoring, backups, rate limits, privacy and payment compliance).
