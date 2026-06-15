import getpass
from typing import Any, Dict, List, Optional

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt

from .agent import run_agent
from .calcom import CalComClient
from .config import load_settings, provider_defaults
from .display import booking_table, bookings_from_tool_result
from .tools import tool_label


HELP_TEXT = """
Commands:

- `/help` - show this help
- `/exit` or `/quit` - leave the chat

Try:

- What's on my calendar this week?
- Book a 30-min intro with a candidate Thursday afternoon
- Move my 3pm to later today
- Cancel my intro with the candidate
"""


def main() -> int:
    console = Console()
    console.print(Panel.fit("Schedule Calendar Agent", style="bold"))

    try:
        settings = load_settings()
    except ValueError as exc:
        console.print("[red]%s[/red]" % exc)
        return 1

    provider, api_key, model = prompt_for_llm(console)
    client = CalComClient(settings)
    history: List[Dict[str, Any]] = []

    console.print("[dim]Type /help for examples, /exit to quit.[/dim]")
    while True:
        try:
            user_text = Prompt.ask("\n[bold cyan]You[/bold cyan]")
        except (EOFError, KeyboardInterrupt):
            console.print()
            return 0

        text = user_text.strip()
        if not text:
            continue
        if text in {"/exit", "/quit"}:
            return 0
        if text == "/help":
            console.print(Markdown(HELP_TEXT))
            continue

        history.append({"role": "user", "content": text})
        for event in run_agent(
            provider=provider,
            api_key=api_key,
            model=model,
            history=history,
            cal_client=client,
            settings=settings,
        ):
            event_type = event.get("type")
            if event_type == "text":
                console.print("\n[bold]Assistant[/bold]")
                console.print(Markdown(str(event.get("text") or "")))
            elif event_type == "tool_call":
                console.print("[dim]%s[/dim]" % tool_label(str(event.get("name") or ""), False))
            elif event_type == "tool_result":
                name = str(event.get("name") or "")
                if event.get("isError"):
                    data = event.get("data") if isinstance(event.get("data"), dict) else {}
                    console.print("[red]%s[/red]" % (data.get("error") or "Tool call failed."))
                else:
                    console.print("[green]%s[/green]" % tool_label(name, True))
                    bookings = bookings_from_tool_result(name, event.get("data"))
                    if bookings:
                        console.print(booking_table(bookings, settings.default_timezone))
            elif event_type == "done":
                messages = event.get("messages")
                if isinstance(messages, list):
                    history = messages
            elif event_type == "error":
                console.print("[red]%s[/red]" % (event.get("message") or "Unexpected error"))


def prompt_for_llm(console: Console) -> tuple:
    defaults = provider_defaults()
    provider = Prompt.ask(
        "Model provider",
        choices=["openai", "anthropic"],
        default="openai",
    )
    api_key = ""
    while not api_key:
        api_key = getpass.getpass("%s API key: " % provider).strip()
        if not api_key:
            console.print("[red]API key is required.[/red]")

    default_model = defaults[provider]
    model = Prompt.ask("Model", default=default_model).strip()
    selected_model: Optional[str] = model or None
    return provider, api_key, selected_model
