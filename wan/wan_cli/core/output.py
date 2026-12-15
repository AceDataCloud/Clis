"""Rich terminal output formatting for Wan CLI."""

import json
from typing import Any

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

WAN_MEDIA_MODELS = {
    "wan2.6-r2v-flash": "Optional audio; image and video references",
    "wan2.7-t2v": "Text to video",
    "wan2.7-i2v": "Frames and clip continuation",
    "wan2.7-r2v": "Image and video references",
    "wan2.7-videoedit": "Edit a source video",
}

# Available models
WAN_MODELS = [
    *WAN_MEDIA_MODELS,
    "wan2.6-t2v",
    "wan2.6-i2v",
    "wan2.6-i2v-flash",
    "wan2.6-r2v",
    "wan3.0-video",
    "happywan",
    "happywan-prime",
    "wan3.0-video-prime",
]

DEFAULT_MODEL = "wan2.6-t2v"

# Available resolutions
RESOLUTIONS = [
    "480P",
    "720P",
    "1080P",
]

# Available shot types
SHOT_TYPES = [
    "single",
    "multi",
]

# Available durations (seconds)
DURATIONS = [-1, 0, *range(2, 46)]


def print_json(data: Any) -> None:
    """Print data as formatted JSON."""
    click.echo(json.dumps(data, indent=2, ensure_ascii=False))


def print_error(message: str) -> None:
    """Print an error message."""
    console.print(f"[bold red]Error:[/bold red] {message}")


def print_success(message: str) -> None:
    """Print a success message."""
    console.print(f"[bold green]✓[/bold green] {message}")


def print_video_result(data: dict[str, Any]) -> None:
    """Print video generation result in a rich format."""
    task_id = data.get("task_id", "N/A")
    trace_id = data.get("trace_id", "N/A")
    items = data.get("data")
    if isinstance(items, dict):
        items = [items]
    elif items is None:
        items = [data]

    console.print(
        Panel(
            f"[bold]Task ID:[/bold] {task_id}\n[bold]Trace ID:[/bold] {trace_id}",
            title="[bold green]Video Result[/bold green]",
            border_style="green",
        )
    )

    if not items:
        console.print("[yellow]No data available yet. Use 'task' to check status.[/yellow]")
        return

    if isinstance(items, dict):
        items = [items]
    if isinstance(items, list):
        for i, item in enumerate(items, 1):
            table = Table(show_header=False, box=None, padding=(0, 2))
            table.add_column("Field", style="bold cyan", width=15)
            table.add_column("Value")
            table.add_row("Video", f"#{i}")
            if item.get("video_url"):
                table.add_row("URL", item["video_url"])
            if item.get("last_frame_url"):
                table.add_row("Last frame", item["last_frame_url"])
            if item.get("state"):
                table.add_row("State", item["state"])
            if item.get("model_name"):
                table.add_row("Model", item["model_name"])
            if item.get("created_at"):
                table.add_row("Created", item["created_at"])
            console.print(table)
            console.print()


def print_task_result(data: dict[str, Any]) -> None:
    """Print task query result in a rich format."""
    tasks = data.get("data", data)
    if isinstance(tasks, dict) and isinstance(tasks.get("items"), list):
        tasks = tasks["items"]

    if isinstance(tasks, list):
        for task_data in tasks:
            table = Table(show_header=False, box=None, padding=(0, 2))
            table.add_column("Field", style="bold cyan", width=15)
            table.add_column("Value")

            for key in ["id", "status", "state", "video_url", "model_name", "created_at"]:
                if task_data.get(key):
                    table.add_row(key.replace("_", " ").title(), str(task_data[key]))

            console.print(table)
            console.print()
    elif isinstance(tasks, dict):
        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column("Field", style="bold cyan", width=15)
        table.add_column("Value")

        for key in ["id", "status", "state", "video_url", "model_name", "created_at"]:
            if tasks.get(key):
                table.add_row(key.replace("_", " ").title(), str(tasks[key]))

        console.print(table)


def print_models() -> None:
    """Print available Wan models."""
    table = Table(title="Available Wan Models")
    table.add_column("Model", style="bold cyan")
    table.add_column("Type", style="bold")
    table.add_column("Notes")

    table.add_row(
        "wan2.6-t2v",
        "Text-to-Video",
        "Text-to-video generation (default)",
    )
    table.add_row(
        "wan2.6-i2v",
        "Image-to-Video",
        "Image-to-video generation",
    )
    table.add_row(
        "wan2.6-i2v-flash",
        "Image-to-Video Flash",
        "Fast image-to-video generation",
    )
    table.add_row(
        "wan2.6-r2v",
        "Reference-to-Video",
        "Reference video-to-video generation",
    )
    table.add_row(
        "wan3.0-video",
        "Video Generation",
        "Wan 3.0 video generation",
    )

    table.add_row("happywan", "All-in-One", "2–45 seconds, edit and extend")
    table.add_row("happywan-prime", "All-in-One", "2–45 seconds, accelerated HappyWan")
    table.add_row("wan3.0-video-prime", "All-in-One", "2–30 seconds, actual serving rate billed")
    for model, detail in WAN_MEDIA_MODELS.items():
        table.add_row(model, "Video", detail)
    console.print(table)
    console.print(f"\n[dim]Default model: {DEFAULT_MODEL}[/dim]")
