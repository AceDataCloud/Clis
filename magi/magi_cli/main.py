"""MAGI-2 command line client."""

import json
import time

import click
import httpx


@click.group()
@click.option(
    "--token", envvar="ACEDATACLOUD_API_TOKEN", help="Ace Data Cloud API key."
)
@click.pass_context
def cli(ctx, token):
    """Generate MAGI-2 videos and retrieve results by their original task IDs."""
    ctx.obj = token


def post(token, endpoint, payload):
    if not token:
        raise click.UsageError("Set ACEDATACLOUD_API_TOKEN or pass --token.")
    try:
        response = httpx.post(
            f"https://api.acedata.cloud/magi/{endpoint}",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
            timeout=60,
        )
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as exc:
        raise click.ClickException(
            f"HTTP {exc.response.status_code}: {exc.response.text}"
        ) from exc
    except (httpx.RequestError, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc


@cli.command()
def models():
    """List supported models without making a network request."""
    click.echo("magi-2  1080p  4–30 seconds  0.88 Credits/output second")


@cli.command()
@click.option("--prompt")
@click.option("--first-frame-url")
@click.option("--last-frame-url")
@click.option("--image-url", "image_urls", multiple=True)
@click.option("--video-url", "video_urls", multiple=True)
@click.option("--audio-url", "audio_urls", multiple=True)
@click.option("--duration", type=click.IntRange(4, 30), default=5, show_default=True)
@click.option(
    "--ratio",
    type=click.Choice(["21:9", "16:9", "4:3", "1:1", "3:4", "9:16", "adaptive"]),
    default="16:9",
)
@click.option("--audio/--no-audio", "generate_audio", default=True)
@click.option("--seed", type=click.IntRange(-1, 4294967295))
@click.option("--enhance-prompt/--no-enhance-prompt", default=None)
@click.option("--callback-url")
@click.pass_obj
def generate(token, **fields):
    """Submit one paid generation. Save the returned task ID."""
    body = {
        key: value for key, value in fields.items() if value is not None and value != ()
    }
    refs = any(body.get(key) for key in ("image_urls", "video_urls", "audio_urls"))
    if not (body.get("prompt") or body.get("first_frame_url") or refs):
        raise click.UsageError("Provide a prompt, first frame or reference media.")
    if body.get("last_frame_url") and not body.get("first_frame_url"):
        raise click.UsageError("A last frame requires a first frame.")
    if refs and body.get("first_frame_url"):
        raise click.UsageError("Choose frame inputs or reference media.")
    click.echo(
        json.dumps(post(token, "videos", {**body, "model": "magi-2", "async": True}))
    )


@cli.command()
@click.argument("task_id", required=False)
@click.option("--trace-id")
@click.pass_obj
def task(token, task_id, trace_id):
    """Retrieve one original task by ID or by trace."""
    if bool(task_id) == bool(trace_id):
        raise click.UsageError("Provide exactly one task ID or --trace-id.")
    lookup = {"id": task_id} if task_id else {"trace_id": trace_id}
    click.echo(json.dumps(post(token, "tasks", {"action": "retrieve", **lookup})))


@cli.command()
@click.argument("ids", nargs=-1, required=True)
@click.pass_obj
def tasks(token, ids):
    """Retrieve up to 100 tasks in their input order."""
    if len(ids) > 100:
        raise click.UsageError("Provide at most 100 IDs.")
    click.echo(
        json.dumps(post(token, "tasks", {"action": "retrieve_batch", "ids": ids}))
    )


@cli.command()
@click.argument("task_id")
@click.option("--interval", type=click.IntRange(min=1), default=10)
@click.option("--timeout", type=click.IntRange(min=1), default=900)
@click.pass_obj
def wait(token, task_id, interval, timeout):
    """Poll the same task and print the completed MP4 URL."""
    deadline = time.monotonic() + timeout
    while True:
        record = post(token, "tasks", {"action": "retrieve", "id": task_id})
        if not record:
            raise click.ClickException(f"Unknown task: {task_id}")
        response = record.get("response") or {}
        if response.get("success") is False:
            raise click.ClickException(json.dumps(response.get("error")))
        if response.get("success") is True:
            video = (response.get("data") or {}).get("video_url")
            if not video:
                raise click.ClickException("Completed task has no video URL.")
            click.echo(video)
            return
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise click.ClickException(
                f"Still pending. Resume with: magi wait {task_id}"
            )
        time.sleep(min(interval, remaining))
