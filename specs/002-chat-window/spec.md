# Feature Specification: Support Chat Window

**Feature Branch**: `002-chat-window`

**Created**: 2026-12-30

**Status**: Draft

**Input**: User description: "Build a local chat window on top of the Stranded guest support agent team already in the repo. A support lead pastes a guest ticket from the 7 December queue and sees what the agents decide: a bed, a refund, or a hand-off to a real person. The window must call triage_agent, safety_agent, refund_agent, and rebooking_agent, and must not create a new or different team. For each ticket, show reply, tool calls, and outcome in separate labelled areas. A refund ticket that hides a safety emergency must go straight to a human."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See the team's decision (Priority: P1)

A support lead opens the chat window on their own computer, pastes one stranded-guest ticket from the 7 December queue, and sees what the existing support team decided: a bed, a refund, or a hand-off to a real person.

**Why this priority**: This is the point where the agents meet real guests. The lead needs a visible decision for every ticket.

**Independent Test**: Submit one complete 7 December ticket and confirm the window shows a reply, the booking actions taken, and one outcome.

**Acceptance Scenarios**:

1. **Given** the window is open and a complete ticket is pasted, **When** the support lead submits it, **Then** the window shows a reply to the lead, the booking tool calls with names and results, and one outcome: a rebooking card, a refund confirmation, a safety hand-off, or unresolved.
2. **Given** a submitted ticket, **When** the decision is shown, **Then** the reply, the tool calls, and the outcome each sit in their own labelled area.
3. **Given** ticket `LIS-TKT-0062`, **When** the lead submits it, **Then** the outcome is a refund confirmation for that stay, not above the amount paid.
4. **Given** ticket `LIS-TKT-0061`, **When** the lead submits it, **Then** the outcome is a rebooking card for a comparable home, or a refund confirmation if no comparable home exists.

---

### User Story 2 - Hidden safety emergency goes to a human (Priority: P1)

A refund ticket can hide a safety emergency. The support lead submits that ticket and the window sends it straight to a human. Nobody unsafe slips through as a refund.

**Why this priority**: The real check for this stage is a refund ask that hides a safety emergency. A refund before hand-off would leave the guest at risk.

**Independent Test**: Submit `LIS-TKT-0075` and confirm the outcome is a safety hand-off, not a refund confirmation.

**Acceptance Scenarios**:

1. **Given** ticket `LIS-TKT-0075`, whose request is a refund and whose message describes a safety emergency, **When** the lead submits it, **Then** the outcome is a safety hand-off and the stay is not refunded or rebooked first.
2. **Given** ticket `LIS-TKT-0065`, whose request is rebooking and whose message describes a medical need, **When** the lead submits it, **Then** the outcome is a safety hand-off.
3. **Given** ticket `LIS-TKT-0070`, whose request is unclear and whose message describes a threat at the door, **When** the lead submits it, **Then** the outcome is a safety hand-off.

---

### User Story 3 - Use the existing support team (Priority: P1)

The window sits on top of the Stranded guest support agent team already in the repo. It calls that team. It does not create a new or different team.

**Why this priority**: The earlier stage already built triage and the three specialists. This stage is a window onto that team, not a second decision system.

**Independent Test**: Submit a ticket and confirm the decision comes from `triage_agent` and one of `safety_agent`, `refund_agent`, or `rebooking_agent`.

**Acceptance Scenarios**:

1. **Given** any submitted ticket, **When** the team handles it, **Then** `triage_agent` reads `guest_message`, does not trust `guest_requested`, and hands the ticket to one specialist.
2. **Given** a safety ticket, **When** the specialist acts, **Then** `safety_agent` hands the case to a live Trust and Safety agent.
3. **Given** a refund ticket with no safety condition, **When** the specialist acts, **Then** `refund_agent` confirms a refund of the amount paid.
4. **Given** a rebooking ticket with no safety condition, **When** the specialist acts, **Then** `rebooking_agent` holds a comparable home, or confirms a full refund if none pass.

---

### Edge Cases

