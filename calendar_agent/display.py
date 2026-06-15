from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from rich.table import Table

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None  # type: ignore


def bookings_from_tool_result(name: str, data: Any) -> List[Dict[str, Any]]:
    if name == "list_bookings" and isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if name in {"create_booking", "reschedule_booking", "cancel_booking"} and isinstance(data, dict):
        return [data]
    return []


def booking_table(bookings: List[Dict[str, Any]], default_timezone: str) -> Table:
    table = Table(show_header=True, header_style="bold")
    table.add_column("Title")
    table.add_column("When")
    table.add_column("Attendee")
    table.add_column("Status")
    for booking in bookings:
        attendee = _first_attendee(booking)
        attendee_tz = attendee.get("timeZone") if attendee else None
        attendee_label = ""
        if attendee:
            attendee_label = attendee.get("name") or ""
            if attendee.get("email"):
                attendee_label = ("%s <%s>" % (attendee_label, attendee["email"])).strip()
        table.add_row(
            str(booking.get("title") or "Booking"),
            format_range(
                booking.get("start"),
                booking.get("end"),
                attendee_tz or default_timezone,
            ),
            attendee_label,
            str(booking.get("status") or ""),
        )
    return table


def format_range(start: Optional[str], end: Optional[str], time_zone: Optional[str]) -> str:
    if not start:
        return ""
    start_dt = _parse_iso(start)
    end_dt = _parse_iso(end) if end else None
    if time_zone and ZoneInfo is not None:
        try:
            tz = ZoneInfo(time_zone)
            start_dt = start_dt.astimezone(tz)
            if end_dt:
                end_dt = end_dt.astimezone(tz)
        except Exception:
            pass
    start_text = _format_dt(start_dt, include_date=True)
    if not end_dt:
        return start_text
    return "%s - %s" % (start_text, _format_dt(end_dt, include_date=False))


def _first_attendee(booking: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    attendees = booking.get("attendees")
    if isinstance(attendees, list) and attendees and isinstance(attendees[0], dict):
        return attendees[0]
    return None


def _parse_iso(value: Optional[str]) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


def _format_dt(value: datetime, *, include_date: bool) -> str:
    pattern = "%a %b %d, %I:%M %p" if include_date else "%I:%M %p"
    text = value.strftime(pattern)
    text = text.replace(" 0", " ")
    return text.lstrip("0")
