"""Rich terminal output formatting for Gemini CLI."""

import json
from typing import Any

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

# Available Gemini chat models
GEMINI_CHAT_MODELS = [
    "gemini-4-carbon",
    "gemini-4-argon",
    "gemini-4-neon",
    "gemini-helium",
    "gemini-4-hydrogen",
    "gemini-3.8-flash",
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.1-pro-preview",
    "gemini-3-flash-preview",
    "gemini-2.5-pro",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
]

GEMINI_NATIVE_TEXT_MODELS = [
    "gemini-3.8-flash",
    "gemini-4-carbon",
    "gemini-4-argon",
    "gemini-4-neon",
    "gemini-4-hydrogen",
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.1-pro-preview",
    "gemini-3-flash-preview",
    "gemini-2.5-pro",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
]

GEMINI_STREAMING_IMAGE_MODELS = [
    "gemini-3.1-flash-image",
    "gemini-2.5-flash-image",
    "gemini-3-pro-image",
]
GEMINI_IMAGE_MODELS = [
    *GEMINI_STREAMING_IMAGE_MODELS,
    "gemini-3.1-flash-lite-image",
    "gemini-nano-banana-2.1",
    "gemini-nano-banana-3",
]
GEMINI_NATIVE_MODELS = [*GEMINI_NATIVE_TEXT_MODELS, *GEMINI_IMAGE_MODELS]
GEMINI_STREAMING_MODELS = [*GEMINI_NATIVE_TEXT_MODELS, *GEMINI_STREAMING_IMAGE_MODELS]

DEFAULT_CHAT_MODEL = "gemini-2.5-flash"

# Available Gemini video models
GEMINI_VIDEO_MODELS = [
    "omni-1.2-flash",
    "omni-flash",
]

DEFAULT_VIDEO_MODEL = "omni-flash"

# Available aspect ratios for video
ASPECT_RATIOS = ["16:9", "9:16"]
DEFAULT_ASPECT_RATIO = "16:9"

# Available resolutions for video
VIDEO_RESOLUTIONS = ["360p", "720p", "1080p", "4K"]
DEFAULT_VIDEO_RESOLUTION = "720p"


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
                    subtitle=(
                        f"[dim]{role} \u00b7 {finish_reason}[/dim]"
                        if finish_reason
                        else f"[dim]{role}[/dim]"
                    ),
                    border_style="green",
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


def print_native_image_result(data: dict[str, Any]) -> None:
    """Summarize native image output without printing Base64 to the terminal."""
    image_count = sum(
        1
        for candidate in data.get("candidates", [])
        for part in candidate.get("content", {}).get("parts", [])
        if not part.get("thought")
        and part.get("inlineData", {}).get("mimeType", "").startswith("image/")
        and part["inlineData"].get("data")
    )
    if image_count:
        click.echo(f"Received {image_count} image part(s). Use --json to capture the image data.")
    else:
        click.echo("No image data returned. Use --json to inspect the full response.")


def print_video_result(data: dict[str, Any]) -> None:
    """Print a video generation result."""
    task_data = data.get("data", {})

    if isinstance(task_data, list) and task_data:
        task_data = task_data[0]

    if isinstance(task_data, dict):
        task_id = task_data.get("id", task_data.get("task_id", ""))
        state = task_data.get("state", task_data.get("status", ""))
        trace_id = task_data.get("trace_id") or data.get("trace_id", "")
        video_url = task_data.get("video_url", "")
        if not video_url:
            videos = task_data.get("videos", [])
            if videos:
                video_url = videos[0].get("url", "")

        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column("Field", style="bold cyan")
        table.add_column("Value")
        if task_id:
            table.add_row("Task ID", str(task_id))
        if state:
            table.add_row("State", str(state))
        if trace_id:
            table.add_row("Trace ID", str(trace_id))
        if video_url:
            table.add_row("Video URL", str(video_url))
        console.print(table)
    else:
        console.print("[yellow]No video result available.[/yellow]")


def print_task_result(data: dict[str, Any]) -> None:
    """Print a task query result."""
    print_video_result(data)


def print_models() -> None:
    """Print available Gemini models."""
    table = Table(title="Available Gemini Chat Models")
    table.add_column("Model", style="bold cyan")
    table.add_column("Notes")

    table.add_row("gemini-helium", "Chat Completions compatibility ID")
    table.add_row("gemini-3.7-flash", "Gemini 3.7 Flash")
    table.add_row("gemini-3.6-flash", "Gemini 3.6 Flash")
    table.add_row("gemini-3.5-flash", "Gemini 3.5 Flash")
    table.add_row("gemini-3.5-flash-lite", "Gemini 3.5 Flash Lite")
    table.add_row("gemini-3.1-flash-lite", "Gemini 3.1 Flash Lite")
    table.add_row("gemini-3.1-pro-preview", "Gemini 3.1 Pro Preview")
    table.add_row("gemini-3-flash-preview", "Gemini 3 Flash Preview")
    table.add_row("gemini-2.5-pro", "Gemini 2.5 Pro")
    table.add_row("gemini-2.5-flash", "Gemini 2.5 Flash (default)")
    table.add_row("gemini-2.5-flash-lite", "Gemini 2.5 Flash Lite")

    console.print(table)
    console.print(f"\n[dim]Default chat model: {DEFAULT_CHAT_MODEL}[/dim]")

    video_table = Table(title="Available Gemini Video Models")
    video_table.add_column("Model", style="bold cyan")
    video_table.add_column("Notes")

    video_table.add_row("omni-flash", "Gemini video generation model (default)")

    video_table.add_row(
        "omni-1.2-flash", "0.40, 0.65 or 1.30 Credits/second depending on resolution"
    )
    console.print(video_table)
    console.print(f"\n[dim]Default video model: {DEFAULT_VIDEO_MODEL}[/dim]")
