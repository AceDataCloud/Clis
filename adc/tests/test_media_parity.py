"""Exercise native media protocols through the public command group."""

import json
from unittest.mock import patch

import httpx
import pytest
import respx
from click.testing import CliRunner

from adc_cli.main import cli

BASE = "https://api.acedata.cloud"


def run(*args):
    return CliRunner().invoke(cli, ["--token", "fixture-token", *args])


@pytest.mark.parametrize("alias", ["gpt-image", "openai"])
@pytest.mark.parametrize(
    "field,value", [("url", "https://example.com/result.png"), ("b64_json", "YWJjZA==")]
)
@respx.mock
def test_gpt_sync_preserves_model_and_delivered_field(alias, field, value):
    response = {"created": 12345, "data": [{field: value}]}
    route = respx.post(BASE + "/openai/images/generations").mock(
        return_value=httpx.Response(200, json=response)
    )
    result = run(
        "image",
        "fox",
        "--service",
        alias,
        "-m",
        "gpt-image-2:official",
        "-s",
        "1536x1024",
        "-n",
        "2",
        "--response-format",
        field,
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.output) == response
    assert json.loads(route.calls.last.request.content) == {
        "prompt": "fox",
        "model": "gpt-image-2:official",
        "n": 2,
        "size": "1536x1024",
        "response_format": field,
    }


@respx.mock
def test_gpt_edit_and_async_have_their_own_contract():
    route = respx.post(BASE + "/openai/images/edits").mock(
        return_value=httpx.Response(200, json={"task_id": "image42"})
    )
    result = run(
        "image",
        "add snow",
        "--service",
        "gpt-image",
        "--model",
        "future-user-model",
        "--image-url",
        "https://example.com/ref.png",
        "--async",
    )
    assert result.exit_code == 0 and result.output.strip() == "Task ID: image42"
    assert json.loads(route.calls.last.request.content) == {
        "prompt": "add snow",
        "model": "future-user-model",
        "image": "https://example.com/ref.png",
        "async": True,
    }


@pytest.mark.parametrize(
    "extra,action",
    [([], "text2video"), (["--image-url", "https://example.com/frame.jpg"], "image2video")],
)
@respx.mock
def test_kling_submits_native_actions_and_exact_model(extra, action):
    answer = {"task_id": "k42", "state": "pending"}
    route = respx.post(BASE + "/kling/videos").mock(return_value=httpx.Response(200, json=answer))
    result = run(
        "video",
        "pan left",
        "--service",
        "kling",
        "-m",
        "kling-v3",
        "--mode",
        "pro",
        "--duration",
        "5",
        "--aspect-ratio",
        "16:9",
        "--json",
        *extra,
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.output) == answer
    body = {
        "action": action,
        "prompt": "pan left",
        "model": "kling-v3",
        "mode": "pro",
        "duration": 5,
        "aspect_ratio": "16:9",
        "async": True,
    }
    if extra:
        body["start_image_url"] = extra[1]
    assert json.loads(route.calls.last.request.content) == body


@pytest.mark.parametrize(
    "service,first_frame,action,default_model,override",
    [
        ("happyhorse", False, "generate", "happyhorse-1.1-t2v", None),
        ("happyhorse", True, "image_to_video", "happyhorse-1.1-i2v", "happyhorse-1.0-i2v"),
        ("wan", False, "text2video", "wan2.6-t2v", "wan3.0-video"),
        ("wan", True, "image2video", "wan2.6-i2v", None),
    ],
)
@respx.mock
def test_happyhorse_and_wan_submit_native_video(
    service, first_frame, action, default_model, override
):
    answer = {"task_id": "video42"}
    route = respx.post(f"{BASE}/{service}/videos").mock(
        return_value=httpx.Response(200, json=answer)
    )
    image = "https://example.com/frame.png"
    args = ["--image-url", image] if first_frame else []
    if override:
        args += ["--model", override]
    result = run(
        "video",
        "pan left",
        "--service",
        service,
        "--duration",
        "5",
        "--aspect-ratio",
        "16:9",
        "--resolution",
        "720p",
        *args,
    )
    assert result.exit_code == 0 and result.output.strip() == "Task ID: video42"
    assert route.call_count == 1
    request = route.calls.last.request
    assert request.headers["authorization"] == "Bearer fixture-token"
    body = {
        "action": action,
        "prompt": "pan left",
        "model": override or default_model,
        "ratio": "16:9",
        "duration": 5,
        "resolution": "720P",
        "async": True,
    }
    if first_frame:
        body["image_url"] = image
    assert json.loads(request.content) == body
    assert isinstance(json.loads(request.content)["duration"], int)


