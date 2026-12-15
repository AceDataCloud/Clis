"""Image generation and editing commands."""

import click

from nanobanana_cli.core.client import get_client
from nanobanana_cli.core.exceptions import NanoBananaError
from nanobanana_cli.core.output import (
    ASPECT_RATIOS,
    DEFAULT_ASPECT_RATIO,
    DEFAULT_MODEL,
    NANOBANANA_MODELS,
    RESOLUTIONS,
    print_error,
    print_image_result,
    print_json,
)


def validate_output_options(
    model: str, resolution: str | None, background: str | None, layers: bool, count: int
) -> None:
    if (resolution == "8K" or background is not None or layers) and model != "nano-banana-3":
        raise click.UsageError("8K, --background and --layers require --model nano-banana-3.")
    if layers and count != 1:
        raise click.UsageError("--layers requires --count 1.")
    if layers and background == "transparent":
        raise click.UsageError("--layers requires background auto or opaque (or omitted).")


@click.command()
@click.argument("prompt")
@click.option(
    "-m",
    "--model",
    type=click.Choice(NANOBANANA_MODELS),
    default=DEFAULT_MODEL,
    help="NanoBanana model version.",
)
@click.option(
    "-a",
    "--aspect-ratio",
    type=click.Choice(ASPECT_RATIOS),
    default=DEFAULT_ASPECT_RATIO,
    help="Aspect ratio; auto infers a preset from the prompt.",
)
@click.option(
    "-r",
    "--resolution",
    type=click.Choice(RESOLUTIONS),
    default=None,
    help="Output resolution; 8K requires nano-banana-3.",
)
@click.option(
    "-n",
    "--count",
    type=click.IntRange(1, 4),
    default=1,
    help="Number of images to generate (1-4, default 1).",
)
@click.option(
    "--background",
    type=click.Choice(["auto", "opaque", "transparent"]),
    default=None,
    help="Nano Banana 3 background; transparent returns an alpha-channel PNG.",
)
@click.option("--layers", is_flag=True, help="Nano Banana 3 ordered layers (count must be 1).")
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
def generate(
    ctx: click.Context,
    prompt: str,
    model: str,
    aspect_ratio: str,
    resolution: str | None,
    count: int,
    background: str | None,
    layers: bool,
    callback_url: str | None,
    async_mode: bool,
    output_json: bool,
) -> None:
    """Generate an image from a text prompt.

    PROMPT is a detailed description of the image to generate. Include subject,
    atmosphere, lighting, camera/lens, and quality keywords for best results.

    Examples:

      nanobanana generate "A cat sitting on a windowsill at sunset"

      nanobanana generate "Product photo of a watch" -m nano-banana-pro -r 4K

      nanobanana generate "Landscape painting" -a 16:9
    """
    validate_output_options(model, resolution, background, layers, count)
    client = get_client(ctx.obj.get("token"))
    try:
        payload: dict[str, object] = {
            "action": "generate",
            "prompt": prompt,
            "model": model,
            "aspect_ratio": aspect_ratio,
            "count": count,
            "callback_url": callback_url,
            "async": async_mode,
        }
        if resolution:
            payload["resolution"] = resolution
        if background is not None:
            payload["background"] = background
        if layers:
            payload["layers"] = True

        result = client.generate_image(**payload)  # type: ignore[arg-type]
        if output_json:
            print_json(result)
        else:
            print_image_result(result)
    except NanoBananaError as e:
        print_error(e.message)
        raise SystemExit(1) from e


@click.command()
@click.argument("prompt")
@click.option(
    "-i",
    "--image-url",
    "image_urls",
    multiple=True,
    help="Image URL(s) to edit. Can be specified multiple times.",
)
@click.option(
    "-m",
    "--model",
    type=click.Choice(NANOBANANA_MODELS),
    default=DEFAULT_MODEL,
    help="NanoBanana model version.",
)
@click.option(
    "-n",
    "--count",
    type=click.IntRange(1, 4),
    default=1,
    help="Number of images to generate (1-4, default 1).",
)
@click.option(
    "-a",
    "--aspect-ratio",
    type=click.Choice(ASPECT_RATIOS),
    default=None,
    help="Aspect ratio; omit for reference-guided framing. Use auto to infer a preset from the prompt.",
)
@click.option(
    "-r",
    "--resolution",
    type=click.Choice(RESOLUTIONS),
    default=None,
    help="Output resolution; 8K requires nano-banana-3.",
)
@click.option(
    "--background",
    type=click.Choice(["auto", "opaque", "transparent"]),
    default=None,
    help="Nano Banana 3 background; transparent returns an alpha-channel PNG.",
)
@click.option("--layers", is_flag=True, help="Nano Banana 3 ordered layers (count must be 1).")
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
def edit(
    ctx: click.Context,
    prompt: str,
    image_urls: tuple[str, ...],
    model: str,
    count: int,
    aspect_ratio: str | None,
    resolution: str | None,
    background: str | None,
    layers: bool,
    callback_url: str | None,
    async_mode: bool,
    output_json: bool,
) -> None:
    """Edit or combine images using AI.

    PROMPT describes the desired edit. Use with one or more image URLs.

    Use cases: virtual try-on, product placement, style transfer, image restoration,
    2D to 3D conversion, poster editing.

    Examples:

      nanobanana edit "Let this person wear this T-shirt" -i person.jpg -i shirt.jpg

      nanobanana edit "Place this product in a modern kitchen" -i product.jpg

      nanobanana edit "Convert to oil painting style" -i photo.jpg
    """
    validate_output_options(model, resolution, background, layers, count)
    client = get_client(ctx.obj.get("token"))
    try:
        payload: dict[str, object] = {
            "action": "edit",
            "prompt": prompt,
            "image_urls": list(image_urls),
            "model": model,
            "count": count,
            "aspect_ratio": aspect_ratio,
            "callback_url": callback_url,
            "async": async_mode,
        }
        if resolution:
            payload["resolution"] = resolution
        if background is not None:
            payload["background"] = background
        if layers:
            payload["layers"] = True
        result = client.edit_image(
            **payload,  # type: ignore[arg-type]
        )
        if output_json:
            print_json(result)
        else:
            print_image_result(result)
    except NanoBananaError as e:
        print_error(e.message)
        raise SystemExit(1) from e
