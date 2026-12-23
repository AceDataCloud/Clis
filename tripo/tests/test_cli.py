from unittest.mock import patch

import httpx
from click.testing import CliRunner

from tripo_cli.main import cli


def test_generation_sends_one_request_without_retry_header():
    with patch(
        "tripo_cli.main.httpx.post",
        return_value=httpx.Response(
            200,
            request=httpx.Request("POST", "https://api.acedata.cloud"),
            json={"task_id": "t"},
        ),
    ) as call:
        result = CliRunner().invoke(
            cli,
            [
                "--token",
                "token",
                "generate",
                "--json",
                '{"prompt":"chair","model":"v3.1-20260211"}',
            ],
        )
    assert result.exit_code == 0
    assert call.call_count == 1
    assert call.call_args.args[0].endswith("/tripo/generations")
    assert call.call_args.kwargs["headers"] == {"Authorization": "Bearer token"}
    assert call.call_args.kwargs["json"] == {
        "prompt": "chair",
        "model": "v3.1-20260211",
        "async": True,
    }


def test_retired_flag_does_not_submit():
    with patch("tripo_cli.main.httpx.post") as post:
        for args in (["generate"], ["models", "convert"], ["animations", "rig"]):
            result = CliRunner().invoke(
                cli,
                ["--token", "token", *args, "--json", "{}", "--idempotency-key", "old"],
            )
            assert result.exit_code == 2
        post.assert_not_called()


def test_submission_timeout_does_not_retry():
    with patch(
        "tripo_cli.main.httpx.post", side_effect=httpx.ReadTimeout("lost")
    ) as post:
        result = CliRunner().invoke(
            cli, ["--token", "token", "generate", "--json", '{"prompt":"chair"}']
        )
    assert result.exit_code == 1
    assert "original task" in result.output and "do not resubmit" in result.output
    post.assert_called_once()


def test_batch_and_operation_input():
    with patch("tripo_cli.main.post") as call:
        assert CliRunner().invoke(cli, ["tasks", "--trace", "a", "b"]).exit_code == 0
        call.assert_called_with(
            "tasks", {"action": "retrieve_batch", "trace_ids": ["a", "b"]}
        )
        assert (
            CliRunner()
            .invoke(
                cli, ["models", "convert", "--json", '{"model_id":"x","format":"FBX"}']
            )
            .exit_code
            == 0
        )
        call.assert_called_with(
            "models",
            {"model_id": "x", "format": "FBX", "action": "convert", "async": True},
        )
        assert (
            CliRunner()
            .invoke(cli, ["animations", "rig", "--json", '{"action":"retarget"}'])
            .exit_code
            != 0
        )
