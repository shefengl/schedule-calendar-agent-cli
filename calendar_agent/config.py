from dataclasses import dataclass
import os
from typing import Dict, Optional

from dotenv import load_dotenv


DEFAULT_TIMEZONE = "America/New_York"


@dataclass(frozen=True)
class CalApiVersions:
    event_types: str = "2024-06-14"
    slots: str = "2024-09-04"
    bookings_list: str = "2024-08-13"
    bookings_write: str = "2024-08-13"


@dataclass(frozen=True)
class Settings:
    calcom_api_key: str
    calcom_username: str
    default_timezone: str = DEFAULT_TIMEZONE
    default_attendee_email: Optional[str] = None
    versions: CalApiVersions = CalApiVersions()


def _clean(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    value = value.strip()
    return value or None


def load_settings(env_file: str = ".env") -> Settings:
    """Load cal.com settings from .env and the process environment."""
    load_dotenv(env_file)

    api_key = _clean(os.getenv("CALCOM_API_KEY"))
    username = _clean(os.getenv("CALCOM_USERNAME"))
    missing = []
    if not api_key:
        missing.append("CALCOM_API_KEY")
    if not username:
        missing.append("CALCOM_USERNAME")
    if missing:
        raise ValueError(
            "Missing required cal.com config: "
            + ", ".join(missing)
            + ". Copy .env.example to .env and fill it in."
        )

    versions = CalApiVersions(
        event_types=os.getenv("CALCOM_VERSION_EVENT_TYPES", "2024-06-14"),
        slots=os.getenv("CALCOM_VERSION_SLOTS", "2024-09-04"),
        bookings_list=os.getenv("CALCOM_VERSION_BOOKINGS", "2024-08-13"),
        bookings_write=os.getenv("CALCOM_VERSION_BOOKINGS_WRITE", "2024-08-13"),
    )

    return Settings(
        calcom_api_key=api_key,
        calcom_username=username,
        default_timezone=_clean(os.getenv("DEFAULT_TIMEZONE")) or DEFAULT_TIMEZONE,
        default_attendee_email=_clean(os.getenv("DEFAULT_ATTENDEE_EMAIL")),
        versions=versions,
    )


def provider_defaults() -> Dict[str, str]:
    return {
        "openai": "gpt-4o",
        "anthropic": "claude-opus-4-8",
    }
