"""Video generation commands."""

import click

from adc_cli.core.client import get_client
from adc_cli.core.exceptions import AdcError
from adc_cli.core.output import print_error, print_json, print_media_response, print_result

VIDEO_VARIANTS = {
    "happyhorse": (("generate", "happyhorse-1.1-t2v"), ("image_to_video", "happyhorse-1.1-i2v")),
    "wan": (("text2video", "wan2.6-t2v"), ("image2video", "wan2.6-i2v")),
}
WAN_MEDIA_MODELS = {
    "wan2.6-r2v-flash",
    "wan2.7-t2v",
    "wan2.7-i2v",
    "wan2.7-r2v",
    "wan2.7-videoedit",
}
NATIVE_VIDEO_SERVICES = ("kling", *VIDEO_VARIANTS)


@click.command()
@click.argument("prompt")
@click.option(
    "--service",
    type=click.Choice(["luma", "veo", "seedance", *NATIVE_VIDEO_SERVICES]),
    default="luma",
    help="Video generation service to use.",
)
@click.option("-a", "--aspect-ratio", default=None, help="Aspect ratio (e.g. 16:9).")
@click.option("--loop", is_flag=True, default=False, help="Enable loop.")
@click.option("-m", "--model", help="Kling, HappyHorse or Wan model ID.")
@click.option("--mode", help="Kling generation mode, for example std, pro or 4k.")
@click.option(
    "--duration", type=float, help="Video duration for Kling, HappyHorse or Wan, in seconds."
)
@click.option("--image-url", help="First-frame image URL for Kling, HappyHorse or Wan.")
@click.option(
    "--resolution",
    type=click.Choice(["480P", "720P", "1080P"], case_sensitive=False),
    help="HappyHorse or Wan resolution. HappyHorse supports 720P and 1080P.",
)
@click.option("--media", multiple=True, help="Wan 2.7 / reference Flash media, repeat TYPE=URL.")
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def video(
    ctx: click.Context,
    prompt: str,
    service: str,
    aspect_ratio: str | None,
    loop: bool,
    model: str | None,
    mode: str | None,
    duration: float | None,
    image_url: str | None,
    resolution: str | None,
    media: tuple[str, ...],
    output_json: bool,
) -> None:
    """Generate a video using AI.

    PROMPT describes the video to generate.

    \b
    Examples:
      adc video "A cinematic sunset over the ocean"
      adc video "Cat playing with yarn" --service luma --loop
      adc video "A rocket launching" --service seedance
      adc video "A paper boat drifting" --service happyhorse --resolution 720P
      adc video "Pan left" --service wan --image-url https://example.com/frame.png
    """
    if mode is not None and service != "kling":
        raise click.UsageError("--mode is available with --service kling.")
    if service not in NATIVE_VIDEO_SERVICES and any(
        value is not None for value in (model, duration, image_url)
    ):
        raise click.UsageError(
            "--model, --duration and --image-url are available for Kling, HappyHorse and Wan."
        )
    if resolution is not None and service not in VIDEO_VARIANTS:
        raise click.UsageError("--resolution is available for HappyHorse and Wan.")
    if service == "happyhorse" and resolution == "480P":
        raise click.UsageError("HappyHorse accepts 720P or 1080P for --resolution.")
    if service in NATIVE_VIDEO_SERVICES and loop:
        raise click.UsageError(f"--loop is unavailable with --service {service}.")
    if service in VIDEO_VARIANTS and duration is not None and not duration.is_integer():
        raise click.UsageError("--duration must be a whole number for HappyHorse and Wan.")
    if media and (service != "wan" or model not in WAN_MEDIA_MODELS):
        raise click.UsageError("--media requires a Wan 2.7 or reference Flash model.")
    client = get_client(ctx.obj.get("token"))
    try:
        payload: dict[str, object] = {
            "action": "generate",
            "prompt": prompt,
            "aspect_ratio": aspect_ratio,
            "loop": loop,
        }

        if service == "kling":
            result = client.request(
                "/kling/videos",
                {
                    "action": "image2video" if image_url else "text2video",
                    "prompt": prompt,
                    "model": model,
                    "mode": mode,
                    "aspect_ratio": aspect_ratio,
                    "duration": duration,
                    "start_image_url": image_url,
                    "async": True,
                },
            )
        elif service == "wan" and model in WAN_MEDIA_MODELS:
            assets = []
            if image_url:
                role = "first_frame" if model == "wan2.7-i2v" else "reference_image"
                assets.append({"type": role, "url": image_url})
            for entry in media:
                role, separator, url = entry.partition("=")
                if not role or not separator or not url:
                    raise click.UsageError("Use --media TYPE=URL.")
                assets.append({"type": role, "url": url})
            request = {
                "model": model,
                "prompt": prompt,
                "async": True,
                "resolution": resolution,
                "duration": int(duration) if duration is not None else None,
                "ratio": aspect_ratio,
                "media": assets or None,
            }
            result = client.request(
                "/wan/videos", {k: v for k, v in request.items() if v is not None}
            )
        elif service == "wan" and model in ("happywan", "happywan-prime", "wan3.0-video-prime"):
            result = client.request(
                "/wan/videos",
                {
                    "model": model,
                    "prompt": prompt,
                    "ratio": aspect_ratio,
                    "duration": int(duration) if duration is not None else None,
                    "resolution": resolution,
                    "media": [{"type": "first_frame", "url": image_url}] if image_url else None,
                    "async": True,
                },
            )
        elif service in VIDEO_VARIANTS:
            text_variant, image_variant = VIDEO_VARIANTS[service]
            action, default_model = image_variant if image_url else text_variant
            result = client.request(
                f"/{service}/videos",
                {
                    "action": action,
                    "prompt": prompt,
                    "model": model or default_model,
                    "ratio": aspect_ratio,
                    "duration": int(duration) if duration is not None else None,
                    "image_url": image_url,
                    "resolution": resolution,
                    "async": True,
                },
            )
        elif service == "luma":
            result = client.luma_video(**payload)  # type: ignore[arg-type]
        else:
            result = client.request(
                f"/{service}/videos",
                client._with_async_callback(payload),  # noqa: SLF001
            )

        if output_json:
            print_json(result)
        elif service in NATIVE_VIDEO_SERVICES:
            print_media_response(result)
        else:
            print_result(result, "Video Result")
    except AdcError as e:
        print_error(e.message)
        raise SystemExit(1) from e
