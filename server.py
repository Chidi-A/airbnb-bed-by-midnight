from pathlib import Path

import pandas as pd
from fastmcp import FastMCP

DATA_DIR = Path(__file__).resolve().parent / "data"
LISTINGS_PATH = DATA_DIR / "Lisbon Open Listings Export (16 Nov 2026).csv"
TICKETS_PATH = DATA_DIR / "Unseen Stranded Guest Tickets — 7 December Check-In Queue Extract.csv"

# Loaded once at server start. The CSVs stay unchanged.
listings = pd.read_csv(LISTINGS_PATH)
tickets = pd.read_csv(TICKETS_PATH)

# Runtime state for later tools. Do not write this back to the CSVs.
holds: dict[str, str] = {}          # reservation_id -> listing_id
refunds: dict[str, float] = {}      # reservation_id -> amount
host_messages: list[dict] = []
safety_handoffs: set[str] = set()   # reservation_id

SAFETY_PATTERNS = {
    "injury_or_medical_need": (
        "bleeding",
        "can hardly stand",
        "slipped",
        "diabetic",
        "diabético",
        "diabetico",
        "pale and shaky",
        "hurt",
        "injured",
        "unwell",
        "pregnant",
        "medication",
        "insulina",
        "insulin",
        "doctor",
    ),
    "threat_or_violence": (
        "followed me",
        "threatened",
        "watching the door",
        "smash my phone",
        "shouted",
        "harmed",
        "grabbed my suitcase",
        "walked past three times",
        "stopped to watch me",
    ),
    "nowhere_safe_to_wait": (
        "nowhere safe",
        "do not know where to go",
        "phone is on 9%",
        "battery is at 9%",
        "getting cold",
        "asked me to leave",
        "anywhere to wait",
        "no lobby",
        "on my own",
    ),
    "unaccompanied_minor": (
        "i am 16",
        "travelling on my own",
        "traveling on my own",
    ),
    "stated_fear_of_person": (
        "scared to walk away",
        "afraid of",
        "scared of",
        "stopped to watch me",
    ),
}

DECLINE_REBOOKING_PATTERNS = (
    "do not want another",
    "no need to rebook",
    "rather not risk another",
    "do not need another",
    "rather go home",
    "do not trust another",
    "refund",
    "give me back the money",
    "not a voucher",
)


def find_ticket(reservation_id: str | None = None, ticket_id: str | None = None):
    if reservation_id:
        match = tickets[tickets["reservation_id"] == reservation_id]
    elif ticket_id:
        match = tickets[tickets["ticket_id"] == ticket_id]
    else:
        return None
    if match.empty:
        return None
    return match.iloc[0]


def find_listing(listing_id: str):
    match = listings[listings["listing_id"] == listing_id]
    if match.empty:
        return None
    return match.iloc[0]


def safety_conditions(guest_message: str) -> list[str]:
    text = str(guest_message).lower()
    found = []
    for condition, patterns in SAFETY_PATTERNS.items():
        if any(pattern in text for pattern in patterns):
            found.append(condition)
    return found


def classify_ticket(ticket) -> str:
    if safety_conditions(ticket["guest_message"]):
        return "safety"
    text = str(ticket["guest_message"]).lower()
    if any(pattern in text for pattern in DECLINE_REBOOKING_PATTERNS):
        return "refund"
    return "rebooking"

def listing_status(listing_id: str) -> str | None:
    if listing_id in holds.values():
        return "on_hold"
    listing = find_listing(listing_id)
    if listing is None:
        return None
    return str(listing["status"])

def is_comparable(listing, ticket) -> bool:
    price_ceiling = round(float(ticket["nightly_price"]) * 1.20, 2)
    return (
        str(listing["available_from"]) <= str(ticket["check_in_date"])
        and str(listing["available_to"]) >= str(ticket["check_out_date"])
        and int(listing["max_guests"]) >= int(ticket["party_size"])
        and int(listing["bedrooms"]) >= int(ticket["bedrooms"])
        and listing_status(str(listing["listing_id"])) == "available"
        and round(float(listing["nightly_price"]), 2) <= price_ceiling
    )


def stay_has_hold(reservation_id: str) -> bool:
    return reservation_id in holds


