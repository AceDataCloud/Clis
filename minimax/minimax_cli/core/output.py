"""Rich terminal output formatting for MiniMax CLI."""

import json
from typing import Any

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()

# Available models
MINIMAX_MODELS = [
    "MiniMax-H3",
]

DEFAULT_MODEL = "MiniMax-H3"


def print_json(data: Any) -> None:
    """Print data as formatted JSON."""
    click.echo(json.dumps(data, indent=2, ensure_ascii=False))


def print_error(message: str) -> None:
    """Print an error message."""
    console.print(f"[bold red]Error:[/bold red] {message}")


def print_success(message: str) -> None:
    """Print a success message."""
    console.print(f"[bold green]\u2713[/bold green] {message}")


def print_video_result(data: dict[str, Any]) -> None:
    """Print video generation result in a rich format."""
    task = data.get("task")
    task = task if isinstance(task, dict) else {}
    task_id = data.get("task_id") or task.get("id", "N/A")

    console.print(
        Panel(
            f"[bold]Task ID:[/bold] {task_id}",
            title="[bold green]Video Result[/bold green]",
            border_style="green",
        )
    )

    content = task.get("content")
    video_url = data.get("video_url")
    if not video_url and isinstance(content, dict):
        video_url = content.get("url")
    if video_url:
        console.print(f"[bold]Video URL:[/bold] {video_url}")
    elif task_id == "N/A":
        console.print("[yellow]No video available yet. Use 'task' to check status.[/yellow]")
    else:
        console.print("[yellow]Video is being generated. Use 'task' to check status.[/yellow]")


def print_task_result(data: dict[str, Any]) -> None:
    """Print task query result in a rich format."""

    def print_task(task_data: dict[str, Any]) -> None:
        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column("Field", style="bold cyan", width=15)
        table.add_column("Value")
        for key in ["id", "status", "model", "resolution", "duration", "ratio", "created_at"]:
            if task_data.get(key):
                table.add_row(key.replace("_", " ").title(), str(task_data[key]))
        content = task_data.get("content")
        if isinstance(content, dict) and content.get("url"):
            table.add_row("Video Url", str(content["url"]))
        console.print(table)

    if isinstance(data.get("task"), dict):
        print_task(data["task"])
        return

    items = data.get("items", [])
    if isinstance(items, list) and items:
        for item in items:
            if isinstance(item, dict):
                print_task(item)
            console.print()
        return

    if data.get("id") and "deleted" in data:
        print_success(f"Task {data['id']} deleted.")
        return

    console.print("[yellow]No data available.[/yellow]")


def print_models() -> None:
    """Print available MiniMax models."""
    table = Table(title="Available MiniMax Models")
    table.add_column("Model", style="bold cyan")
    table.add_column("Type")
    table.add_column("Notes")

    table.add_row("MiniMax-M4", "Chat Completions", "Text, images, video, reasoning and tools")
    table.add_row("MiniMax-H3", "Video Generation", "Supports text, image, video, and audio inputs")

    console.print(table)
    console.print(f"\n[dim]Default model: {DEFAULT_MODEL}[/dim]")
