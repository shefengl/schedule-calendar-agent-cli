# Schedule Calendar CLI

A Python terminal version of the Schedule Calendar Agent. It lets a busy founder
manage a cal.com calendar through plain conversation:

- "What's on my calendar this week?"
- "Book a 30-min intro with a candidate Thursday afternoon"
- "Move my 3pm to later today"
- "Cancel my intro with the candidate"

The CLI supports OpenAI and Anthropic. It asks for the LLM provider and API key
at startup, keeps that key only in memory, and reads cal.com config from `.env`.

## Setup

```bash
cd /Users/shefengli/Projects/schedule-calendar-cli
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env`:

```bash
CALCOM_API_KEY=cal_live_...
CALCOM_USERNAME=your-cal-username
DEFAULT_TIMEZONE=America/New_York
DEFAULT_ATTENDEE_EMAIL=
```

## Run

```bash
python -m calendar_agent
```

Inside the chat:

- `/help` shows examples
- `/exit` or `/quit` exits

## How It Works

The model can call six typed tools that wrap cal.com v2:

| Tool | cal.com endpoint |
| --- | --- |
| `list_event_types` | `GET /event-types` |
| `find_slots` | `GET /slots` |
| `list_bookings` | `GET /bookings` |
| `create_booking` | `POST /bookings` |
| `cancel_booking` | `POST /bookings/{uid}/cancel` |
| `reschedule_booking` | `POST /bookings/{uid}/reschedule` |

The assistant prompt matches the Next.js version: resolve relative dates in the
configured timezone, gather only required details, confirm before booking or
changing events, and send tool times as UTC ISO 8601 strings.

## Test

```bash
python -m unittest discover
```
