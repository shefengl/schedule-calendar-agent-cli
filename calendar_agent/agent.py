import json
from datetime import datetime
from typing import Any, Dict, Generator, List, Optional

from anthropic import Anthropic
from openai import OpenAI

from .calcom import CalComClient
from .config import Settings, provider_defaults
from .tools import anthropic_tools, openai_tools, run_tool

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - Python 3.8 fallback, kept harmless.
    ZoneInfo = None  # type: ignore


MAX_TOKENS = 4096
MAX_TURNS = 12


def system_prompt(settings: Settings) -> str:
    tz = settings.default_timezone
    now = _now_in_timezone(tz)
    default_email = settings.default_attendee_email
    lines = [
        "You are a scheduling assistant for a busy founder who manages their calendar through cal.com.",
        "The current date and time is %s (the user's timezone is %s)." % (now, tz),
        'Resolve relative dates ("Thursday afternoon", "tomorrow", "later today", "next week") against that.',
        "",
        "How to work:",
        "- Be concise and act rather than interrogate. Gather only the details you actually need.",
        "- To book: call list_event_types to pick the right event, find_slots to get open times, then state the specific time and confirm in one short line before calling create_booking.",
        "- Before cancel_booking or reschedule_booking, call list_bookings if needed and confirm exactly which event you'll change.",
        "- When several events or slots match, show a short numbered list and let the user pick.",
        '- Always show times in the user\'s timezone, written naturally (e.g. "Thu Jun 18, 2:30 PM").',
        "- All times sent to tools must be ISO 8601 in UTC.",
    ]
    if default_email:
        lines.append("- When an attendee email isn't given, use %s." % default_email)
    else:
        lines.append("- If you need an attendee email and don't have one, ask for it.")
    lines.append("- If a tool returns an error, briefly explain what went wrong and suggest a next step.")
    return "\n".join(lines)


def run_agent(
    *,
    provider: str,
    api_key: str,
    model: Optional[str],
    history: List[Dict[str, Any]],
    cal_client: CalComClient,
    settings: Settings,
) -> Generator[Dict[str, Any], None, None]:
    selected_model = model or provider_defaults()[provider]
    try:
        if provider == "anthropic":
            yield from _run_anthropic(
                api_key=api_key,
                model=selected_model,
                history=history,
                cal_client=cal_client,
                settings=settings,
            )
        else:
            yield from _run_openai(
                api_key=api_key,
                model=selected_model,
                history=history,
                cal_client=cal_client,
                settings=settings,
            )
    except Exception as exc:
        yield {"type": "error", "message": str(exc)}


def _run_openai(
    *,
    api_key: str,
    model: str,
    history: List[Dict[str, Any]],
    cal_client: CalComClient,
    settings: Settings,
) -> Generator[Dict[str, Any], None, None]:
    client = OpenAI(api_key=api_key)
    convo = list(history)

    for _turn in range(MAX_TURNS):
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system_prompt(settings)}] + convo,
            tools=openai_tools(),
        )
        message = response.choices[0].message
        tool_calls = list(getattr(message, "tool_calls", None) or [])

        assistant_message: Dict[str, Any] = {
            "role": "assistant",
            "content": getattr(message, "content", None) or "",
        }
        if tool_calls:
            assistant_message["tool_calls"] = [_to_plain(call) for call in tool_calls]
        convo.append(assistant_message)

        if assistant_message["content"].strip():
            yield {"type": "text", "text": assistant_message["content"]}

        if not tool_calls:
            yield {"type": "done", "messages": convo}
            return

        for call in tool_calls:
            function = call.function
            name = function.name
            try:
                tool_input = json.loads(function.arguments or "{}")
            except json.JSONDecodeError:
                tool_input = {}

            yield {"type": "tool_call", "id": call.id, "name": name, "input": tool_input}
            try:
                data = run_tool(name, tool_input, client=cal_client, settings=settings)
                yield {
                    "type": "tool_result",
                    "id": call.id,
                    "name": name,
                    "data": data,
                    "isError": False,
                }
                convo.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": json.dumps(data),
                    }
                )
            except Exception as exc:
                message = str(exc)
                yield {
                    "type": "tool_result",
                    "id": call.id,
                    "name": name,
                    "data": {"error": message},
                    "isError": True,
                }
                convo.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": "Error: %s" % message,
                    }
                )

    yield {
        "type": "text",
        "text": "I've taken several steps without finishing - could you clarify what you'd like me to do?",
    }
    yield {"type": "done", "messages": convo}


def _run_anthropic(
    *,
    api_key: str,
    model: str,
    history: List[Dict[str, Any]],
    cal_client: CalComClient,
    settings: Settings,
) -> Generator[Dict[str, Any], None, None]:
    client = Anthropic(api_key=api_key)
    messages = list(history)

    for _turn in range(MAX_TURNS):
        response = client.messages.create(
            model=model,
            max_tokens=MAX_TOKENS,
            system=system_prompt(settings),
            tools=anthropic_tools(),
            messages=messages,
        )
        content = [_to_plain(block) for block in response.content]
        messages.append({"role": "assistant", "content": content})

        for block in response.content:
            if _block_type(block) == "text":
                text = getattr(block, "text", "") or ""
                if text.strip():
                    yield {"type": "text", "text": text}

        if getattr(response, "stop_reason", None) != "tool_use":
            yield {"type": "done", "messages": messages}
            return

        tool_results = []
        for block in response.content:
            if _block_type(block) != "tool_use":
                continue
            name = getattr(block, "name")
            tool_id = getattr(block, "id")
            tool_input = getattr(block, "input", None) or {}
            yield {"type": "tool_call", "id": tool_id, "name": name, "input": tool_input}
            try:
                data = run_tool(name, tool_input, client=cal_client, settings=settings)
                yield {
                    "type": "tool_result",
                    "id": tool_id,
                    "name": name,
                    "data": data,
                    "isError": False,
                }
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_id,
                        "content": json.dumps(data),
                    }
                )
            except Exception as exc:
                message = str(exc)
                yield {
                    "type": "tool_result",
                    "id": tool_id,
                    "name": name,
                    "data": {"error": message},
                    "isError": True,
                }
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_id,
                        "content": "Error: %s" % message,
                        "is_error": True,
                    }
                )
        messages.append({"role": "user", "content": tool_results})

    yield {
        "type": "text",
        "text": "I've taken several steps without finishing - could you clarify what you'd like me to do?",
    }
    yield {"type": "done", "messages": messages}


def _now_in_timezone(time_zone: str) -> str:
    if ZoneInfo is not None:
        try:
            now = datetime.now(ZoneInfo(time_zone))
            return now.strftime("%b %d, %Y, %I:%M %p %Z")
        except Exception:
            pass
    return datetime.now().strftime("%b %d, %Y, %I:%M %p")


def _block_type(block: Any) -> Optional[str]:
    if isinstance(block, dict):
        return block.get("type")
    return getattr(block, "type", None)


def _to_plain(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(exclude_none=True)
    if isinstance(value, dict):
        return {key: _to_plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_to_plain(item) for item in value]
    return value
