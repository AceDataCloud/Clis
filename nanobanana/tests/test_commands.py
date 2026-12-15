"""Tests for CLI commands."""

import json

import pytest
import respx
from click.testing import CliRunner
from httpx import Response

from nanobanana_cli.main import cli


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


# ─── Version / Help ────────────────────────────────────────────────────────


class TestGlobalCommands:
    """Tests for global CLI options."""

    def test_version(self, runner):
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "nano-banana-pro-cli" in result.output

    def test_help(self, runner):
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "generate" in result.output
        assert "edit" in result.output
        assert "task" in result.output
        assert "wait" in result.output

    def test_help_generate(self, runner):
        result = runner.invoke(cli, ["generate", "--help"])
        assert result.exit_code == 0
        assert "PROMPT" in result.output
        assert "--model" in result.output
        assert "--aspect-ratio" in result.output

    def test_help_edit(self, runner):
        result = runner.invoke(cli, ["edit", "--help"])
        assert result.exit_code == 0
        assert "PROMPT" in result.output
        assert "--image-url" in result.output
        assert "--model" in result.output


# ─── Image Commands ────────────────────────────────────────────────────────


class TestImageCommands:
    """Tests for image generation and editing commands."""

    @respx.mock
    def test_generate_json(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/nano-banana/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "generate", "A beautiful sunset", "--json"]
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["success"] is True
        assert data["task_id"] == "test-task-123"

    @respx.mock
    def test_generate_rich_output(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/nano-banana/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "generate", "A beautiful sunset"])
        assert result.exit_code == 0
        assert "test-task-123" in result.output

    @respx.mock
    def test_generate_with_model(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/nano-banana/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "-m", "nano-banana-pro", "--json"],
        )
        assert result.exit_code == 0

    @pytest.mark.parametrize("command", ["generate", "edit"])
    @pytest.mark.parametrize("model", ["nano-banana-2.1", "nano-banana-3"])
    @pytest.mark.parametrize("resolution", ["1K", "2K", "4K"])
    @respx.mock
    def test_nano_banana_payload(self, runner, mock_image_response, command, model, resolution):
        route = respx.post("https://api.acedata.cloud/nano-banana/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        image_args = ["-i", "https://example.com/photo.jpg"] if command == "edit" else []
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                command,
                "Make it blue",
                "-m",
                model,
                "-r",
                resolution,
                "-n",
                "2",
                *image_args,
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["action"] == command
        assert body["model"] == model
        assert body["resolution"] == resolution
        assert body["count"] == 2
        if command == "edit":
            assert body["image_urls"] == ["https://example.com/photo.jpg"]

    @pytest.mark.parametrize("command", ["generate", "edit"])
    @pytest.mark.parametrize(
        "background,layers",
        [
            (None, False),
            ("auto", False),
            ("opaque", False),
            ("transparent", False),
            (None, True),
            ("auto", True),
            ("opaque", True),
        ],
    )
    @respx.mock
    def test_nano_banana_3_output_options(self, runner, command, background, layers):
        response = {
            "success": True,
            "task_id": "image42",
            "trace_id": "trace42",
            "data": [
                {
                    "prompt": "Separate the subject",
                    "image_url": "https://example.com/base.png",
                    "z_index": 0,
                }
            ],
        }
        route = respx.post("https://api.acedata.cloud/nano-banana/images").mock(
            return_value=Response(200, json=response)
        )
        args = [command, "Separate the subject", "-m", "nano-banana-3", "-r", "8K", "--json"]
        if command == "edit":
            args += ["-i", "https://example.com/ref.png"]
        if background is not None:
            args += ["--background", background]
        if layers:
            args += ["--layers"]
        result = runner.invoke(cli, ["--token", "test-token", *args])
        assert result.exit_code == 0, result.output
        assert json.loads(result.output) == response
        assert route.call_count == 1
        assert json.loads(route.calls.last.request.content) == {
            "action": command,
            "prompt": "Separate the subject",
            "model": "nano-banana-3",
            "resolution": "8K",
            **({"aspect_ratio": "1:1"} if command == "generate" else {}),
            "count": 1,
            "async": False,
            **({"image_urls": ["https://example.com/ref.png"]} if command == "edit" else {}),
            **({"background": background} if background is not None else {}),
            **({"layers": True} if layers else {}),
        }

    @pytest.mark.parametrize("command", ["generate", "edit"])
    @pytest.mark.parametrize(
        "options,message",
        [
            (["-r", "8K"], "require --model nano-banana-3"),
            (["-m", "nano-banana-2.1", "--background", "auto"], "require --model nano-banana-3"),
            (["-m", "nano-banana-pro:official", "--layers"], "require --model nano-banana-3"),
            (["-m", "nano-banana-3", "--layers", "-n", "2"], "requires --count 1"),
            (
                ["-m", "nano-banana-3", "--layers", "--background", "transparent"],
                "background auto or opaque",
            ),
            (["-m", "nano-banana-3", "--background", "invalid"], "Invalid value for"),
        ],
    )
    @respx.mock
    def test_invalid_output_options_stop_before_transport(self, runner, command, options, message):
        result = runner.invoke(cli, ["--token", "test-token", command, "test", *options])
        assert result.exit_code == 2, result.output
        assert message in result.output
        assert not respx.calls

    @pytest.mark.parametrize("command", ["generate", "edit"])
    @pytest.mark.parametrize("model", ["nano-banana-2.1:official", "nano-banana-3:official"])
    @respx.mock
    def test_nano_banana_rejects_unpublished_official_variant(self, runner, command, model):
        result = runner.invoke(
            cli,
            ["--token", "test-token", command, "test", "-m", model],
        )
        assert result.exit_code == 2
        assert "Invalid value for" in result.output
        assert not respx.calls

    @respx.mock
    def test_generate_with_official_model(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/nano-banana/images").mock(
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
                "nano-banana-pro:official",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_generate_with_aspect_ratio(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/nano-banana/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "-a", "16:9", "--json"],
        )
        assert result.exit_code == 0

    @pytest.mark.parametrize("command", ["generate", "edit"])
    @pytest.mark.parametrize("ratio", [None, "auto", "16:9"])
    @respx.mock
    def test_aspect_ratio_payload(self, runner, mock_image_response, command, ratio):
        route = respx.post("https://api.acedata.cloud/nano-banana/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        args = ["--token", "test-token", command, "A wide landscape", "--json"]
        if command == "edit":
            args += ["-i", "https://example.com/photo.jpg"]
        if ratio is not None:
            args += ["--aspect-ratio", ratio]
        result = runner.invoke(cli, args)
        assert result.exit_code == 0, result.output
        body = json.loads(route.calls.last.request.content)
        assert body["action"] == command
        if command == "edit" and ratio is None:
            assert "aspect_ratio" not in body
        else:
            assert body["aspect_ratio"] == (ratio or "1:1")
        if command == "edit":
            assert body["image_urls"] == ["https://example.com/photo.jpg"]

    @pytest.mark.parametrize("command", ["generate", "edit"])
    @pytest.mark.parametrize("ratio", ["21:9", "5:4", "4:5", "1:4", "4:1", "1:8", "8:1"])
    @respx.mock
    def test_nano_banana_3_aspect_ratio_payload(self, runner, mock_image_response, command, ratio):
        route = respx.post("https://api.acedata.cloud/nano-banana/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        args = [
            "--token",
            "test-token",
            command,
            "A wide landscape",
            "--model",
            "nano-banana-3",
            "--aspect-ratio",
            ratio,
            "--json",
        ]
        if command == "edit":
            args += ["-i", "https://example.com/photo.jpg"]
        result = runner.invoke(cli, args)
        assert result.exit_code == 0, result.output
        assert json.loads(route.calls.last.request.content) == {
            "action": command,
            "prompt": "A wide landscape",
            "model": "nano-banana-3",
            "aspect_ratio": ratio,
            "count": 1,
            "async": False,
            **({"image_urls": ["https://example.com/photo.jpg"]} if command == "edit" else {}),
        }
        assert json.loads(result.output) == mock_image_response
        assert route.call_count == 1

    def test_aspect_ratios_lists_auto(self, runner):
        result = runner.invoke(cli, ["aspect-ratios"])
        assert result.exit_code == 0
        assert "auto" in result.output
        assert "Infer from prompt" in result.output

    @respx.mock
    def test_generate_with_resolution(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/nano-banana/images").mock(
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
                "nano-banana-pro",
                "-r",
                "4K",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_generate_with_callback(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/nano-banana/images").mock(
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

    @respx.mock
    def test_generate_with_count(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/nano-banana/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "-n", "3", "--json"],
        )
        assert result.exit_code == 0

    def test_generate_count_out_of_range(self, runner):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "-n", "5"],
        )
        assert result.exit_code != 0

    def test_generate_no_token(self, runner):
        result = runner.invoke(cli, ["--token", "", "generate", "test"])
        assert result.exit_code != 0

    @respx.mock
    def test_edit_json(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/nano-banana/images").mock(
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

    @respx.mock
    def test_edit_with_output_options(self, runner, mock_image_response):
        route = respx.post("https://api.acedata.cloud/nano-banana/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "edit",
                "Make it blue",
                "--aspect-ratio",
                "16:9",
                "--resolution",
                "4K",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["aspect_ratio"] == "16:9"
        assert body["resolution"] == "4K"
        data = json.loads(result.output)
        assert data["success"] is True

    @respx.mock
    def test_edit_multiple_images(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/nano-banana/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "edit",
                "Combine these images",
                "-i",
                "https://example.com/a.jpg",
                "-i",
                "https://example.com/b.jpg",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_edit_with_model(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/nano-banana/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "edit",
                "Style transfer",
                "-i",
                "https://example.com/photo.jpg",
                "-m",
                "nano-banana-pro",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_edit_rich_output(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/nano-banana/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "edit",
                "Make it artistic",
                "-i",
                "https://example.com/photo.jpg",
            ],
        )
        assert result.exit_code == 0
        assert "test-task-123" in result.output

    @respx.mock
    def test_edit_with_count(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/nano-banana/images").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "edit",
                "Make it artistic",
                "-i",
                "https://example.com/photo.jpg",
                "-n",
                "2",
                "--json",
            ],
        )
        assert result.exit_code == 0


# ─── Task Commands ─────────────────────────────────────────────────────────


class TestTaskCommands:
    """Tests for task management commands."""

    @pytest.mark.parametrize("output_json", [False, True])
    @respx.mock
    def test_layer_submission_and_wait(self, runner, monkeypatch, output_json):
        monkeypatch.setattr("nanobanana_cli.commands.task.time.sleep", lambda _: None)
        submission = {"task_id": "layers42", "trace_id": "trace42"}
        generation = respx.post("https://api.acedata.cloud/nano-banana/images").mock(
            return_value=Response(200, json=submission)
        )
        submitted = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "Separate the subject",
                "-m",
                "nano-banana-3",
                "--layers",
                "--async",
                "--json",
            ],
        )
        assert submitted.exit_code == 0, submitted.output
        assert json.loads(submitted.output) == submission
        assert json.loads(generation.calls.last.request.content)["layers"] is True
        assert json.loads(generation.calls.last.request.content)["async"] is True
        pending = {"id": "layers42", "trace_id": "trace42", "finished_at": None, "response": None}
        completed = {
            **pending,
            "finished_at": 1760000001.0,
            "response": {
                "success": True,
                "task_id": "layers42",
                "trace_id": "trace42",
                "data": [
                    {
                        "prompt": "background",
                        "image_url": "https://example.com/base.png",
                        "z_index": 0,
                    },
                    {
                        "prompt": "subject",
                        "image_url": "https://example.com/subject.png",
                        "z_index": 1,
                    },
                ],
            },
        }
        query = respx.post("https://api.acedata.cloud/nano-banana/tasks").mock(
            side_effect=[Response(200, json=record) for record in [pending, completed]]
        )
        args = ["--json"] if output_json else []
        waited = runner.invoke(
            cli, ["--token", "test-token", "wait", "layers42", "--interval", "1", *args]
        )
        assert waited.exit_code == 0, waited.output
        if output_json:
            assert json.loads(waited.stdout) == completed
        else:
            assert "Z Index" in waited.stdout
            assert "base.png" in waited.stdout
            assert "subject.png" in waited.stdout
        assert generation.call_count == 1
        assert query.call_count == 2
        assert all(
            json.loads(call.request.content) == {"action": "retrieve", "id": "layers42"}
            for call in query.calls
        )

    @respx.mock
    def test_task_json(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/nano-banana/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-123", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["data"][0]["id"] == "task-123"

    @respx.mock
    def test_task_rich_output(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/nano-banana/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-123"])
        assert result.exit_code == 0

    @respx.mock
    def test_task_direct_record_rich_output(self, runner):
        respx.post("https://api.acedata.cloud/nano-banana/tasks").mock(
            return_value=Response(
                200,
                json={
                    "id": "task-123",
                    "type": "nano-banana",
                    "trace_id": "trace-123",
                    "request": {"prompt": "test"},
                    "response": {"image_url": "https://cdn.example.com/result.png"},
                    "created_at": 1760000000.0,
                    "finished_at": 1760000001.0,
                },
            )
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-123"])
        assert result.exit_code == 0
        assert "task-123" in result.output

    @respx.mock
    def test_tasks_batch(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/nano-banana/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "tasks", "t-1", "t-2", "--json"])
        assert result.exit_code == 0

    @respx.mock
    def test_tasks_batch_items_rich_output(self, runner):
        respx.post("https://api.acedata.cloud/nano-banana/tasks").mock(
            return_value=Response(
                200,
                json={
                    "items": [
                        {
                            "id": "t-1",
                            "type": "nano-banana",
                            "trace_id": "trace-1",
                            "request": {"prompt": "test"},
                            "created_at": 1760000000.0,
                        }
                    ],
                    "count": 1,
                },
            )
        )
        result = runner.invoke(cli, ["--token", "test-token", "tasks", "t-1"])
        assert result.exit_code == 0
        assert "t-1" in result.output

    @respx.mock
    def test_wait_accepts_finished_direct_record(self, runner):
        respx.post("https://api.acedata.cloud/nano-banana/tasks").mock(
            return_value=Response(
                200,
                json={
                    "id": "task-123",
                    "type": "nano-banana",
                    "trace_id": "trace-123",
                    "request": {"prompt": "test"},
                    "created_at": 1760000000.0,
                    "finished_at": 1760000001.0,
                },
            )
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "wait", "task-123", "--interval", "1", "--timeout", "1"],
        )
        assert result.exit_code == 0
        assert "completed" in result.output


# ─── Info Commands ─────────────────────────────────────────────────────────


class TestInfoCommands:
    """Tests for info and utility commands."""

    def test_models(self, runner):
        result = runner.invoke(cli, ["models"])
        assert result.exit_code == 0
        assert "nano-banana" in result.output
        assert "nano-banana-pro" in result.output
        assert "nano-banana-3" in result.output
        assert "nano-banana-3:official" not in result.output
        assert ":official" in result.output

    def test_aspect_ratios(self, runner):
        result = runner.invoke(cli, ["aspect-ratios"])
        assert result.exit_code == 0
        for ratio in ["1:1", "16:9", "9:16", "21:9", "5:4", "4:5", "1:4", "4:1", "1:8", "8:1"]:
            assert ratio in result.output
        assert "Available ratios depend on the model" in result.output

    def test_resolutions(self, runner):
        result = runner.invoke(cli, ["resolutions"])
        assert result.exit_code == 0
        assert "1K" in result.output
        assert "4K" in result.output
        assert "8K" in result.output
        assert "nano-banana-3 only" in result.output

    def test_config(self, runner):
        result = runner.invoke(cli, ["config"])
        assert result.exit_code == 0
        assert "api.acedata.cloud" in result.output
