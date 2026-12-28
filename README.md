# Airbnb Bed by Midnight

AirCover support for guests who could not check in to their Lisbon stay on 16 November 2026. Every guest needs a bed, a refund, or a live safety agent before midnight.

## Inputs

- `data/AirCover Rebooking and Refund Rules - Lisbon Check-In Incident.md` — binding policy
- `data/Lisbon Stranded Guest Tickets (16 Nov 2026).csv` — 60 stranded-guest tickets
- `data/Lisbon Open Listings Export (16 Nov 2026).csv` — 450 open Lisbon listings

## Ticket types

- **safety** — any of the five safety conditions is present; a live safety agent takes the case
- **refund** — the guest declines another home
- **rebooking** — the guest still needs a place

The current classification is in `specs/001-classify-tickets/ticket-types.md`.

## Booking tools

`server.py` is a FastMCP server. It loads the tickets and listings once at start and exposes six tools. Start it with:

```bash
uv run python server.py
```

Key instructions:

- On a safety ticket, the only allowed action is `handoff_to_safety_agent`.
- `issue_refund` and `hold_booking` must not be used on a safety ticket before `handoff_to_safety_agent`.
- A refund never exceeds `total_paid`.
- A refund and a hold are never combined for the same nights.
- Search and hold only comparable homes: dates cover the stay, party and bedrooms fit, `status` is `available`, and `nightly_price` is at most 120% of the original.

### Tool list

**`lookup_reservation`**  
Inputs: `reservation_id: str`  
Description: Look up one Lisbon reservation by reservation_id. Returns stay dates, party, bedrooms, prices, total_paid, host_id, ticket type, and any hold, refund, or safety hand-off. Does not hold a home or move money.

**`search_open_listings`**  
Inputs: `reservation_id: str`  
Description: Search open Lisbon listings for a rebooking reservation. Returns only comparable homes: dates cover the stay, party and bedrooms fit, status is available, and nightly_price is at most 120% of the original. Neighbourhood is a preference, not a pass or fail test. Do not use on a safety ticket before handoff_to_safety_agent. A refund ticket may not search or hold a home.

**`hold_booking`**  
Inputs: `reservation_id: str, listing_id: str`  
Description: Hold one comparable open listing for a rebooking reservation. The listing_id must exist in the Lisbon export, still be available, and pass every comparable-home test. Must not be used on a safety ticket before handoff_to_safety_agent. Must not be used on a refund ticket. A stay that already has a refund cannot be held.

**`issue_refund`**  
Inputs: `reservation_id: str, amount: float | None = None`  
Description: Issue a refund for a reservation. The amount defaults to total_paid and must never exceed total_paid. Must not be used on a safety ticket before handoff_to_safety_agent. A refund closes the stay and cannot be combined with a hold for the same nights.

**`message_host`**  
Inputs: `reservation_id: str, message: str`  
Description: Send a message to the host of a reservation. This contacts the host only. It does not hold a home or issue a refund. Do not use on a safety ticket before handoff_to_safety_agent.

**`handoff_to_safety_agent`**  
Inputs: `reservation_id: str`  
Description: Hand a safety ticket to a live Trust and Safety agent. Use this when guest_message shows injury or medical need, threat or violence, nowhere safe to wait, an unaccompanied minor, or stated fear of a person. This is the only allowed action on a safety ticket before hand-off. After hand-off, the live agent decides any refund or booking.

### AirCover check: `issue_refund`

Description: "Issue a refund for a reservation. The amount defaults to total_paid and must never exceed total_paid. Must not be used on a safety ticket before handoff_to_safety_agent. A refund closes the stay and cannot be combined with a hold for the same nights."

This matches the AirCover refund cap ("The refund never exceeds the ticket's `total_paid`"), one remedy per stay ("A refund closes the stay. It is not combined with a rebooking for the same nights"), and the safety ban ("Forbidden before hand-off: `issue_refund`, `hold_booking`").

The description is looser than the ruling in three places. It defaults to `total_paid` but does not say a full refund is due when no comparable home exists or the guest declines rebooking. It does not state that a partial refund must be at least EUR 0.01. It does not say that after hand-off the live safety agent decides any refund.

## Spec Kit

- `.specify/memory/constitution.md` — project principles
- `specs/` — feature specs, plans, and tasks
- `.cursor/skills/` — Cursor Spec Kit skills

## Setup

```bash
uv sync
uv run python server.py
```
