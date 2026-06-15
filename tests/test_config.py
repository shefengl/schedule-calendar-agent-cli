import os
import unittest
from unittest.mock import patch

from calendar_agent.config import load_settings


class ConfigTest(unittest.TestCase):
    def test_load_settings_reads_environment(self):
        env = {
            "CALCOM_API_KEY": "cal_test",
            "CALCOM_USERNAME": "founder",
            "DEFAULT_TIMEZONE": "America/Los_Angeles",
            "DEFAULT_ATTENDEE_EMAIL": "founder@example.com",
        }
        with patch.dict(os.environ, env, clear=True):
            settings = load_settings(env_file="/tmp/does-not-exist")

        self.assertEqual(settings.calcom_api_key, "cal_test")
        self.assertEqual(settings.calcom_username, "founder")
        self.assertEqual(settings.default_timezone, "America/Los_Angeles")
        self.assertEqual(settings.default_attendee_email, "founder@example.com")

    def test_missing_required_settings_raises_clear_error(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "CALCOM_API_KEY, CALCOM_USERNAME"):
                load_settings(env_file="/tmp/does-not-exist")


if __name__ == "__main__":
    unittest.main()
