"""Tests for Kimi CLI commands."""

import json

import pytest
import respx
from click.testing import CliRunner
from httpx import Response

from kimi_cli.core.output import DEFAULT_MODEL, KIMI_MODELS
from kimi_cli.main import cli


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


class TestGlobalCommands:
    """Tests for global CLI options."""

    def test_version(self, runner):
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "kimi-cli" in result.output

    def test_help(self, runner):
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "chat" in result.output
        assert "models" in result.output
        assert "config" in result.output

    def test_help_chat(self, runner):
        result = runner.invoke(cli, ["chat", "--help"])
        assert result.exit_code == 0
        assert "PROMPT" in result.output
        assert "--model" in result.output


class TestChatCommand:
    """Tests for chat commands."""

    @respx.mock
    def test_chat_json(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/kimi/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "chat", "What is the capital of France?", "--json"]
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["choices"][0]["message"]["content"] == "The capital of France is Paris."
        sent = json.loads(route.calls.last.request.content)
        assert sent["model"] == "kimi-k3.1-pro"
        assert "reasoning_effort" not in sent
        assert "thinking" not in sent

    @respx.mock
    def test_chat_rich_output(self, runner, mock_chat_response):
        respx.post("https://api.acedata.cloud/kimi/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "chat", "Hello"])
        assert result.exit_code == 0
        assert "Paris" in result.output

    @pytest.mark.parametrize("model", ["kimi-k3.1-pro", "kimi-k3", "kimi-k2.6", "kimi-k2.7-code"])
    @respx.mock
    def test_chat_with_model(self, runner, mock_chat_response, model):
        route = respx.post("https://api.acedata.cloud/kimi/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "chat", "Hello", "-m", model, "--json"]
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["model"] == model

    @pytest.mark.parametrize(
        "model",
        ["kimi-k2-turbo-preview", "kimi-k2.5", "kimi-k2-thinking", "kimi-k2-thinking-turbo"],
    )
    @respx.mock
    def test_chat_rejects_removed_model(self, runner, model):
        result = runner.invoke(
            cli,
            ["chat", "Hello", "-m", model],
        )
        assert result.exit_code != 0

    @respx.mock
    def test_chat_with_system_prompt(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/kimi/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "-s", "You are helpful", "--json"],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["messages"][0]["role"] == "system"

    @respx.mock
    def test_chat_with_temperature(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/kimi/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "chat", "Hello", "--temperature", "0.5", "--json"]
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["temperature"] == 0.5

    @respx.mock
    def test_chat_with_k3_reasoning_effort(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/kimi/chat/completions").mock(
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
                "kimi-k3",
                "--reasoning-effort",
                "max",
                "--json",
            ],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["reasoning_effort"] == "max"

    @pytest.mark.parametrize("effort", ["none", "standard", "medium"])
    @respx.mock
    def test_chat_with_invalid_reasoning_effort(self, runner, effort):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--reasoning-effort", effort],
        )
        assert result.exit_code == 2
        assert "Invalid value for '--reasoning-effort'" in result.output
        assert not respx.calls

    @respx.mock
    def test_chat_with_service_tier(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/kimi/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--service-tier", "flex", "--json"],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["service_tier"] == "flex"

    @respx.mock
    def test_chat_with_logprobs(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/kimi/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat",
                "Hello",
                "--logprobs",
                "--top-logprobs",
                "5",
                "--json",
            ],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["logprobs"] is True
        assert sent["top_logprobs"] == 5

    @respx.mock
    def test_chat_with_max_completion_tokens(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/kimi/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat",
                "Hello",
                "--max-completion-tokens",
                "100",
                "--json",
            ],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["max_completion_tokens"] == 100

    @respx.mock
    def test_chat_with_parallel_tool_calls(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/kimi/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--parallel-tool-calls", "--json"],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["parallel_tool_calls"] is True

    @respx.mock
    def test_chat_with_no_parallel_tool_calls(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/kimi/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--no-parallel-tool-calls", "--json"],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["parallel_tool_calls"] is False

    @pytest.mark.parametrize("effort", ["low", "high", "max"])
    @respx.mock
    def test_chat_with_reasoning_effort(self, runner, mock_chat_response, effort):
        route = respx.post("https://api.acedata.cloud/kimi/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--reasoning-effort", effort, "--json"],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["model"] == "kimi-k3.1-pro"
        assert sent["reasoning_effort"] == effort
        assert "thinking" not in sent

    @respx.mock
    def test_chat_with_store(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/kimi/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--store", "--json"],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["store"] is True

    @respx.mock
    def test_chat_streams_server_sent_events(self, runner):
        route = respx.post("https://api.acedata.cloud/kimi/chat/completions").mock(
            return_value=Response(
                200,
                content='data: {"choices":[{"delta":{"content":"Hello"}}]}\n\ndata: [DONE]\n\n',
                headers={"content-type": "text/event-stream"},
            )
        )
        result = runner.invoke(cli, ["--token", "test-token", "chat", "Hello", "--stream"])
        assert result.exit_code == 0
        assert 'data: {"choices":[{"delta":{"content":"Hello"}}]}' in result.output
        assert "data: [DONE]" in result.output
        assert json.loads(route.calls.last.request.content)["stream"] is True

    @respx.mock
    def test_chat_with_extended_openapi_options(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/kimi/chat/completions").mock(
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
                '{"type": "json_object"}',
                "--tools",
                '[{"type":"function","function":{"name":"lookup"}}]',
                "--tool-choice",
                "auto",
                "--stream-options",
                '{"include_usage": true}',
                "--metadata",
                '{"source": "test"}',
                "--logit-bias",
                '{"123": -1}',
                "--modalities",
                '["text"]',
                "--audio",
                '{"voice": "alloy"}',
                "--prediction",
                '{"type": "content", "content": "Hello"}',
                "--web-search-options",
                '{"search_context_size": "low"}',
                "--thinking",
                '{"type": "enabled", "keep": "all"}',
                "--json",
            ],
        )
        assert result.exit_code == 0
        sent = json.loads(route.calls[0].request.content)
        assert sent["stream"] is True
        assert sent["response_format"] == {"type": "json_object"}
        assert sent["tools"] == [{"type": "function", "function": {"name": "lookup"}}]
        assert sent["tool_choice"] == "auto"
        assert sent["stream_options"] == {"include_usage": True}
        assert sent["metadata"] == {"source": "test"}
        assert sent["logit_bias"] == {"123": -1}
        assert sent["modalities"] == ["text"]
        assert sent["audio"] == {"voice": "alloy"}
        assert sent["prediction"] == {"type": "content", "content": "Hello"}
        assert sent["web_search_options"] == {"search_context_size": "low"}
        assert sent["thinking"] == {"type": "enabled", "keep": "all"}

    def test_chat_rejects_invalid_json_option(self, runner):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--metadata", "not-json"],
        )
        assert result.exit_code != 0
        assert "--metadata must be valid JSON." in result.output

    def test_chat_no_token(self, runner):
        result = runner.invoke(cli, ["--token", "", "chat", "Hello"])
        assert result.exit_code != 0


class TestInfoCommands:
    """Tests for info and utility commands."""

    def test_models(self, runner):
        result = runner.invoke(cli, ["models"])
        assert result.exit_code == 0
        assert "kimi-k3.1-pro" in result.output
        assert "Kimi K3.1 Pro (default)" in result.output
        assert "recommended" not in result.output.lower()
        assert "Default model: kimi-k3.1-pro" in result.output
        assert DEFAULT_MODEL == "kimi-k3.1-pro"
        assert KIMI_MODELS == [
            "kimi-k3.1-pro",
            "kimi-k3",
            "kimi-k2.6",
            "kimi-k2.7-code",
        ]

    def test_config(self, runner):
        result = runner.invoke(cli, ["config"])
        assert result.exit_code == 0
        assert "api.acedata.cloud" in result.output