@pytest.mark.parametrize(
    "service,path,output",
    [
        ("gpt-image", "openai", {"created": 42, "data": [{"b64_json": "YWJjZA=="}]}),
        ("openai", "openai", {"created": 42, "data": [{"url": "https://example.com/result.png"}]}),
        ("kling", "kling", {"success": True, "video_url": "https://example.com/output.mp4"}),
        (
            "happyhorse",
            "happyhorse",
            {
                "success": True,
                "task_id": "42",
                "data": [{"video_url": "https://example.com/horse.mp4", "state": "succeeded"}],
            },
        ),
        (
            "wan",
            "wan",
            {
                "success": True,
                "task_id": "42",
                "state": "completed",
                "video_url": "https://example.com/wan.mp4",
            },
        ),
    ],
)
@respx.mock
def test_task_and_wait_preserve_nested_delivery(service, path, output):
    found = {"id": "42", "finished_at": "2026-11-27T18:00:00Z", "response": output}
    queued = {"id": "42", "response": {"state": "processing"}, "finished_at": None}
    route = respx.post(f"{BASE}/{path}/tasks").mock(
        side_effect=[httpx.Response(200, json=r) for r in (found, queued, found)]
    )
    assert json.loads(run("task", "42", "-s", service).output) == found
    with patch("adc_cli.commands.task.time.sleep"):
        waited = run("wait", "42", "-s", service, "--interval", "1", "--json")
    assert waited.exit_code == 0 and json.loads(waited.output) == found
    assert len(route.calls) == 3
    assert all(
        json.loads(call.request.content) == {"action": "retrieve", "id": "42"}
        for call in route.calls
    )
    assert all(
        call.request.headers["authorization"] == "Bearer fixture-token" for call in route.calls
    )


@pytest.mark.parametrize(
    "output", [{"success": False, "error": {"message": "upstream failure"}}, {"data": []}]
)
@pytest.mark.parametrize(
    "service,path",
    [
        ("gpt-image", "openai"),
        ("happyhorse", "happyhorse"),
        ("wan", "wan"),
        ("nano-banana", "nano-banana"),
        ("nanobanana", "nano-banana"),
    ],
)
@respx.mock
def test_finished_tasks_without_delivery_exit_nonzero(output, service, path):
    record = {"id": "42", "finished_at": "2026-11-27T18:00:00Z", "response": output}
    respx.post(f"{BASE}/{path}/tasks").mock(return_value=httpx.Response(200, json=record))
    result = run("wait", "42", "-s", service, "--json")
    assert result.exit_code == 1 and json.loads(result.stdout) == record


@pytest.mark.parametrize("service", ["nano-banana", "nanobanana"])
@pytest.mark.parametrize("model", ["nano-banana-2.1", "nano-banana-3"])
@pytest.mark.parametrize(
    "size,field",
    [
        ("auto", "aspect_ratio"),
        ("16:9", "aspect_ratio"),
        ("21:9", "aspect_ratio"),
        ("5:4", "aspect_ratio"),
        ("4:5", "aspect_ratio"),
        ("1:4", "aspect_ratio"),
        ("4:1", "aspect_ratio"),
        ("1:8", "aspect_ratio"),
        ("8:1", "aspect_ratio"),
        ("1K", "resolution"),
        ("2K", "resolution"),
        ("4K", "resolution"),
    ],
)
@pytest.mark.parametrize("editing", [False, True])
@respx.mock
def test_nano_banana_size_mapping(service, model, size, field, editing):
    route = respx.post(BASE + "/nano-banana/images").mock(
        return_value=httpx.Response(200, json={"task_id": "image42"})
    )
    args = ["--image-url", "https://example.com/ref.png"] if editing else []
    result = run(
        "image",
        "A wide landscape",
        "--service",
        service,
        "--model",
        model,
        "--size",
        size,
        *args,
    )
    assert result.exit_code == 0, result.output
    body = json.loads(route.calls.last.request.content)
    assert body == {
        "action": "edit" if editing else "generate",
        "prompt": "A wide landscape",
        "model": model,
        field: size,
        "async": True,
        **({"image_urls": ["https://example.com/ref.png"]} if editing else {}),
    }
    assert route.call_count == 1


