#!/usr/bin/env python3
"""
Claude CLI Chat - A modern command-line interface for Claude.

Features:
- Streaming responses for real-time output
- Rich terminal formatting with markdown support
- System prompt customization
- Token usage tracking
- Conversation save/load
- Tool use examples
- Extended thinking mode
- Async support
"""

import argparse
import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

import anthropic
from dotenv import load_dotenv
from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.theme import Theme

# Load environment variables
load_dotenv()

# Constants
DEFAULT_MODEL = "claude-sonnet-4-20250514"
THINKING_MODEL = "claude-sonnet-4-20250514"
CONVERSATIONS_DIR = Path("conversations")

# Custom theme for rich console
custom_theme = Theme({
    "info": "cyan",
    "warning": "yellow",
    "error": "red bold",
    "success": "green",
})

console = Console(theme=custom_theme)


# =============================================================================
# Tool Definitions (for tool use mode)
# =============================================================================

TOOLS: list[dict[str, Any]] = [
    {
        "name": "get_weather",
        "description": "Get the current weather for a specified location. Returns temperature, conditions, and humidity.",
        "input_schema": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "The city and state/country, e.g. 'San Francisco, CA' or 'London, UK'"
                },
                "unit": {
                    "type": "string",
                    "enum": ["celsius", "fahrenheit"],
                    "description": "Temperature unit (default: fahrenheit)"
                }
            },
            "required": ["location"]
        }
    },
    {
        "name": "calculate",
        "description": "Perform a mathematical calculation. Supports basic arithmetic and common functions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "The mathematical expression to evaluate, e.g. '2 + 2' or 'sqrt(16) * 3'"
                }
            },
            "required": ["expression"]
        }
    }
]


def execute_tool(name: str, args: dict[str, Any]) -> str:
    """Execute a tool and return the result as a string."""
    if name == "get_weather":
        # Simulated weather data (in production, call a real API)
        location = args.get("location", "Unknown")
        unit = args.get("unit", "fahrenheit")
        temp = 72 if unit == "fahrenheit" else 22
        return json.dumps({
            "location": location,
            "temperature": temp,
            "unit": unit,
            "condition": "Partly Cloudy",
            "humidity": "45%",
            "note": "This is simulated data for demonstration"
        })
    elif name == "calculate":
        expression = args.get("expression", "0")
        try:
            # Safe evaluation of mathematical expressions
            import math
            allowed_names = {
                k: v for k, v in math.__dict__.items()
                if not k.startswith("_")
            }
            allowed_names.update({"abs": abs, "round": round, "min": min, "max": max})
            result = eval(expression, {"__builtins__": {}}, allowed_names)
            return json.dumps({"expression": expression, "result": result})
        except Exception as e:
            return json.dumps({"error": str(e)})
    return json.dumps({"error": f"Unknown tool: {name}"})


# =============================================================================
# Conversation Management
# =============================================================================

def save_conversation(
    messages: list[dict[str, Any]],
    system_prompt: str | None = None,
    filename: str | None = None
) -> Path:
    """Save conversation to a JSON file."""
    CONVERSATIONS_DIR.mkdir(exist_ok=True)

    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"conversation_{timestamp}.json"

    filepath = CONVERSATIONS_DIR / filename
    data = {
        "timestamp": datetime.now().isoformat(),
        "system_prompt": system_prompt,
        "messages": messages
    }

    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)

    return filepath


def load_conversation(filepath: Path) -> tuple[list[dict[str, Any]], str | None]:
    """Load conversation from a JSON file."""
    with open(filepath) as f:
        data = json.load(f)
    return data.get("messages", []), data.get("system_prompt")


def list_conversations() -> list[Path]:
    """List all saved conversations."""
    if not CONVERSATIONS_DIR.exists():
        return []
    return sorted(CONVERSATIONS_DIR.glob("*.json"), reverse=True)


# =============================================================================
# Display Helpers
# =============================================================================

