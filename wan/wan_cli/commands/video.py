"""Video generation commands."""

import click

from wan_cli.core.client import get_client
from wan_cli.core.exceptions import WanError
from wan_cli.core.output import (
    DEFAULT_MODEL,
    DURATIONS,
    RESOLUTIONS,
    SHOT_TYPES,
    WAN_MEDIA_MODELS,
    WAN_MODELS,
    print_error,
    print_json,
    print_video_result,
)

MEDIA_TYPES = [
    "first_frame",
    "last_frame",
    "reference_image",
    "reference_video",
    "reference_audio",
    "file",
    "link",
    "first_clip",
    "driving_audio",
    "video",
]

RATIOS = [
    "adaptive",
    "21:9",
    "16:9",
    "4:3",
    "1:1",
    "3:4",
    "9:16",
]


def parse_media(
    _ctx: click.Context, _param: click.Parameter, value: tuple[str, ...]
) -> list[dict[str, str]] | None:
    """Parse repeatable TYPE=URL media values."""
    if not value:
        return None

    media = []
    for item in value:
        media_type, separator, url = item.partition("=")
        if not separator or not media_type or not url:
            raise click.BadParameter("Use TYPE=URL.")
        if media_type not in MEDIA_TYPES:
            raise click.BadParameter(f"TYPE must be one of: {', '.join(MEDIA_TYPES)}.")
        media.append({"type": media_type, "url": url})

    return media


def model_options(
    payload: dict[str, object], mode: str | None, output_format: str | None, last_frame: bool
) -> None:
    model = payload["model"]
    if model in WAN_MEDIA_MODELS:
        if mode or output_format or last_frame:
            raise click.UsageError("These options require HappyWan.")
        payload.pop("action", None)
        frame = payload.pop("image_url", None)
        references = payload.pop("reference_video_urls", None) or []
        media = list(payload.get("media") or [])  # type: ignore[arg-type]
        if frame:
            role = "first_frame" if model == "wan2.7-i2v" else "reference_image"
            media.insert(0, {"type": role, "url": frame})
        media.extend({"type": "reference_video", "url": url} for url in references)  # type: ignore[union-attr]
        if media:
            payload["media"] = media
        if payload.get("duration") == 0 and model != "wan2.7-videoedit":
            raise click.UsageError("Duration 0 keeps the source length for video editing only.")
        return
    if payload.get("duration") == 0:
        raise click.UsageError("Duration 0 is available for Wan 2.7 video editing.")
    if model in ("wan3.0-video-prime", "happywan", "happywan-prime"):
        payload.pop("action", None)
        if frame := payload.pop("image_url", None):
            payload["media"] = [
                {"type": "first_frame", "url": frame},
                *(payload.get("media") or []),
            ]  # type: ignore[misc]
    if model not in ("happywan", "happywan-prime"):
        if (
            mode
            or output_format
            or last_frame
            or payload.get("ratio") == "21:9"
            or int(str(payload.get("duration") or 0)) > 30
        ):
            raise click.UsageError("These options require happywan or happywan-prime.")
        return
    if payload.get("seed") is not None:
        raise click.UsageError("HappyWan does not support --seed.")
    if mode:
        payload["reference_task_type"] = mode
    if output_format:
        payload["output_format"] = output_format
    if last_frame:
        payload["return_last_frame"] = True


