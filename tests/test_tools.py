import unittest

from calendar_agent.config import Settings
from calendar_agent.tools import anthropic_tools, openai_tools, run_tool, tool_label


class FakeClient:
    def __init__(self):
        self.calls = []

    def list_event_types(self, username):
        self.calls.append(("list_event_types", username))
        return [{"id": 1}]

    def find_slots(self, event_type_id, start, end, time_zone):
        self.calls.append(("find_slots", event_type_id, start, end, time_zone))
        return {}

    def list_bookings(self, status):
        self.calls.append(("list_bookings", status))
        return []

    def create_booking(self, event_type_id, start, attendee_name, attendee_email, time_zone):
        self.calls.append(("create_booking", event_type_id, start, attendee_name, attendee_email, time_zone))
        return {"uid": "abc"}

    def cancel_booking(self, booking_uid, reason=None):
        self.calls.append(("cancel_booking", booking_uid, reason))
        return {"uid": booking_uid}

    def reschedule_booking(self, booking_uid, new_start, reason=None):
        self.calls.append(("reschedule_booking", booking_uid, new_start, reason))
        return {"uid": booking_uid}


class ToolsTest(unittest.TestCase):
    def test_provider_tool_shapes(self):
        self.assertEqual(openai_tools()[0]["type"], "function")
        self.assertIn("input_schema", anthropic_tools()[0])

    def test_tool_label_matches_chat_copy(self):
        self.assertEqual(tool_label("create_booking", False), "Booking...")
        self.assertEqual(tool_label("create_booking", True), "Booked")

    def test_run_tool_dispatches_create_booking(self):
        client = FakeClient()
        settings = Settings(calcom_api_key="cal_test", calcom_username="founder")

        result = run_tool(
            "create_booking",
            {
                "eventTypeId": 7,
                "start": "2026-06-18T18:00:00Z",
                "attendeeName": "Sam",
                "attendeeEmail": "sam@example.com",
                "timeZone": "America/New_York",
            },
            client=client,
            settings=settings,
        )

        self.assertEqual(result, {"uid": "abc"})
        self.assertEqual(
            client.calls[0],
            (
                "create_booking",
                7,
                "2026-06-18T18:00:00Z",
                "Sam",
                "sam@example.com",
                "America/New_York",
            ),
        )

    def test_run_tool_uses_configured_username_for_event_types(self):
        client = FakeClient()
        settings = Settings(calcom_api_key="cal_test", calcom_username="founder")

        run_tool("list_event_types", {}, client=client, settings=settings)

        self.assertEqual(client.calls[0], ("list_event_types", "founder"))


if __name__ == "__main__":
    unittest.main()