def display_welcome(mode: str, model: str, system_prompt: str | None = None) -> None:
    """Display welcome message with session info."""
    mode_info = {
        "standard": "Standard Chat",
        "tools": "Tool Use Demo",
        "thinking": "Extended Thinking",
        "async": "Async Mode"
    }

    console.print(Panel(
        f"[bold cyan]Claude CLI Chat[/bold cyan]\n\n"
        f"Mode: [green]{mode_info.get(mode, mode)}[/green]\n"
        f"Model: [yellow]{model}[/yellow]"
        + (f"\nSystem: [dim]{system_prompt[:50]}...[/dim]" if system_prompt and len(system_prompt) > 50 else "")
        + (f"\nSystem: [dim]{system_prompt}[/dim]" if system_prompt and len(system_prompt) <= 50 else ""),
        title="Welcome",
        border_style="cyan"
    ))
    console.print("[dim]Commands: 'exit' to quit, 'save' to save conversation, 'clear' to reset[/dim]\n")


def display_token_usage(usage: Any) -> None:
    """Display token usage information."""
    if hasattr(usage, "input_tokens") and hasattr(usage, "output_tokens"):
        console.print(
            f"[dim]Tokens - Input: {usage.input_tokens}, "
            f"Output: {usage.output_tokens}, "
            f"Total: {usage.input_tokens + usage.output_tokens}[/dim]"
        )


def display_thinking(thinking_text: str) -> None:
    """Display Claude's thinking process."""
    console.print(Panel(
        thinking_text,
        title="[yellow]Claude's Thinking[/yellow]",
        border_style="yellow",
        padding=(1, 2)
    ))


# =============================================================================
# Chat Modes
# =============================================================================

def chat_standard(
    client: anthropic.Anthropic,
    model: str,
    system_prompt: str | None = None,
    initial_messages: list[dict[str, Any]] | None = None
) -> None:
    """Standard chat mode with streaming responses."""
    messages: list[dict[str, Any]] = initial_messages.copy() if initial_messages else []

    display_welcome("standard", model, system_prompt)

    while True:
        try:
            user_input = Prompt.ask("\n[bold blue]You[/bold blue]")
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Goodbye![/yellow]")
            break

        if not user_input.strip():
            continue

        # Handle commands
        if user_input.lower() == "exit":
            console.print("[yellow]Goodbye![/yellow]")
            break
        elif user_input.lower() == "save":
            filepath = save_conversation(messages, system_prompt)
            console.print(f"[success]Conversation saved to {filepath}[/success]")
            continue
        elif user_input.lower() == "clear":
            messages = []
            console.print("[info]Conversation cleared.[/info]")
            continue

        messages.append({"role": "user", "content": user_input})

        try:
            console.print("\n[bold green]Claude[/bold green]")

            # Build request kwargs
            request_kwargs: dict[str, Any] = {
                "model": model,
                "max_tokens": 4096,
                "messages": messages,
            }
            if system_prompt:
                request_kwargs["system"] = system_prompt

            # Stream the response
            full_response = ""
            with client.messages.stream(**request_kwargs) as stream:
                with Live(Markdown(""), console=console, refresh_per_second=10) as live:
                    for text in stream.text_stream:
                        full_response += text
                        live.update(Markdown(full_response))

                # Get final message for usage stats
                response = stream.get_final_message()

            messages.append({"role": "assistant", "content": full_response})
            display_token_usage(response.usage)

        except anthropic.APIError as e:
            console.print(f"[error]API Error: {e}[/error]")
            messages.pop()  # Remove failed message


