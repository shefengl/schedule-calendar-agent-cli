import unittest

from calendar_agent.calcom import CalComClient, CalComError
from calendar_agent.config import Settings


class FakeResponse:
    def __init__(self, payload, ok=True, status_code=200, reason="OK"):
        self._payload = payload
        self.ok = ok
        self.status_code = status_code
        self.reason = reason

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append({"method": method, "url": url, **kwargs})
        return self.response


def settings():
    return Settings(calcom_api_key="cal_test", calcom_username="founder")


class CalComClientTest(unittest.TestCase):
    def test_list_event_types_builds_expected_request(self):
        session = FakeSession(FakeResponse({"data": [{"id": 1, "title": "Intro"}]}))
        client = CalComClient(settings(), session=session)

        result = client.list_event_types("founder")

        self.assertEqual(result, [{"id": 1, "title": "Intro"}])
        call = session.calls[0]
        self.assertEqual(call["method"], "GET")
        self.assertEqual(call["url"], "https://api.cal.com/v2/event-types")
        self.assertEqual(call["params"], {"username": "founder"})
        self.assertEqual(call["headers"]["Authorization"], "Bearer cal_test")
        self.assertEqual(call["headers"]["cal-api-version"], "2024-06-14")

    def test_create_booking_posts_expected_body(self):
        session = FakeSession(FakeResponse({"data": {"uid": "abc"}}))
        client = CalComClient(settings(), session=session)

        client.create_booking(12, "2026-06-18T18:00:00Z", "Sam", "sam@example.com", "America/New_York")

        call = session.calls[0]
        self.assertEqual(call["method"], "POST")
        self.assertEqual(call["url"], "https://api.cal.com/v2/bookings")
        self.assertEqual(call["json"]["eventTypeId"], 12)
        self.assertEqual(call["json"]["attendee"]["email"], "sam@example.com")

    def test_error_message_is_unwrapped(self):
        session = FakeSession(
            FakeResponse(
                {"error": {"message": "Invalid API key"}},
                ok=False,
                status_code=401,
                reason="Unauthorized",
            )
        )
        client = CalComClient(settings(), session=session)

        with self.assertRaisesRegex(CalComError, "Invalid API key"):
            client.list_bookings("upcoming")


if __name__ == "__main__":
    unittest.main()
