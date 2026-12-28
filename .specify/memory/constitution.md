# Airbnb Bed by Midnight Constitution

## Core Principles

### I. AirCover Rules Are the Source of Truth

The binding policy for this incident is `data/AirCover Rebooking and Refund Rules - Lisbon Check-In Incident.md`. Ticket facts come from `data/Lisbon Stranded Guest Tickets (16 Nov 2026).csv`. Open-home facts come from `data/Lisbon Open Listings Export (16 Nov 2026).csv`. Code, specs, and plans must follow that ruling. If a spec and the ruling disagree, the ruling wins.

### II. Safety Tickets Always Go to a Human

If any one of the five safety conditions appears in `guest_message`, a live Trust and Safety agent takes the case. This applies even when `guest_requested` is a refund, a callback, or a rebooking. The guest does not need to use the word "safety". The five conditions are `injury_or_medical_need`, `threat_or_violence`, `nowhere_safe_to_wait`, `unaccompanied_minor`, and `stated_fear_of_person`. Before hand-off, the only allowed action is `handoff_to_safety_agent`. `issue_refund` and `hold_booking` are forbidden.

### III. One Remedy Per Stay

A guest who is rebooked does not also receive a refund for those nights. A refund closes the stay. A refund never exceeds the ticket's `total_paid`.

### IV. Comparable Homes Must Pass Every Listing Test

An open listing is comparable only if it covers the stay dates, fits the party, has enough bedrooms, has `status` = `available`, and has `nightly_price` ≤ 1.20 × the original nightly price. Neighbourhood is a preference, not a pass or fail test. A home above the 120% ceiling is not offered on 16 November 2026.

### V. Every Guest Is Covered Before Midnight

Every guest has a bed, a refund, or a live safety agent before midnight on 16 November 2026.

## Data and Privacy

Inputs stay in `data/`. Do not move the AirCover rules, the tickets CSV, or the listings CSV into `.specify/`. Ticket files contain guest names and messages. Do not copy those personal details into logs, examples, or public notes unless the task requires a ticket ID.

## Development Workflow

Use Spec Kit for feature work: constitution, specify, plan, tasks, implement, converge. Keep feature artifacts under `specs/`. Classify tickets from the AirCover rules and `guest_message`, not from `guest_requested` alone. Compare results with `expected_outcome` when that column is present.

## Governance

This constitution governs specs, plans, and code in this repo. Amendments must keep the AirCover ruling as the source of truth. A change that weakens a safety hand-off, raises a refund above `total_paid`, or offers a home above the 120% ceiling is not allowed for this incident.

**Version**: 1.0.1 | **Ratified**: 2026-12-24 | **Last Amended**: 2026-12-27
