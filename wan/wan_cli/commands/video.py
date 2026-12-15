"""Video generation commands."""

from typing import Any

import click

from wan_cli.core.client import get_client
from wan_cli.core.exceptions import WanError
from wan_cli.core.output import (
    DEFAULT_MODEL,
    DURATIONS,
    RESOLUTIONS,
    SHOT_TYPES,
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

WAN_MEDIA_TYPES = {
    "wan2.6-r2v-flash": {"reference_image", "reference_video"},
    "wan2.7-t2v": set(),
    "wan2.7-i2v": {"first_frame", "last_frame", "first_clip", "driving_audio"},
    "wan2.7-r2v": {"first_frame", "reference_image", "reference_video"},
    "wan2.7-videoedit": {"video", "reference_image"},
}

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


def modern_wan_options(payload: dict[str, Any], reference_voices: tuple[str, ...]) -> None:
    model = payload["model"]
    editing = model == "wan2.7-videoedit"
    media = payload.get("media") or []
    kinds = [item["type"] for item in media]
    if set(kinds) - WAN_MEDIA_TYPES[model]:
        raise click.UsageError(f"Unsupported --media type for {model}.")
    if payload.get("resolution") == "480P":
        raise click.UsageError(f"{model} supports 720P and 1080P.")
    if payload.get("reference_video_urls"):
        raise click.UsageError("Use --media reference_video=URL instead of --reference-video-urls.")
    if payload.get("audio_setting") and not editing:
        raise click.UsageError("--audio-setting requires wan2.7-videoedit.")
    if model == "wan2.7-i2v":
        if kinds.count("first_frame") + kinds.count("first_clip") != 1 or len(kinds) != len(
            set(kinds)
        ):
            raise click.UsageError(
                "Provide one first_frame or first_clip and at most one of each other media type."
            )
        if "first_clip" in kinds and "driving_audio" in kinds:
            raise click.UsageError("driving_audio requires first_frame, not first_clip.")
    elif editing:
        if kinds.count("video") != 1 or kinds.count("reference_image") > 4:
            raise click.UsageError("Provide one video and up to four reference images.")
    else:
        if not (payload.get("prompt") or "").strip():
            raise click.UsageError(f"PROMPT is required for {model}.")
        if model != "wan2.7-t2v":
            clips = kinds.count("reference_video")
            if (
                not 1 <= clips + kinds.count("reference_image") <= 5
                or kinds.count("first_frame") > 1
            ):
                raise click.UsageError(
                    "Provide one to five references (images or videos) and at most one first frame."
                )
            if model == "wan2.6-r2v-flash" and clips > 3:
                raise click.UsageError(
                    "Provide at most three reference videos for wan2.6-r2v-flash."
                )
    cap = 10 if editing or model == "wan2.6-r2v-flash" or "reference_video" in kinds else 15
    duration = payload.get("duration")
    if duration is not None and not (2 <= duration <= cap or editing and duration == 0):
        raise click.UsageError(
            f"--duration must be 2–{cap} seconds"
            + (" or 0 to keep the source length." if editing else ".")
        )
    for value in reference_voices:
        number, _, url = value.partition("=")
        try:
            index = int(number) - 1
        except ValueError:
            index = -1
        if (
            model != "wan2.7-r2v"
            or not url
            or not 0 <= index < len(media)
            or kinds[index] not in {"reference_image", "reference_video"}
            or "reference_voice" in media[index]
        ):
            raise click.UsageError(
                "Use --reference-voice INDEX=URL once per reference image/video in wan2.7-r2v (1-based media index)."
            )
        media[index]["reference_voice"] = url


def model_options(
    payload: dict[str, Any],
    mode: str | None,
    output_format: str | None,
    last_frame: bool,
    reference_voices: tuple[str, ...],
) -> None:
    model = payload["model"]
    if model in WAN_MEDIA_TYPES or model in ("wan3.0-video-prime", "happywan", "happywan-prime"):
        payload.pop("action", None)
        if frame := payload.pop("image_url", None):
            payload["media"] = [
                {"type": "first_frame", "url": frame},
                *(payload.get("media") or []),
            ]
    if model in WAN_MEDIA_TYPES:
        modern_wan_options(payload, reference_voices)
    elif (
        payload.get("duration") == 0
        or payload.get("audio_setting")
        or reference_voices
        or any(
            item["type"] in {"first_clip", "driving_audio", "video"}
            for item in payload.get("media") or []
        )
    ):
        raise click.UsageError("These media, audio or duration options require a Wan 2.7 model.")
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
@click.argument("prompt", required=False)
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
    help="Seconds; 0 retains source length for Wan 2.7 editing, -1 is auto for Wan 3/HappyWan.",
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
    help=f"Media item (repeatable). TYPE: {', '.join(MEDIA_TYPES)}.",
)
@click.option(
    "--audio-setting",
    type=click.Choice(["auto", "origin"]),
    help="Wan 2.7 editing audio; origin retains source audio.",
)
@click.option(
    "--reference-voice",
    "reference_voices",
    multiple=True,
    metavar="INDEX=URL",
    help="Voice URL for a Wan 2.7 R2V reference image/video; use its 1-based media index.",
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
    prompt: str | None,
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
    audio_setting: str | None,
    reference_voices: tuple[str, ...],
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
    """Generate or edit a video.

    PROMPT describes the desired result. It is optional for Wan 2.7 I2V and editing.

    Examples:

      wan generate "Astronauts shuttle from space to volcano"

      wan generate "A cat playing with yarn" -m wan2.6-t2v

      wan generate "Transform this scene" -m wan2.6-r2v --reference-video-urls https://example.com/ref.mp4
    """
    if prompt is None and model not in {"wan2.7-i2v", "wan2.7-videoedit"}:
        raise click.UsageError("PROMPT is required for the selected model.")
    client = get_client(ctx.obj.get("token"))
    try:
        payload: dict[str, Any] = {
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
            "audio_setting": audio_setting,
            "ratio": ratio,
            "seed": seed,
            "watermark": watermark,
            "callback_url": callback_url,
            "async": async_mode,
        }

        model_options(
            payload, reference_task_type, output_format, return_last_frame, reference_voices
        )
        result = client.generate_video(**payload)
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
    help="Seconds; 0 retains source length for Wan 2.7 editing, -1 is auto for Wan 3/HappyWan.",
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
    help=f"Media item (repeatable). TYPE: {', '.join(MEDIA_TYPES)}.",
)
@click.option(
    "--reference-voice",
    "reference_voices",
    multiple=True,
    metavar="INDEX=URL",
    help="Voice URL for a Wan 2.7 R2V reference image/video; use its 1-based media index.",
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
    reference_voices: tuple[str, ...],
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
        payload: dict[str, Any] = {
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

        model_options(
            payload, reference_task_type, output_format, return_last_frame, reference_voices
        )
        result = client.generate_video(**payload)
        if output_json:
            print_json(result)
        else:
            print_video_result(result)
    except WanError as e:
        print_error(e.message)
        raise SystemExit(1) from e
