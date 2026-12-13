"""Video generation commands."""

import click

from gemini_cli.core.client import get_client
from gemini_cli.core.exceptions import GeminiError
from gemini_cli.core.output import (
    ASPECT_RATIOS,
    DEFAULT_ASPECT_RATIO,
    DEFAULT_VIDEO_MODEL,
    DEFAULT_VIDEO_RESOLUTION,
    GEMINI_VIDEO_MODELS,
    VIDEO_RESOLUTIONS,
    print_error,
    print_json,
    print_video_result,
)


@click.command()
@click.argument("prompt")
@click.option(
    "-m",
    "--model",
    type=click.Choice(GEMINI_VIDEO_MODELS),
    default=DEFAULT_VIDEO_MODEL,
    show_default=True,
    help="Gemini video model to use.",
)
@click.option(
    "-a",
    "--aspect-ratio",
    type=click.Choice(ASPECT_RATIOS),
    default=DEFAULT_ASPECT_RATIO,
    show_default=True,
    help="Aspect ratio of the output video.",
)
@click.option(
    "-r",
    "--resolution",
    type=click.Choice(VIDEO_RESOLUTIONS),
    default=DEFAULT_VIDEO_RESOLUTION,
    show_default=True,
    help="Resolution of the output video.",
)
@click.option(
    "--duration",
    type=click.IntRange(3, 15),
    default=None,
    help="Omni 1.2 generation seconds; omit for video edits.",
)
@click.option("--callback-url", default=None, help="Webhook callback URL.")
@click.option(
    "--accept",
    type=click.Choice(["application/json", "application/x-ndjson"]),
    default="application/json",
    show_default=True,
    help="Response content type to accept.",
)
@click.option(
    "--async",
    "async_mode",
    is_flag=True,
    default=False,
    help="Submit asynchronously; returns a task_id to poll instead of waiting.",
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def generate(
    ctx: click.Context,
    prompt: str,
    model: str,
    aspect_ratio: str,
    resolution: str,
    duration: int | None,
    callback_url: str | None,
    accept: str,
    async_mode: bool,
    output_json: bool,
) -> None:
    """Generate a video from a text prompt.

    PROMPT is a detailed description of what to generate.

    \b
    Examples:
      gemini generate "A cinematic scene of a sunset over the ocean"
      gemini generate "A cat playing with yarn" --aspect-ratio 9:16
      gemini generate "Dancing robots" --resolution 1080p
      gemini generate "Dancing robots" --async
    """
    client = get_client(ctx.obj.get("token"))
    try:
        payload: dict[str, object] = {
            "prompt": prompt,
            "model": model,
            "aspect_ratio": aspect_ratio,
            "resolution": resolution,
            "callback_url": callback_url,
            **({"duration": duration} if duration is not None else {}),
            **({"async": True} if async_mode else {}),
        }

        result = client.generate_video(accept=accept, **payload)  # type: ignore[arg-type]
        if output_json:
            print_json(result)
        else:
            print_video_result(result)
    except GeminiError as e:
        print_error(e.message)
        raise SystemExit(1) from e


@click.command("image-to-video")
@click.argument("prompt")
@click.option(
    "-i",
    "--image-url",
    "image_urls",
    required=True,
    multiple=True,
    help="Image URL(s) for reference. Can be specified multiple times.",
)
@click.option(
    "-m",
    "--model",
    type=click.Choice(GEMINI_VIDEO_MODELS),
    default=DEFAULT_VIDEO_MODEL,
    show_default=True,
    help="Gemini video model to use.",
)
@click.option(
    "-a",
    "--aspect-ratio",
    type=click.Choice(ASPECT_RATIOS),
    default=DEFAULT_ASPECT_RATIO,
    show_default=True,
    help="Aspect ratio of the output video.",
)
@click.option(
    "-r",
    "--resolution",
    type=click.Choice(VIDEO_RESOLUTIONS),
    default=DEFAULT_VIDEO_RESOLUTION,
    show_default=True,
    help="Resolution of the output video.",
)
@click.option(
    "--duration",
    type=click.IntRange(3, 15),
    default=None,
    help="Omni 1.2 generation seconds; omit for video edits.",
)
@click.option("--callback-url", default=None, help="Webhook callback URL.")
@click.option(
    "--accept",
    type=click.Choice(["application/json", "application/x-ndjson"]),
    default="application/json",
    show_default=True,
    help="Response content type to accept.",
)
@click.option(
    "--async",
    "async_mode",
    is_flag=True,
    default=False,
    help="Submit asynchronously; returns a task_id to poll instead of waiting.",
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def image_to_video(
    ctx: click.Context,
    prompt: str,
    image_urls: tuple[str, ...],
    model: str,
    aspect_ratio: str,
    resolution: str,
    duration: int | None,
    callback_url: str | None,
    accept: str,
    async_mode: bool,
    output_json: bool,
) -> None:
    """Generate a video from reference image(s).

    PROMPT describes the desired video. Provide one or more image URLs as reference.

    \b
    Examples:
      gemini image-to-video "Animate this scene" -i https://example.com/photo.jpg
      gemini image-to-video "Bring to life" -i img1.jpg -i img2.jpg
      gemini image-to-video "Animate" -i img.jpg --resolution 1080p
    """
    client = get_client(ctx.obj.get("token"))
    try:
        result = client.generate_video(
            accept=accept,
            prompt=prompt,
            image_urls=list(image_urls),
            model=model,
            aspect_ratio=aspect_ratio,
            resolution=resolution,
            callback_url=callback_url,
            **({"duration": duration} if duration is not None else {}),
            **({"async": True} if async_mode else {}),
        )
        if output_json:
            print_json(result)
        else:
            print_video_result(result)
    except GeminiError as e:
        print_error(e.message)
        raise SystemExit(1) from e


@click.command("video-to-video")
@click.argument("prompt")
@click.option(
    "--mode",
    type=click.Choice(["edit", "extend"]),
    default="edit",
    help="Omni 1.2 video operation.",
)
@click.option(
    "-v",
    "--video-url",
    "video_url",
    required=True,
    help="Video URL for reference.",
)
@click.option(
    "-m",
    "--model",
    type=click.Choice(GEMINI_VIDEO_MODELS),
    default=DEFAULT_VIDEO_MODEL,
    show_default=True,
    help="Gemini video model to use.",
)
@click.option(
    "-a",
    "--aspect-ratio",
    type=click.Choice(ASPECT_RATIOS),
    default=DEFAULT_ASPECT_RATIO,
    show_default=True,
    help="Aspect ratio of the output video.",
)
@click.option(
    "-r",
    "--resolution",
    type=click.Choice(VIDEO_RESOLUTIONS),
    default=DEFAULT_VIDEO_RESOLUTION,
    show_default=True,
    help="Resolution of the output video.",
)
@click.option(
    "--duration",
    type=click.IntRange(3, 15),
    default=None,
    help="Omni 1.2 generation seconds; omit for video edits.",
)
@click.option("--callback-url", default=None, help="Webhook callback URL.")
@click.option(
    "--accept",
    type=click.Choice(["application/json", "application/x-ndjson"]),
    default="application/json",
    show_default=True,
    help="Response content type to accept.",
)
@click.option(
    "--async",
    "async_mode",
    is_flag=True,
    default=False,
    help="Submit asynchronously; returns a task_id to poll instead of waiting.",
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def video_to_video(
    ctx: click.Context,
    prompt: str,
    mode: str,
    video_url: str,
    model: str,
    aspect_ratio: str,
    resolution: str,
    duration: int | None,
    callback_url: str | None,
    accept: str,
    async_mode: bool,
    output_json: bool,
) -> None:
    """Generate a video from reference video(s).

    PROMPT describes the desired video. Provide a video URL as reference.

    \b
    Examples:
      gemini video-to-video "Transform this scene" -v https://example.com/video.mp4
      gemini video-to-video "Transform" -v vid.mp4 --resolution 1080p
    """
    client = get_client(ctx.obj.get("token"))
    try:
        result = client.generate_video(
            accept=accept,
            prompt=prompt,
            video_urls=[video_url],
            **({"generation_type": mode} if model == "omni-1.2-flash" else {}),
            model=model,
            aspect_ratio=aspect_ratio,
            resolution=resolution,
            callback_url=callback_url,
            **({"duration": duration} if duration is not None else {}),
            **({"async": True} if async_mode else {}),
        )
        if output_json:
            print_json(result)
        else:
            print_video_result(result)
    except GeminiError as e:
        print_error(e.message)
        raise SystemExit(1) from e
