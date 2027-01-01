"""Tests for CLI commands."""

import json

import pytest
import respx
from click.testing import CliRunner
from httpx import ConnectError, ReadTimeout, Response

from openai_cli.main import cli, get_version


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


# ─── Version / Help ────────────────────────────────────────────────────────


class TestGlobalCommands:
    """Tests for global CLI options."""

    def test_version(self, runner):
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "openai-cli" in result.output

    def test_version_uses_distribution_name(self, monkeypatch):
        monkeypatch.setattr(
            "openai_cli.main.metadata.version",
            lambda name: "1.2.3" if name == "openai-pro-cli" else None,
        )

        assert get_version() == "1.2.3"

    def test_help(self, runner):
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "chat" in result.output
        assert "embed" in result.output
        assert "image" in result.output
        assert "speech" in result.output
        assert "realtime" in result.output

    def test_chat_help(self, runner):
        result = runner.invoke(cli, ["chat", "--help"])
        assert result.exit_code == 0
        assert "PROMPT" in result.output
        assert "--model" in result.output

    def test_embed_help(self, runner):
        result = runner.invoke(cli, ["embed", "--help"])
        assert result.exit_code == 0
        assert "TEXT" in result.output
        assert "--model" in result.output

    def test_image_help(self, runner):
        result = runner.invoke(cli, ["image", "--help"])
        assert result.exit_code == 0
        assert "PROMPT" in result.output
        assert "gpt-image-2.5-flare:reverse" in result.output
        assert "gpt-image-2.5-sunburst:reverse" in result.output
        assert "including :reverse and :official" in " ".join(result.output.split())
        assert ":official GPT Image variants use actual-token billing" in " ".join(
            result.output.split()
        )

    def test_edit_help(self, runner):
        result = runner.invoke(cli, ["edit", "--help"])
        assert result.exit_code == 0
        assert "PROMPT" in result.output
        assert "--image-url" in result.output
        assert "gpt-image-2.5-flare:reverse" in result.output
        assert "gpt-image-2.5-sunburst:reverse" in result.output
        assert "including :reverse and :official" in " ".join(result.output.split())
        assert ":official GPT Image variants use actual-token billing" in " ".join(
            result.output.split()
        )

    def test_response_help(self, runner):
        result = runner.invoke(cli, ["response", "--help"])
        assert result.exit_code == 0
        assert "PROMPT" in result.output
        assert "--background" not in result.output

    @respx.mock
    def test_response_rejects_background_without_sending_request(self, runner):
        result = runner.invoke(cli, ["--token", "test-token", "response", "Hello", "--background"])
        assert result.exit_code == 2
        assert "No such option" in result.output
        assert "--background" in result.output
        assert not respx.calls

    def test_speech_help(self, runner):
        result = runner.invoke(cli, ["speech", "--help"])
        assert result.exit_code == 0
        assert "INPUT_TEXT" in result.output
        assert "--voice" in result.output

    def test_realtime_help(self, runner):
        result = runner.invoke(cli, ["realtime", "--help"])
        assert result.exit_code == 0
        assert "--model" in result.output
        assert "--voice" in result.output


# ─── Chat Commands ────────────────────────────────────────────────────────