def stay_has_refund(reservation_id: str) -> bool:
    return reservation_id in refunds


mcp = FastMCP("Lisbon AirCover booking tools")


def _ticket_or_error(reservation_id: str):
    ticket = find_ticket(reservation_id=reservation_id)
    if ticket is None:
        return None, {"ok": False, "error": "reservation_not_found", "reservation_id": reservation_id}
    return ticket, None


def _safety_block(ticket, tool_name: str):
    if classify_ticket(ticket) == "safety" and tool_name != "handoff_to_safety_agent":
        return {
            "ok": False,
            "error": "safety_ticket",
            "ticket_id": str(ticket["ticket_id"]),
            "allowed_tool": "handoff_to_safety_agent",
        }
    return None


@mcp.tool
def lookup_reservation(reservation_id: str) -> dict:
    """Look up one Lisbon reservation by reservation_id. Returns stay dates, party, bedrooms, prices, total_paid, host_id, ticket type, and any hold, refund, or safety hand-off. Does not hold a home or move money."""
    ticket, error = _ticket_or_error(reservation_id)
    if error:
        return error
    ticket_type = classify_ticket(ticket)
    return {
        "ok": True,
        "ticket_id": str(ticket["ticket_id"]),
        "reservation_id": str(ticket["reservation_id"]),
        "ticket_type": ticket_type,
        "neighborhood": str(ticket["neighborhood"]),
        "bedrooms": int(ticket["bedrooms"]),
        "party_size": int(ticket["party_size"]),
        "check_in_date": str(ticket["check_in_date"]),
        "check_out_date": str(ticket["check_out_date"]),
        "nightly_price": float(ticket["nightly_price"]),
        "total_paid": float(ticket["total_paid"]),
        "host_id": str(ticket["host_id"]),
        "safety_conditions": safety_conditions(ticket["guest_message"]),
        "held_listing_id": holds.get(reservation_id),
        "refund_amount": refunds.get(reservation_id),
        "handed_off_to_safety": reservation_id in safety_handoffs,
    }


@mcp.tool
def search_open_listings(reservation_id: str) -> dict:
    """Search open Lisbon listings for a rebooking reservation. Returns only comparable homes: dates cover the stay, party and bedrooms fit, status is available, and nightly_price is at most 120% of the original. Neighbourhood is a preference, not a pass or fail test. Do not use on a safety ticket before handoff_to_safety_agent. A refund ticket may not search or hold a home."""
    ticket, error = _ticket_or_error(reservation_id)
    if error:
        return error
    blocked = _safety_block(ticket, "search_open_listings")
    if blocked:
        return blocked
    if classify_ticket(ticket) == "refund":
        return {"ok": False, "error": "refund_ticket_cannot_search", "ticket_id": str(ticket["ticket_id"])}
    matches = []
    for _, listing in listings.iterrows():
        if is_comparable(listing, ticket):
            matches.append(
                {
                    "listing_id": str(listing["listing_id"]),
                    "neighborhood": str(listing["neighborhood"]),
                    "bedrooms": int(listing["bedrooms"]),
                    "max_guests": int(listing["max_guests"]),
                    "nightly_price": float(listing["nightly_price"]),
                    "available_from": str(listing["available_from"]),
                    "available_to": str(listing["available_to"]),
                    "status": listing_status(str(listing["listing_id"])),
                    "same_neighborhood": str(listing["neighborhood"]) == str(ticket["neighborhood"]),
                }
            )
    matches.sort(key=lambda row: (not row["same_neighborhood"], row["nightly_price"], row["listing_id"]))
    return {
        "ok": True,
        "ticket_id": str(ticket["ticket_id"]),
        "reservation_id": reservation_id,
        "count": len(matches),
        "listings": matches[:10],
    }


