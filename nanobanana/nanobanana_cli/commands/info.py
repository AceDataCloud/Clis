"""Info and utility commands."""

import os

import click

from nanobanana_cli.core.config import settings
from nanobanana_cli.core.output import ASPECT_RATIOS, RESOLUTIONS, console, print_models


@click.command()
def models() -> None:
    """List available NanoBanana models."""
    print_models()


@click.command("aspect-ratios")
def aspect_ratios() -> None:
    """List available aspect ratios.

    Examples:

      nanobanana aspect-ratios
    """
    from rich.table import Table

    table = Table(title="Available Aspect Ratios")
    table.add_column("Ratio", style="bold cyan")
    table.add_column("Orientation")

    for ratio in ASPECT_RATIOS:
        if ratio == "auto":
            table.add_row(ratio, "Infer from prompt; otherwise use default or reference image")
            continue
        w, h = ratio.split(":")
        if int(w) > int(h):
            orientation = "Landscape"
        elif int(w) < int(h):
            orientation = "Portrait"
        else:
            orientation = "Square"
        table.add_row(ratio, orientation)

    console.print(table)
    console.print(
        "[dim]Available ratios depend on the model. "
        "nano-banana-3 also supports 1:4, 4:1, 1:8, and 8:1.[/dim]"
    )


@click.command()
def resolutions() -> None:
    """List available output resolutions (nano-banana-2, 2.1, 3, and pro).

    Examples:

      nanobanana resolutions
    """
    from rich.table import Table

    table = Table(title="Available Resolutions (nano-banana-2, 2.1, 3, and pro)")
    table.add_column("Resolution", style="bold cyan")
    table.add_column("Description")

    table.add_row("1K", "Default resolution")
    table.add_row("2K", "High resolution")
    table.add_row("4K", "Ultra-high resolution")
    table.add_row("8K", "8192 × 8192 square output (nano-banana-3 only)")

    console.print(table)
    console.print(f"\n[dim]Available resolutions: {', '.join(RESOLUTIONS)}[/dim]")


@click.command()
def config() -> None:
    """Show current configuration.

    Examples:

      nanobanana config
    """
    from rich.table import Table

    table = Table(title="NanoBanana CLI Configuration")
    table.add_column("Setting", style="bold cyan")
    table.add_column("Value")

    table.add_row("API Base URL", settings.api_base_url)
    if os.getenv("ACEDATACLOUD_API_KEY_ONCE", "").strip().lower() in {"true", "1"}:
        table.add_row("API Token", "Configured" if settings.api_token else "Not set")
    else:
        table.add_row(
            "API Token",
            f"{settings.api_token[:8]}..." if settings.api_token else "[red]Not set[/red]",
        )
    table.add_row("Default Model", settings.default_model)
    table.add_row("Request Timeout", f"{settings.request_timeout}s")

    console.print(table)
