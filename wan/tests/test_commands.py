"""Tests for CLI commands."""

import json

import pytest
import respx
from click.testing import CliRunner
from httpx import Response

from wan_cli.main import cli


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


# ─── Version / Help ────────────────────────────────────────────────────────


class TestGlobalCommands:
    """Tests for global CLI options."""

    def test_version(self, runner):
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "wan-cli" in result.output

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
    """Tests for video generation commands."""

    @respx.mock
    def test_generate_json(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/wan/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "generate", "A test prompt", "--json"]
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["success"] is True
        assert data["task_id"] == "test-task-123"

    @respx.mock
    def test_generate_rich_output(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/wan/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "generate", "A test prompt"])
        assert result.exit_code == 0
        assert "test-task-123" in result.output

    @respx.mock
    def test_generate_handles_top_level_video_response(self, runner):
        respx.post("https://api.acedata.cloud/wan/videos").mock(
            return_value=Response(
                200,
                json={
                    "task_id": "test-task-123",
                    "state": "completed",
                    "video_url": "https://cdn.example.com/test-video.mp4",
                },
            )
        )
        result = runner.invoke(cli, ["--token", "test-token", "generate", "A test prompt"])
        assert result.exit_code == 0
        assert "https://cdn.example.com/test-video.mp4" in result.output

    @respx.mock
    def test_generate_with_model(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/wan/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "-m", "wan2.6-t2v", "--json"],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_generate_with_resolution(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/wan/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "-r", "720P", "--json"],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_generate_with_duration(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/wan/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "--duration", "5", "--json"],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_generate_with_wan3_options(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/wan/videos").mock(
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
                "wan3.0-video",
                "--duration",
                "30",
                "--media",
                "first_frame=https://example.com/start.png",
                "--ratio",
                "16:9",
                "--seed",
                "123",
                "--watermark",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["model"] == "wan3.0-video"
        assert body["duration"] == 30
        assert body["media"] == [{"type": "first_frame", "url": "https://example.com/start.png"}]
        assert body["ratio"] == "16:9"
        assert body["seed"] == 123
        assert body["watermark"] is True

    @respx.mock
    @pytest.mark.parametrize("model", ["happywan", "happywan-prime"])
    def test_happywan_generate(self, runner, mock_video_response, model):
        route = respx.post("https://api.acedata.cloud/wan/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "boat",
                "--model",
                model,
                "--duration",
                "45",
                "--output-format",
                "mov",
                "--return-last-frame",
                "--json",
            ],
        )
        assert result.exit_code == 0, result.output
        body = json.loads(route.calls.last.request.content)
        assert (
            body["model"],
            body["duration"],
            body["output_format"],
            body["return_last_frame"],
        ) == (model, 45, "mov", True)
        assert "action" not in body

    @respx.mock
    def test_json_preserves_long_urls_and_brackets(self, runner):
        url = "https://example.com/" + "a" * 140 + "?title=[blue]"
        reply = {
            "id": "test-task",
            "response": {"success": True, "data": {"model": "happywan", "video_url": url}},
        }
        respx.post("https://api.acedata.cloud/wan/tasks").mock(
            return_value=Response(200, json=reply)
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "test-task", "--json"])
        assert result.exit_code == 0
        assert json.loads(result.output) == reply

    @respx.mock
    def test_generate_with_shot_type(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/wan/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "--shot-type", "single", "--json"],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_generate_with_audio(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/wan/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "--audio", "--json"],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_generate_with_prompt_extend(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/wan/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "--prompt-extend", "--json"],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_generate_with_callback(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/wan/videos").mock(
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

    @respx.mock
    def test_generate_with_reference_video_urls(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/wan/videos").mock(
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
                "wan2.6-r2v",
                "--reference-video-urls",
                "https://example.com/ref1.mp4",
                "--reference-video-urls",
                "https://example.com/ref2.mp4",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["reference_video_urls"] == [
            "https://example.com/ref1.mp4",
            "https://example.com/ref2.mp4",
        ]

    def test_generate_no_token(self, runner):
        result = runner.invoke(cli, ["--token", "", "generate", "test"])
        assert result.exit_code != 0

    @respx.mock
    def test_image_to_video_json(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/wan/videos").mock(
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

    @respx.mock
    def test_image_to_video_with_model(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/wan/videos").mock(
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
                "-m",
                "wan2.6-i2v-flash",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_image_to_video_with_resolution(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/wan/videos").mock(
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
                "-r",
                "1080P",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_image_to_video_with_reference_video_urls(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/wan/videos").mock(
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
                "--reference-video-urls",
                "https://example.com/ref1.mp4",
                "--reference-video-urls",
                "https://example.com/ref2.mp4",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["reference_video_urls"] == [
            "https://example.com/ref1.mp4",
            "https://example.com/ref2.mp4",
        ]


# ─── Task Commands ─────────────────────────────────────────────────────────


class TestTaskCommands:
    """Tests for task management commands."""

    @respx.mock
    def test_task_json(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/wan/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-123", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["data"][0]["id"] == "task-123"

    @respx.mock
    def test_task_rich_output_handles_top_level_response(self, runner):
        respx.post("https://api.acedata.cloud/wan/tasks").mock(
            return_value=Response(200, json={"id": "task-123", "state": "completed"})
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-123"])
        assert result.exit_code == 0
        assert "task-123" in result.output

    @respx.mock
    def test_tasks_batch(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/wan/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "tasks", "t-1", "t-2", "--json"])
        assert result.exit_code == 0


# ─── Info Commands ─────────────────────────────────────────────────────────


class TestInfoCommands:
    """Tests for info and utility commands."""

    def test_models(self, runner):
        result = runner.invoke(cli, ["models"])
        assert result.exit_code == 0
        assert "wan2.6-t2v" in result.output
        assert "wan2.6-i2v" in result.output
        assert "wan3.0-video" in result.output

    def test_resolutions(self, runner):
        result = runner.invoke(cli, ["resolutions"])
        assert result.exit_code == 0
        assert "720P" in result.output
        assert "1080P" in result.output

    def test_config(self, runner):
        result = runner.invoke(cli, ["config"])
        assert result.exit_code == 0
        assert "api.acedata.cloud" in result.output


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (
            ["generate", "waves", "-m", "wan2.7-t2v", "--duration", "15"],
            {"prompt": "waves", "duration": 15},
        ),
        (
            [
                "image-to-video",
                "pan left",
                "-m",
                "wan2.7-i2v",
                "-i",
                "https://example.com/frame.png",
                "--media",
                "driving_audio=https://example.com/audio.wav",
            ],
            {
                "prompt": "pan left",
                "media": [
                    {"type": "first_frame", "url": "https://example.com/frame.png"},
                    {"type": "driving_audio", "url": "https://example.com/audio.wav"},
                ],
            },
        ),
        (
            ["generate", "-m", "wan2.7-i2v", "--media", "first_clip=https://example.com/intro.mp4"],
            {"media": [{"type": "first_clip", "url": "https://example.com/intro.mp4"}]},
        ),
        (
            [
                "generate",
                "a walk",
                "-m",
                "wan2.7-r2v",
                "--media",
                "reference_video=https://example.com/ref.mp4",
                "--reference-voice",
                "1=https://example.com/voice.wav",
            ],
            {
                "prompt": "a walk",
                "media": [
                    {
                        "type": "reference_video",
                        "url": "https://example.com/ref.mp4",
                        "reference_voice": "https://example.com/voice.wav",
                    }
                ],
            },
        ),
        (
            [
                "generate",
                "-m",
                "wan2.7-videoedit",
                "--media",
                "video=https://example.com/source.mp4",
                "--duration",
                "0",
                "--audio-setting",
                "origin",
            ],
            {
                "media": [{"type": "video", "url": "https://example.com/source.mp4"}],
                "duration": 0,
                "audio_setting": "origin",
            },
        ),
        (
            [
                "generate",
                "riding a bike",
                "-m",
                "wan2.6-r2v-flash",
                "--media",
                "reference_image=https://example.com/hero.png",
                "--no-audio",
            ],
            {
                "prompt": "riding a bike",
                "media": [{"type": "reference_image", "url": "https://example.com/hero.png"}],
                "audio": False,
            },
        ),
    ],
)
@respx.mock
def test_new_model_payload(runner, args, expected):
    route = respx.post("https://api.acedata.cloud/wan/videos").mock(
        return_value=Response(200, json={"task_id": "wan-job"})
    )
    result = runner.invoke(cli, ["--token", "test-token", *args, "--async", "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(route.calls.last.request.content) == {
        "model": args[args.index("-m") + 1],
        "async": True,
        **expected,
    }


@pytest.mark.parametrize(
    "args",
    [
        ["-m", "wan2.7-t2v"],
        ["waves", "-m", "wan2.7-t2v", "--resolution", "480P"],
        ["waves", "-m", "wan2.7-t2v", "--media", "first_frame=https://example.com/a.png"],
        ["-m", "wan2.7-i2v", "--media", "last_frame=https://example.com/a.png"],
        ["-m", "wan2.7-videoedit", "--media", "reference_image=https://example.com/a.png"],
        [
            "walk",
            "-m",
            "wan2.7-r2v",
            "--media",
            "reference_video=https://example.com/ref.mp4",
            "--duration",
            "11",
        ],
        [
            "walk",
            "-m",
            "wan2.7-r2v",
            "--media",
            "reference_image=https://example.com/a.png",
            "--reference-voice",
            "2=https://example.com/a.wav",
        ],
        ["waves", "--duration", "0"],
    ],
)
@respx.mock
def test_invalid_new_model_options_do_not_submit(runner, args):
    result = runner.invoke(cli, ["--token", "test-token", "generate", *args])
    assert result.exit_code == 2, result.output
    assert not respx.calls


@pytest.mark.parametrize("success", [False, True])
@respx.mock
def test_wait_polls_same_task_until_nested_result(runner, monkeypatch, success):
    monkeypatch.setattr("wan_cli.commands.task.time.sleep", lambda _: None)
    pending = {"id": "wan-job", "finished_at": None}
    response = {"success": success}
    if success:
        response["data"] = {"video_url": "https://cdn.acedata.cloud/result.mp4"}
    else:
        response["error"] = {"code": "api_error"}
    complete = {"id": "wan-job", "finished_at": 100.0, "response": response}
    route = respx.post("https://api.acedata.cloud/wan/tasks").mock(
        side_effect=[Response(200, json=pending), Response(200, json=complete)]
    )
    result = runner.invoke(cli, ["--token", "test-token", "wait", "wan-job", "--json"])
    assert result.exit_code == (0 if success else 1), result.output
    assert json.loads(result.output) == complete
    assert [json.loads(c.request.content) for c in route.calls] == [
        {"action": "retrieve", "id": "wan-job"},
        {"action": "retrieve", "id": "wan-job"},
    ]
