import unittest

from calendar_agent.display import bookings_from_tool_result, format_range


class DisplayTest(unittest.TestCase):
    def test_format_range_uses_target_timezone(self):
        text = format_range(
            "2026-06-18T18:00:00Z",
            "2026-06-18T18:30:00Z",
            "America/New_York",
        )

        self.assertIn("Thu Jun 18", text)
        self.assertIn("2:00 PM", text)
        self.assertIn("2:30 PM", text)

    def test_bookings_from_mutation_result_wraps_single_booking(self):
        booking = {"uid": "abc", "title": "Intro"}

        self.assertEqual(bookings_from_tool_result("create_booking", booking), [booking])

    def test_bookings_from_list_result_keeps_booking_list(self):
        bookings = [{"uid": "a"}, {"uid": "b"}]

        self.assertEqual(bookings_from_tool_result("list_bookings", bookings), bookings)


if __name__ == "__main__":
    unittest.main()
