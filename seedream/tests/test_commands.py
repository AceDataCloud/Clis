"""Tests for CLI commands."""

import json

import pytest
import respx
from click.testing import CliRunner
from httpx import Response

from seedream_cli.main import cli


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


# ─── Version / Help ────────────────────────────────────────────────────────


class TestGlobalCommands:
    """Tests for global CLI options."""

    def test_version(self, runner):
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "seedream-cli" in result.output

    def test_help(self, runner):
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "generate" in result.output
        assert "task" in result.output
        assert "wait" in result.output

    def test_help_generate(self, runner):
        result = runner.invoke(cli, ["generate", "--help"])
        assert result.exit_code == 0
        assert "PROMPT" in result.output
        assert "--model" in result.output


# ─── Generate Commands ─────────────────────────────────────────────────────


class TestGenerateCommands:
    """Tests for image generation commands."""

    @respx.mock
    def test_generate_json(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/seedream/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "generate", "A test prompt", "--json"]
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["success"] is True
        assert data["task_id"] == "test-task-123"

    @respx.mock
    def test_generate_rich_output(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/seedream/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "generate", "A test prompt"])
        assert result.exit_code == 0
        assert "test-task-123" in result.output

    @respx.mock
    def test_generate_with_model(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/seedream/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "test",
                "-m",
                "doubao-seedream-4-5-251128",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_generate_with_callback(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/seedream/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "test",
                "--callback-url",
                "https://example.com/callback",
                "--json",
            ],
        )
        assert result.exit_code == 0

    def test_generate_no_token(self, runner):
        result = runner.invoke(cli, ["--token", "", "generate", "test"])
        assert result.exit_code != 0

    def test_generate_rejects_removed_adaptive_resolution(self, runner):
        result = runner.invoke(
            cli, ["--token", "test-token", "generate", "test", "--resolution", "adaptive"]
        )
        assert result.exit_code != 0
        assert "not a supported preset or WIDTHxHEIGHT size" in result.output

    def test_generate_help_excludes_removed_options(self, runner):
        result = runner.invoke(cli, ["generate", "--help"])
        assert result.exit_code == 0
        assert "--seed" not in result.output
        assert "--guidance-scale" not in result.output

    @respx.mock
    def test_generate_with_watermark_disabled(self, runner, mock_image_response):
        route = respx.post("https://api.acedata.cloud/seedream/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "--no-watermark", "--json"],
        )
        assert result.exit_code == 0
        assert route.called
        assert json.loads(route.calls[0].request.content)["watermark"] is False

    @respx.mock
    def test_generate_with_response_format(self, runner, mock_image_response):
        route = respx.post("https://api.acedata.cloud/seedream/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "test",
                "--response-format",
                "b64_json",
                "--json",
            ],
        )
        assert result.exit_code == 0
        assert route.called
        assert json.loads(route.calls[0].request.content)["response_format"] == "b64_json"

    @pytest.mark.parametrize("max_images", [1, 4, 15])
    @respx.mock
    def test_generate_with_sequential_image_generation(
        self, runner, mock_image_response, max_images
    ):
        response = {**mock_image_response, "usage": {"generated_images": 1, "input_images": 0}}
        route = respx.post("https://api.acedata.cloud/seedream/images").mock(
            return_value=Response(200, json=response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "test",
                "--sequential-image-generation",
                "auto",
                "--sequential-max-images",
                str(max_images),
                "--json",
            ],
        )
        assert result.exit_code == 0
        assert route.called
        body = json.loads(route.calls[0].request.content)
        assert body["sequential_image_generation"] == "auto"
        assert body["sequential_image_generation_options"] == {"max_images": max_images}
        assert "count" not in body
        assert json.loads(result.output) == response

    @respx.mock
    def test_generate_with_stream(self, runner, mock_image_response):
        route = respx.post("https://api.acedata.cloud/seedream/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "--stream", "--json"],
        )
        assert result.exit_code == 0
        assert route.called
        assert json.loads(route.calls[0].request.content)["stream"] is True

    @respx.mock
    def test_generate_with_output_format(self, runner, mock_image_response):
        route = respx.post("https://api.acedata.cloud/seedream/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "--output-format", "png", "--json"],
        )
        assert result.exit_code == 0
        assert route.called
        assert json.loads(route.calls[0].request.content)["output_format"] == "png"

    @respx.mock
    def test_generate_with_web_search(self, runner, mock_image_response):
        route = respx.post("https://api.acedata.cloud/seedream/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "--web-search", "--json"],
        )
        assert result.exit_code == 0
        assert route.called
        body = json.loads(route.calls[0].request.content)
        assert body["tools"] == [{"type": "web_search"}]

    @respx.mock
    def test_edit_json(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/seedream/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "edit",
                "Make it blue",
                "-i",
                "https://example.com/photo.jpg",
                "--json",
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["success"] is True

    @pytest.mark.parametrize("image_count", [1, 2, 7])
    @respx.mock
    def test_pro_edit_preserves_reference_count(self, runner, mock_image_response, image_count):
        route = respx.post("https://api.acedata.cloud/seedream/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        images = [f"https://example.com/{index}.jpg" for index in range(image_count)]
        options = [option for image in images for option in ("-i", image)]
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "edit",
                "Combine",
                "--model",
                "doubao-seedream-5-0-pro-260628",
                "--resolution",
                "1.5K",
                "--json",
                *options,
            ],
        )
        assert result.exit_code == 0, result.output
        body = json.loads(route.calls[0].request.content)
        assert body["model"] == "doubao-seedream-5-0-pro-260628"
        assert body["image"] == images
        assert body["size"] == "1.5K"
        assert "count" not in body
        assert "input_image_count" not in body
        assert json.loads(result.output) == mock_image_response

    @respx.mock
    def test_edit_uses_image_key(self, runner, mock_image_response):
        """Verify edit command sends 'image' (not 'image_urls') and no 'action' field."""
        route = respx.post("https://api.acedata.cloud/seedream/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "edit",
                "Make it blue",
                "-i",
                "https://example.com/photo.jpg",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls[0].request.content)
        assert "image" in body
        assert body["image"] == ["https://example.com/photo.jpg"]
        assert "image_urls" not in body
        assert "action" not in body

    def test_edit_help_excludes_removed_options(self, runner):
        result = runner.invoke(cli, ["edit", "--help"])
        assert result.exit_code == 0
        assert "--seed" not in result.output
        assert "--guidance-scale" not in result.output

    @respx.mock
    def test_decompose_builds_pro_layer_request(self, runner, mock_image_response):
        route = respx.post("https://api.acedata.cloud/seedream/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "decompose",
                "https://example.com/poster.png",
                "--resolution",
                "1.5K",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls[0].request.content)
        assert body["model"] == "doubao-seedream-5-0-pro-260628"
        assert body["image"] == "https://example.com/poster.png"
        assert body["layer_decomposition"] is True
        assert body["size"] == "1.5K"
        assert "prompt" not in body

    def test_stream_rejects_async_combination(self, runner):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "--stream", "--async"],
        )
        assert result.exit_code != 0
        assert "cannot be combined" in result.output