class TestChatCommands:
    """Tests for the chat command."""

    @pytest.mark.parametrize("model", ["mimo-v2.6-pro", "mimo-v2.6-flash"])
    @respx.mock
    def test_mimo_chat_only(self, runner, model, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "chat", "Hello", "-m", model, "--json"]
        )
        assert result.exit_code == 0
        assert json.loads(route.calls.last.request.content)["model"] == model
        result = runner.invoke(cli, ["response", "Hello", "-m", model])
        assert result.exit_code == 2

    @pytest.mark.parametrize("effort", ["xhigh", "max"])
    @respx.mock
    def test_terra_reasoning_effort(self, runner, effort, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat",
                "Hello",
                "-m",
                "gpt-6.1-terra",
                "--reasoning-effort",
                effort,
                "--json",
            ],
        )
        assert result.exit_code == 0
        assert json.loads(route.calls.last.request.content)["reasoning_effort"] == effort

    @respx.mock
    def test_chat_json(self, runner, mock_chat_response):
        respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "What is the capital of France?", "--json"],
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "choices" in data

    @respx.mock
    def test_chat_rich_output(self, runner, mock_chat_response):
        respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "chat", "What is the capital of France?"]
        )
        assert result.exit_code == 0
        assert "Paris" in result.output

    @respx.mock
    def test_chat_with_model(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "-m", "gpt-5.4-mini", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["model"] == "gpt-5.4-mini"

    @respx.mock
    def test_chat_with_system_prompt(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat",
                "Hello",
                "-s",
                "You are a helpful assistant",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        messages = body["messages"]
        assert messages[0]["role"] == "system"
        assert messages[0]["content"] == "You are a helpful assistant"
        assert messages[1]["role"] == "user"

    @respx.mock
    def test_chat_with_temperature(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--temperature", "0.5", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["temperature"] == 0.5

    def test_chat_rejects_temperature_above_openapi_max(self, runner):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--temperature", "2.1"],
        )
        assert result.exit_code != 0
        assert "2.1 is not in the range 0<=x<=2" in result.output

    @respx.mock
    def test_chat_with_top_p(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--top-p", "0.9", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["top_p"] == 0.9

    @respx.mock
    def test_chat_with_frequency_penalty(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--frequency-penalty", "0.5", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["frequency_penalty"] == 0.5

    @respx.mock
    def test_chat_with_reasoning_effort(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--reasoning-effort", "high", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["reasoning_effort"] == "high"

    @respx.mock
    def test_chat_with_seed(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--seed", "42", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["seed"] == 42

    @respx.mock
    def test_chat_with_stop(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--stop", "END", "--stop", "STOP", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert "END" in body["stop"]
        assert "STOP" in body["stop"]

    @respx.mock
    def test_chat_with_max_completion_tokens(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--max-completion-tokens", "512", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["max_completion_tokens"] == 512

    @respx.mock
    def test_chat_with_user(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--user", "user-123", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["user"] == "user-123"

    @respx.mock
    def test_chat_with_service_tier(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--service-tier", "flex", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["service_tier"] == "flex"

    @respx.mock
    def test_chat_gpt54_model(self, runner, mock_chat_response):
        """Verify gpt-5.4 is available (restored by revert commit)."""
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "-m", "gpt-5.4", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["model"] == "gpt-5.4"

    @respx.mock
    def test_chat_gpt54_pro_model(self, runner, mock_chat_response):
        """Verify gpt-5.4-pro is available."""
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "-m", "gpt-5.4-pro", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["model"] == "gpt-5.4-pro"

    @pytest.mark.parametrize(
        "model", ["gpt-6-astra", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6.3-astra"]
    )
    @respx.mock
    def test_chat_gpt6_model(self, runner, mock_chat_response, model):
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "-m", model, "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["model"] == model

    @respx.mock
    def test_chat_free_model(self, runner, mock_chat_response):
        """Verify newly synced free chat models are accepted."""
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "-m", "gpt-4o-mini:free", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["model"] == "gpt-4o-mini:free"

    @respx.mock
    def test_chat_with_extended_openapi_options(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/openai/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat",
                "Hello",
                "--stream",
                "--response-format",
                '{"type":"json_object"}',
                "--tools",
                '[{"type":"function","function":{"name":"lookup"}}]',
                "--tool-choice",
                '{"type":"function","function":{"name":"lookup"}}',
                "--stream-options",
                '{"include_usage":true}',
                "--metadata",
                '{"source":"cli"}',
                "--logit-bias",
                '{"42":1}',
                "--modalities",
                '["text"]',
                "--audio",
                '{"voice":"alloy","format":"mp3"}',
                "--prediction",
                '{"type":"content","content":"Hi"}',
                "--web-search-options",
                '{"search_context_size":"medium"}',
                "--no-parallel-tool-calls",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["stream"] is True
        assert body["response_format"] == {"type": "json_object"}
        assert body["tools"][0]["function"]["name"] == "lookup"
        assert body["tool_choice"]["function"]["name"] == "lookup"
        assert body["stream_options"] == {"include_usage": True}
        assert body["metadata"] == {"source": "cli"}
        assert body["logit_bias"] == {"42": 1}
        assert body["modalities"] == ["text"]
        assert body["audio"] == {"voice": "alloy", "format": "mp3"}
        assert body["prediction"] == {"type": "content", "content": "Hi"}
        assert body["web_search_options"] == {"search_context_size": "medium"}
        assert body["parallel_tool_calls"] is False


# ─── Embed Commands ────────────────────────────────────────────────────────


class TestEmbedCommands:
    """Tests for the embed command."""

    def test_retired_ada_model_is_not_offered(self, runner):
        help_result = runner.invoke(cli, ["embed", "--help"])
        assert "text-embedding-ada-002" not in help_result.output

        result = runner.invoke(
            cli, ["--token", "test-token", "embed", "Hello", "--model", "text-embedding-ada-002"]
        )
        assert result.exit_code != 0

    @respx.mock
    def test_embed_json(self, runner, mock_embedding_response):
        respx.post("https://api.acedata.cloud/openai/embeddings").mock(
            return_value=Response(200, json=mock_embedding_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "embed", "Hello world", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "data" in data

    @respx.mock
    def test_embed_with_model(self, runner, mock_embedding_response):
        route = respx.post("https://api.acedata.cloud/openai/embeddings").mock(
            return_value=Response(200, json=mock_embedding_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "embed", "Hello", "-m", "text-embedding-3-large", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["model"] == "text-embedding-3-large"

    @respx.mock
    def test_embed_rich_output(self, runner, mock_embedding_response):
        respx.post("https://api.acedata.cloud/openai/embeddings").mock(
            return_value=Response(200, json=mock_embedding_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "embed", "Hello world"])
        assert result.exit_code == 0
        assert "Dimensions" in result.output

    @respx.mock
    def test_embed_single_text_sends_string(self, runner, mock_embedding_response):
        route = respx.post("https://api.acedata.cloud/openai/embeddings").mock(
            return_value=Response(200, json=mock_embedding_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "embed", "Hello world", "--json"])
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["input"] == "Hello world"

    @respx.mock
    def test_embed_multiple_texts_sends_array(self, runner, mock_embedding_response):
        route = respx.post("https://api.acedata.cloud/openai/embeddings").mock(
            return_value=Response(200, json=mock_embedding_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "embed", "First text", "Second text", "Third text", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["input"] == ["First text", "Second text", "Third text"]

    def test_embed_rejects_non_positive_dimensions(self, runner):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "embed", "Hello world", "--dimensions", "0"],
        )
        assert result.exit_code != 0
        assert "0 is not in the range x>=1" in result.output


# ─── Image Commands ────────────────────────────────────────────────────────


class TestImageCommands:
    """Tests for image generation and editing commands."""

    @respx.mock
    def test_image_json(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/openai/images/generations").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "image", "A sunset", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "data" in data

    @respx.mock
    def test_image_rich_output(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/openai/images/generations").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "image", "A sunset"])
        assert result.exit_code == 0
        assert "generated-image.png" in result.output

    @respx.mock
    def test_image_with_model(self, runner, mock_image_response):
        route = respx.post("https://api.acedata.cloud/openai/images/generations").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "image", "A cat", "-m", "gpt-image-2", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["model"] == "gpt-image-2"

    @pytest.mark.parametrize(
        ("command", "endpoint", "image_args"),
        [
            ("image", "generations", []),
            ("edit", "edits", ["--image-url", "https://example.com/photo.jpg"]),
        ],
    )
    @respx.mock
    def test_nano_banana_2_1_json_payload(
        self, runner, mock_image_response, command, endpoint, image_args
    ):
        route = respx.post(f"https://api.acedata.cloud/openai/images/{endpoint}").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                command,
                "Make it blue",
                "-m",
                "nano-banana-2.1",
                "-n",
                "2",
                *image_args,
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["model"] == "nano-banana-2.1"
        assert body["n"] == 2
        if command == "edit":
            assert body["image"] == "https://example.com/photo.jpg"

    @pytest.mark.parametrize("quality", ["xhigh", "max"])
    @pytest.mark.parametrize(
        "model",
        [
            "gpt-image-2.5-flare",
            "gpt-image-2.6-flare",
            "gpt-image-2.5-sunburst",
            "gpt-image-2.6-sunburst",
            "gpt-image-2.5-flare:reverse",
            "gpt-image-2.6-flare:reverse",
            "gpt-image-2.5-sunburst:reverse",
            "gpt-image-2.6-sunburst:reverse",
            "gpt-image-2.5-flare:official",
            "gpt-image-2.6-flare:official",
            "gpt-image-2.5-sunburst:official",
            "gpt-image-2.6-sunburst:official",
        ],
    )
    @pytest.mark.parametrize("mode", ["generate", "url", "file"])
    @respx.mock
    def test_extended_quality_payload(
        self, runner, tmp_path, mock_image_response, quality, model, mode
    ):
        endpoint = "generations" if mode == "generate" else "edits"
        route = respx.post(f"https://api.acedata.cloud/openai/images/{endpoint}").mock(
            return_value=Response(200, json=mock_image_response)
        )
        args = ["--token", "test-token", "image" if mode == "generate" else "edit", "A vase"]
        if mode == "url":
            args += ["--image-url", "https://example.com/photo.jpg"]
        elif mode == "file":
            image_file = tmp_path / "photo.png"
            image_file.write_bytes(b"test-image")
            args += ["--image-file", str(image_file)]
        args += ["--model", model, "--quality", quality, "--json"]

        result = runner.invoke(cli, args)

        assert result.exit_code == 0, result.output
        request = route.calls.last.request
        if mode == "file":
            assert "multipart/form-data" in request.headers["content-type"]
            content = request.content.decode()
            assert f'name="quality"\r\n\r\n{quality}\r\n' in content
            assert f'name="model"\r\n\r\n{model}\r\n' in content
        else:
            body = json.loads(request.content)
            assert body["quality"] == quality
            assert body["model"] == model

    @pytest.mark.parametrize("quality", ["xhigh", "max"])
    @pytest.mark.parametrize(
        "model",
        [
            "gpt-image-2",
            "gpt-image-2:reverse",
            "gpt-image-2:official",
            "nano-banana-2.1",
        ],
    )
    @pytest.mark.parametrize("command", ["image", "edit"])
    @respx.mock
    def test_extended_quality_rejects_other_models(self, runner, quality, model, command):
        args = ["--token", "test-token", command, "A vase", "--model", model, "--quality", quality]
        if command == "edit":
            args += ["--image-url", "https://example.com/photo.jpg"]

        result = runner.invoke(cli, args)

        assert result.exit_code == 2
        assert "Invalid value for --quality" in result.output
        assert not respx.calls

    @pytest.mark.parametrize(
        ("command", "model", "quality"),
        [
            ("image", "gpt-image-2", "high"),
            ("edit", "gpt-image-2", "auto"),
            ("image", "gpt-image-2:reverse", "high"),
            ("edit", "gpt-image-2:reverse", "auto"),
        ],
    )
    @respx.mock
    def test_existing_quality_options(self, runner, mock_image_response, command, model, quality):
        endpoint = "generations" if command == "image" else "edits"
        route = respx.post(f"https://api.acedata.cloud/openai/images/{endpoint}").mock(
            return_value=Response(200, json=mock_image_response)
        )
        args = [
            "--token",
            "test-token",
            command,
            "A vase",
            "--model",
            model,
            "--quality",
            quality,
            "--json",
        ]
        if command == "edit":
            args += ["--image-url", "https://example.com/photo.jpg"]

        result = runner.invoke(cli, args)

        assert result.exit_code == 0, result.output
        assert json.loads(route.calls.last.request.content)["quality"] == quality

    @pytest.mark.parametrize("command", ["image", "edit"])
    @respx.mock
    @pytest.mark.parametrize(
        "model",
        ["nano-banana-2.1:official", "dall-e-2", "dall-e-3", "gpt-image-1", "gpt-image-1.5"],
    )
    def test_rejects_unavailable_image_models(self, runner, command, model):
        result = runner.invoke(
            cli,
            ["--token", "test-token", command, "test", "-m", model],
        )
        assert result.exit_code == 2
        assert "Invalid value for" in result.output
        assert not respx.calls

    def test_image_rejects_count_above_openapi_max(self, runner):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "image", "A cat", "--count", "11"],
        )
        assert result.exit_code != 0
        assert "11 is not in the range 1<=x<=10" in result.output

    @respx.mock
    def test_edit_json(self, runner, mock_image_response):
        respx.post("https://api.acedata.cloud/openai/images/edits").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "edit",
                "Add a rainbow",
                "--image-url",
                "https://example.com/photo.jpg",
                "--json",
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "data" in data

    @respx.mock
    def test_edit_sends_image_url(self, runner, mock_image_response):
        route = respx.post("https://api.acedata.cloud/openai/images/edits").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "edit",
                "Add clouds",
                "--image-url",
                "https://example.com/base.png",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["image"] == "https://example.com/base.png"

    @respx.mock
    def test_edit_sends_multiple_image_urls(self, runner, mock_image_response):
        route = respx.post("https://api.acedata.cloud/openai/images/edits").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "edit",
                "Combine these images",
                "--image-url",
                "https://example.com/base.png",
                "--image-url",
                "https://example.com/reference.png",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["image"] == [
            "https://example.com/base.png",
            "https://example.com/reference.png",
        ]

    @respx.mock
    def test_edit_sends_multipart_image_file(self, runner, tmp_path, mock_image_response):
        image_file = tmp_path / "base.png"
        image_file.write_bytes(b"fake-image")
        mask_file = tmp_path / "mask.png"
        mask_file.write_bytes(b"fake-mask")
        route = respx.post("https://api.acedata.cloud/openai/images/edits").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "edit",
                "Remove the background",
                "--image-file",
                str(image_file),
                "--mask-file",
                str(mask_file),
                "--partial-images",
                "2",
                "--json",
            ],
        )
        assert result.exit_code == 0
        assert "multipart/form-data" in route.calls.last.request.headers["content-type"]
        content = route.calls.last.request.content.decode()
        assert 'name="image"; filename="base.png"' in content
        assert 'name="mask"; filename="mask.png"' in content
        assert 'name="partial_images"' in content
        assert "2" in content

    def test_edit_help_excludes_mask_url(self, runner):
        result = runner.invoke(cli, ["edit", "--help"])
        assert result.exit_code == 0
        assert "--mask-file" in result.output
        assert "--mask-url" not in result.output

    def test_edit_requires_image_url(self, runner):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "edit", "Add a rainbow"],
        )
        assert result.exit_code != 0
        assert "Provide at least one of --image-url or --image-file" in result.output

    def test_edit_rejects_more_than_sixteen_image_urls(self, runner):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "edit",
                "Combine these images",
                *[
                    value
                    for index in range(17)
                    for value in ("--image-url", f"https://example.com/{index}.png")
                ],
            ],
        )
        assert result.exit_code != 0
        assert "at most 16" in result.output

    @pytest.mark.parametrize("model", ["nano-banana-2-lite", "nano-banana-2.1"])
    @respx.mock
    def test_edit_supports_nano_banana_for_image_file(
        self, runner, tmp_path, mock_image_response, model
    ):
        image_file = tmp_path / "base.png"
        image_file.write_bytes(b"fake-image")
        route = respx.post("https://api.acedata.cloud/openai/images/edits").mock(
            return_value=Response(200, json=mock_image_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "edit",
                "Remove the background",
                "--image-file",
                str(image_file),
                "--model",
                model,
                "--json",
            ],
        )
        assert result.exit_code == 0
        content = route.calls.last.request.content.decode()
        assert 'name="model"' in content
        assert model in content


# ─── Response Commands ─────────────────────────────────────────────────────


class TestResponseCommands:
    """Tests for the response command."""

    @respx.mock
    def test_response_json(self, runner, mock_response_api_response):
        respx.post("https://api.acedata.cloud/openai/responses").mock(
            return_value=Response(200, json=mock_response_api_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "response", "What is 2+2?", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "output" in data

    @respx.mock
    def test_response_rich_output(self, runner, mock_response_api_response):
        respx.post("https://api.acedata.cloud/openai/responses").mock(
            return_value=Response(200, json=mock_response_api_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "response", "What is 2+2?"])
        assert result.exit_code == 0
        assert "42" in result.output

    @respx.mock
    def test_response_rich_output_uses_output_text_fallback(self, runner):
        respx.post("https://api.acedata.cloud/openai/responses").mock(
            return_value=Response(
                200,
                json={
                    "id": "resp-abc123",
                    "object": "response",
                    "model": "gpt-5.6-sol",
                    "output": [],
                    "output_text": "Fallback answer from the Responses API.",
                },
            )
        )
        result = runner.invoke(cli, ["--token", "test-token", "response", "Hello"])
        assert result.exit_code == 0
        assert "Fallback answer" in result.output

    @respx.mock
    def test_response_with_model(self, runner, mock_response_api_response):
        route = respx.post("https://api.acedata.cloud/openai/responses").mock(
            return_value=Response(200, json=mock_response_api_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "response", "Hello", "-m", "gpt-5.4-nano", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["model"] == "gpt-5.4-nano"

    @pytest.mark.parametrize(
        "model", ["gpt-6-astra", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6.3-astra"]
    )
    @respx.mock
    def test_response_gpt6_model(self, runner, mock_response_api_response, model):
        route = respx.post("https://api.acedata.cloud/openai/responses").mock(
            return_value=Response(200, json=mock_response_api_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "response", "Hello", "-m", model, "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["model"] == model

    @respx.mock
    def test_response_with_count(self, runner, mock_response_api_response):
        route = respx.post("https://api.acedata.cloud/openai/responses").mock(
            return_value=Response(200, json=mock_response_api_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "response", "Hello", "-n", "2", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["n"] == 2

    def test_response_rejects_non_positive_max_output_tokens(self, runner):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "response", "Hello", "--max-output-tokens", "0"],
        )
        assert result.exit_code != 0
        assert "0 is not in the range x>=1" in result.output

    @respx.mock
    def test_response_with_response_format(self, runner, mock_response_api_response):
        route = respx.post("https://api.acedata.cloud/openai/responses").mock(
            return_value=Response(200, json=mock_response_api_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "response",
                "Hello",
                "--response-format",
                '{"type": "json_object"}',
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["response_format"] == {"type": "json_object"}

    def test_response_invalid_response_format(self, runner):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "response",
                "Hello",
                "--response-format",
                "not-json",
            ],
        )
        assert result.exit_code != 0

    @respx.mock
    @pytest.mark.parametrize("model", ["gpt-5.5", "gemini-4-neon"])
    def test_response_with_tools_and_stream(self, runner, model):
        events = 'event: response.output_text.delta\ndata: {"type":"response.output_text.delta","delta":"Hello"}\n\ndata: [DONE]\n\n'
        route = respx.post("https://api.acedata.cloud/openai/responses").mock(
            return_value=Response(200, text=events, headers={"content-type": "text/event-stream"})
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "response",
                "Hello",
                "--model",
                model,
                "--tools",
                '[{"type":"web_search_preview"}]',
                "--stream",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["tools"] == [{"type": "web_search_preview"}]
        assert body["stream"] is True
        assert route.calls.last.request.headers["accept"] == "text/event-stream"
        assert result.output == events

    @pytest.mark.parametrize(
        "model",
        [
            "gemini-3.8-flash",
            "gemini-4-argon",
            "gemini-4-carbon",
            "gemini-4-hydrogen",
            "gemini-4-neon",
            "gemini-helium",
            "claude-opus-5-6",
            "claude-sonnet-5-6",
            "deepseek-v4.1-flash-1214",
            "MiniMax-M4",
        ],
    )
    @respx.mock
    def test_response_compatibility_model(self, runner, mock_response_api_response, model):
        route = respx.post("https://api.acedata.cloud/openai/responses").mock(
            return_value=Response(200, json={**mock_response_api_response, "model": model})
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "response", "Hello", "-m", model, "--no-store", "--json"]
        )
        assert result.exit_code == 0, result.output
        assert json.loads(route.calls.last.request.content) == {
            "model": model,
            "input": [{"role": "user", "content": "Hello"}],
            "store": False,
        }
        assert json.loads(result.output)["model"] == model

    @pytest.mark.parametrize(
        ("status", "message"),
        [
            (302, "Request failed"),
            (400, "Request failed"),
            (401, "Invalid API token"),
            (403, "Access denied"),
            (429, "Request failed"),
            (500, "Request failed"),
        ],
    )
    @respx.mock
    def test_response_stream_error(self, runner, status, message):
        route = respx.post("https://api.acedata.cloud/openai/responses").mock(
            return_value=Response(status, json={"error": {"message": "Request failed"}})
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "response", "Hello", "-m", "gemini-4-neon", "--stream"]
        )
        assert result.exit_code == 1
        assert route.call_count == 1
        assert message in result.output

    @pytest.mark.parametrize(
        ("error", "message"),
        [
            (ReadTimeout("Read timed out"), "timed out"),
            (ConnectError("Connection failed"), "Connection failed"),
        ],
    )
    @respx.mock
    def test_response_stream_transport_error(self, runner, error, message):
        route = respx.post("https://api.acedata.cloud/openai/responses").mock(side_effect=error)
        result = runner.invoke(cli, ["--token", "test-token", "response", "Hello", "--stream"])
        assert result.exit_code == 1
        assert route.call_count == 1
        assert message in result.output

    @respx.mock
    def test_response_with_extended_openapi_options(self, runner, mock_response_api_response):
        route = respx.post("https://api.acedata.cloud/openai/responses").mock(
            return_value=Response(200, json=mock_response_api_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "response",
                "Hello",
                "--tool-choice",
                '{"type":"function","function":{"name":"lookup"}}',
                "--include",
                "reasoning.encrypted_content",
                "--include",
                "web_search_call.action.sources",
                "--max-output-tokens",
                "256",
                "--parallel-tool-calls",
                "--reasoning",
                '{"effort":"high"}',
                "--text",
                '{"format":{"type":"text"}}',
                "--stream-options",
                '{"include_usage":true}',
                "--store",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["tool_choice"] == {"type": "function", "function": {"name": "lookup"}}
        assert body["include"] == [
            "reasoning.encrypted_content",
            "web_search_call.action.sources",
        ]
        assert body["max_output_tokens"] == 256
        assert body["parallel_tool_calls"] is True
        assert body["reasoning"] == {"effort": "high"}
        assert body["text"] == {"format": {"type": "text"}}
        assert body["stream_options"] == {"include_usage": True}
        assert body["store"] is True

    @respx.mock
    def test_response_with_no_store(self, runner, mock_response_api_response):
        route = respx.post("https://api.acedata.cloud/openai/responses").mock(
            return_value=Response(200, json=mock_response_api_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "response", "Hello", "--no-store", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["store"] is False


class TestSpeechAndRealtimeCommands:
    """Tests for speech and realtime commands."""

    @respx.mock
    def test_speech_saves_audio_file(self, runner, tmp_path):
        route = respx.post("https://api.acedata.cloud/v1/audio/speech").mock(
            return_value=Response(200, content=b"fake-audio-data")
        )
        output_path = tmp_path / "voice.wav"
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "speech",
                "Hello from AceDataCloud",
                "--model",
                "tts-1",
                "--voice",
                "nova",
                "--response-format",
                "wav",
                "--speed",
                "1.25",
                "--output",
                str(output_path),
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body == {
            "model": "tts-1",
            "input": "Hello from AceDataCloud",
            "voice": "nova",
            "response_format": "wav",
            "speed": 1.25,
        }
        assert output_path.read_bytes() == b"fake-audio-data"
        data = json.loads(result.output)
        assert data["path"] == str(output_path)
        assert data["bytes"] == len(b"fake-audio-data")

    def test_realtime_json(self, runner):
        result = runner.invoke(cli, ["realtime", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["model"] == "gpt-realtime-2.1"
        assert data["voice"] == "alloy"
        assert (
            data["url"] == "wss://api.acedata.cloud/v1/realtime?model=gpt-realtime-2.1&voice=alloy"
        )

    def test_realtime_accepts_new_mini_model(self, runner):
        result = runner.invoke(
            cli,
            ["realtime", "--model", "gpt-realtime-2.1-mini", "--voice", "cedar", "--json"],
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["model"] == "gpt-realtime-2.1-mini"
        assert data["voice"] == "cedar"


class TestTranscribeCommands:
    """Tests for the transcribe command."""

    @respx.mock
    def test_transcribe_basic(self, runner, tmp_path):
        audio_file = tmp_path / "audio.mp3"
        audio_file.write_bytes(b"fake-audio-data")
        route = respx.post("https://api.acedata.cloud/v1/audio/transcriptions").mock(
            return_value=Response(200, json={"text": "Hello world."})
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "transcribe",
                str(audio_file),
            ],
        )
        assert result.exit_code == 0
        assert route.called
        assert "Hello world." in result.output

    @respx.mock
    def test_transcribe_json_output(self, runner, tmp_path):
        audio_file = tmp_path / "audio.wav"
        audio_file.write_bytes(b"fake-audio-data")
        respx.post("https://api.acedata.cloud/v1/audio/transcriptions").mock(
            return_value=Response(200, json={"text": "Testing transcription."})
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "transcribe",
                str(audio_file),
                "--json",
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["text"] == "Testing transcription."

    @respx.mock
    def test_transcribe_with_options(self, runner, tmp_path):
        audio_file = tmp_path / "speech.flac"
        audio_file.write_bytes(b"fake-audio-data")
        route = respx.post("https://api.acedata.cloud/v1/audio/transcriptions").mock(
            return_value=Response(200, json={"text": "Bonjour."})
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "transcribe",
                str(audio_file),
                "--model",
                "gpt-transcribe",
                "--language",
                "fr",
                "--languages",
                "fr",
                "--languages",
                "en",
                "--keywords",
                "bonjour",
                "--keywords",
                "salut",
                "--response-format",
                "verbose_json",
                "--temperature",
                "0.2",
                "--prompt",
                "French speech",
                "--json",
            ],
        )
        assert result.exit_code == 0
        assert route.called
        content = route.calls[0].request.content.decode()
        assert 'name="model"' in content
        assert "gpt-transcribe" in content
        assert 'name="languages[]"' in content
        assert "bonjour" in content
        assert "salut" in content

    @respx.mock
    def test_transcribe_text_response_format(self, runner, tmp_path):
        audio_file = tmp_path / "audio.mp3"
        audio_file.write_bytes(b"fake-audio-data")
        respx.post("https://api.acedata.cloud/v1/audio/transcriptions").mock(
            return_value=Response(
                200,
                text="WEBVTT\n\n1\n00:00:00.000 --> 00:00:01.000\nHello world.\n",
                headers={"content-type": "text/plain; charset=utf-8"},
            )
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "transcribe",
                str(audio_file),
                "--response-format",
                "vtt",
            ],
        )
        assert result.exit_code == 0
        assert "WEBVTT" in result.output

    @respx.mock
    def test_transcribe_stream(self, runner, tmp_path):
        audio_file = tmp_path / "audio.mp3"
        audio_file.write_bytes(b"fake-audio-data")
        route = respx.post("https://api.acedata.cloud/v1/audio/transcriptions").mock(
            return_value=Response(200, json={"text": "Streamed text."})
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "transcribe",
                str(audio_file),
                "--stream",
            ],
        )
        assert result.exit_code == 0
        assert route.called
        request = route.calls[0].request
        content = request.content.decode()
        assert "stream" in content
        assert "True" in content

    def test_transcribe_help(self, runner):
        result = runner.invoke(cli, ["transcribe", "--help"])
        assert result.exit_code == 0
        assert "transcribe" in result.output.lower()
        assert "FILE" in result.output
        assert "--languages" in result.output
        assert "--stream" in result.output


class TestInfoCommands:
    """Tests for info and utility commands."""

    @respx.mock
    def test_models(self, runner):
        respx.get("https://api.acedata.cloud/openai/models").mock(
            return_value=Response(
                200,
                json={
                    "object": "list",
                    "data": [
                        {
                            "id": "gpt-5.4",
                            "object": "model",
                            "created": 1714500000,
                            "owned_by": "system",
                        },
                        {
                            "id": "gpt-4o",
                            "object": "model",
                            "created": 1714500000,
                            "owned_by": "system",
                        },
                    ],
                    "models": [
                        {
                            "slug": "gpt-5.6-sol",
                            "display_name": "gpt-5.6-sol",
                            "description": "gpt-5.6-sol via AceDataCloud",
                            "supported_reasoning_levels": [
                                {"effort": "low", "description": "Fast responses"},
                                {"effort": "medium", "description": "Balanced reasoning"},
                            ],
                            "supported_in_api": True,
                            "input_modalities": ["text", "image"],
                        }
                    ],
                },
            )
        )
        result = runner.invoke(cli, ["--token", "test-token", "models"])
        assert result.exit_code == 0
        assert "gpt-5.4" in result.output
        assert "gpt-4o" in result.output
        assert "gpt-5.6-sol" in result.output
        assert "text, image" in result.output

    @respx.mock
    def test_models_json(self, runner):
        respx.get("https://api.acedata.cloud/openai/models").mock(
            return_value=Response(
                200,
                json={
                    "object": "list",
                    "data": [
                        {
                            "id": "gpt-5.4",
                            "object": "model",
                            "created": 1714500000,
                            "owned_by": "system",
                        }
                    ],
                },
            )
        )
        result = runner.invoke(cli, ["--token", "test-token", "models", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["data"][0]["id"] == "gpt-5.4"

    def test_config(self, runner):
        result = runner.invoke(cli, ["config"])
        assert result.exit_code == 0
        assert "api.acedata.cloud" in result.output


# ─── Tasks Commands ─────────────────────────────────────────────────────────


class TestTasksCommands:
    """Tests for the tasks command group."""

    def test_tasks_help(self, runner):
        result = runner.invoke(cli, ["tasks", "--help"])
        assert result.exit_code == 0
        assert "retrieve" in result.output
        assert "batch" in result.output

    def test_tasks_retrieve_help(self, runner):
        result = runner.invoke(cli, ["tasks", "retrieve", "--help"])
        assert result.exit_code == 0
        assert "--id" in result.output
        assert "--trace-id" in result.output

    def test_tasks_batch_help(self, runner):
        result = runner.invoke(cli, ["tasks", "batch", "--help"])
        assert result.exit_code == 0
        assert "--ids" in result.output
        assert "--trace-ids" in result.output

    def test_tasks_retrieve_requires_id_or_trace_id(self, runner):
        result = runner.invoke(cli, ["--token", "test-token", "tasks", "retrieve"])
        assert result.exit_code != 0

    @respx.mock
    def test_tasks_retrieve_by_id_json(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/openai/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "tasks",
                "retrieve",
                "--id",
                "7489df4c-ef03-4de0-b598-e9a590793434",
                "--json",
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["id"] == "7489df4c-ef03-4de0-b598-e9a590793434"

    @respx.mock
    def test_tasks_retrieve_by_trace_id_json(self, runner, mock_task_response):
        route = respx.post("https://api.acedata.cloud/openai/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "tasks",
                "retrieve",
                "--trace-id",
                "my-custom-trace-001",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["action"] == "retrieve"
        assert body["trace_id"] == "my-custom-trace-001"

    @respx.mock
    def test_tasks_retrieve_rich_output(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/openai/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "tasks",
                "retrieve",
                "--id",
                "7489df4c-ef03-4de0-b598-e9a590793434",
            ],
        )
        assert result.exit_code == 0
        assert "7489df4c" in result.output
        assert "Started" in result.output
        assert "Elapsed" in result.output

    @respx.mock
    def test_tasks_retrieve_empty_response(self, runner):
        respx.post("https://api.acedata.cloud/openai/tasks").mock(
            return_value=Response(200, json={})
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "tasks",
                "retrieve",
                "--id",
                "nonexistent-id",
            ],
        )
        assert result.exit_code == 0
        assert "No task found" in result.output

    @respx.mock
    def test_tasks_batch_json(self, runner, mock_task_batch_response):
        respx.post("https://api.acedata.cloud/openai/tasks").mock(
            return_value=Response(200, json=mock_task_batch_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "tasks",
                "batch",
                "--trace-ids",
                "my-trace-001",
                "--json",
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "items" in data
        assert data["count"] == 1

    @respx.mock
    def test_tasks_batch_sends_retrieve_batch_action(self, runner, mock_task_batch_response):
        route = respx.post("https://api.acedata.cloud/openai/tasks").mock(
            return_value=Response(200, json=mock_task_batch_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "tasks",
                "batch",
                "--ids",
                "id-1",
                "--ids",
                "id-2",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["action"] == "retrieve_batch"
        assert "id-1" in body["ids"]
        assert "id-2" in body["ids"]

    @respx.mock
    def test_tasks_batch_rich_output(self, runner, mock_task_batch_response):
        respx.post("https://api.acedata.cloud/openai/tasks").mock(
            return_value=Response(200, json=mock_task_batch_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "tasks",
                "batch",
                "--application-id",
                "9dec7b2a-1cad-41ff-8536-d4ddaf2525d4",
            ],
        )
        assert result.exit_code == 0
        assert "Found 1 task" in result.output

    @respx.mock
    def test_history_uses_continuation_and_prints_only_page_size(
        self, runner, mock_task_batch_response
    ):
        page = {**mock_task_batch_response, "count": 500, "has_more": True, "next_cursor": "after"}
        route = respx.post("https://api.acedata.cloud/openai/tasks").mock(
            return_value=Response(200, json=page)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "tasks", "batch", "--cursor", "before"]
        )
        assert result.exit_code == 0, result.output
        assert json.loads(route.calls.last.request.content) == {
            "action": "retrieve_batch",
            "cursor": "before",
        }
        assert "Found 1 task" in result.output and "next_cursor: after" in result.output

    @respx.mock
    def test_tasks_batch_type_filter(self, runner, mock_task_batch_response):
        route = respx.post("https://api.acedata.cloud/openai/tasks").mock(
            return_value=Response(200, json=mock_task_batch_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "tasks",
                "batch",
                "--type",
                "images_generations",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["type"] == "images_generations"

    def test_tasks_batch_invalid_type(self, runner):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "tasks",
                "batch",
                "--type",
                "invalid_type",
            ],
        )
        assert result.exit_code != 0


@pytest.mark.parametrize(
    "model",
    [
        "gpt-image-2.5-flare",
        "gpt-image-2.6-flare",
        "gpt-image-2.5-sunburst",
        "gpt-image-2.6-sunburst",
        "gpt-image-2.5-flare:reverse",
        "gpt-image-2.6-flare:reverse",
        "gpt-image-2.5-sunburst:reverse",
        "gpt-image-2.6-sunburst:reverse",
        "gpt-image-2.5-flare:official",
        "gpt-image-2.6-flare:official",
        "gpt-image-2.5-sunburst:official",
        "gpt-image-2.6-sunburst:official",
    ],
)
@respx.mock
def test_image_commands_accept_exact_gpt_image_2_5_and_2_6_models(
    runner, mock_image_response, model
):
    generation = respx.post("https://api.acedata.cloud/openai/images/generations").mock(
        return_value=Response(200, json=mock_image_response)
    )
    result = runner.invoke(
        cli, ["--token", "test-token", "image", "a circle", "--model", model, "--json"]
    )
    assert result.exit_code == 0
    assert json.loads(generation.calls.last.request.content)["model"] == model

    editing = respx.post("https://api.acedata.cloud/openai/images/edits").mock(
        return_value=Response(200, json=mock_image_response)
    )
    result = runner.invoke(
        cli,
        [
            "--token",
            "test-token",
            "edit",
            "make it red",
            "--image-url",
            "https://example.com/source.png",
            "--model",
            model,
            "--json",
        ],
    )
    assert result.exit_code == 0
    assert json.loads(editing.calls.last.request.content)["model"] == model


@pytest.mark.parametrize(
    "model",
    [
        "gpt-image-2.5",
        "gpt-image-2.5:official",
        "gpt-image-2.5:reverse",
        "gpt-image-2.6",
        "gpt-image-2.6:official",
        "gpt-image-2.6:reverse",
    ],
)
@pytest.mark.parametrize("command", ["image", "edit"])
@respx.mock
def test_image_commands_reject_unsupported_gpt_image_2_5_and_2_6_aliases(runner, model, command):
    args = ["--token", "test-token", command, "a circle", "--model", model]
    if command == "edit":
        args += ["--image-url", "https://example.com/photo.jpg"]
    result = runner.invoke(cli, args)
    assert result.exit_code == 2
    assert "Invalid value for '-m' / '--model'" in result.output
    assert not respx.calls


@pytest.mark.parametrize("variant", ["flare", "sunburst"])
@pytest.mark.parametrize("suffix", ["", ":reverse", ":official"])
@pytest.mark.parametrize("frame_count,frame_duration_ms", [(2, 20), (9, 200), (16, 655350)])
@pytest.mark.parametrize("mode", ["generate", "url", "file"])
@respx.mock
def test_gif_parameters_reach_each_image_transport(
    runner, tmp_path, mock_image_response, mode, variant, suffix, frame_count, frame_duration_ms
):
    endpoint = "generations" if mode == "generate" else "edits"
    route = respx.post(f"https://api.acedata.cloud/openai/images/{endpoint}").mock(
        return_value=Response(200, json=mock_image_response)
    )
    args = [
        "--token",
        "test-token",
        "image" if mode == "generate" else "edit",
        "animate",
        "--model",
        f"gpt-image-2.6-{variant}{suffix}",
        "--output-format",
        "gif",
        "--frame-count",
        str(frame_count),
        "--frame-duration-ms",
        str(frame_duration_ms),
        "--json",
    ]
    if mode == "url":
        args += ["--image-url", "https://example.com/reference.png"]
    elif mode == "file":
        image = tmp_path / "reference.png"
        image.write_bytes(b"fixture")
        args += ["--image-file", str(image)]
    result = runner.invoke(cli, args)
    assert result.exit_code == 0, result.output
    request = route.calls.last.request
    if mode == "file":
        content = request.content.decode()
        for field, value in [
            ("model", f"gpt-image-2.6-{variant}{suffix}"),
            ("output_format", "gif"),
            ("frame_count", str(frame_count)),
            ("frame_duration_ms", str(frame_duration_ms)),
        ]:
            assert f'name="{field}"\r\n\r\n{value}\r\n' in content
    else:
        body = json.loads(request.content)
        assert body["model"] == f"gpt-image-2.6-{variant}{suffix}"
        assert body["output_format"] == "gif"
        assert body["frame_count"] == frame_count
        assert body["frame_duration_ms"] == frame_duration_ms


@pytest.mark.parametrize("mode", ["generate", "url", "file"])
@pytest.mark.parametrize("size", [None, "auto"])
@respx.mock
def test_gif_defaults_are_left_to_backend(runner, tmp_path, mock_image_response, mode, size):
    endpoint = "generations" if mode == "generate" else "edits"
    route = respx.post(f"https://api.acedata.cloud/openai/images/{endpoint}").mock(
        return_value=Response(200, json=mock_image_response)
    )
    args = [
        "--token",
        "test-token",
        "image" if mode == "generate" else "edit",
        "animate",
        "--model",
        "gpt-image-2.6-sunburst:official",
        "--output-format",
        "gif",
    ]
    if size is not None:
        args += ["--size", size]
    if mode == "url":
        args += ["--image-url", "https://example.test/base.png"]
    elif mode == "file":
        image = tmp_path / "base.png"
        image.write_bytes(b"reference-fixture")
        args += ["--image-file", str(image)]
    result = runner.invoke(cli, args)
    assert result.exit_code == 0, result.output
    content = route.calls.last.request.content
    if mode == "file":
        for field in ["frame_count", "frame_duration_ms", "complexity"]:
            assert f'name="{field}"'.encode() not in content
        if size is None:
            assert b'name="size"' not in content
        else:
            assert b'name="size"\r\n\r\nauto\r\n' in content
    else:
        body = json.loads(content)
        assert not {"frame_count", "frame_duration_ms", "complexity"} & body.keys()
        if size is None:
            assert "size" not in body
        else:
            assert body["size"] == "auto"


@pytest.mark.parametrize("mode", ["generate", "url", "file"])
@pytest.mark.parametrize("size", ["3840x2160", "2160x3840"])
@pytest.mark.parametrize("complexity", ["low", "medium", "high"])
@respx.mock
def test_static_4k_and_complexity_reach_each_transport(
    runner, tmp_path, mock_image_response, mode, size, complexity
):
    endpoint = "generations" if mode == "generate" else "edits"
    route = respx.post(f"https://api.acedata.cloud/openai/images/{endpoint}").mock(
        return_value=Response(200, json=mock_image_response)
    )
    args = [
        "--token",
        "test-token",
        "image" if mode == "generate" else "edit",
        "a landscape",
        "--model",
        "gpt-image-2.6-sunburst:reverse",
        "--size",
        size,
        "--output-format",
        "png",
        "--complexity",
        complexity,
    ]
    if mode == "url":
        args += ["--image-url", "https://example.test/base.png"]
    elif mode == "file":
        image = tmp_path / "base.png"
        image.write_bytes(b"reference-fixture")
        args += ["--image-file", str(image)]
    result = runner.invoke(cli, args)
    assert result.exit_code == 0, result.output
    content = route.calls.last.request.content
    if mode == "file":
        assert f'name="size"\r\n\r\n{size}\r\n'.encode() in content
        assert f'name="complexity"\r\n\r\n{complexity}\r\n'.encode() in content
    else:
        body = json.loads(content)
        assert body["size"] == size
        assert body["complexity"] == complexity


@pytest.mark.parametrize("model", ["gpt-image-2", "gpt-image-2.5-sunburst", "gpt-image-2.5-flare"])
def test_unsupported_gif_model_is_rejected_locally(runner, model):
    result = runner.invoke(cli, ["image", "animate", "--model", model, "--output-format", "gif"])
    assert result.exit_code == 2
    assert "GIF requires" in result.output


def test_gif_frame_controls_reject_static_output(runner):
    result = runner.invoke(
        cli, ["image", "image", "--model", "gpt-image-2.6-flare", "--frame-count", "9"]
    )
    assert result.exit_code == 2
    assert "Frame controls require" in result.output


@pytest.mark.parametrize(
    "flag,value",
    [
        ("--frame-count", "1"),
        ("--frame-count", "17"),
        ("--frame-count", "2.5"),
        ("--frame-duration-ms", "19"),
        ("--frame-duration-ms", "655351"),
        ("--frame-duration-ms", "20.5"),
    ],
)
@pytest.mark.parametrize("command", ["image", "edit"])
@respx.mock
def test_invalid_gif_boundaries_do_not_make_requests(runner, flag, value, command):
    result = runner.invoke(
        cli,
        [
            command,
            "animate",
            "--model",
            "gpt-image-2.6-sunburst",
            "--output-format",
            "gif",
            flag,
            value,
        ],
    )
    assert result.exit_code == 2
    assert not respx.calls


@pytest.mark.parametrize("command", ["image", "edit"])
@pytest.mark.parametrize("option", ["--output-compression", "--partial-images"])
@respx.mock
def test_gif_incompatible_options_rejected_locally(runner, command, option):
    result = runner.invoke(
        cli,
        [
            command,
            "animate",
            "--model",
            "gpt-image-2.6-flare",
            "--output-format",
            "gif",
            option,
            "1",
        ],
    )
    assert result.exit_code == 2
    assert "GIF does not support" in result.output
    assert not respx.calls


@pytest.mark.parametrize(
    "options,message",
    [
        (["--model", "gpt-image-2.5-flare", "--complexity", "high"], "requires GPT Image 2.6"),
        (
            ["--model", "gpt-image-2.5-flare", "--markup-url", "https://example.test/markup.png"],
            "Markup requires",
        ),
        (
            ["--output-format", "gif", "--markup-url", "https://example.test/markup.png"],
            "Markup requires",
        ),
        (["--markup-url", "https://example.test/markup.png", "--mask-file"], "Markup requires"),
        (["--output-format", "gif", "--mask-file"], "GIF does not support masks"),
        (["--markup-url", "https://example.test/markup.png", "--markup-file"], "not both"),
    ],
)
@respx.mock
def test_invalid_annotation_combinations_do_not_make_requests(runner, tmp_path, options, message):
    if options[-1] in {"--mask-file", "--markup-file"}:
        image = tmp_path / "annotation.png"
        image.write_bytes(b"annotation-fixture")
        options = [*options, str(image)]
    result = runner.invoke(
        cli,
        [
            "edit",
            "recolor",
            "--model",
            "gpt-image-2.6-flare",
            "--image-url",
            "https://example.test/base.png",
            *options,
        ],
    )
    assert result.exit_code == 2
    assert message in result.output
    assert not respx.calls


@pytest.mark.parametrize("mode", ["url", "file"])
@pytest.mark.parametrize("markup_source", ["url", "file"])
@pytest.mark.parametrize("complexity", ["low", "medium", "high"])
@respx.mock
def test_complexity_and_markup_reach_edit_transport(
    runner, tmp_path, mock_image_response, mode, markup_source, complexity
):
    route = respx.post("https://api.acedata.cloud/openai/images/edits").mock(
        return_value=Response(200, json=mock_image_response)
    )
    args = [
        "--token",
        "test-token",
        "edit",
        "recolor",
        "--model",
        "gpt-image-2.6-flare",
        "--complexity",
        complexity,
        "--json",
    ]
    if mode == "url":
        args += ["--image-url", "https://example.test/base.png"]
    else:
        image = tmp_path / "base.png"
        image.write_bytes(b"reference-fixture")
        args += ["--image-file", str(image)]
    if markup_source == "url":
        args += ["--markup-url", "https://example.test/markup.png"]
    else:
        markup = tmp_path / "markup.png"
        markup.write_bytes(b"annotation-fixture")
        args += ["--markup-file", str(markup)]
    result = runner.invoke(cli, args)
    assert result.exit_code == 0, result.output
    content = route.calls.last.request.content
    if mode == "url":
        body = json.loads(content)
        assert body["complexity"] == complexity
        if markup_source == "url":
            assert body["markup"] == "https://example.test/markup.png"
        else:
            assert body["markup"] == "data:image/png;base64,YW5ub3RhdGlvbi1maXh0dXJl"
    else:
        assert f'name="complexity"\r\n\r\n{complexity}\r\n'.encode() in content
        if markup_source == "url":
            assert b'name="markup"\r\n\r\nhttps://example.test/markup.png\r\n' in content
        else:
            assert b'name="markup"; filename="markup.png"' in content
            assert b"Content-Type: image/png" in content
            assert b"annotation-fixture" in content