@pytest.mark.parametrize("service", ["nano-banana", "nanobanana"])
@pytest.mark.parametrize("editing", [False, True])
@pytest.mark.parametrize(
    "background,layers",
    [(None, False), ("transparent", False), (None, True), ("auto", True), ("opaque", True)],
)
@respx.mock
def test_nano_banana_3_output_options(service, editing, background, layers):
    response = {"task_id": "image42", "trace_id": "trace42"}
    route = respx.post(BASE + "/nano-banana/images").mock(
        return_value=httpx.Response(200, json=response)
    )
    args = ["--image-url", "https://example.com/ref.png"] if editing else []
    if background is not None:
        args += ["--background", background]
    if layers:
        args += ["--layers"]
    result = run(
        "image",
        "Separate the subject",
        "--service",
        service,
        "-m",
        "nano-banana-3",
        "-s",
        "8K",
        "--json",
        *args,
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.output) == response
    assert route.call_count == 1
    assert json.loads(route.calls.last.request.content) == {
        "action": "edit" if editing else "generate",
        "prompt": "Separate the subject",
        "model": "nano-banana-3",
        "resolution": "8K",
        "async": True,
        **({"image_urls": ["https://example.com/ref.png"]} if editing else {}),
        **({"background": background} if background is not None else {}),
        **({"layers": True, "count": 1} if layers else {}),
    }


@pytest.mark.parametrize("service", ["nano-banana", "nanobanana"])
@respx.mock
def test_nano_banana_layers_wait_preserves_delivery(service):
    generation = respx.post(BASE + "/nano-banana/images").mock(
        return_value=httpx.Response(200, json={"task_id": "layers42", "trace_id": "trace42"})
    )
    submitted = run(
        "image",
        "Separate the subject",
        "--service",
        service,
        "-m",
        "nano-banana-3",
        "--layers",
        "--json",
    )
    assert submitted.exit_code == 0, submitted.output
    task_id = json.loads(submitted.output)["task_id"]
    pending = {"id": task_id, "finished_at": None, "response": None}
    completed = {
        **pending,
        "finished_at": 1760000001.0,
        "response": {
            "success": True,
            "task_id": task_id,
            "trace_id": "trace42",
            "data": [
                {"prompt": "background", "image_url": "https://example.com/base.png", "z_index": 0},
                {"prompt": "subject", "image_url": "https://example.com/subject.png", "z_index": 1},
            ],
        },
    }
    query = respx.post(BASE + "/nano-banana/tasks").mock(
        side_effect=[httpx.Response(200, json=record) for record in [pending, completed]]
    )
    with patch("adc_cli.commands.task.time.sleep"):
        waited = run("wait", task_id, "--service", service, "--interval", "1", "--json")
    assert waited.exit_code == 0, waited.output
    assert json.loads(waited.stdout) == completed
    assert generation.call_count == 1
    assert query.call_count == 2
    assert all(
        json.loads(call.request.content) == {"action": "retrieve", "id": task_id}
        for call in query.calls
    )


@pytest.mark.parametrize(
    "options",
    [
        ["--service", "flux", "--layers"],
        ["--service", "gpt-image", "-m", "gpt-image-2", "--background", "auto"],
        ["--service", "nano-banana", "--background", "transparent"],
        ["--service", "nanobanana", "-m", "nano-banana-2.1", "-s", "8K"],
        ["--service", "nano-banana", "-m", "nano-banana-3", "--layers", "-n", "2"],
        [
            "--service",
            "nanobanana",
            "-m",
            "nano-banana-3",
            "--layers",
            "--background",
            "transparent",
        ],
    ],
)
@respx.mock
def test_invalid_nano_banana_options_stop_before_transport(options):
    result = run("image", "test", *options)
    assert result.exit_code == 2, result.output
    assert not respx.calls


