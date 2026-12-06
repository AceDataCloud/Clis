"""Tests for CLI commands."""

import json

import pytest
import respx
from click.testing import CliRunner
from httpx import Response

from seedance_cli.main import cli


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


# ─── Version / Help ────────────────────────────────────────────────────────


class TestGlobalCommands:
    """Tests for global CLI options."""

    def test_version(self, runner):
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "seedance-cli" in result.output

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
        assert "--audio-url" in result.output
        assert "--video-url" in result.output
        help_text = " ".join(result.output.split())
        assert "1.0 Pro/Fast: 1080p, Lite/1.5 Pro: 720p" in help_text
        assert "1.5 Pro defaults to audio" in help_text


# ─── Generate Commands ─────────────────────────────────────────────────────


class TestGenerateCommands:
    """Tests for video generation commands."""

    @respx.mock
    def test_generate_json(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/seedance/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "generate", "A test prompt", "--json"]
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["success"] is True
        assert data["task_id"] == "test-task-123"
        # Verify the API payload uses the content array format
        sent = json.loads(route.calls[0].request.content)
        assert sent["content"] == [{"type": "text", "text": "A test prompt"}]
        assert "prompt" not in sent
        assert sent["ratio"] == "16:9"
        assert "aspect_ratio" not in sent

    @respx.mock
    def test_generate_rich_output(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/seedance/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "generate", "A test prompt"])
        assert result.exit_code == 0
        assert "test-task-123" in result.output

    @respx.mock
    def test_generate_with_model(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/seedance/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "test",
                "-m",
                "doubao-seedance-1-5-pro-251215",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @pytest.mark.parametrize("command", ["generate", "image-to-video"])
    @pytest.mark.parametrize("audio", [None, "false", "true"])
    @respx.mock
    def test_model_defaults_and_explicit_audio(self, runner, mock_video_response, command, audio):
        route = respx.post("https://api.acedata.cloud/seedance/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        options = ["-i", "https://example.com/photo.jpg"] if command == "image-to-video" else []
        if audio is not None:
            options.extend(["--generate-audio", audio])
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                command,
                "test",
                "--model",
                "doubao-seedance-1-5-pro-251215",
                "--json",
                *options,
            ],
        )
        assert result.exit_code == 0, result.output
        body = json.loads(route.calls[0].request.content)
        assert body["model"] == "doubao-seedance-1-5-pro-251215"
        assert "resolution" not in body
        if audio is None:
            assert "generate_audio" not in body
        else:
            assert body["generate_audio"] is (audio == "true")

    @respx.mock
    def test_generate_with_callback(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/seedance/videos").mock(
            return_value=Response(200, json=mock_video_response)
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
        sent = json.loads(route.calls[0].request.content)
        assert sent["callback_url"] == "https://example.com/callback"

    @respx.mock
    def test_generate_with_async_without_callback(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/seedance/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "--async", "--json"],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["async"] is True

    @respx.mock
    def test_generate_with_new_params(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/seedance/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "test",
                "--seed",
                "42",
                "--watermark",
                "false",
                "--generate-audio",
                "true",
                "--return-last-frame",
                "true",
                "--execution-expires-after",
                "7200",
                "--json",
            ],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["seed"] == 42
        assert sent["watermark"] is False
        assert sent["generate_audio"] is True
        assert sent["return_last_frame"] is True
        assert "service_tier" not in sent
        assert sent["execution_expires_after"] == 7200

    @respx.mock
    def test_generate_with_seedance_25_options(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/seedance/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "test",
                "--model",
                "doubao-seedance-2-5-260628",
                "--duration",
                "30",
                "--task-type",
                "reference",
                "--output-format",
                "mov",
                "--tool-json",
                (
                    '{"type":"web_search","limit":5,"max_keyword":3,'
                    '"sources":["toutiao","search_engine"]}'
                ),
                "--priority",
                "4",
                "--safety-identifier",
                "anonymous-user-123",
                "--json",
            ],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["model"] == "doubao-seedance-2-5-260628"
        assert sent["duration"] == 30
        assert sent["omni_reference_task_type"] == "reference"
        assert sent["output_format"] == "mov"
        assert sent["tools"] == [
            {
                "type": "web_search",
                "limit": 5,
                "max_keyword": 3,
                "sources": ["toutiao", "search_engine"],
            }
        ]
        assert sent["priority"] == 4
        assert sent["safety_identifier"] == "anonymous-user-123"

    @pytest.mark.parametrize(
        "tool_json",
        [
            "[]",
            "{}",
            '{"type":"other"}',
            '{"type":"web_search","limit":51}',
            '{"type":"web_search","limit":null}',
            '{"type":"web_search","sources":["invalid"]}',
            '{"type":"web_search","unknown":true}',
        ],
    )
    def test_generate_rejects_invalid_tool_json(self, runner, tool_json):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "--tool-json", tool_json],
        )
        assert result.exit_code != 0
        assert "--tool-json" in result.output

    def test_generate_rejects_multiple_tools(self, runner):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "test",
                "--tool-json",
                '{"type":"web_search"}',
                "--tool-json",
                '{"type":"web_search"}',
            ],
        )
        assert result.exit_code != 0
        assert "only be specified once" in result.output

    @pytest.mark.parametrize(
        "options",
        [
            ["--priority", "10"],
            ["--safety-identifier", "x" * 65],
            ["--duration", "31"],
            ["--frames", "290"],
            ["--seed", "4294967296"],
            ["--execution-expires-after", "3599"],
        ],
    )
    def test_generate_rejects_out_of_range_options(self, runner, options):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", *options],
        )
        assert result.exit_code != 0

    @respx.mock
    def test_generate_with_frames(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/seedance/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "--frames", "29", "--json"],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["frames"] == 29
        assert "duration" not in sent

    def test_generate_duration_frames_exclusive(self, runner):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "test",
                "--duration",
                "5",
                "--frames",
                "29",
            ],
        )
        assert result.exit_code != 0

    @respx.mock
    def test_generate_adaptive_ratio(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/seedance/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "-a", "adaptive", "--json"],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["ratio"] == "adaptive"

    def test_generate_no_token(self, runner):
        result = runner.invoke(cli, ["--token", "", "generate", "test"])
        assert result.exit_code != 0

    @respx.mock
    def test_image_to_video_json(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/seedance/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "image-to-video",
                "Animate this",
                "-i",
                "https://example.com/photo.jpg",
                "--json",
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["success"] is True
        # Verify the content array contains text + image_url items
        sent = json.loads(route.calls[0].request.content)
        assert {"type": "text", "text": "Animate this"} in sent["content"]
        assert {
            "type": "image_url",
            "role": "reference_image",
            "image_url": {"url": "https://example.com/photo.jpg"},
        } in sent["content"]
        assert "image_urls" not in sent

    @respx.mock
    def test_image_to_video_multiple_images(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/seedance/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "image-to-video",
                "Bring to life",
                "-i",
                "https://example.com/img1.jpg",
                "-i",
                "https://example.com/img2.jpg",
                "--json",
            ],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        content = sent["content"]
        assert len(content) == 3  # 1 text + 2 image_url
        assert content[0] == {"type": "text", "text": "Bring to life"}
        assert content[1] == {
            "type": "image_url",
            "role": "reference_image",
            "image_url": {"url": "https://example.com/img1.jpg"},
        }
        assert content[2] == {
            "type": "image_url",
            "image_url": {"url": "https://example.com/img2.jpg"},
            "role": "reference_image",
        }

    @respx.mock
    def test_generate_with_reference_media(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/seedance/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "test",
                "--first-frame-url",
                "https://example.com/first.jpg",
                "--last-frame-url",
                "https://example.com/last.jpg",
                "--reference-image-url",
                "https://example.com/ref.jpg",
                "--audio-url",
                "https://example.com/ref.mp3",
                "--video-url",
                "https://example.com/ref.mp4",
                "--json",
            ],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["content"] == [
            {"type": "text", "text": "test"},
            {
                "type": "image_url",
                "role": "first_frame",
                "image_url": {"url": "https://example.com/first.jpg"},
            },
            {
                "type": "image_url",
                "role": "last_frame",
                "image_url": {"url": "https://example.com/last.jpg"},
            },
            {
                "type": "image_url",
                "role": "reference_image",
                "image_url": {"url": "https://example.com/ref.jpg"},
            },
            {
                "type": "audio_url",
                "role": "reference_audio",
                "audio_url": {"url": "https://example.com/ref.mp3"},
            },
            {
                "type": "video_url",
                "role": "reference_video",
                "video_url": {"url": "https://example.com/ref.mp4"},
            },
        ]


# ─── Task Commands ─────────────────────────────────────────────────────────


class TestTaskCommands:
    """Tests for task management commands."""

    @respx.mock
    def test_task_json(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/seedance/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-123", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["id"] == "task-123"

    @respx.mock
    def test_task_rich_output(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/seedance/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-123"])
        assert result.exit_code == 0

    @respx.mock
    def test_tasks_batch(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/seedance/tasks").mock(
            return_value=Response(200, json={"items": [mock_task_response], "count": 1})
        )
        result = runner.invoke(cli, ["--token", "test-token", "tasks", "t-1", "t-2", "--json"])
        assert result.exit_code == 0
        assert json.loads(result.output)["count"] == 1

    @respx.mock
    def test_wait_reads_recorded_response_status(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/seedance/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "wait", "task-123"])
        assert result.exit_code == 0
        assert "completed" in result.output


# ─── Info Commands ─────────────────────────────────────────────────────────


class TestInfoCommands:
    """Tests for info and utility commands."""

    def test_models(self, runner):
        result = runner.invoke(cli, ["models"])
        assert result.exit_code == 0
        assert "seedance-1-5-pro" in result.output

    def test_aspect_ratios(self, runner):
        result = runner.invoke(cli, ["aspect-ratios"])
        assert result.exit_code == 0
        assert "16:9" in result.output

    def test_resolutions(self, runner):
        result = runner.invoke(cli, ["resolutions"])
        assert result.exit_code == 0
        assert "480p" in result.output

    def test_config(self, runner):
        result = runner.invoke(cli, ["config"])
        assert result.exit_code == 0
        assert "api.acedata.cloud" in result.output
