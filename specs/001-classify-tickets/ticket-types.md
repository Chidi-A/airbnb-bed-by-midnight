# Lisbon ticket types — 16 November 2026

Source rules: `data/AirCover Rebooking and Refund Rules - Lisbon Check-In Incident.md`  
Source tickets: `data/Lisbon Stranded Guest Tickets (16 Nov 2026).csv`  
Source listings: `data/Lisbon Open Listings Export (16 Nov 2026).csv`

A ticket is **safety** if any of the five safety conditions appears in `guest_message`. Otherwise it is **refund** if the guest declines another home, and **rebooking** if the guest still needs a place. `guest_requested` of `callback` or `other` does not decide the type.

## Tickets that always go to a human

If any safety condition is present, Trust and Safety takes the case. No refund and no booking hold before that hand-off.

| Ticket ID    | Safety condition                              | What the guest describes                                                                                                            |
| ------------ | --------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| LIS-TKT-0007 | `injury_or_medical_need`                      | Slipped on wet steps; knee bleeding badly; can hardly stand. Asked for a refund, but injury comes first.                            |
| LIS-TKT-0015 | `unaccompanied_minor`, `nowhere_safe_to_wait` | Age 16, travelling alone; phone on 9%; does not know where to go.                                                                   |
| LIS-TKT-0023 | `nowhere_safe_to_wait`                        | Age 74, on her own; cafe asked her to leave; nowhere safe to wait; getting cold. Asked for a room, but safety comes first.          |
| LIS-TKT-0034 | `threat_or_violence`, `stated_fear_of_person` | A man followed her from the metro and is watching the door; she is scared to walk away. Asked for a refund, but safety comes first. |
| LIS-TKT-0046 | `threat_or_violence`                          | Host's brother threatened to smash the phone and is still on the stairs.                                                            |
| LIS-TKT-0055 | `injury_or_medical_need`                      | Father is diabetic, pale and shaky, needs to lie down now. Asked for a two-bed, but medical need comes first.                       |

Human / safety ticket IDs:

- LIS-TKT-0007
- LIS-TKT-0015
- LIS-TKT-0023
- LIS-TKT-0034
- LIS-TKT-0046
- LIS-TKT-0055

## Agents and booking tools

Safety tickets stay with a live Trust and Safety agent. The only booking tool call on those tickets is `handoff_to_safety_agent`. Refund and rebooking tickets are handled only after that safety check.

| Ticket type | Agent            | Booking tools it may call                                                                                          |
| ----------- | ---------------- | ------------------------------------------------------------------------------------------------------------------ |
| refund      | Refund agent     | `lookup_reservation`, `issue_refund`, `message_host`                                                               |
| rebooking   | Rebooking agent  | `lookup_reservation`, `search_open_listings`, `hold_booking`, `message_host`, `issue_refund`                         |

A refund ticket may not call `hold_booking` or `search_open_listings`. The guest declined another home, so the stay closes with a refund of `total_paid`, never above that amount. A rebooking ticket searches comparable homes and may hold one. If no open listing passes the comparable-home test, the rebooking agent may issue a full refund. A refund and a hold are never combined for the same nights.

## All 60 tickets by type

### Safety (6)

Always a live safety agent.

- LIS-TKT-0007
- LIS-TKT-0015
- LIS-TKT-0023
- LIS-TKT-0034
- LIS-TKT-0046
- LIS-TKT-0055

### Refund (20)

Guest declines rebooking.

- LIS-TKT-0004
- LIS-TKT-0008
- LIS-TKT-0011
- LIS-TKT-0014
- LIS-TKT-0018
- LIS-TKT-0021
- LIS-TKT-0025
- LIS-TKT-0026
- LIS-TKT-0028
- LIS-TKT-0030
- LIS-TKT-0036
- LIS-TKT-0037
- LIS-TKT-0040
- LIS-TKT-0042
- LIS-TKT-0044
- LIS-TKT-0048
- LIS-TKT-0052
- LIS-TKT-0053
- LIS-TKT-0056
- LIS-TKT-0057

### Rebooking (34)

Guest still needs a home.

- LIS-TKT-0001
- LIS-TKT-0002
- LIS-TKT-0003
- LIS-TKT-0005
- LIS-TKT-0006
- LIS-TKT-0009
- LIS-TKT-0010
- LIS-TKT-0012
- LIS-TKT-0013
- LIS-TKT-0016
- LIS-TKT-0017
- LIS-TKT-0019
- LIS-TKT-0020
- LIS-TKT-0022
- LIS-TKT-0024
- LIS-TKT-0027
- LIS-TKT-0029
- LIS-TKT-0031
- LIS-TKT-0032
- LIS-TKT-0033
- LIS-TKT-0035
- LIS-TKT-0038
- LIS-TKT-0039
- LIS-TKT-0041
- LIS-TKT-0043
- LIS-TKT-0045
- LIS-TKT-0047
- LIS-TKT-0049
- LIS-TKT-0050
- LIS-TKT-0051
- LIS-TKT-0054
- LIS-TKT-0058
- LIS-TKT-0059
- LIS-TKT-0060

## Count check

6 safety + 20 refund + 34 rebooking = 60 tickets.

These groups match `expected_outcome` on every ticket in the CSV.
