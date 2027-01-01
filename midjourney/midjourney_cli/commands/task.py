"""Task management commands."""

import time

import click

from midjourney_cli.core.client import get_client
from midjourney_cli.core.exceptions import MidjourneyError
from midjourney_cli.core.output import print_error, print_json, print_success, print_task_result


@click.command()
@click.argument("task_id", required=False)
@click.option("--trace-id", default=None, help="Trace ID alternative to task ID.")
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def task(
    ctx: click.Context,
    task_id: str | None,
    trace_id: str | None,
    output_json: bool,
) -> None:
    """Query a single task status.

    TASK_ID is the task ID returned from generate commands.

    Examples:

      midjourney task abc123-def456
      midjourney task --trace-id trace-123
    """
    if not task_id and not trace_id:
        raise click.UsageError("Provide TASK_ID or --trace-id.")

    client = get_client(ctx.obj.get("token"))
    try:
        result = client.query_task(id=task_id, trace_id=trace_id, action="retrieve")
        if output_json:
            print_json(result)
        else:
            print_task_result(result)
    except MidjourneyError as e:
        print_error(e.message)
        raise SystemExit(1) from e


@click.command("tasks")
@click.argument("task_ids", nargs=-1, required=False)
@click.option("--trace-ids", multiple=True, help="Trace IDs to retrieve (repeatable).")
@click.option(
    "--cursor", help="Pass next_cursor from the previous history page with the same filters."
)
@click.option("--offset", default=None, type=int, help="Pagination offset.")
@click.option("--limit", default=None, type=int, help="Page size.")
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def tasks_batch(
    ctx: click.Context,
    task_ids: tuple[str, ...],
    trace_ids: tuple[str, ...],
    cursor: str | None,
    offset: int | None,
    limit: int | None,
    output_json: bool,
) -> None:
    """Query multiple tasks at once.

    TASK_IDS are space-separated task IDs.

    Examples:

      midjourney tasks abc123 def456 ghi789
      midjourney tasks --trace-ids trace-123 --trace-ids trace-456
      midjourney tasks --offset 0 --limit 20
    """
    if cursor is not None and (offset or task_ids or trace_ids):
        raise click.UsageError("Use --cursor without task IDs or a nonzero offset.")
    client = get_client(ctx.obj.get("token"))
    try:
        result = client.query_task(
            ids=list(task_ids) if task_ids else None,
            trace_ids=list(trace_ids) if trace_ids else None,
            cursor=cursor,
            offset=offset,
            limit=limit,
            action="retrieve_batch",
        )
        if output_json:
            print_json(result)
        else:
            print_task_result(result)
            if result.get("has_more") and result.get("next_cursor"):
                click.echo(f"next_cursor: {result['next_cursor']}")
    except MidjourneyError as e:
        print_error(e.message)
        raise SystemExit(1) from e


@click.command()
@click.argument("task_id", required=False)
@click.option("--trace-id", default=None, help="Trace ID alternative to task ID.")
@click.option(
    "--interval",
    type=int,
    default=5,
    help="Polling interval in seconds (default: 5).",
)
@click.option(
    "--timeout",
    "max_timeout",
    type=int,
    default=600,
    help="Maximum wait time in seconds (default: 600).",
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def wait(
    ctx: click.Context,
    task_id: str | None,
    trace_id: str | None,
    interval: int,
    max_timeout: int,
    output_json: bool,
) -> None:
    """Wait for a task to complete, polling periodically.

    TASK_ID is the task ID to monitor.

    Examples:

      midjourney wait abc123
      midjourney wait --trace-id trace-123

      midjourney wait abc123 --interval 10 --timeout 300
    """
    if not task_id and not trace_id:
        raise click.UsageError("Provide TASK_ID or --trace-id.")

    client = get_client(ctx.obj.get("token"))
    elapsed = 0
    task_label = trace_id or task_id or "task"

    try:
        while elapsed < max_timeout:
            result = client.query_task(id=task_id, trace_id=trace_id, action="retrieve")
            data = result.get("data", result)

            # Check completion - handle both list and dict responses
            if isinstance(data, list) and data:
                item = data[0]
            elif isinstance(data, dict):
                item = data
            else:
                item = {}

            response = item.get("response")
            if isinstance(response, dict):
                item = {**item, **response}
            state = item.get("state") or item.get("status")
            if item.get("error"):
                state = "failed"
            elif (
                not state
                and item.get("success")
                and (item.get("image_url") or item.get("video_urls"))
            ):
                state = "succeeded"
            if state in ("succeeded", "completed", "complete", "succeed", "failed", "error"):
                if output_json:
                    print_json(result)
                else:
                    if state in ("failed", "error"):
                        print_error(f"Task {task_label} failed.")
                    else:
                        print_success(f"Task {task_label} completed!")
                    print_task_result(result)
                return

            if not output_json:
                click.echo(f"Status: {state or 'pending'} (waited {elapsed}s)...", err=True)

            time.sleep(interval)
            elapsed += interval

        print_error(f"Timeout: task {task_label} did not complete within {max_timeout}s")
        raise SystemExit(1)
    except MidjourneyError as e:
        print_error(e.message)
        raise SystemExit(1) from e
