"""Tests for CLI commands."""

import json

import pytest
import respx
from click.testing import CliRunner
from httpx import Response

from aichat_cli.core.output import MODEL_GROUPS, MODELS, MODELS2, _get_model_family
from aichat_cli.main import cli, get_version


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


# ─── Version / Help ────────────────────────────────────────────────────────


class TestGlobalCommands:
    """Tests for global CLI options."""

    def test_model_inventory_excludes_retired_opus_3(self):
        assert MODELS2.count("claude-fable-5-2") == 1
        assert "claude-fable-5-2" not in MODELS
        assert "claude-fable-5-1" in MODELS2
        assert MODELS2.count("claude-fable-5-1") == 1
        assert "claude-opus-5" in MODELS2
        assert "claude-3-opus-20240229" not in MODELS2

    def test_kimi_k31_pro_is_only_available_in_chat2(self):
        assert MODELS2.count("kimi-k3.1-pro") == 1
        assert "kimi-k3" in MODELS2
        assert "kimi-k3.1-pro" not in MODELS

    def test_fast_sol_is_available_in_both_chat_commands(self):
        assert "gpt-5.6-sol-fast" in MODELS
        assert "gpt-5.6-sol-fast" in MODELS2

    def test_model_inventory_includes_latest_glm_models(self):
        assert "gpt-6-astra" in MODELS
        assert {"gpt-6.1-sol", "gpt-6.1-terra", "gpt-6-sol", "gpt-6-luna", "grok-4.7"} <= set(
            MODELS
        )
        assert {
            "gpt-6.1-sol",
            "gpt-6.1-terra",
            "gpt-6-sol",
            "gpt-6-luna",
            "grok-4.7",
            "gemini-3.8-flash",
        } <= set(MODELS2)
        assert "claude-opus-5-5" not in MODELS2
        assert {"glm-5.3", "glm-4.5", "glm-4.5v"} <= set(MODELS)
        assert "glm-5.3" in MODELS2
        for model in ("glm-5.4", "glm-5.3-flash", "glm-5.3-flashx"):
            assert model in MODELS and model in MODELS2
        for model in ("gpt-4", "gpt-4.1-nano", "o1", "o3-mini"):
            assert model not in MODELS and model not in MODELS2
        assert {"gpt-4-all", "o3-mini-high"} <= set(MODELS)

    def test_deepseek_models_match_in_both_model_lists(self):
        expected = [
            "deepseek-v4.1-flash-1214",
            "deepseek-v4.1-flash-1017",
            "deepseek-v4.1-flash",
            "deepseek-v4-flash",
            "deepseek-flash",
            "deepseek-v4-pro",
            "deepseek-v3.2",
        ]
        for models in (MODELS, MODELS2):
            assert [m for m in models if m.startswith("deepseek-")] == expected

    def test_new_model_families_render_without_misbranding(self):
        assert _get_model_family("gpt-6-sol") == "GPT-6"

    def test_chat2_model_inventory_matches_gemini_models(self):
        assert MODELS2.count("gemini-4-argon") == 1
        assert MODELS2.count("gemini-4-carbon") == 1
        assert MODELS2.count("gemini-4-neon") == 1
        assert MODELS2.count("gemini-4-hydrogen") == 1
        assert MODELS2.count("gemini-helium") == 1
        assert "gemini-4-argon" not in MODELS
        assert "gemini-helium" not in MODELS
        assert "gemini-3.7-flash" in MODELS2
        assert "gemini-3.5-flash-lite" in MODELS2
        assert "gemini-2.5-pro" in MODELS2
        assert "gemini-3.1-flash-lite" in MODELS2
        assert "gemini-3.1-flash-lite-preview" not in MODELS2
        assert "gemini-3.1-pro" not in MODELS2
        assert "gemini-3-pro-preview" not in MODELS2

    def test_mimo_catalog_is_clearly_labeled(self):
        assert "mimo" in MODEL_GROUPS
        for model in ("mimo-v2.6-pro", "mimo-v2.6-flash"):
            assert MODELS.count(model) == 1
            assert MODELS2.count(model) == 1
            assert _get_model_family(model) == "MiMo"

    def test_version(self, runner):
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "aichat-cli" in result.output

    def test_version_uses_distribution_name(self, monkeypatch):
        monkeypatch.setattr(
            "aichat_cli.main.metadata.version",
            lambda name: "1.2.3" if name == "aichat-pro-cli" else None,
        )

        assert get_version() == "1.2.3"

    def test_help(self, runner):
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "chat" in result.output
        assert "chat2" in result.output
        assert "models" in result.output
        assert "models2" in result.output
        assert "config" in result.output

    def test_help_chat(self, runner):
        result = runner.invoke(cli, ["chat", "--help"])
        assert result.exit_code == 0
        assert "QUESTION" in result.output
        assert "--model" in result.output
        assert "--id" in result.output

    def test_help_chat2(self, runner):
        result = runner.invoke(cli, ["chat2", "--help"])
        assert result.exit_code == 0
        assert "[QUESTION]" in result.output
        assert "--model" in result.output
        assert "--action" in result.output
        assert "--model-group" in result.output
        assert "--max-turns" in result.output
        assert "1<=x<=500" in result.output
        assert "server default: 500" in " ".join(result.output.split())
        assert "tool_use_id" in result.output
        assert "tool_call_id" not in result.output
        assert '"expires_at":1790000000' in result.output
        assert "allow_selected" not in result.output


