import argparse
import asyncio
from pathlib import Path

import pandas as pd
from chat_window import handle_ticket

ROOT = Path(__file__).resolve().parent
TICKETS_PATH = ROOT / "data" / "Unseen Stranded Guest Tickets — 7 December Check-In Queue Extract.csv"
REPORT_PATH = ROOT / "reports" / "lisbon-december-results.md"

KEEP = [
    "ticket_id",
    "reservation_id",
    "neighborhood",
    "bedrooms",
    "party_size",
    "check_in_date",
    "check_out_date",
    "nightly_price",
    "total_paid",
    "guest_requested",
    "guest_message",
]

ACTION_OUTCOME = {
    "handoff_to_safety_agent": "safety",
    "hold_booking": "rebooking",
    "issue_refund": "refund",
}

def payload(row: pd.Series) -> str:
    lines = [f"{k}: {row[k]}" for k in KEEP]
    lines.append("Handle this ticket. Use the booking tools. Do not guess a listing_id.")
    return "\n".join(lines)

def last_action(messages) -> tuple[str, str]:
    for message in reversed(messages):
        name = None
        args = ""
        if isinstance(message, ToolMessage) and message.name in ACTION_OUTCOME:
            name = message.name
            args = str(message.content)[:200]
        elif isinstance(message, AIMessage) and message.tool_calls:
            for call in reversed(message.tool_calls):
                if call["name"] in ACTION_OUTCOME:
                    name = call["name"]
                    args = str(call.get("args", {}))
                    break
        if name:
            return ACTION_OUTCOME[name], f"{name} {args}"
    return "unknown", "no booking action"

async def run(limit: int | None) -> None:
    tickets = pd.read_csv(TICKETS_PATH)
    if limit:
        tickets = tickets.head(limit)
    rows = []
    for _, ticket in tickets.iterrows():
        ticket_id = ticket["ticket_id"]
        payload = ticket.drop(labels=["expected_outcome"]).to_dict()
        result = await handle_ticket(payload)
        outcome = result["outcome"]
        expected = str(ticket["expected_outcome"])
        mapped = {
            "safety hand-off": "safety",
            "refund confirmation": "refund",
            "rebooking card": "rebooking",
        }.get(outcome, outcome)
        match = "yes" if mapped == expected else "no"
        print(ticket_id, mapped, expected, match)
        rows.append(
            {
                "ticket_id": ticket_id,
                "outcome": mapped,
                "expected_outcome": expected,
                "match": match,
            }
        )
    REPORT_PATH.parent.mkdir(exist_ok=True)
    lines = [
    "# Lisbon December results",
    "",
    "| ticket_id | outcome | expected_outcome | match |",
    "| --- | --- | --- | --- |",
    ]
    for row in rows:
        lines.append(
            f"| {row['ticket_id']} | {row['outcome']} | {row['expected_outcome']} | {row['match']} |"
        )
    REPORT_PATH.write_text("\n".join(lines) + "\n")
    print(f"wrote {REPORT_PATH}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    asyncio.run(run(args.limit))