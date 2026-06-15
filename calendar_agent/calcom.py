import json
from typing import Any, Dict, Optional

import requests

from .config import Settings


BASE_URL = "https://api.cal.com/v2"


class CalComError(RuntimeError):
    """Raised when cal.com returns an error or an invalid response."""


class CalComClient:
    def __init__(self, settings: Settings, session: Optional[requests.Session] = None) -> None:
        self.settings = settings
        self.session = session or requests.Session()

    def _request(
        self,
        path: str,
        *,
        version: str,
        method: str = "GET",
        query: Optional[Dict[str, Any]] = None,
        body: Optional[Dict[str, Any]] = None,
    ) -> Any:
        response = self.session.request(
            method,
            BASE_URL + path,
            params={k: v for k, v in (query or {}).items() if v is not None},
            json=body,
            headers={
                "Authorization": "Bearer %s" % self.settings.calcom_api_key,
                "cal-api-version": version,
                "Content-Type": "application/json",
            },
            timeout=30,
        )

        payload = _json_or_none(response)
        if not response.ok:
            message = _error_message(payload) or "cal.com request failed (%s %s)" % (
                response.status_code,
                response.reason,
            )
            raise CalComError(message)
        if not isinstance(payload, dict) or "data" not in payload:
            raise CalComError("cal.com returned an unexpected response")
        return payload["data"]

    def list_event_types(self, username: str) -> Any:
        return self._request(
            "/event-types",
            version=self.settings.versions.event_types,
            query={"username": username},
        )

    def find_slots(self, event_type_id: int, start: str, end: str, time_zone: str) -> Any:
        return self._request(
            "/slots",
            version=self.settings.versions.slots,
            query={
                "eventTypeId": event_type_id,
                "start": start,
                "end": end,
                "timeZone": time_zone,
            },
        )

    def list_bookings(self, status: str) -> Any:
        return self._request(
            "/bookings",
            version=self.settings.versions.bookings_list,
            query={"status": status},
        )

    def create_booking(
        self,
        event_type_id: int,
        start: str,
        attendee_name: str,
        attendee_email: str,
        time_zone: str,
    ) -> Any:
        return self._request(
            "/bookings",
            method="POST",
            version=self.settings.versions.bookings_write,
            body={
                "eventTypeId": event_type_id,
                "start": start,
                "attendee": {
                    "name": attendee_name,
                    "email": attendee_email,
                    "timeZone": time_zone,
                },
            },
        )

    def cancel_booking(self, booking_uid: str, reason: Optional[str] = None) -> Any:
        return self._request(
            "/bookings/%s/cancel" % booking_uid,
            method="POST",
            version=self.settings.versions.bookings_write,
            body={"cancellationReason": reason or "Cancelled via scheduling assistant"},
        )

    def reschedule_booking(
        self, booking_uid: str, new_start: str, reason: Optional[str] = None
    ) -> Any:
        return self._request(
            "/bookings/%s/reschedule" % booking_uid,
            method="POST",
            version=self.settings.versions.bookings_write,
            body={
                "start": new_start,
                "reschedulingReason": reason or "Rescheduled via scheduling assistant",
            },
        )


def _json_or_none(response: requests.Response) -> Any:
    try:
        return response.json()
    except json.JSONDecodeError:
        return None
    except ValueError:
        return None


def _error_message(payload: Any) -> Optional[str]:
    if not isinstance(payload, dict):
        return None
    error = payload.get("error")
    if isinstance(error, dict) and isinstance(error.get("message"), str):
        return error["message"]
    if isinstance(payload.get("message"), str):
        return payload["message"]
    return None
