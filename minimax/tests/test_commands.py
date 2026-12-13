"""Tests for CLI commands."""

import json

import pytest
import respx
from click.testing import CliRunner
from httpx import Response

from minimax_cli.main import cli


@respx.mock
def _mock_videos(response):
    return respx.post("https://api.acedata.cloud/minimax/videos").mock(
        return_value=Response(200, json=response)
    )


@respx.mock
def _mock_tasks(response):
    return respx.post("https://api.acedata.cloud/minimax/tasks").mock(
        return_value=Response(200, json=response)
    )


class TestGlobalCommands:
    """Tests for global CLI options."""

    def test_version(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "minimax-cli" in result.output

    def test_help(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "generate" in result.output
        assert "task" in result.output
        assert "wait" in result.output

    def test_help_generate(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["generate", "--help"])
        assert result.exit_code == 0
        assert "PROMPT" in result.output
        assert "--model" in result.output


class TestChatCommands:
    @pytest.mark.parametrize("output_json", [False, True])
    @respx.mock
    def test_chat(self, output_json):
        content = "[bold]literal[/bold] " + "a" * 240 + "\nOK"
        response = {
            "model": "MiniMax-M4",
            "choices": [{"message": {"role": "assistant", "content": content}}],
            "usage": {"prompt_tokens": 9, "completion_tokens": 2, "total_tokens": 11},
        }
        route = respx.post("https://api.acedata.cloud/minimax/chat/completions").mock(
            return_value=Response(200, json=response)
        )
        result = CliRunner().invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", *(["--json"] if output_json else [])],
        )
        assert result.exit_code == 0, result.output
        assert json.loads(route.calls.last.request.content) == {
            "model": "MiniMax-M4",
            "messages": [{"role": "user", "content": "Hello"}],
        }
        assert route.calls.last.request.headers["authorization"] == "Bearer test-token"
        if output_json:
            assert json.loads(result.output) == response
        else:
            assert result.output == content + "\n"

    @respx.mock
    def test_chat_options(self):
        route = respx.post("https://api.acedata.cloud/minimax/chat/completions").mock(
            return_value=Response(200, json={"choices": []})
        )
        result = CliRunner().invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat",
                "Hello",
                "--system",
                "Be concise",
                "--max-completion-tokens",
                "262144",
                "--reasoning-effort",
                "max",
                "--json",
            ],
        )
        assert result.exit_code == 0, result.output
        assert json.loads(route.calls.last.request.content) == {
            "model": "MiniMax-M4",
            "messages": [
                {"role": "system", "content": "Be concise"},
                {"role": "user", "content": "Hello"},
            ],
            "max_completion_tokens": 262144,
            "reasoning_effort": "max",
        }

    @respx.mock
    def test_chat_preserves_messages_and_tools(self):
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": "https://example.com/image.jpg"}}
                ],
            },
            {
                "role": "assistant",
                "content": None,
                "reasoning_content": "reasoning",
                "tool_calls": [
                    {
                        "id": "call-1",
                        "type": "function",
                        "function": {"name": "lookup", "arguments": "{}"},
                    }
                ],
            },
            {"role": "tool", "tool_call_id": "call-1", "content": "result"},
        ]
        tools = [
            {"type": "function", "function": {"name": "lookup", "parameters": {"type": "object"}}}
        ]
        response = {
            "choices": [{"message": {"content": None, "tool_calls": messages[1]["tool_calls"]}}]
        }
        route = respx.post("https://api.acedata.cloud/minimax/chat/completions").mock(
            return_value=Response(200, json=response)
        )
        result = CliRunner().invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat",
                "--messages",
                json.dumps(messages),
                "--tools",
                json.dumps(tools),
                "--max-tokens",
                "120",
            ],
        )
        assert result.exit_code == 0, result.output
        assert json.loads(result.output) == response
        assert json.loads(route.calls.last.request.content) == {
            "model": "MiniMax-M4",
            "messages": messages,
            "tools": tools,
            "max_tokens": 120,
        }

    @respx.mock
    def test_chat_stream(self):
        events = 'data: {"choices":[{"delta":{"content":"OK"}}]}\n\ndata: {"usage":{"total_tokens":11}}\n\ndata: [DONE]\n\n'
        route = respx.post("https://api.acedata.cloud/minimax/chat/completions").mock(
            return_value=Response(200, text=events, headers={"content-type": "text/event-stream"})
        )
        result = CliRunner().invoke(
            cli, ["--token", "test-token", "chat", "Hello", "--stream", "--include-usage"]
        )
        assert result.exit_code == 0, result.output
        assert result.output == events
        sent = json.loads(route.calls.last.request.content)
        assert sent["stream"] is True
        assert sent["stream_options"] == {"include_usage": True}
        assert route.calls.last.request.headers["accept"] == "text/event-stream"

    @pytest.mark.parametrize(
        "arguments",
        [
            [],
            ["--messages", "[]"],
            ["--messages", "{}"],
            ["--messages", "[1]"],
            ["--messages", "not-json"],
            ["Hello", "--messages", '[{"role":"user","content":"Hi"}]'],
            ["--system", "system", "--messages", '[{"role":"user","content":"Hi"}]'],
            ["Hello", "--tools", "{}"],
            ["Hello", "--tools", "invalid"],
            ["Hello", "--max-tokens", "0"],
            ["Hello", "--max-completion-tokens", "262145"],
            ["Hello", "--max-tokens", "10", "--max-completion-tokens", "10"],
            ["Hello", "--reasoning-effort", "minimal"],
            ["Hello", "--include-usage"],
            ["Hello", "--model", "MiniMax-H3"],
        ],
    )
    @respx.mock
    def test_chat_invalid_options_do_not_submit(self, arguments):
        result = CliRunner().invoke(cli, ["--token", "test-token", "chat", *arguments])
        assert result.exit_code == 2, result.output
        assert not respx.calls

    @pytest.mark.parametrize("stream", [False, True])
    @respx.mock
    def test_chat_auth_error(self, stream):
        respx.post("https://api.acedata.cloud/minimax/chat/completions").mock(
            return_value=Response(401, json={"error": {"message": "Unauthorized"}})
        )
        result = CliRunner().invoke(
            cli, ["--token", "bad-token", "chat", "Hello", *(["--stream"] if stream else [])]
        )
        assert result.exit_code == 1
        assert "Invalid API token" in result.output