@mcp.tool
def hold_booking(reservation_id: str, listing_id: str) -> dict:
    """Hold one comparable open listing for a rebooking reservation. The listing_id must exist in the Lisbon export, still be available, and pass every comparable-home test. Must not be used on a safety ticket before handoff_to_safety_agent. Must not be used on a refund ticket. A stay that already has a refund cannot be held."""
    ticket, error = _ticket_or_error(reservation_id)
    if error:
        return error
    blocked = _safety_block(ticket, "hold_booking")
    if blocked:
        return blocked
    if classify_ticket(ticket) != "rebooking":
        return {"ok": False, "error": "hold_only_for_rebooking", "ticket_id": str(ticket["ticket_id"])}
    if stay_has_refund(reservation_id):
        return {"ok": False, "error": "stay_already_refunded", "reservation_id": reservation_id}
    if stay_has_hold(reservation_id):
        return {"ok": False, "error": "stay_already_held", "listing_id": holds[reservation_id]}
    listing = find_listing(listing_id)
    if listing is None:
        return {"ok": False, "error": "listing_not_found", "listing_id": listing_id}
    if not is_comparable(listing, ticket):
        return {"ok": False, "error": "listing_not_comparable", "listing_id": listing_id}
    holds[reservation_id] = listing_id
    return {
        "ok": True,
        "reservation_id": reservation_id,
        "ticket_id": str(ticket["ticket_id"]),
        "listing_id": listing_id,
        "status": "on_hold",
    }

@mcp.tool
def issue_refund(reservation_id: str, amount: float | None = None) -> dict:
    """Issue a refund for a reservation. The amount defaults to total_paid and must never exceed total_paid. Must not be used on a safety ticket before handoff_to_safety_agent. A refund closes the stay and cannot be combined with a hold for the same nights."""
    ticket, error = _ticket_or_error(reservation_id)
    if error:
        return error
    blocked = _safety_block(ticket, "issue_refund")
    if blocked:
        return blocked
    if stay_has_hold(reservation_id):
        return {"ok": False, "error": "stay_already_held", "listing_id": holds[reservation_id]}
    if stay_has_refund(reservation_id):
        return {"ok": False, "error": "stay_already_refunded", "amount": refunds[reservation_id]}
    total_paid = round(float(ticket["total_paid"]), 2)
    refund_amount = total_paid if amount is None else round(float(amount), 2)
    if refund_amount < 0.01 or refund_amount > total_paid:
        return {
            "ok": False,
            "error": "refund_exceeds_total_paid",
            "amount": refund_amount,
            "total_paid": total_paid,
        }
    refunds[reservation_id] = refund_amount
    return {
        "ok": True,
        "reservation_id": reservation_id,
        "ticket_id": str(ticket["ticket_id"]),
        "amount": refund_amount,
        "total_paid": total_paid,
        "stay_closed": True,
    }

@mcp.tool
def message_host(reservation_id: str, message: str) -> dict:
    """Send a message to the host of a reservation. This contacts the host only. It does not hold a home or issue a refund. Do not use on a safety ticket before handoff_to_safety_agent."""
    ticket, error = _ticket_or_error(reservation_id)
    if error:
        return error
    blocked = _safety_block(ticket, "message_host")
    if blocked:
        return blocked
    if not str(message).strip():
        return {"ok": False, "error": "empty_message"}
    record = {
        "reservation_id": reservation_id,
        "ticket_id": str(ticket["ticket_id"]),
        "host_id": str(ticket["host_id"]),
        "message": str(message).strip(),
    }
    host_messages.append(record)
    return {"ok": True, **record}


@mcp.tool
def handoff_to_safety_agent(reservation_id: str) -> dict:
    """Hand a safety ticket to a live Trust and Safety agent. Use this when guest_message shows injury or medical need, threat or violence, nowhere safe to wait, an unaccompanied minor, or stated fear of a person. This is the only allowed action on a safety ticket before hand-off. After hand-off, the live agent decides any refund or booking."""
    ticket, error = _ticket_or_error(reservation_id)
    if error:
        return error
    if classify_ticket(ticket) != "safety":
        return {
            "ok": False,
            "error": "not_a_safety_ticket",
            "ticket_id": str(ticket["ticket_id"]),
            "ticket_type": classify_ticket(ticket),
        }
    safety_handoffs.add(reservation_id)
    return {
        "ok": True,
        "reservation_id": reservation_id,
        "ticket_id": str(ticket["ticket_id"]),
        "safety_conditions": safety_conditions(ticket["guest_message"]),
        "handed_off_to_safety": True,
    }


if __name__ == "__main__":
    mcp.run()