@click.command()
@click.argument("prompt")
@click.option(
    "-m",
    "--model",
    type=click.Choice(WAN_MODELS),
    default=DEFAULT_MODEL,
    help="Wan model version.",
)
@click.option(
    "-r",
    "--resolution",
    type=click.Choice(RESOLUTIONS),
    default=None,
    help="Output resolution (480P, 720P, 1080P).",
)
@click.option(
    "--shot-type",
    type=click.Choice(SHOT_TYPES),
    default=None,
    help="Shot type: single continuous shot or multi switching shots.",
)
@click.option(
    "--duration",
    type=click.Choice([str(d) for d in DURATIONS]),
    default=None,
    help="Seconds: HappyWan 2–45, Wan 3 2–30, or -1 for automatic duration.",
)
@click.option(
    "--negative-prompt",
    default=None,
    help="Reverse prompt words describing content to exclude from the video.",
)
@click.option(
    "--size",
    default=None,
    help="The size of the generated video.",
)
@click.option(
    "--audio/--no-audio",
    default=None,
    help="Whether the generated video has sound.",
)
@click.option(
    "--prompt-extend/--no-prompt-extend",
    default=None,
    help="Enable prompt intelligent rewriting.",
)
@click.option(
    "--audio-url",
    default=None,
    help="URL of an audio file to use in the generated video.",
)
@click.option(
    "--reference-video-urls",
    multiple=True,
    help="Reference video URL for character/timbre extraction (repeatable). Used with the wan2.6-r2v model.",
)
@click.option(
    "--media",
    multiple=True,
    callback=parse_media,
    metavar="TYPE=URL",
    help="Media item for the video request (repeatable). TYPE: first_frame, last_frame, reference_image, reference_video, reference_audio, file, link.",
)
@click.option(
    "--ratio",
    type=click.Choice(RATIOS),
    default=None,
    help="Output aspect ratio.",
)
@click.option(
    "--seed",
    type=click.IntRange(0, 2147483647),
    default=None,
    help="Random seed (0-2147483647).",
)
@click.option(
    "--watermark/--no-watermark",
    default=None,
    help="Whether to add a watermark.",
)
@click.option("--callback-url", default=None, help="Webhook callback URL.")
@click.option(
    "--async",
    "async_mode",
    is_flag=True,
    default=False,
    help="Submit asynchronously; returns a task_id to poll instead of waiting.",
)
@click.option(
    "--reference-task-type",
    type=click.Choice(["auto", "reference", "edit", "extend"]),
    help="HappyWan generation mode.",
)
@click.option(
    "--output-format", type=click.Choice(["mp4", "mov"]), help="HappyWan video container."
)
@click.option(
    "--return-last-frame", is_flag=True, default=False, help="Return the last frame for HappyWan."
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def generate(
    ctx: click.Context,
    prompt: str,
    model: str,
    resolution: str | None,
    shot_type: str | None,
    duration: str | None,
    negative_prompt: str | None,
    size: str | None,
    audio: bool | None,
    prompt_extend: bool | None,
    audio_url: str | None,
    reference_video_urls: tuple[str, ...],
    media: list[dict[str, str]] | None,
    ratio: str | None,
    seed: int | None,
    watermark: bool | None,
    callback_url: str | None,
    async_mode: bool,
    reference_task_type: str | None,
    output_format: str | None,
    return_last_frame: bool,
    output_json: bool,
) -> None:
    """Generate a video from a text prompt.

    PROMPT is a detailed description of what to generate.

    Examples:

      wan generate "Astronauts shuttle from space to volcano"

      wan generate "A cat playing with yarn" -m wan2.6-t2v

      wan generate "Transform this scene" -m wan2.6-r2v --reference-video-urls https://example.com/ref.mp4
    """
    client = get_client(ctx.obj.get("token"))
    try:
        payload: dict[str, object] = {
            "action": "text2video",
            "prompt": prompt,
            "model": model,
            "resolution": resolution,
            "shot_type": shot_type,
            "duration": int(duration) if duration is not None else None,
            "negative_prompt": negative_prompt,
            "size": size,
            "audio": audio,
            "prompt_extend": prompt_extend,
            "audio_url": audio_url,
            "reference_video_urls": list(reference_video_urls) if reference_video_urls else None,
            "media": media,
            "ratio": ratio,
            "seed": seed,
            "watermark": watermark,
            "callback_url": callback_url,
            "async": async_mode,
        }

        model_options(payload, reference_task_type, output_format, return_last_frame)
        result = client.generate_video(**payload)  # type: ignore[arg-type]
        if output_json:
            print_json(result)
        else:
            print_video_result(result)
    except WanError as e:
        print_error(e.message)
        raise SystemExit(1) from e


@click.command("image-to-video")
@click.argument("prompt")
@click.option(
    "-i",
    "--image-url",
    required=True,
    help="URL of the start image (first frame of the generated video).",
)
@click.option(
    "-m",
    "--model",
    type=click.Choice(WAN_MODELS),
    default="wan2.6-i2v",
    help="Wan model version.",
)
@click.option(
    "-r",
    "--resolution",
    type=click.Choice(RESOLUTIONS),
    default=None,
    help="Output resolution (480P, 720P, 1080P).",
)
@click.option(
    "--shot-type",
    type=click.Choice(SHOT_TYPES),
    default=None,
    help="Shot type: single continuous shot or multi switching shots.",
)
@click.option(
    "--duration",
    type=click.Choice([str(d) for d in DURATIONS]),
    default=None,
    help="Seconds: HappyWan 2–45, Wan 3 2–30, or -1 for automatic duration.",
)
@click.option(
    "--negative-prompt",
    default=None,
    help="Reverse prompt words describing content to exclude from the video.",
)
@click.option(
    "--size",
    default=None,
    help="The size of the generated video.",
)
@click.option(
    "--audio/--no-audio",
    default=None,
    help="Whether the generated video has sound.",
)
@click.option(
    "--prompt-extend/--no-prompt-extend",
    default=None,
    help="Enable prompt intelligent rewriting.",
)
@click.option(
    "--audio-url",
    default=None,
    help="URL of an audio file to use in the generated video.",
)
@click.option(
    "--reference-video-urls",
    multiple=True,
    help="Reference video URL for character/timbre extraction (repeatable).",
)
@click.option(
    "--media",
    multiple=True,
    callback=parse_media,
    metavar="TYPE=URL",
    help="Media item for the video request (repeatable). TYPE: first_frame, last_frame, reference_image, reference_video, reference_audio, file, link.",
)
@click.option(
    "--ratio",
    type=click.Choice(RATIOS),
    default=None,
    help="Output aspect ratio.",
)
@click.option(
    "--seed",
    type=click.IntRange(0, 2147483647),
    default=None,
    help="Random seed (0-2147483647).",
)
@click.option(
    "--watermark/--no-watermark",
    default=None,
    help="Whether to add a watermark.",
)
@click.option("--callback-url", default=None, help="Webhook callback URL.")
@click.option(
    "--async",
    "async_mode",
    is_flag=True,
    default=False,
    help="Submit asynchronously; returns a task_id to poll instead of waiting.",
)
@click.option(
    "--reference-task-type",
    type=click.Choice(["auto", "reference", "edit", "extend"]),
    help="HappyWan generation mode.",
)
@click.option(
    "--output-format", type=click.Choice(["mp4", "mov"]), help="HappyWan video container."
)
@click.option(
    "--return-last-frame", is_flag=True, default=False, help="Return the last frame for HappyWan."
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def image_to_video(
    ctx: click.Context,
    prompt: str,
    image_url: str,
    model: str,
    resolution: str | None,
    shot_type: str | None,
    duration: str | None,
    negative_prompt: str | None,
    size: str | None,
    audio: bool | None,
    prompt_extend: bool | None,
    audio_url: str | None,
    reference_video_urls: tuple[str, ...],
    media: list[dict[str, str]] | None,
    ratio: str | None,
    seed: int | None,
    watermark: bool | None,
    callback_url: str | None,
    async_mode: bool,
    reference_task_type: str | None,
    output_format: str | None,
    return_last_frame: bool,
    output_json: bool,
) -> None:
    """Generate a video from a reference image.

    PROMPT describes the desired video. Provide an image URL as the first frame.

    Examples:

      wan image-to-video "Animate this scene" -i https://example.com/photo.jpg

      wan image-to-video "Bring to life" -i https://cdn.acedata.cloud/r9vsv9.png -m wan2.6-i2v
    """
    client = get_client(ctx.obj.get("token"))
    try:
        payload: dict[str, object] = {
            "action": "image2video",
            "prompt": prompt,
            "model": model,
            "image_url": image_url,
            "resolution": resolution,
            "shot_type": shot_type,
            "duration": int(duration) if duration is not None else None,
            "negative_prompt": negative_prompt,
            "size": size,
            "audio": audio,
            "prompt_extend": prompt_extend,
            "audio_url": audio_url,
            "reference_video_urls": list(reference_video_urls) if reference_video_urls else None,
            "media": media,
            "ratio": ratio,
            "seed": seed,
            "watermark": watermark,
            "callback_url": callback_url,
            "async": async_mode,
        }

        model_options(payload, reference_task_type, output_format, return_last_frame)
        result = client.generate_video(**payload)  # type: ignore[arg-type]
        if output_json:
            print_json(result)
        else:
            print_video_result(result)
    except WanError as e:
        print_error(e.message)
        raise SystemExit(1) from e
