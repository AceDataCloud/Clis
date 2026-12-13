"""Rich terminal output formatting for Claude CLI."""

import json
from typing import Any

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

# Claude chat completion models (OpenAI-compatible endpoint)
CHAT_MODELS = [
    "gpt-5.6-sol-fast",
    "claude-fable-5-2",
    "claude-fable-5-1",
    "claude-fable-5",
    "claude-opus-5-5",
    "claude-opus-5",
    "claude-opus-4-8",
    "claude-sonnet-5-5",
    "claude-sonnet-5",
    "claude-sonnet-4-6",
    "claude-opus-4-7",
    "claude-opus-4-6",
    "claude-opus-4-5-20251101",
    "claude-haiku-4-5-20251001",
    "claude-sonnet-4-5-20250929",
    "claude-opus-4-1-20250805",
    "claude-sonnet-4-20250514",
    "claude-opus-4-20250514",
    "claude-3-7-sonnet-20250219",
    "claude-3-5-sonnet-20241022",
    "claude-3-5-haiku-20241022",
    "claude-3-5-sonnet-20240620",
    "claude-3-haiku-20240307",
    "claude-3-sonnet-20240229",
]

# Claude Messages API models
MESSAGES_MODELS = [
    "gpt-6.3-astra",
    "gpt-6.2-astra",
    "gpt-6.2-sol",
    "gpt-6.1-sol",
    "gpt-6.1-terra",
    "gpt-6-sol",
    "gpt-6-luna",
    "gpt-6-astra",
    "glm-5.3",
    "glm-5.2",
    "glm-5.1",
    "glm-5-turbo",
    "glm-5",
    "gpt-5.6-sol",
    "gemini-3.6-flash",
    "claude-opus-5-5",
    "claude-sonnet-5-5",
    *[model for model in CHAT_MODELS if model not in {"claude-opus-5-5", "claude-sonnet-5-5"}],
]
COUNT_TOKENS_MODELS = [model for model in MESSAGES_MODELS if model != "claude-fable-5-2"]
MESSAGES_MODELS += [
    "gemini-3.8-flash",
    "gemini-4-argon",
    "gemini-4-carbon",
    "gemini-4-hydrogen",
    "gemini-4-neon",
    "grok-3",
    "grok-4",
    "grok-4.5",
    "grok-4.7",
]

DEFAULT_CHAT_MODEL = "claude-3-5-haiku-20241022"
DEFAULT_MESSAGES_MODEL = "claude-3-5-haiku-20241022"


def print_json(data: Any) -> None:
    """Print data as formatted JSON."""
    click.echo(json.dumps(data, indent=2, ensure_ascii=False))


def print_error(message: str) -> None:
    """Print an error message."""
    console.print(f"[bold red]Error:[/bold red] {message}")


def print_success(message: str) -> None:
    """Print a success message."""
    console.print(f"[bold green]\u2713[/bold green] {message}")


def print_chat_result(data: dict[str, Any]) -> None:
    """Print a chat completion result."""
    choices = data.get("choices", [])
    if choices:
        for i, choice in enumerate(choices, 1):
            message = choice.get("message", {})
            content = message.get("content", "")
            role = message.get("role", "assistant")
            finish_reason = choice.get("finish_reason", "")
            title = (
                f"[bold green]Response #{i}[/bold green]"
                if len(choices) > 1
                else "[bold green]Response[/bold green]"
            )
            console.print(
                Panel(
                    content or "[dim](empty)[/dim]",
                    title=title,
                    subtitle=f"[dim]{role} · {finish_reason}[/dim]"
                    if finish_reason
                    else f"[dim]{role}[/dim]",
                    border_style="green",
                )
            )
    else:
        task_id = data.get("task_id", "")
        if task_id:
            console.print(
                Panel(
                    f"[bold]Task ID:[/bold] {task_id}",
                    title="[bold yellow]Queued[/bold yellow]",
                    border_style="yellow",
                )
            )
        else:
            console.print("[yellow]No response content available.[/yellow]")

    usage = data.get("usage", {})
    if usage:
        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column("Field", style="dim")
        table.add_column("Value", style="dim")
        if usage.get("prompt_tokens"):
            table.add_row("Prompt tokens", str(usage["prompt_tokens"]))
        if usage.get("completion_tokens"):
            table.add_row("Completion tokens", str(usage["completion_tokens"]))
        if usage.get("total_tokens"):
            table.add_row("Total tokens", str(usage["total_tokens"]))
        console.print(table)


def print_messages_result(data: dict[str, Any]) -> None:
    """Print a Claude Messages API result."""
    content_list = data.get("content", [])
    if content_list:
        for i, block in enumerate(content_list, 1):
            block_type = block.get("type", "")
            if block_type == "text":
                text = block.get("text", "")
                title = (
                    f"[bold green]Response #{i}[/bold green]"
                    if len(content_list) > 1
                    else "[bold green]Response[/bold green]"
                )
                role = data.get("role", "assistant")
                stop_reason = data.get("stop_reason", "")
                console.print(
                    Panel(
                        text or "[dim](empty)[/dim]",
                        title=title,
                        subtitle=f"[dim]{role} · {stop_reason}[/dim]"
                        if stop_reason
                        else f"[dim]{role}[/dim]",
                        border_style="green",
                    )
                )
            elif block_type == "thinking":
                thinking = block.get("thinking", "")
                console.print(
                    Panel(
                        thinking or "[dim](empty)[/dim]",
                        title="[bold blue]Thinking[/bold blue]",
                        border_style="blue",
                    )
                )
    else:
        task_id = data.get("task_id", "")
        if task_id:
            console.print(
                Panel(
                    f"[bold]Task ID:[/bold] {task_id}",
                    title="[bold yellow]Queued[/bold yellow]",
                    border_style="yellow",
                )
            )
        else:
            console.print("[yellow]No response content available.[/yellow]")

    usage = data.get("usage", {})
    if usage:
        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column("Field", style="dim")
        table.add_column("Value", style="dim")
        if usage.get("input_tokens"):
            table.add_row("Input tokens", str(usage["input_tokens"]))
        if usage.get("output_tokens"):
            table.add_row("Output tokens", str(usage["output_tokens"]))
        console.print(table)


def print_count_tokens_result(data: dict[str, Any]) -> None:
    """Print a token count result."""
    input_tokens = data.get("input_tokens")
    if input_tokens is not None:
        console.print(
            Panel(
                f"[bold]Input tokens:[/bold] {input_tokens}",
                title="[bold green]Token Count[/bold green]",
                border_style="green",
            )
        )
    else:
        console.print("[yellow]No token count returned.[/yellow]")


def print_models() -> None:
    """Print models available to chat and messages."""
    table = Table(title="Available Chat / Messages Models")
    table.add_column("Model", style="bold cyan")
    table.add_column("Protocol", style="dim")
    for model in MESSAGES_MODELS:
        protocol = "Messages only" if model not in CHAT_MODELS else "Chat / Messages"
        table.add_row(model, protocol)
    console.print(table)
