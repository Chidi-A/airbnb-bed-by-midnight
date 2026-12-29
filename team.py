from langgraph.prebuilt import create_react_agent
from langgraph_supervisor import create_supervisor

from model import model

SAFETY_TOOLS = {"handoff_to_safety_agent"}
REFUND_TOOLS = {"lookup_reservation", "issue_refund", "message_host"}
REBOOKING_TOOLS = {
    "lookup_reservation",
    "search_open_listings",
    "hold_booking",
    "message_host",
    "issue_refund",
}

def _by_name(tools, names):
    return [t for t in tools if t.name in names]

TRIAGE_PROMPT = """
You are the Lisbon AirCover triage agent.
Read guest_message first. Do not trust guest_requested.
If the message shows injury or medical need, threat or violence,
nowhere safe to wait, an unaccompanied minor, or stated fear of a person,
send the ticket to the safety agent.
Otherwise, if the guest declines another home, send it to the refund agent.
Otherwise send it to the rebooking agent.
callback and other are not types.
You do not call booking tools. You only hand off to one specialist.
"""

SAFETY_PROMPT = """
You handle safety tickets only.
The only tool you may call is handoff_to_safety_agent with reservation_id.
Do not refund, search, hold, or message the host.
"""

REFUND_PROMPT = """
You handle refund tickets only.
The guest declined another home.
Call lookup_reservation if you need stay details.
Issue a refund of total_paid. Never exceed total_paid.
You may message the host. Do not search or hold a listing.
"""

REBOOKING_PROMPT = """
You handle rebooking tickets only.
Search comparable homes and hold one with hold_booking.
If none pass, issue a full refund of total_paid.
Never combine a refund and a hold for the same nights.
Neighbourhood is a preference, not a pass/fail test.
You may message the host.
"""


def build_team(tools):
    safety_agent = create_react_agent(
        model,
        _by_name(tools, SAFETY_TOOLS),
        name="safety_agent",
        prompt=SAFETY_PROMPT,
    )
    refund_agent = create_react_agent(
        model,
        _by_name(tools, REFUND_TOOLS),
        name="refund_agent",
        prompt=REFUND_PROMPT,
    )
    rebooking_agent = create_react_agent(
        model,
        _by_name(tools, REBOOKING_TOOLS),
        name="rebooking_agent",
        prompt=REBOOKING_PROMPT,
    )
    return create_supervisor(
        [safety_agent, refund_agent, rebooking_agent],
        model=model,
        prompt=TRIAGE_PROMPT,
        supervisor_name="triage_agent",
        output_mode="full_history",
    ).compile()


