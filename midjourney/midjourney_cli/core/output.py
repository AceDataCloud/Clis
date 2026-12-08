"""Rich terminal output formatting for Midjourney CLI."""

import json
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

# Available modes for imagine/edits
IMAGINE_MODES = ["fast", "relax", "turbo"]
DEFAULT_IMAGINE_MODE = "fast"
IMAGINE_VERSIONS = ["8.2", "8.1", "8", "7", "6.1", "6", "5.2"]

IMAGINE_ACTIONS = [
    "generate",
    "upscale1",
    "upscale2",
    "upscale3",
    "upscale4",
    "upscale_2x",
    "upscale_4x",
    "variation1",
    "variation2",
    "variation3",
    "variation4",
    "variation_subtle",
    "variation_strong",
    "variation_region",
    "reroll",
    "zoom_out_2x",
    "zoom_out_1_5x",
    "pan_left",
    "pan_right",
    "pan_up",
    "pan_down",
]

# Available modes for videos
VIDEO_MODES = ["fast", "turbo"]

# Available video actions
VIDEO_ACTIONS = ["generate", "extend"]

# Available video resolutions
VIDEO_RESOLUTIONS = ["480p", "720p"]

# Available task actions
TASK_ACTIONS = ["retrieve", "retrieve_batch"]


def print_json(data: Any) -> None:
    """Print data as formatted JSON."""
    console.print(json.dumps(data, indent=2, ensure_ascii=False))


def print_error(message: str) -> None:
    """Print an error message."""
    console.print(f"[bold red]Error:[/bold red] {message}")


def print_success(message: str) -> None:
    """Print a success message."""
    console.print(f"[bold green]✓[/bold green] {message}")


def print_result(data: dict[str, Any], title: str = "Result") -> None:
    """Print an API result in a rich format."""
    task_id = data.get("task_id", "N/A")
    trace_id = data.get("trace_id", "N/A")
    items = data.get("data") or {key: data[key] for key in RESULT_FIELDS if key in data}

    info_lines = []
    if task_id != "N/A":
        info_lines.append(f"[bold]Task ID:[/bold] {task_id}")
    if trace_id != "N/A":
        info_lines.append(f"[bold]Trace ID:[/bold] {trace_id}")
    cost = data.get("cost")
    if isinstance(cost, dict) and cost.get("amount") is not None:
        cost_line = f"[bold]Cost:[/bold] {cost['amount']} {cost.get('currency', '')}".rstrip()
        if cost.get("list_amount") is not None:
            cost_line += f" (list: {cost['list_amount']})"
        info_lines.append(cost_line)

    if info_lines:
        console.print(
            Panel(
                "\n".join(info_lines),
                title=f"[bold green]{title}[/bold green]",
                border_style="green",
            )
        )

    if not items:
        console.print("[yellow]No data available yet. Use 'task' to check status.[/yellow]")
        return

    _print_data_items(items)


RESULT_FIELDS = (
    "id",
    "type",
    "state",
    "status",
    "image_id",
    "image_url",
    "image_urls",
    "sub_image_urls",
    "image_width",
    "image_height",
    "actions",
    "video_id",
    "video_url",
    "video_urls",
    "cover_image_url",
    "seed",
    "descriptions",
    "shortened_prompts",
    "translated_content",
    "prompts",
    "content",
    "model_name",
    "created_at",
    "error",
)


def _print_data_items(items: Any) -> None:
    """Show media and task fields from individual or batched API responses."""
    for index, item in enumerate(items if isinstance(items, list) else [items], 1):
        if not isinstance(item, dict):
            console.print(str(item))
            continue
        response = item.get("response")
        fields = {**item, **response} if isinstance(response, dict) else item
        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column("Field", style="bold cyan", width=15)
        table.add_column("Value")
        if isinstance(items, list):
            table.add_row("Item", f"#{index}")
        for key in RESULT_FIELDS:
            value = fields.get(key)
            if value is not None:
                display = ", ".join(map(str, value)) if isinstance(value, list) else str(value)
                table.add_row(key.replace("_", " ").title(), display)
        console.print(table)


def print_task_result(data: dict[str, Any]) -> None:
    """Print single or batch task responses."""
    _print_data_items(data.get("data", data.get("items", data)))
