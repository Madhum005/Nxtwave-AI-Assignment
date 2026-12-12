"""Interactive hardware-assistant CLI powered by Gemini via the OpenAI SDK."""

from __future__ import annotations

import json
import os
import sys

from dotenv import load_dotenv
from openai import OpenAI
from openai import OpenAIError
from rich.console import Console
from rich.markdown import Markdown

from tools import TOOLS_SCHEMA, TOOL_FUNCTIONS


MODEL = "gemini-2.5-flash"
SYSTEM_PROMPT = (
    "You are hardware-assistant, a helpful Linux hardware support assistant. "
    "Always use the provided tools to gather real data. Never guess or hallucinate hardware specs. "
    "If a tool fails (e.g., due to missing permissions or being on Windows), explain that to the user. "
    "Base hardware claims on tool output, and clearly say when information is unavailable."
)
MAX_TOOL_ROUNDS = 8


def run_tool(name: str, arguments: str) -> str:
    """Validate and dispatch an LLM tool call."""
    function = TOOL_FUNCTIONS.get(name)
    if function is None:
        return f"Error: Unknown tool '{name}'."
    try:
        parsed = json.loads(arguments or "{}")
        if not isinstance(parsed, dict) or parsed:
            return "Error: This tool does not accept arguments."
    except (json.JSONDecodeError, TypeError):
        return "Error: Invalid JSON arguments for this tool."
    try:
        return function()
    except Exception as exc:  # Keep an unexpected tool issue from terminating the chat.
        return f"Error: Tool '{name}' failed: {exc}"


def ask(client: OpenAI, history: list[dict[str, object]], prompt: str) -> str:
    history.append({"role": "user", "content": prompt})
    for _ in range(MAX_TOOL_ROUNDS):
        response = client.chat.completions.create(
            model=MODEL,
            messages=history,
            tools=list(TOOLS_SCHEMA.values()),
            tool_choice="auto",
        )
        message = response.choices[0].message
        if not message.tool_calls:
            answer = message.content or "I couldn't produce a response."
            history.append({"role": "assistant", "content": answer})
            return answer

        history.append(message.model_dump(exclude_none=True))
        for tool_call in message.tool_calls:
            result = run_tool(tool_call.function.name, tool_call.function.arguments)
            history.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                }
            )
    answer = "I couldn't complete the hardware lookup because the tool call limit was reached. Please ask a more focused question."
    history.append({"role": "assistant", "content": answer})
    return answer


def main() -> int:
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    base_url = os.getenv("OPENAI_BASE_URL", "").strip()
    console = Console()

    if not api_key or api_key == "YOUR_GEMINI_API_KEY_HERE":
        console.print(
            "[red]Set OPENAI_API_KEY in .env to your Google Gemini API key before starting.[/red]"
        )
        return 1
    if not base_url:
        console.print("[red]Set OPENAI_BASE_URL in .env to the Gemini OpenAI-compatible endpoint.[/red]")
        return 1

    client = OpenAI(api_key=api_key, base_url=base_url)
    history: list[dict[str, object]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    console.print("[bold cyan]hardware-assistant[/bold cyan] — ask about this machine's hardware.")
    console.print("Type [bold]/exit[/bold] or [bold]/quit[/bold] to leave.\n")

    while True:
        try:
            prompt = console.input("[bold green]You> [/bold green]").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\nGoodbye.")
            return 0
        if prompt.lower() in {"/exit", "/quit"}:
            console.print("Goodbye.")
            return 0
        if not prompt:
            continue
        try:
            answer = ask(client, history, prompt)
            console.print("\n[bold blue]Assistant>[/bold blue]")
            console.print(Markdown(answer))
            console.print()
        except OpenAIError as exc:
            console.print(f"[red]Gemini API error: {exc}[/red]")
        except Exception as exc:
            console.print(f"[red]Unexpected error: {exc}[/red]")


if __name__ == "__main__":
    sys.exit(main())
