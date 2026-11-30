"""Rich terminal output formatting for Seedance CLI."""

import json
from typing import Any

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

# Available models
SEEDANCE_MODELS = [
    "doubao-seedance-2-5-260628",
    "doubao-seedance-1-5-pro-251215",
    "doubao-seedance-1-0-pro-250528",
    "doubao-seedance-1-0-pro-fast-251015",
    "doubao-seedance-1-0-lite-t2v-250428",
    "doubao-seedance-1-0-lite-i2v-250428",
    "doubao-seedance-2-0-260128",
    "doubao-seedance-2-0-fast-260128",
    "doubao-seedance-2-0-mini-260615",
]

DEFAULT_MODEL = "doubao-seedance-2-0-260128"

# Available aspect ratios
ASPECT_RATIOS = [
    "16:9",
    "9:16",
    "1:1",
    "4:3",
    "3:4",
    "21:9",
    "adaptive",
]

DEFAULT_ASPECT_RATIO = "16:9"

# Available resolutions
RESOLUTIONS = [
    "480p",
    "720p",
    "1080p",
    "4k",
]

DEFAULT_RESOLUTION = "720p"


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
    items = data.get("data", [])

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

    normalized = items if isinstance(items, list) else [items] if isinstance(items, dict) else []
    for i, item in enumerate(normalized, 1):
        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column("Field", style="bold cyan", width=15)
        table.add_column("Value")
        table.add_row("Video", f"#{i}")
        video_url = item.get("video_url") or (item.get("content") or {}).get("video_url")
        if video_url:
            table.add_row("URL", video_url)
        status = item.get("status") or item.get("state")
        if status:
            table.add_row("Status", status)
        model = item.get("model") or item.get("model_name")
        if model:
            table.add_row("Model", model)
        if item.get("created_at"):
            table.add_row("Created", item["created_at"])
        console.print(table)
        console.print()


def print_task_result(data: dict[str, Any]) -> None:
    """Print task query result in a rich format."""
    for task_data in normalize_task_records(data):
        response = task_data.get("response")
        response_data = response.get("data") if isinstance(response, dict) else None
        display_data = {
            **task_data,
            **(response_data if isinstance(response_data, dict) else {}),
        }
        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column("Field", style="bold cyan", width=15)
        table.add_column("Value")

        for key in ["id", "status", "state", "video_url", "model", "model_name", "created_at"]:
            if display_data.get(key) is not None:
                table.add_row(key.replace("_", " ").title(), str(display_data[key]))

        console.print(table)
        console.print()


def normalize_task_records(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize single, batch, and legacy task query responses."""
    if isinstance(data.get("items"), list):
        return [item for item in data["items"] if isinstance(item, dict)]
    if "id" in data:
        return [data]
    legacy_data = data.get("data")
    if isinstance(legacy_data, list):
        return [item for item in legacy_data if isinstance(item, dict)]
    if isinstance(legacy_data, dict):
        return [legacy_data]
    return []


def get_task_state(task_data: dict[str, Any]) -> str:
    """Extract task state from a task record's captured API response."""
    response = task_data.get("response")
    response_data = response.get("data") if isinstance(response, dict) else None
    if isinstance(response_data, dict):
        state = response_data.get("status") or response_data.get("state")
        if isinstance(state, str):
            return state
    state = task_data.get("state") or task_data.get("status")
    return state if isinstance(state, str) else ""


def print_models() -> None:
    """Print available Seedance models."""
    table = Table(title="Available Seedance Models")
    table.add_column("Model", style="bold cyan")
    table.add_column("Version", style="bold")
    table.add_column("Notes")

    table.add_row(
        "doubao-seedance-2-5-260628",
        "V2.5",
        "Latest flagship, up to 30s, multimodal edit and extend",
    )
    table.add_row(
        "doubao-seedance-1-5-pro-251215",
        "V1.5 Pro",
        "Newest 1.x, supports audio generation",
    )
    table.add_row(
        "doubao-seedance-1-0-pro-250528",
        "V1.0 Pro",
        "Standard quality",
    )
    table.add_row(
        "doubao-seedance-1-0-pro-fast-251015",
        "V1.0 Fast",
        "Faster generation",
    )
    table.add_row(
        "doubao-seedance-1-0-lite-t2v-250428",
        "V1.0 Lite T2V",
        "Lightweight text-to-video",
    )
    table.add_row(
        "doubao-seedance-1-0-lite-i2v-250428",
        "V1.0 Lite I2V",
        "Lightweight image-to-video",
    )
    table.add_row(
        "doubao-seedance-2-0-260128",
        "V2.0",
        "Highest resolution, up to 4k",
    )
    table.add_row(
        "doubao-seedance-2-0-fast-260128",
        "V2.0 Fast",
        "Faster next-generation generation",
    )
    table.add_row(
        "doubao-seedance-2-0-mini-260615",
        "V2.0 Mini",
        "Compact next-generation model",
    )

    console.print(table)
    console.print(f"\n[dim]Default model: {DEFAULT_MODEL}[/dim]")
