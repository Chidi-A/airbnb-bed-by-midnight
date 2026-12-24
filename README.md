# Airbnb Bed by Midnight

AirCover support for guests who could not check in to their Lisbon stay on 16 November 2026. Every guest needs a bed, a refund, or a live safety agent before midnight.

## Inputs

- `data/AirCover Rebooking and Refund Rules - Lisbon Check-In Incident.md` — binding policy
- `data/Lisbon Stranded Guest Tickets (16 Nov 2026).csv` — 60 stranded-guest tickets

The policy also refers to an open-listings export. That file is not in this repo yet.

## Ticket types

- **safety** — any of the five safety conditions is present; a live safety agent takes the case
- **refund** — the guest declines another home
- **rebooking** — the guest still needs a place

The current classification is in `specs/001-classify-tickets/ticket-types.md`.

## Spec Kit

- `.specify/memory/constitution.md` — project principles
- `specs/` — feature specs, plans, and tasks
- `.cursor/skills/` — Cursor Spec Kit skills

## Setup

```bash
uv sync
uv run python main.py
```