# ─── Task Commands ─────────────────────────────────────────────────────────


class TestTaskCommands:
    """Tests for task management commands."""

    @respx.mock
    def test_task_json(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/seedream/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-123", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["id"] == "task-123"

    @respx.mock
    def test_task_rich_output(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/seedream/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-123"])
        assert result.exit_code == 0

    @respx.mock
    def test_tasks_batch(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/seedream/tasks").mock(
            return_value=Response(
                200,
                json={"items": [mock_task_response], "count": 1},
            )
        )
        result = runner.invoke(cli, ["--token", "test-token", "tasks", "t-1", "t-2", "--json"])
        assert result.exit_code == 0

    @respx.mock
    def test_wait_completes_from_finished_task_record(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/seedream/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "wait", "task-123", "--json"])
        assert result.exit_code == 0
        assert json.loads(result.output)["id"] == "task-123"


# ─── Info Commands ─────────────────────────────────────────────────────────


class TestInfoCommands:
    """Tests for info and utility commands."""

    def test_models(self, runner):
        result = runner.invoke(cli, ["models"])
        assert result.exit_code == 0
        assert "doubao-seedream-5-0-pro-260628" in result.output
        assert "doubao-seedream-5-0-lite-260128" in result.output
        assert "doubao-seedream-5-0-260128" not in result.output
        assert "doubao-seedream-4-5-251128" in result.output

    def test_resolutions(self, runner):
        result = runner.invoke(cli, ["resolutions"])
        assert result.exit_code == 0
        assert "1K" in result.output
        assert "3K" in result.output

    def test_config(self, runner):
        result = runner.invoke(cli, ["config"])
        assert result.exit_code == 0
        assert "api.acedata.cloud" in result.output
