from typing import Any, Dict, List

from .calcom import CalComClient
from .config import Settings


TOOL_DEFS: List[Dict[str, Any]] = [
    {
        "name": "list_event_types",
        "description": (
            "List the user's cal.com event types (id, title, length, slug). "
            "Call this to resolve which event type to book before calling "
            "find_slots or create_booking."
        ),
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "find_slots",
        "description": (
            "Find available booking times for an event type within a date range. "
            "Returns open slots grouped by date. Use this to propose concrete "
            "times before booking."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "eventTypeId": {
                    "type": "integer",
                    "description": "Event type id from list_event_types",
                },
                "start": {
                    "type": "string",
                    "description": "Range start, ISO 8601 (e.g. 2026-06-18T00:00:00Z)",
                },
                "end": {"type": "string", "description": "Range end, ISO 8601"},
                "timeZone": {
                    "type": "string",
                    "description": "IANA timezone, e.g. America/New_York",
                },
            },
            "required": ["eventTypeId", "start", "end", "timeZone"],
        },
    },
    {
        "name": "list_bookings",
        "description": "List the user's bookings filtered by status.",
        "parameters": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["upcoming", "past", "cancelled"]}
            },
            "required": ["status"],
        },
    },
    {
        "name": "create_booking",
        "description": (
            "Book a new event at a specific start time. Confirm the event type, "
            "time, and attendee with the user before calling this."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "eventTypeId": {"type": "integer"},
                "start": {"type": "string", "description": "Booking start, ISO 8601 in UTC"},
                "attendeeName": {"type": "string"},
                "attendeeEmail": {"type": "string"},
                "timeZone": {"type": "string", "description": "Attendee IANA timezone"},
            },
            "required": [
                "eventTypeId",
                "start",
                "attendeeName",
                "attendeeEmail",
                "timeZone",
            ],
        },
    },
    {
        "name": "cancel_booking",
        "description": (
            "Cancel a booking by its uid (from list_bookings). Confirm which "
            "event the user means before calling this."
        ),
        "parameters": {
            "type": "object",
            "properties": {"bookingUid": {"type": "string"}, "reason": {"type": "string"}},
            "required": ["bookingUid"],
        },
    },
    {
        "name": "reschedule_booking",
        "description": (
            "Reschedule a booking (by uid) to a new start time. Confirm the "
            "event and new time before calling this."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "bookingUid": {"type": "string"},
                "newStart": {"type": "string", "description": "New start, ISO 8601 in UTC"},
                "reason": {"type": "string"},
            },
            "required": ["bookingUid", "newStart"],
        },
    },
]


TOOL_LABELS = {
    "list_event_types": ("Looking up your event types...", "Looked up event types"),
    "find_slots": ("Checking availability...", "Checked availability"),
    "list_bookings": ("Checking your calendar...", "Checked your calendar"),
    "create_booking": ("Booking...", "Booked"),
    "cancel_booking": ("Cancelling...", "Cancelled"),
    "reschedule_booking": ("Rescheduling...", "Rescheduled"),
}


def openai_tools() -> List[Dict[str, Any]]:
    return [{"type": "function", "function": item} for item in TOOL_DEFS]


def anthropic_tools() -> List[Dict[str, Any]]:
    return [
        {
            "name": item["name"],
            "description": item["description"],
            "input_schema": item["parameters"],
        }
        for item in TOOL_DEFS
    ]


def tool_label(name: str, done: bool = False) -> str:
    active_done = TOOL_LABELS.get(name)
    if active_done:
        return active_done[1 if done else 0]
    return ("Ran %s" if done else "Running %s...") % name


def run_tool(
    name: str,
    tool_input: Dict[str, Any],
    *,
    client: CalComClient,
    settings: Settings,
) -> Any:
    if name == "list_event_types":
        return client.list_event_types(settings.calcom_username)
    if name == "find_slots":
        return client.find_slots(
            event_type_id=int(tool_input["eventTypeId"]),
            start=str(tool_input["start"]),
            end=str(tool_input["end"]),
            time_zone=str(tool_input["timeZone"]),
        )
    if name == "list_bookings":
        return client.list_bookings(status=str(tool_input["status"]))
    if name == "create_booking":
        return client.create_booking(
            event_type_id=int(tool_input["eventTypeId"]),
            start=str(tool_input["start"]),
            attendee_name=str(tool_input["attendeeName"]),
            attendee_email=str(tool_input["attendeeEmail"]),
            time_zone=str(tool_input["timeZone"]),
        )
    if name == "cancel_booking":
        return client.cancel_booking(
            booking_uid=str(tool_input["bookingUid"]),
            reason=str(tool_input["reason"]) if tool_input.get("reason") else None,
        )
    if name == "reschedule_booking":
        return client.reschedule_booking(
            booking_uid=str(tool_input["bookingUid"]),
            new_start=str(tool_input["newStart"]),
            reason=str(tool_input["reason"]) if tool_input.get("reason") else None,
        )
    raise ValueError("Unknown tool: %s" % name)
