"""Videos (video generation) command."""

import click

from midjourney_cli.core.client import get_client
from midjourney_cli.core.exceptions import MidjourneyError
from midjourney_cli.core.output import (
    VIDEO_ACTIONS,
    VIDEO_MODES,
    VIDEO_RESOLUTIONS,
    print_error,
    print_json,
    print_result,
)


@click.command()
@click.option(
    "--action",
    type=click.Choice(VIDEO_ACTIONS),
    default=None,
    help="Video action: generate or extend.",
)
@click.option(
    "--mode",
    type=click.Choice(VIDEO_MODES),
    default=None,
    help="Generation mode: fast or turbo.",
)
@click.option(
    "--resolution",
    type=click.Choice(VIDEO_RESOLUTIONS),
    default=None,
    help="Video resolution: 480p or 720p.",
)
@click.option("--prompt", default=None, help="Video generation prompt.")
@click.option("--video-id", default=None, help="Video ID for extension.")
@click.option("--video-index", default=None, type=int, help="Video index.")
@click.option("--loop/--no-loop", default=None, help="Enable loop mode.")
@click.option("--image-url", default=None, help="Reference image URL.")
@click.option("--end-image-url", default=None, help="End frame image URL.")
@click.option("--callback-url", default=None, help="Webhook callback URL.")
@click.option(
    "--async",
    "async_mode",
    is_flag=True,
    default=False,
    help="Submit asynchronously; returns a task_id to poll instead of waiting.",
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def videos(
    ctx: click.Context,
    action: str | None,
    mode: str | None,
    resolution: str | None,
    prompt: str | None,
    video_id: str | None,
    video_index: int | None,
    loop: bool | None,
    image_url: str | None,
    end_image_url: str | None,
    callback_url: str | None,
    async_mode: bool,
    output_json: bool,
) -> None:
    """Generate a video with Midjourney.

    Examples:

      midjourney videos --prompt "A flowing river" --action generate

      midjourney videos --video-id abc123 --action extend --mode turbo

      midjourney videos --image-url https://example.com/photo.jpg --action generate --resolution 720p
    """
    client = get_client(ctx.obj.get("token"))
    try:
        payload: dict[str, object] = {
            "action": action,
            "mode": mode,
            "resolution": resolution,
            "prompt": prompt,
            "video_id": video_id,
            "video_index": video_index,
            "loop": loop,
            "image_url": image_url,
            "end_image_url": end_image_url,
            "callback_url": callback_url,
            "async": async_mode if async_mode else None,
        }
        result = client.videos(**payload)  # type: ignore[arg-type]
        if output_json:
            print_json(result)
        else:
            print_result(result, title="Videos Result")
    except MidjourneyError as e:
        print_error(e.message)
        raise SystemExit(1) from e


@click.command()
@click.argument("prompt")
@click.option(
    "--image-url",
    required=True,
    help="URL of the first-frame reference image. Required for 'generate' action (image-to-video only; pure text-to-video is not supported).",
)
@click.option(
    "-m",
    "--mode",
    type=click.Choice(VIDEO_MODES),
    default="fast",
    help="Generation mode (fast or turbo).",
)
@click.option(
    "--resolution",
    type=click.Choice(VIDEO_RESOLUTIONS),
    default="720p",
    help="Video resolution.",
)
@click.option("--end-image-url", default=None, help="URL of the last frame reference image.")
@click.option("--loop", is_flag=True, default=False, help="Generate a looping video.")
@click.option("--callback-url", default=None, help="Webhook callback URL.")
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def video(
    ctx: click.Context,
    prompt: str,
    image_url: str,
    mode: str,
    resolution: str,
    end_image_url: str | None,
    loop: bool,
    callback_url: str | None,
    output_json: bool,
) -> None:
    """Generate a video from text prompt and first-frame reference image.

    PROMPT describes the desired video content.

    Midjourney video generation is image-to-video only; pure text-to-video
    is not supported. --image-url is required for generation.

    \b
    Examples:
      midjourney video "A cat walking" --image-url https://example.com/cat.jpg
      midjourney video "Ocean waves" --image-url img.jpg --resolution 720p --loop
    """
    ctx.invoke(
        videos,
        action="generate",
        prompt=prompt,
        image_url=image_url,
        mode=mode,
        resolution=resolution,
        end_image_url=end_image_url,
        loop=loop,
        callback_url=callback_url,
        async_mode=not callback_url,
        output_json=output_json,
    )


@click.command("extend-video")
@click.argument("video_id")
@click.argument("prompt")
@click.option(
    "--video-index",
    type=int,
    default=0,
    help="Index of the video to extend from video_urls (0-indexed).",
)
@click.option(
    "-m",
    "--mode",
    type=click.Choice(VIDEO_MODES),
    default="fast",
    help="Generation mode.",
)
@click.option("--end-image-url", default=None, help="URL of the final frame image.")
@click.option("--callback-url", default=None, help="Webhook callback URL.")
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def extend_video(
    ctx: click.Context,
    video_id: str,
    prompt: str,
    video_index: int,
    mode: str,
    end_image_url: str | None,
    callback_url: str | None,
    output_json: bool,
) -> None:
    """Extend an existing generated video to make it longer.

    VIDEO_ID is the video_id from a previous video generation.
    PROMPT describes how the video should continue.

    \b
    Examples:
      midjourney extend-video vid-123 "Continue the action"
      midjourney extend-video vid-123 "Zoom into the scene" --video-index 1
    """
    ctx.invoke(
        videos,
        action="extend",
        video_id=video_id,
        prompt=prompt,
        video_index=video_index,
        mode=mode,
        end_image_url=end_image_url,
        callback_url=callback_url,
        async_mode=not callback_url,
        output_json=output_json,
    )