class TestGenerateCommands:
    """Tests for video generation commands."""

    @respx.mock
    def test_generate_json(self, mock_video_response):
        runner = CliRunner()
        route = respx.post("https://api.acedata.cloud/minimax/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "generate", "A test prompt", "--json"]
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["success"] is True
        assert data["task_id"] == "test-task-123"
        sent = json.loads(route.calls[0].request.content)
        assert sent["content"] == [{"type": "text", "text": "A test prompt"}]
        assert sent["model"] == "MiniMax-H3"
        assert sent["async"] is False

    @respx.mock
    def test_generate_rich_output(self, mock_video_response):
        runner = CliRunner()
        respx.post("https://api.acedata.cloud/minimax/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "generate", "A test prompt"])
        assert result.exit_code == 0
        assert "test-task-123" in result.output

    @respx.mock
    def test_generate_with_model(self, mock_video_response):
        runner = CliRunner()
        route = respx.post("https://api.acedata.cloud/minimax/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "test", "--model", "MiniMax-H3", "--json"],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["model"] == "MiniMax-H3"

    @respx.mock
    def test_generate_with_image_and_audio_inputs(self, mock_video_response):
        runner = CliRunner()
        route = respx.post("https://api.acedata.cloud/minimax/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "--image-url",
                "https://example.com/1.jpg",
                "--image-role",
                "reference_image",
                "--video-url",
                "https://example.com/1.mp4",
                "--video-role",
                "reference_video",
                "--audio-url",
                "https://example.com/1.mp3",
                "--audio-role",
                "reference_audio",
                "--json",
            ],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["content"] == [
            {
                "type": "image_url",
                "image_url": {"url": "https://example.com/1.jpg"},
                "role": "reference_image",
            },
            {
                "type": "video_url",
                "video_url": {"url": "https://example.com/1.mp4"},
                "role": "reference_video",
            },
            {
                "type": "audio_url",
                "audio_url": {"url": "https://example.com/1.mp3"},
                "role": "reference_audio",
            },
        ]

    @respx.mock
    def test_generate_with_resolution(self, mock_video_response):
        runner = CliRunner()
        route = respx.post("https://api.acedata.cloud/minimax/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "A test prompt",
                "--resolution",
                "768P",
                "--json",
            ],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["resolution"] == "768P"
        assert "aigc_watermark" not in sent

    @respx.mock
    def test_generate_with_async(self, mock_video_response):
        runner = CliRunner()
        route = respx.post("https://api.acedata.cloud/minimax/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "generate", "A test prompt", "--async", "--json"],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["async"] is True

    def test_generate_requires_any_input(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--token", "test-token", "generate"])
        assert result.exit_code != 0

    def test_generate_rejects_long_prompt(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--token", "test-token", "generate", "a" * 7001])
        assert result.exit_code != 0
        assert "at most 7000 characters" in result.output

    def test_generate_rejects_unmatched_media_roles(self):
        runner = CliRunner()
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "--image-url",
                "https://example.com/1.jpg",
                "--image-role",
                "first_frame",
                "--image-role",
                "last_frame",
            ],
        )
        assert result.exit_code != 0
        assert "one --image-role for each --image-url" in result.output

    def test_generate_rejects_video_without_role(self):
        runner = CliRunner()
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "--video-url",
                "https://example.com/1.mp4",
            ],
        )
        assert result.exit_code != 0
        assert "one --video-role for each --video-url" in result.output

    def test_generate_rejects_audio_without_role(self):
        runner = CliRunner()
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "--audio-url",
                "https://example.com/1.mp3",
            ],
        )
        assert result.exit_code != 0
        assert "one --audio-role for each --audio-url" in result.output

    def test_generate_rejects_invalid_image_role(self):
        runner = CliRunner()
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "--image-url",
                "https://example.com/1.jpg",
                "--image-role",
                "reference_audio",
            ],
        )
        assert result.exit_code != 0
        assert "Invalid value for '--image-role'" in result.output

    def test_generate_no_token(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["--token", "", "generate", "test"])
        assert result.exit_code != 0

    @respx.mock
    def test_image_to_video_json(self, mock_video_response):
        runner = CliRunner()
        route = respx.post("https://api.acedata.cloud/minimax/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "image-to-video",
                "Animate this",
                "--image-url",
                "https://example.com/photo.jpg",
                "--json",
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["success"] is True
        sent = json.loads(route.calls[0].request.content)
        assert sent["content"][1] == {
            "type": "image_url",
            "image_url": {"url": "https://example.com/photo.jpg"},
            "role": "first_frame",
        }
        assert sent["async"] is False

    @respx.mock
    def test_image_to_video_with_model(self, mock_video_response):
        runner = CliRunner()
        route = respx.post("https://api.acedata.cloud/minimax/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "image-to-video",
                "test",
                "--image-url",
                "https://example.com/img.jpg",
                "--model",
                "MiniMax-H3",
                "--json",
            ],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["model"] == "MiniMax-H3"

    @respx.mock
    def test_image_to_video_with_resolution(self, mock_video_response):
        runner = CliRunner()
        route = respx.post("https://api.acedata.cloud/minimax/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "image-to-video",
                "Animate this",
                "--image-url",
                "https://example.com/photo.jpg",
                "--resolution",
                "768P",
                "--json",
            ],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["resolution"] == "768P"
        assert "aigc_watermark" not in sent

    @respx.mock
    def test_image_to_video_with_async(self, mock_video_response):
        runner = CliRunner()
        route = respx.post("https://api.acedata.cloud/minimax/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "image-to-video",
                "Animate this",
                "--image-url",
                "https://example.com/photo.jpg",
                "--async",
                "--json",
            ],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["async"] is True


class TestTaskCommands:
    """Tests for task management commands."""

    @respx.mock
    def test_task_json(self, mock_task_response):
        runner = CliRunner()
        route = respx.post("https://api.acedata.cloud/minimax/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-123", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["task"]["id"] == "task-123"
        sent = json.loads(route.calls[0].request.content)
        assert sent["action"] == "retrieve"
        assert sent["id"] == "task-123"

    @respx.mock
    def test_task_rich_output(self, mock_task_response):
        runner = CliRunner()
        respx.post("https://api.acedata.cloud/minimax/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-123"])
        assert result.exit_code == 0

    @respx.mock
    def test_tasks_batch(self, mock_tasks_batch_response):
        runner = CliRunner()
        route = respx.post("https://api.acedata.cloud/minimax/tasks").mock(
            return_value=Response(200, json=mock_tasks_batch_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "tasks", "t-1", "t-2", "--json"])
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["action"] == "retrieve_batch"
        assert sent["ids"] == ["t-1", "t-2"]

    @respx.mock
    def test_tasks_batch_filters(self, mock_tasks_batch_response):
        runner = CliRunner()
        route = respx.post("https://api.acedata.cloud/minimax/tasks").mock(
            return_value=Response(200, json=mock_tasks_batch_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "tasks",
                "--limit",
                "10",
                "--offset",
                "2",
                "--created-at-min",
                "100",
                "--created-at-max",
                "200",
                "--json",
            ],
        )
        assert result.exit_code == 0
        assert json.loads(route.calls[0].request.content) == {
            "action": "retrieve_batch",
            "limit": 10,
            "offset": 2,
            "created_at_min": 100.0,
            "created_at_max": 200.0,
        }

    @respx.mock
    def test_delete_task(self):
        runner = CliRunner()
        route = respx.post("https://api.acedata.cloud/minimax/tasks").mock(
            return_value=Response(200, json={"id": "task-123", "deleted": True})
        )
        result = runner.invoke(cli, ["--token", "test-token", "delete", "task-123", "--json"])
        assert result.exit_code == 0
        assert json.loads(route.calls[0].request.content) == {"action": "delete", "id": "task-123"}


class TestInfoCommands:
    """Tests for info and utility commands."""

    def test_models(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["models"])
        assert result.exit_code == 0
        assert "MiniMax-H3" in result.output
        assert "MiniMax-M4" in result.output

    def test_config(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["config"])
        assert result.exit_code == 0
        assert "api.acedata.cloud" in result.output


class TestImageToVideoModelChoices:
    """Tests for image-to-video model enum."""

    @respx.mock
    def test_image_to_video_with_minimax_h3(self, mock_video_response):
        runner = CliRunner()
        route = respx.post("https://api.acedata.cloud/minimax/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "image-to-video",
                "Animate this scene",
                "--image-url",
                "https://example.com/img.jpg",
                "--model",
                "MiniMax-H3",
                "--json",
            ],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["model"] == "MiniMax-H3"