def chat_with_tools(
    client: anthropic.Anthropic,
    model: str,
    system_prompt: str | None = None,
    initial_messages: list[dict[str, Any]] | None = None
) -> None:
    """Chat mode demonstrating tool use capabilities."""
    messages: list[dict[str, Any]] = initial_messages.copy() if initial_messages else []

    # Add tool-aware system prompt
    tool_system = (system_prompt or "") + (
        "\n\nYou have access to tools for getting weather information and "
        "performing calculations. Use them when appropriate to answer user questions."
    )

    display_welcome("tools", model, tool_system)
    console.print("[info]Available tools: get_weather, calculate[/info]\n")

    while True:
        try:
            user_input = Prompt.ask("\n[bold blue]You[/bold blue]")
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Goodbye![/yellow]")
            break

        if not user_input.strip():
            continue

        if user_input.lower() == "exit":
            console.print("[yellow]Goodbye![/yellow]")
            break
        elif user_input.lower() == "save":
            filepath = save_conversation(messages, tool_system)
            console.print(f"[success]Conversation saved to {filepath}[/success]")
            continue
        elif user_input.lower() == "clear":
            messages = []
            console.print("[info]Conversation cleared.[/info]")
            continue

        messages.append({"role": "user", "content": user_input})

        try:
            # Initial request with tools
            response = client.messages.create(
                model=model,
                max_tokens=4096,
                system=tool_system,
                tools=TOOLS,
                messages=messages
            )

            # Process response, handling tool use
            while response.stop_reason == "tool_use":
                # Find tool use blocks
                tool_uses = [
                    block for block in response.content
                    if block.type == "tool_use"
                ]

                # Add assistant's response (with tool calls) to messages
                messages.append({"role": "assistant", "content": response.content})

                # Execute tools and collect results
                tool_results = []
                for tool_use in tool_uses:
                    console.print(f"[info]Using tool: {tool_use.name}[/info]")
                    result = execute_tool(tool_use.name, tool_use.input)
                    console.print(f"[dim]Result: {result}[/dim]")
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_use.id,
                        "content": result
                    })

                # Add tool results and get next response
                messages.append({"role": "user", "content": tool_results})
                response = client.messages.create(
                    model=model,
                    max_tokens=4096,
                    system=tool_system,
                    tools=TOOLS,
                    messages=messages
                )

            # Extract final text response
            text_content = ""
            for block in response.content:
                if hasattr(block, "text"):
                    text_content += block.text

            console.print("\n[bold green]Claude[/bold green]")
            console.print(Markdown(text_content))

            messages.append({"role": "assistant", "content": response.content})
            display_token_usage(response.usage)

        except anthropic.APIError as e:
            console.print(f"[error]API Error: {e}[/error]")
            messages.pop()


def chat_with_thinking(
    client: anthropic.Anthropic,
    model: str,
    system_prompt: str | None = None,
    budget_tokens: int = 10000,
    initial_messages: list[dict[str, Any]] | None = None
) -> None:
    """Chat mode with extended thinking enabled."""
    messages: list[dict[str, Any]] = initial_messages.copy() if initial_messages else []

    display_welcome("thinking", model, system_prompt)
    console.print(f"[info]Thinking budget: {budget_tokens} tokens[/info]\n")

    while True:
        try:
            user_input = Prompt.ask("\n[bold blue]You[/bold blue]")
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Goodbye![/yellow]")
            break

        if not user_input.strip():
            continue

        if user_input.lower() == "exit":
            console.print("[yellow]Goodbye![/yellow]")
            break
        elif user_input.lower() == "save":
            filepath = save_conversation(messages, system_prompt)
            console.print(f"[success]Conversation saved to {filepath}[/success]")
            continue
        elif user_input.lower() == "clear":
            messages = []
            console.print("[info]Conversation cleared.[/info]")
            continue

        messages.append({"role": "user", "content": user_input})

        try:
            console.print("\n[dim]Claude is thinking...[/dim]")

            # Build request with extended thinking
            request_kwargs: dict[str, Any] = {
                "model": model,
                "max_tokens": 16000,
                "thinking": {
                    "type": "enabled",
                    "budget_tokens": budget_tokens
                },
                "messages": messages,
            }
            if system_prompt:
                request_kwargs["system"] = system_prompt

            response = client.messages.create(**request_kwargs)

            # Process response blocks
            thinking_text = ""
            response_text = ""

            for block in response.content:
                if block.type == "thinking":
                    thinking_text += block.thinking
                elif block.type == "text":
                    response_text += block.text

            # Display thinking process
            if thinking_text:
                display_thinking(thinking_text)

            # Display response
            console.print("\n[bold green]Claude[/bold green]")
            console.print(Markdown(response_text))

            # Store only the text response in conversation history
            messages.append({"role": "assistant", "content": response.content})
            display_token_usage(response.usage)

        except anthropic.APIError as e:
            console.print(f"[error]API Error: {e}[/error]")
            messages.pop()