def test_service_only_options_fail_before_transport():
    assert run("image", "fox", "--service", "gpt-image").exit_code == 2
    assert run("video", "pan", "--service", "kling", "--loop").exit_code == 2
    assert run("video", "pan", "--service", "seedance", "--mode", "pro").exit_code == 2
    assert run("video", "pan", "--service", "happyhorse", "--resolution", "480P").exit_code == 2
    assert run("video", "pan", "--service", "wan", "--duration", "5.5").exit_code == 2


@pytest.mark.parametrize(
    "reply", [{}, {"id": "different-job", "finished_at": "2026-11-27T18:00:00Z"}]
)
@pytest.mark.parametrize("service", ["kling", "happyhorse", "wan", "nano-banana", "nanobanana"])
@respx.mock
def test_lookup_does_not_report_a_missing_or_different_task_as_success(reply, service):
    path = "nano-banana" if service == "nanobanana" else service
    respx.post(f"{BASE}/{path}/tasks").mock(return_value=httpx.Response(200, json=reply))
    result = run("task", "42", "--service", service)
    assert result.exit_code == 1 and "No matching task" in result.output


@pytest.mark.parametrize("service", ["happyhorse", "wan"])
@pytest.mark.parametrize("code,message", [(401, "Invalid API token"), (403, "Access denied")])
@respx.mock
def test_native_video_auth_errors_exit_nonzero(service, code, message):
    route = respx.post(f"{BASE}/{service}/videos").mock(return_value=httpx.Response(code))
    response = run("video", "pan left", "--service", service, "--json")
    assert response.exit_code == 1 and message in response.output
    assert route.call_count == 1


@pytest.mark.parametrize("service", ["happyhorse", "wan"])
@respx.mock
def test_native_video_without_a_token_stops_before_transport(monkeypatch, service):
    monkeypatch.delenv("ACEDATACLOUD_API_TOKEN", raising=False)
    monkeypatch.setattr("adc_cli.core.client.settings.api_token", "")
    route = respx.post(f"{BASE}/{service}/videos").mock(return_value=httpx.Response(200))
    response = CliRunner().invoke(cli, ["video", "pan left", "--service", service])
    assert response.exit_code == 1 and "API token not configured" in response.output
    assert route.call_count == 0


@respx.mock
@pytest.mark.parametrize("model", ["happywan", "happywan-prime", "wan3.0-video-prime"])
def test_happywan_image_url_uses_typed_frame(model):
    route = respx.post(BASE + "/wan/videos").mock(
        return_value=httpx.Response(200, json={"task_id": "job"})
    )
    result = run(
        "video",
        "a paper boat",
        "--service",
        "wan",
        "--model",
        model,
        "--duration",
        "30",
        "--image-url",
        "https://example.com/boat.png",
        "--json",
    )
    assert result.exit_code == 0, result.output
    body = json.loads(route.calls.last.request.content)
    assert body["duration"] == 30 and body["model"] == model
    assert body["media"] == [{"type": "first_frame", "url": "https://example.com/boat.png"}]
    assert "image_url" not in body and "action" not in body


@pytest.mark.parametrize("image", [None, "https://example.com/frame.png"])
@respx.mock
def test_wan27_uses_public_model_and_typed_first_frame(image):
    route = respx.post(BASE + "/wan/videos").mock(
        return_value=httpx.Response(200, json={"task_id": "wan-job"})
    )
    model = "wan2.7-i2v" if image else "wan2.7-t2v"
    args = ["--image-url", image] if image else []
    result = run("video", "pan left", "--service", "wan", "--model", model, *args)
    assert result.exit_code == 0, result.output
    assert json.loads(route.calls.last.request.content) == {
        "model": model,
        "prompt": "pan left",
        "async": True,
        **({"media": [{"type": "first_frame", "url": image}]} if image else {}),
    }
