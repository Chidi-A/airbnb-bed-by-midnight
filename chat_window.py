import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

import asyncio
from typing import Any

from langchain_core.messages import AIMessage, ToolMessage

from mcp_client import booking_tools
from team import build_team

REQUIRED = ("ticket_id", "reservation_id", "guest_message")
OPTIONAL = (
    "opened_at",
    "guest_name",
    "guest_language",
    "original_listing_id",
    "original_listing_title",
    "neighborhood",
    "property_type",
    "bedrooms",
    "party_size",
    "check_in_date",
    "check_out_date",
    "nightly_price",
    "total_paid",
    "host_id",
    "host_cancelled_at",
    "host_last_reply_at",
    "guest_requested",
)
ACTION_OUTCOME = {
    "handoff_to_safety_agent": "safety hand-off",
    "hold_booking": "rebooking card",
    "issue_refund": "refund confirmation",
}
BOOKING_TOOLS = {
    "lookup_reservation",
    "search_open_listings",
    "hold_booking",
    "issue_refund",
    "message_host",
    "handoff_to_safety_agent",
}


def missing_required(ticket: dict[str, Any]) -> list[str]:
    return [name for name in REQUIRED if not str(ticket.get(name, "")).strip()]


def payload(ticket: dict[str, Any]) -> str:
    lines = []
    for key in REQUIRED + OPTIONAL:
        if key in ticket and str(ticket[key]).strip():
            lines.append(f"{key}: {ticket[key]}")
    lines.append("Handle this ticket. Use the booking tools. Do not guess a listing_id.")
    return "\n".join(lines)


def collect_tool_calls(messages) -> list[dict[str, str]]:
    calls = []
    for message in messages:
        if isinstance(message, ToolMessage) and message.name in BOOKING_TOOLS:
            calls.append({"name": message.name, "result": str(message.content)})
        elif isinstance(message, AIMessage) and message.tool_calls:
            for call in message.tool_calls:
                if call["name"] in BOOKING_TOOLS and not any(
                    row["name"] == call["name"] and row.get("args") == str(call.get("args", {}))
                    for row in calls
                ):
                    calls.append(
                        {
                            "name": call["name"],
                            "args": str(call.get("args", {})),
                            "result": "",
                        }
                    )
    return calls


def last_reply(messages) -> str:
    for message in reversed(messages):
        if isinstance(message, AIMessage) and str(message.content).strip():
            return str(message.content).strip()
    return "No reply from the team."


def outcome_from(tool_calls: list[dict[str, str]]) -> str:
    for call in reversed(tool_calls):
        if call["name"] in ACTION_OUTCOME and call.get("result"):
            if '"ok": true' in call["result"].lower() or '"ok":true' in call["result"].lower():
                return ACTION_OUTCOME[call["name"]]
    return "unresolved"


async def handle_ticket(ticket: dict[str, Any]) -> dict[str, Any]:
    missing = missing_required(ticket)
    if missing:
        return {
            "reply": "Missing required field(s): " + ", ".join(missing),
            "tool_calls": [],
            "outcome": "unresolved",
        }

    async with booking_tools() as tools:
        team = build_team(tools)
        result = await team.ainvoke(
            {"messages": [{"role": "user", "content": payload(ticket)}]}
        )

    messages = result["messages"]
    tool_calls = collect_tool_calls(messages)
    return {
        "reply": last_reply(messages),
        "tool_calls": tool_calls,
        "outcome": outcome_from(tool_calls),
    }


ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "index.html"
CSS = ROOT / "style.css"


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path in {"/", "/index.html"}:
            self._send(200, INDEX.read_bytes(), "text/html; charset=utf-8")
            return
        if path == "/styles.css":
            self._send(200, CSS.read_bytes(), "text/css; charset=utf-8")
            return
        self._send(404, b"Not found", "text/plain; charset=utf-8")

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/handle":
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            ticket = json.loads(self.rfile.read(length).decode("utf-8"))
            ticket.pop("expected_outcome", None)
            result = LOOP.run_until_complete(handle_ticket(ticket))
            body = json.dumps(result).encode("utf-8")
            self._send(200, body, "application/json; charset=utf-8")
        except Exception as exc:
            body = json.dumps(
                {
                    "reply": f"Request failed: {exc}",
                    "tool_calls": [],
                    "outcome": "unresolved",
                }
            ).encode("utf-8")
            self._send(500, body, "application/json; charset=utf-8")


LOOP = asyncio.new_event_loop()
asyncio.set_event_loop(LOOP)

if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8000), Handler)
    print("Open http://127.0.0.1:8000")
    server.serve_forever()