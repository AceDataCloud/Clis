"""Imagine (image generation) command."""

import click

from midjourney_cli.core.client import get_client
from midjourney_cli.core.exceptions import MidjourneyError
from midjourney_cli.core.output import (
    DEFAULT_IMAGINE_MODE,
    IMAGINE_ACTIONS,
    IMAGINE_MODES,
    IMAGINE_VERSIONS,
    print_error,
    print_json,
    print_result,
)


@click.command()
@click.argument("prompt", required=False)
@click.option("--action", default="generate", help="Action to perform (default: generate).")
@click.option(
    "-m",
    "--mode",
    type=click.Choice(IMAGINE_MODES),
    default=DEFAULT_IMAGINE_MODE,
    help="Generation mode: fast, relax, or turbo.",
)
@click.option("--image-id", default=None, help="Image ID for reference.")
@click.option("--mask", default=None, help="Mask for the generation.")
@click.option(
    "--translation/--no-translation",
    default=False,
    help="Enable prompt translation.",
)
@click.option("--callback-url", default=None, help="Webhook callback URL.")
@click.option(
    "--async/--sync",
    "async_mode",
    default=None,
    help="Return a task ID by default. Use --sync to wait for the result.",
)
@click.option(
    "--split-images/--no-split-images",
    "--split/--no-split",
    "split_images",
    default=False,
    help="Split generated images into individual files.",
)
@click.option(
    "--version",
    type=click.Choice(IMAGINE_VERSIONS),
    default=None,
    help="Select the Midjourney version (not model); omit to use the API default.",
)
@click.option("--hd/--no-hd", default=False, help="Enable HD generation.")
@click.option("--quality", default=None, help="Quality setting.")
@click.option(
    "--style-reference/--no-style-reference",
    default=False,
    help="Enable style reference.",
)
@click.option("--moodboard/--no-moodboard", default=False, help="Enable moodboard mode.")
@click.option(
    "--timeout", default=None, type=int, help="Timeout in seconds for the API to return data."
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def imagine(
    ctx: click.Context,
    prompt: str | None,
    action: str,
    mode: str,
    image_id: str | None,
    mask: str | None,
    translation: bool,
    callback_url: str | None,
    async_mode: bool | None,
    split_images: bool,
    version: str | None,
    hd: bool,
    quality: str | None,
    style_reference: bool,
    moodboard: bool,
    timeout: int | None,
    output_json: bool,
) -> None:
    """Generate images with Midjourney.

    PROMPT is a description of the image to generate.

    Examples:

      midjourney imagine "A beautiful sunset over the ocean"

      midjourney imagine "A futuristic cityscape" --mode turbo --hd
    """
    client = get_client(ctx.obj.get("token"))
    try:
        payload: dict[str, object] = {
            "action": action,
            "prompt": prompt,
            "mode": mode,
            "image_id": image_id,
            "mask": mask,
            "translation": translation,
            "callback_url": callback_url,
            "async": (not callback_url if async_mode is None else async_mode) or None,
            "split_images": split_images,
            "version": version,
            "hd": hd if hd else None,
            "quality": quality,
            "style_reference": style_reference if style_reference else None,
            "moodboard": moodboard if moodboard else None,
            "timeout": timeout,
        }
        result = client.imagine(**payload)  # type: ignore[arg-type]
        if output_json:
            print_json(result)
        else:
            print_result(result, title="Imagine Result")
    except MidjourneyError as e:
        print_error(e.message)
        raise SystemExit(1) from e


@click.command()
@click.argument("image_id")
@click.argument(
    "action",
    type=click.Choice(
        [a for a in IMAGINE_ACTIONS if a != "generate"],
    ),
)
@click.option("--prompt", default=None, help="Prompt for variation_region action.")
@click.option("--mask", default=None, help="Base64-encoded mask for variation_region.")
@click.option(
    "-m",
    "--mode",
    type=click.Choice(IMAGINE_MODES),
    default=DEFAULT_IMAGINE_MODE,
    help="Generation mode.",
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def transform(
    ctx: click.Context,
    image_id: str,
    action: str,
    prompt: str | None,
    mask: str | None,
    mode: str,
    output_json: bool,
) -> None:
    """Transform an existing image (upscale, variation, zoom, pan).

    IMAGE_ID is the image_id from a previous generation.
    ACTION is the transformation to perform.

    \b
    Examples:
      midjourney transform abc123 upscale1
      midjourney transform abc123 variation_strong
      midjourney transform abc123 zoom_out_2x
      midjourney transform abc123 pan_left
    """
    ctx.invoke(
        imagine,
        action=action,
        image_id=image_id,
        prompt=prompt,
        mask=mask,
        mode=mode,
        async_mode=True,
        output_json=output_json,
    )


@click.command()
@click.argument("image_urls", nargs=-1, required=True)
@click.option("--prompt", default="", help="Description of how to blend the images.")
@click.option(
    "-m",
    "--mode",
    type=click.Choice(IMAGINE_MODES),
    default=DEFAULT_IMAGINE_MODE,
    help="Generation mode.",
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def blend(
    ctx: click.Context,
    image_urls: tuple[str, ...],
    prompt: str,
    mode: str,
    output_json: bool,
) -> None:
    """Blend multiple images together (2-5 images).

    IMAGE_URLS are space-separated URLs of images to blend.

    \b
    Examples:
      midjourney blend https://example.com/bear.jpg https://example.com/chainsaw.jpg
      midjourney blend img1.jpg img2.jpg --prompt "The bear holds the chainsaw"
    """
    blended_prompt = " ".join((*image_urls, prompt) if prompt else image_urls)
    ctx.invoke(
        imagine,
        action="generate",
        prompt=blended_prompt,
        mode=mode,
        async_mode=True,
        output_json=output_json,
    )
