"""Submit Tripo operations and retrieve the original task."""

import json
from typing import Any

import click
import httpx


@click.group()
@click.option(
    "--token", envvar="ACEDATACLOUD_API_TOKEN", help="Ace application API token."
)
@click.pass_context
def cli(ctx: click.Context, token: str | None) -> None:
    """Generate 3D assets, process models and retrieve results."""
    ctx.obj = token


def post(resource: str, body: dict[str, Any]) -> None:
    token = click.get_current_context().obj
    if not token:
        raise click.ClickException("Set ACEDATACLOUD_API_TOKEN or supply --token.")
    headers = {"Authorization": f"Bearer {token}"}
    try:
        response = httpx.post(
            f"https://api.acedata.cloud/tripo/{resource}",
            json=body,
            headers=headers,
            timeout=90,
        )
        response.raise_for_status()
        result = response.json()
    except httpx.HTTPStatusError as exc:
        raise click.ClickException(
            f"HTTP {exc.response.status_code}: {exc.response.text}"
        ) from exc
    except (httpx.RequestError, ValueError) as exc:
        hint = (
            " Query the original task if you have its ID; do not resubmit the operation."
            if resource != "tasks"
            else " Try querying the same task again."
        )
        raise click.ClickException("Response unavailable." + hint) from exc
    click.echo(json.dumps(result, indent=2, ensure_ascii=False))


def request_body(text: str) -> dict[str, Any]:
    try:
        value = json.loads(text)
    except ValueError as exc:
        raise click.BadParameter(
            "Expected a JSON object.", param_hint="--json"
        ) from exc
    if not isinstance(value, dict):
        raise click.BadParameter("Expected a JSON object.", param_hint="--json")
    return value


@cli.command()
@click.option(
    "--json",
    "payload",
    required=True,
    help="Generation inputs such as prompt, image_url or image_urls.",
)
def generate(payload: str) -> None:
    """Generate a model from text, an image or multiple views."""
    body = request_body(payload)
    body.setdefault("async", True)
    post("generations", body)


def process(resource: str, action: str, payload: str) -> None:
    body = request_body(payload)
    if body.get("action", action) != action:
        raise click.BadParameter("The JSON action must match the selected command.")
    body["action"] = action
    body.setdefault("async", True)
    post(resource, body)


@cli.command()
@click.argument("action", type=click.Choice(["import", "texture", "convert"]))
@click.option(
    "--json",
    "payload",
    required=True,
    help="Model input and operation-specific options.",
)
def models(action: str, payload: str) -> None:
    """Import, texture or convert a model."""
    process("models", action, payload)


@cli.command()
@click.argument("action", type=click.Choice(["rig_check", "rig", "retarget"]))
@click.option(
    "--json", "payload", required=True, help="Model input and animation options."
)
def animations(action: str, payload: str) -> None:
    """Check riggability, bind a skeleton or retarget animation."""
    process("animations", action, payload)


@cli.command()
@click.argument("ids", nargs=-1, required=True)
@click.option("--trace", is_flag=True, help="Interpret IDs as trace IDs.")
@click.option(
    "--batch", is_flag=True, help="Return the batch envelope even for one ID."
)
def tasks(ids: tuple[str, ...], trace: bool, batch: bool) -> None:
    """Retrieve tasks. Multiple IDs are returned in input order."""
    if len(ids) > 100:
        raise click.UsageError("Provide up to 100 IDs per request.")
    field = "trace_id" if trace else "id"
    if batch or len(ids) > 1:
        post("tasks", {"action": "retrieve_batch", field + "s": list(ids)})
    else:
        post("tasks", {field: ids[0]})