async def chat_async(
    model: str,
    system_prompt: str | None = None,
    initial_messages: list[dict[str, Any]] | None = None
) -> None:
    """Async chat mode demonstrating async/await patterns."""
    client = anthropic.AsyncAnthropic(
        api_key=os.getenv("ANTHROPIC_API_KEY")
    )
    messages: list[dict[str, Any]] = initial_messages.copy() if initial_messages else []

    display_welcome("async", model, system_prompt)

    while True:
        try:
            # Note: In a real async app, you'd use an async input method
            user_input = await asyncio.to_thread(
                Prompt.ask, "\n[bold blue]You[/bold blue]"
            )
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Goodbye![/yellow]")
            break

        if not user_input.strip():
            continue

        if user_input.lower() == "exit":
            console.print("[yellow]Goodbye![/yellow]")
            break
        elif user_input.lower() == "save":
            filepath = save_conversation(messages, system_prompt)
            console.print(f"[success]Conversation saved to {filepath}[/success]")
            continue
        elif user_input.lower() == "clear":
            messages = []
            console.print("[info]Conversation cleared.[/info]")
            continue

        messages.append({"role": "user", "content": user_input})

        try:
            console.print("\n[bold green]Claude[/bold green]")

            # Build request kwargs
            request_kwargs: dict[str, Any] = {
                "model": model,
                "max_tokens": 4096,
                "messages": messages,
            }
            if system_prompt:
                request_kwargs["system"] = system_prompt

            # Async streaming
            full_response = ""
            async with client.messages.stream(**request_kwargs) as stream:
                with Live(Markdown(""), console=console, refresh_per_second=10) as live:
                    async for text in stream.text_stream:
                        full_response += text
                        live.update(Markdown(full_response))

                response = await stream.get_final_message()

            messages.append({"role": "assistant", "content": full_response})
            display_token_usage(response.usage)

        except anthropic.APIError as e:
            console.print(f"[error]API Error: {e}[/error]")
            messages.pop()


# =============================================================================
# Main Entry Point
# =============================================================================

def main() -> None:
    """Main entry point with argument parsing."""
    parser = argparse.ArgumentParser(
        description="Claude CLI Chat - Modern command-line interface for Claude",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                           # Standard chat
  python main.py --tools                   # Chat with tool use
  python main.py --thinking                # Extended thinking mode
  python main.py --async                   # Async mode
  python main.py --system "Be concise"     # Custom system prompt
  python main.py --load conversations/...  # Load saved conversation
        """
    )

    parser.add_argument(
        "--model", "-m",
        default=os.getenv("MODEL", DEFAULT_MODEL),
        help=f"Model to use (default: {DEFAULT_MODEL})"
    )
    parser.add_argument(
        "--system", "-s",
        default=os.getenv("SYSTEM_PROMPT"),
        help="System prompt for the conversation"
    )
    parser.add_argument(
        "--tools", "-t",
        action="store_true",
        help="Enable tool use mode with example tools"
    )
    parser.add_argument(
        "--thinking", "-T",
        action="store_true",
        help="Enable extended thinking mode"
    )
    parser.add_argument(
        "--thinking-budget",
        type=int,
        default=10000,
        help="Token budget for extended thinking (default: 10000)"
    )
    parser.add_argument(
        "--async", "-a",
        dest="async_mode",
        action="store_true",
        help="Run in async mode"
    )
    parser.add_argument(
        "--load", "-l",
        type=Path,
        help="Load a previous conversation from file"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List saved conversations"
    )

    args = parser.parse_args()

    # List conversations and exit
    if args.list:
        conversations = list_conversations()
        if not conversations:
            console.print("[info]No saved conversations found.[/info]")
        else:
            console.print("[bold]Saved Conversations:[/bold]")
            for conv in conversations:
                console.print(f"  {conv}")
        return

    # Validate API key
    if not os.getenv("ANTHROPIC_API_KEY"):
        console.print("[error]ANTHROPIC_API_KEY not set. Please add it to your .env file.[/error]")
        return

    # Load conversation if specified
    system_prompt = args.system
    loaded_messages: list[dict[str, Any]] | None = None
    if args.load:
        if not args.load.exists():
            console.print(f"[error]File not found: {args.load}[/error]")
            return
        loaded_messages, loaded_system = load_conversation(args.load)
        if loaded_system and not system_prompt:
            system_prompt = loaded_system
        console.print(f"[success]Loaded {len(loaded_messages)} messages from {args.load}[/success]")

    # Create client
    client = anthropic.Anthropic(
        api_key=os.getenv("ANTHROPIC_API_KEY")
    )

    # Run appropriate chat mode
    try:
        if args.async_mode:
            asyncio.run(chat_async(args.model, system_prompt, loaded_messages))
        elif args.thinking:
            chat_with_thinking(client, args.model, system_prompt, args.thinking_budget, loaded_messages)
        elif args.tools:
            chat_with_tools(client, args.model, system_prompt, loaded_messages)
        else:
            chat_standard(client, args.model, system_prompt, loaded_messages)
    except KeyboardInterrupt:
        console.print("\n[yellow]Goodbye![/yellow]")


if __name__ == "__main__":
    main()