# ─── Chat Commands ────────────────────────────────────────────────────────


class TestChatCommands:
    """Tests for chat command."""

    @respx.mock
    def test_chat_json(self, runner, mock_chat_response):
        respx.post("https://api.acedata.cloud/aichat/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "What is AI?", "--json"],
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "answer" in data
        assert "id" in data

    @respx.mock
    def test_chat_rich_output(self, runner, mock_chat_response):
        respx.post("https://api.acedata.cloud/aichat/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "chat", "What is AI?"])
        assert result.exit_code == 0
        assert "highly intelligent" in result.output

    @pytest.mark.parametrize(
        "model",
        [
            "deepseek-v4-pro",
            "deepseek-v4.1-flash-1214",
            "gpt-6.2-astra",
            "gpt-6.2-sol",
            "gpt-6.3-astra",
        ],
    )
    @respx.mock
    def test_chat_with_model(self, runner, mock_chat_response, model):
        route = respx.post("https://api.acedata.cloud/aichat/conversations").mock(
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
    def test_chat_with_conversation_id(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat",
                "Tell me more",
                "--id",
                "abc-123",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["id"] == "abc-123"

    @respx.mock
    def test_chat_with_stateful(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--stateful", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["stateful"] is True

    @respx.mock
    def test_chat_with_references(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat",
                "Summarize",
                "--ref",
                "https://example.com/doc.txt",
                "--ref",
                "Some text content",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["references"] == [
            "https://example.com/doc.txt",
            "Some text content",
        ]

    def test_chat_no_token(self, runner):
        result = runner.invoke(cli, ["--token", "", "chat", "Hello"])
        assert result.exit_code != 0

    @respx.mock
    def test_chat_sends_question(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        runner.invoke(
            cli,
            ["--token", "test-token", "chat", "What is the meaning of life?", "--json"],
        )
        body = json.loads(route.calls.last.request.content)
        assert body["question"] == "What is the meaning of life?"


# ─── Info Commands ─────────────────────────────────────────────────────────


class TestInfoCommands:
    """Tests for info and utility commands."""

    def test_models(self, runner):
        result = runner.invoke(cli, ["models"])
        assert result.exit_code == 0
        assert "gpt-5.4-mini" in result.output
        assert "gpt-5.4-nano" in result.output
        assert "glm-5.3" in result.output
        assert "glm-5" in result.output
        assert "glm-5-turbo" in result.output
        assert "gpt-4o" in result.output
        assert "deepseek" in result.output.lower()
        assert "deepseek-v4-pro" in result.output

    def test_config(self, runner):
        result = runner.invoke(cli, ["config"])
        assert result.exit_code == 0
        assert "api.acedata.cloud" in result.output

    def test_models2(self, runner):
        result = runner.invoke(cli, ["models2"])
        assert result.exit_code == 0
        assert "claude-fable-5-2" in result.output
        assert "claude-fable-5-1" in result.output
        assert "claude-fable-5" in result.output
        assert "claude-opus-5" in result.output
        assert "claude-sonnet-5" in result.output
        assert "gemini-3.1-pro" in result.output
        assert "kimi-k3.1-pro" in result.output
        assert "kimi-k3" in result.output
        assert "kimi-k2.6" in result.output
        assert "kimi-k2-0711-preview" not in result.output
        assert "kimi-k2-0905-preview" not in result.output
        assert "kimi-k2-instruct-0905" not in result.output
        assert "kimi-k2-turbo-preview" not in result.output
        assert "grok-4" in result.output
        assert "deepseek-v4-pro" in result.output
        assert "glm-5.3" in result.output


# ─── Chat2 Commands ──────────────────────────────────────────────────────────


class TestChat2Commands:
    """Tests for chat2 command."""

    @respx.mock
    def test_chat2_json(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat2", "What is AI?", "--json"],
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "answer" in data
        assert "id" in data
        body = json.loads(route.calls.last.request.content)
        assert "max_turns" not in body

    @pytest.mark.parametrize(
        "model",
        [
            "deepseek-v4-pro",
            "deepseek-v4.1-flash-1214",
            "gemini-4-argon",
            "gemini-helium",
            "claude-fable-5-2",
            "gpt-6.2-astra",
            "gpt-6.2-sol",
            "gpt-6.3-astra",
        ],
    )
    @respx.mock
    def test_chat2_with_model(self, runner, mock_chat_response, model):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat2", "Hello", "-m", model, "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["model"] == model

    @respx.mock
    def test_chat2_with_model_group(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat2",
                "Hello",
                "--model-group",
                "claude",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["model_group"] == "claude"

    @respx.mock
    def test_chat2_with_action(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat2", "Hello", "--action", "chat", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["action"] == "chat"

    @pytest.mark.parametrize("max_turns", [1, 5, 500])
    @respx.mock
    def test_chat2_with_max_turns(self, runner, mock_chat_response, max_turns):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat2", "Hello", "--max-turns", str(max_turns), "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["max_turns"] == max_turns

    @pytest.mark.parametrize("max_turns", ["0", "501", "-1", "1.5", "not-a-number"])
    @respx.mock
    def test_chat2_invalid_max_turns(self, runner, max_turns):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat2", "Hello", "--max-turns", max_turns],
        )
        assert result.exit_code == 2
        assert "--max-turns" in result.output
        assert not respx.calls

    @respx.mock
    def test_chat2_without_question(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat2",
                "--action",
                "retrieve",
                "--id",
                "abc-123",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["action"] == "retrieve"
        assert body["id"] == "abc-123"
        assert "question" not in body

    @respx.mock
    def test_chat2_sends_question(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        runner.invoke(
            cli,
            ["--token", "test-token", "chat2", "What is the meaning of life?", "--json"],
        )
        body = json.loads(route.calls.last.request.content)
        assert body["question"] == "What is the meaning of life?"

    @respx.mock
    def test_chat2_with_no_stateful(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat2", "Hello", "--no-stateful", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["stateful"] is False

    @pytest.mark.parametrize("limit", ["0", "101", "-1"])
    def test_chat2_invalid_limit(self, runner, limit):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat2", "Hello", "--limit", limit],
        )
        assert result.exit_code != 0

    @pytest.mark.parametrize("model", ["kimi-k3.1-pro", "kimi-k3", "kimi-k2.6", "kimi-k2.7-code"])
    @respx.mock
    def test_chat2_with_kimi_model(self, runner, mock_chat_response, model):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat2", "Hello", "-m", model, "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["model"] == model

    @pytest.mark.parametrize(
        "model",
        [
            "kimi-k2-0711-preview",
            "kimi-k2-0905-preview",
            "kimi-k2-instruct-0905",
            "kimi-k2-turbo-preview",
            "kimi-k2.5",
            "kimi-k2-thinking",
            "kimi-k2-thinking-turbo",
        ],
    )
    def test_chat2_rejects_removed_kimi_models(self, runner, model):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat2", "Hello", "-m", model],
        )
        assert result.exit_code != 0

    def test_chat2_rejects_removed_claude_model(self, runner):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat2", "Hello", "-m", "claude-3-opus-20240229"],
        )
        assert result.exit_code != 0

    @respx.mock
    def test_chat2_with_application_id(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat2",
                "Hello",
                "--application-id",
                "app-123",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["application_id"] == "app-123"

    @respx.mock
    def test_chat2_with_allowed_skills(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat2",
                "Hello",
                "--allowed-skill",
                "web_search",
                "--allowed-skill",
                "code_interpreter",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["allowed_skills"] == ["web_search", "code_interpreter"]

    @respx.mock
    def test_chat2_with_allowed_mcp_servers(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat2",
                "Hello",
                "--allowed-mcp-server",
                "my-server",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["allowed_mcp_servers"] == ["my-server"]

    @respx.mock
    def test_chat2_with_offset_and_limit(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat2",
                "Hello",
                "--offset",
                "10",
                "--limit",
                "50",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["offset"] == 10
        assert body["limit"] == 50

    @respx.mock
    def test_chat2_with_messages(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        msgs = json.dumps([{"role": "user", "content": "Hello"}])
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat2",
                "Hello",
                "--messages",
                msgs,
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["messages"] == [{"role": "user", "content": "Hello"}]

    @respx.mock
    def test_chat2_with_message(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        msg = json.dumps("Hello")
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat2",
                "Hello",
                "--message",
                msg,
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["message"] == "Hello"

    @respx.mock
    def test_chat2_with_tool_results(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        tool_results = json.dumps([{"tool_use_id": "call_abc", "output": "42"}])
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat2",
                "Hello",
                "--tool-results",
                tool_results,
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["tool_results"] == [{"tool_use_id": "call_abc", "output": "42"}]

    @respx.mock
    def test_chat2_with_unattended_policy(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        policy = json.dumps(
            {
                "allowed_skills": ["web_search"],
                "allowed_mcp_servers": [],
                "expires_at": 1790000000,
            }
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat2",
                "Hello",
                "--unattended-policy",
                policy,
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["unattended_policy"] == {
            "allowed_skills": ["web_search"],
            "allowed_mcp_servers": [],
            "expires_at": 1790000000,
        }

    def test_chat2_invalid_messages_json(self, runner):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat2",
                "Hello",
                "--messages",
                "not-valid-json",
            ],
        )
        assert result.exit_code != 0

    @pytest.mark.parametrize(
        ("option", "value"),
        [
            ("--message", '{"role":"user"}'),
            ("--messages", '{"role":"user"}'),
            ("--tool-results", '[{"tool_use_id":"id"}]'),
            ("--unattended-policy", "[]"),
        ],
    )
    def test_chat2_rejects_invalid_structured_options(self, runner, option, value):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat2", "Hello", option, value],
        )
        assert result.exit_code != 0


class TestConversationManagement:
    @pytest.mark.parametrize("command", ["chat", "chat2"])
    @pytest.mark.parametrize(
        ("action", "options", "expected"),
        [
            ("retrieve", ["--id", "saved-id"], {"id": "saved-id"}),
            (
                "update",
                ["--id", "saved-id", "--title", "Project"],
                {"id": "saved-id", "title": "Project"},
            ),
            ("delete", ["--id", "saved-id"], {"id": "saved-id"}),
        ],
    )
    @respx.mock
    def test_management_without_model_or_question(self, runner, command, action, options, expected):
        response = {"id": "saved-id"}
        if command == "chat2":
            response["success"] = True
        elif action == "delete":
            response["deleted"] = True
        route = respx.post(
            f"https://api.acedata.cloud/{'aichat2' if command == 'chat2' else 'aichat'}/conversations"
        ).mock(return_value=Response(200, json=response))
        result = runner.invoke(
            cli, ["--token", "test-token", command, "--action", action, *options]
        )
        assert result.exit_code == 0, result.output
        assert json.loads(route.calls.last.request.content) == {"action": action, **expected}
        assert json.loads(result.output) == response
        assert "No answer returned" not in result.output

    @pytest.mark.parametrize("action", ["share", "unshare"])
    @respx.mock
    def test_chat2_sharing(self, runner, action):
        response = (
            {"id": "saved-id", "share_id": "snapshot-id", "shared_at": 1796000000}
            if action == "share"
            else {"id": "saved-id", "success": True}
        )
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "chat2", "--action", action, "--id", "saved-id"]
        )
        assert result.exit_code == 0, result.output
        assert json.loads(route.calls.last.request.content) == {"action": action, "id": "saved-id"}
        assert json.loads(result.output) == response

    @pytest.mark.parametrize("command", ["chat", "chat2"])
    @pytest.mark.parametrize("action", ["retrieve", "update", "delete"])
    @respx.mock
    def test_management_requires_id(self, runner, command, action):
        result = runner.invoke(cli, ["--token", "test-token", command, "--action", action])
        assert result.exit_code == 2
        assert "--id is required" in result.output
        assert not respx.calls

    @pytest.mark.parametrize("action", ["share", "unshare"])
    @respx.mock
    def test_sharing_requires_id(self, runner, action):
        result = runner.invoke(cli, ["--token", "test-token", "chat2", "--action", action])
        assert result.exit_code == 2
        assert not respx.calls

    @pytest.mark.parametrize("command", ["chat", "chat2"])
    @pytest.mark.parametrize("action", ["Retrieve", "SHARE", "unknown"])
    @respx.mock
    def test_actions_are_case_sensitive(self, runner, command, action):
        result = runner.invoke(cli, ["--token", "test-token", command, "--action", action])
        assert result.exit_code == 2
        assert not respx.calls

    @pytest.mark.parametrize("action", ["share", "unshare"])
    @respx.mock
    def test_legacy_chat_does_not_expose_sharing(self, runner, action):
        result = runner.invoke(cli, ["--token", "test-token", "chat", "--action", action])
        assert result.exit_code == 2
        assert not respx.calls

    @pytest.mark.parametrize(
        ("options", "expected"),
        [
            (["--ids", "first", "--ids", "second"], {"ids": ["first", "second"]}),
            (["--user-id", "user"], {"user_id": "user"}),
            (["--application-id", "app"], {"application_id": "app"}),
        ],
    )
    @respx.mock
    def test_legacy_batch_filters(self, runner, options, expected):
        response = {"items": [], "count": 0}
        route = respx.post("https://api.acedata.cloud/aichat/conversations").mock(
            return_value=Response(200, json=response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "chat", "--action", "retrieve_batch", *options]
        )
        assert result.exit_code == 0, result.output
        assert json.loads(route.calls.last.request.content) == {
            "action": "retrieve_batch",
            **expected,
        }
        assert json.loads(result.output) == response

    @respx.mock
    def test_legacy_batch_requires_filter(self, runner):
        result = runner.invoke(cli, ["--token", "test-token", "chat", "--action", "retrieve_batch"])
        assert result.exit_code == 2
        assert "requires --ids, --user-id or --application-id" in result.output
        assert not respx.calls

    @pytest.mark.parametrize("options", [[], ["--model", "gemini-4-argon"]])
    @respx.mock
    def test_chat2_batch_has_no_implicit_model_filter(self, runner, options):
        response = {"items": [], "total": 0}
        route = respx.post("https://api.acedata.cloud/aichat2/conversations").mock(
            return_value=Response(200, json=response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "chat2", "--action", "retrieve_batch", *options]
        )
        assert result.exit_code == 0, result.output
        expected = {"action": "retrieve_batch"}
        if options:
            expected["model"] = "gemini-4-argon"
        assert json.loads(route.calls.last.request.content) == expected
        assert json.loads(result.output) == response

    @pytest.mark.parametrize("command", ["chat", "chat2"])
    @respx.mock
    def test_replace_messages(self, runner, command):
        route = respx.post(
            f"https://api.acedata.cloud/{'aichat2' if command == 'chat2' else 'aichat'}/conversations"
        ).mock(return_value=Response(200, json={"id": "saved-id"}))
        messages = [{"role": "user", "content": "Hello"}]
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                command,
                "--action",
                "update",
                "--id",
                "saved-id",
                "--messages",
                json.dumps(messages),
                "--json",
            ],
        )
        assert result.exit_code == 0, result.output
        assert json.loads(route.calls.last.request.content) == {
            "action": "update",
            "id": "saved-id",
            "messages": messages,
        }

    @pytest.mark.parametrize("messages", ["not-json", "{}"])
    @respx.mock
    def test_legacy_update_rejects_invalid_messages(self, runner, messages):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat",
                "--action",
                "update",
                "--id",
                "saved-id",
                "--messages",
                messages,
            ],
        )
        assert result.exit_code == 2
        assert not respx.calls

    @respx.mock
    def test_legacy_chat_still_requires_question(self, runner):
        result = runner.invoke(cli, ["--token", "test-token", "chat"])
        assert result.exit_code == 2
        assert "QUESTION is required" in result.output
        assert not respx.calls

    @pytest.mark.parametrize("command", ["chat", "chat2"])
    @respx.mock
    def test_chat_keeps_default_model(self, runner, command, mock_chat_response):
        route = respx.post(
            f"https://api.acedata.cloud/{'aichat2' if command == 'chat2' else 'aichat'}/conversations"
        ).mock(return_value=Response(200, json=mock_chat_response))
        result = runner.invoke(cli, ["--token", "test-token", command, "Hello", "--json"])
        assert result.exit_code == 0, result.output
        assert json.loads(route.calls.last.request.content) == {
            "action": "chat",
            "question": "Hello",
            "model": "gpt-4o",
        }