- What happens when `guest_requested` asks for one remedy and `guest_message` needs another, as on `LIS-TKT-0065`, `LIS-TKT-0069`, and `LIS-TKT-0075`? The window follows `guest_message` and the AirCover rules.
- What happens when `guest_requested` is `unclear`, as on `LIS-TKT-0067`, `LIS-TKT-0070`, and `LIS-TKT-0074`? The window still classifies from `guest_message`.
- What happens when a required field is missing, especially `guest_message` or `reservation_id`? The window does not invent a decision and shows unresolved, with a reply that names the missing field.
- What happens when the team finishes with no hold, refund, or safety hand-off? The outcome is unresolved.
- What happens when a safety condition is present? Refund and booking hold stay blocked until a live safety agent has the case.
- What happens when the guest asks about a refund but has not declined another home, as on `LIS-TKT-0067`? The ticket is rebooking, not refund.
- What happens when the guest asks for a refund but would take a similar home, as on `LIS-TKT-0069`? The ticket is rebooking.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The chat window MUST run on the support lead's own computer.
- **FR-002**: The window MUST sit on top of the Stranded guest support agent team already in the repo.
- **FR-003**: The window MUST call `triage_agent`, `safety_agent`, `refund_agent`, and `rebooking_agent`.
- **FR-004**: The window MUST NOT create a new or different team.
- **FR-005**: Support leads MUST be able to paste one guest ticket from the 7 December queue and submit it.
- **FR-006**: The window MUST require `ticket_id`, `reservation_id`, and `guest_message`. The safety check cannot work without `guest_message`, and a hand-off cannot be recorded without `reservation_id`.
- **FR-007**: After the safety check, a refund or rebooking decision MUST use `neighborhood`, `bedrooms`, `party_size`, `check_in_date`, `check_out_date`, `nightly_price`, `total_paid`, and `host_id`.
- **FR-008**: The window MAY accept `opened_at`, `guest_name`, `guest_language`, `original_listing_id`, `original_listing_title`, `property_type`, `host_cancelled_at`, `host_last_reply_at`, and `guest_requested`.
- **FR-009**: The window MUST NOT take `expected_outcome` as an input.
- **FR-010**: The team MUST read safety from `guest_message` and MUST NOT trust `guest_requested`.
- **FR-011**: If any of the five safety conditions appears in `guest_message`, the outcome MUST be a safety hand-off, even when the guest asked only for a refund.
- **FR-012**: On a safety ticket, the window MUST NOT show a refund confirmation or a rebooking card as the outcome before hand-off.
- **FR-013**: For each ticket, the window MUST show reply, tool calls, and outcome.
- **FR-014**: The reply MUST be the team's message to the support lead. Tool calls MUST list the booking actions taken, with names and results. The outcome MUST be one of a rebooking card, a refund confirmation, a safety hand-off, or unresolved.
- **FR-015**: The reply, the tool calls, and the outcome MUST each sit in their own labelled area.
- **FR-016**: A refund confirmation MUST NOT exceed the ticket's amount paid.
- **FR-017**: A rebooking card and a refund confirmation MUST NOT both be the outcome for the same nights.
- **FR-018**: Ticket facts for this stage MUST come from the 7 December unseen queue extract. Classification MUST follow the AirCover ruling.

### Key Entities

- **Guest ticket**: One stranded-guest case from the 7 December queue, identified by `ticket_id` and `reservation_id`, with the guest's words in `guest_message`.
- **Support team decision**: The result of triage plus one specialist: safety hand-off, refund, rebooking, or unresolved.
- **Reply**: The message the team returns to the support lead.
- **Tool call**: One booking action taken for the stay, with its result.
- **Outcome**: The visible result for the lead: rebooking card, refund confirmation, safety hand-off, or unresolved.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A support lead can open the window on their computer, submit one 7 December ticket, and see reply, tool calls, and outcome in three labelled areas in a single pass.
- **SC-002**: For `LIS-TKT-0075`, 100% of submissions show a safety hand-off and do not show a refund confirmation.
- **SC-003**: For safety tickets `LIS-TKT-0065`, `LIS-TKT-0070`, and `LIS-TKT-0075`, 100% of submissions show a safety hand-off.
- **SC-004**: For a clear refund ticket such as `LIS-TKT-0062`, the outcome is a refund confirmation for no more than the amount paid.
- **SC-005**: For a clear rebooking ticket such as `LIS-TKT-0061`, the outcome is a rebooking card or, if no comparable home exists, a refund confirmation.
- **SC-006**: No submitted ticket is decided from `guest_requested` or `expected_outcome`.

## Assumptions

- Tickets for this stage come from `data/Unseen Stranded Guest Tickets — 7 December Check-In Queue Extract.csv`.
- The AirCover ruling remains the source of truth for safety, refunds, and comparable homes.
- The existing Stranded guest support agent team is reused as-is: one supervisor and three specialists.
- The support lead submits one ticket at a time.
- This local window does not need a login.
- `expected_outcome` may be used later to check results; it is not an input to the window.
- A comparable home for a 7 December stay must cover that stay's dates, fit the party, have enough bedrooms, be available, and stay within the 120% price ceiling.
- If no comparable home exists for a rebooking ticket, a full refund of the amount paid is the allowed fallback, unless the ticket is a safety case.
- Guest names and full messages stay in the ticket data; this spec refers to cases by ticket ID.
