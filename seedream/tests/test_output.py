"""Tests for output formatting."""

import json

from seedream_cli.core.output import (
    DEFAULT_MODEL,
    RESOLUTIONS,
    SEEDREAM_MODELS,
    print_error,
    print_image_result,
    print_json,
    print_models,
    print_success,
    print_task_result,
)


class TestConstants:
    """Tests for output constants."""

    def test_models_count(self):
        assert len(SEEDREAM_MODELS) == 6
        assert "doubao-seedream-5-5-261028" in SEEDREAM_MODELS
        assert "doubao-seedream-5-0-flash-260915" in SEEDREAM_MODELS

    def test_default_model_in_models(self):
        assert DEFAULT_MODEL in SEEDREAM_MODELS

    def test_models_include_all(self):
        for model in [
            "doubao-seedream-5-0-pro-260628",
            "doubao-seedream-5-0-lite-260128",
            "doubao-seedream-4-5-251128",
            "doubao-seedream-4-0-250828",
        ]:
            assert model in SEEDREAM_MODELS

    def test_models_exclude_alias_and_unavailable_models(self):
        assert "doubao-seedream-5-0-260128" not in SEEDREAM_MODELS
        assert "doubao-seedream-3-0-t2i-250415" not in SEEDREAM_MODELS
        assert "doubao-seededit-3-0-i2i-250628" not in SEEDREAM_MODELS

    def test_resolutions(self):
        assert len(RESOLUTIONS) == 5


class TestPrintJson:
    """Tests for JSON output."""

    def test_print_json_dict(self, capsys):
        print_json({"key": "value"})
        captured = capsys.readouterr()
        assert '"key": "value"' in captured.out

    def test_print_json_unicode(self, capsys):
        print_json({"text": "你好世界"})
        captured = capsys.readouterr()
        assert "你好世界" in captured.out

    def test_print_json_nested(self, capsys):
        print_json({"data": [{"id": "123"}]})
        captured = capsys.readouterr()
        assert '"id": "123"' in captured.out

    def test_print_json_preserves_long_strings_and_markup(self, capsys):
        data = {
            "data": [
                {
                    "image_url": "https://cdn.acedata.cloud/assets/examples/seedream/db93b46e-c302-4676-8a11-63f0ba638a27-1c6f66f6b7e8.jpg",
                    "prompt": "[bold]你好[/bold]" * 30,
                }
            ],
            "usage": {"generated_images": 1, "input_images": 2},
        }
        print_json(data)
        output = capsys.readouterr().out
        assert json.loads(output) == data
        assert "\u001b" not in output


class TestPrintMessages:
    """Tests for message output."""

    def test_print_error(self, capsys):
        print_error("Something went wrong")
        captured = capsys.readouterr()
        assert "Something went wrong" in captured.out

    def test_print_success(self, capsys):
        print_success("Done!")
        captured = capsys.readouterr()
        assert "Done!" in captured.out


class TestPrintImageResult:
    """Tests for image result formatting."""

    def test_print_image_result(self, capsys):
        data = {
            "task_id": "task-123",
            "trace_id": "trace-456",
            "data": [
                {
                    "image_url": "https://cdn.example.com/image.png",
                    "state": "succeeded",
                    "model_name": "doubao-seedream-4-0-250828",
                }
            ],
        }
        print_image_result(data)
        captured = capsys.readouterr()
        assert "task-123" in captured.out

    def test_print_image_result_empty_data(self, capsys):
        data = {"task_id": "t-123", "trace_id": "tr-456", "data": []}
        print_image_result(data)
        captured = capsys.readouterr()
        assert "t-123" in captured.out


class TestPrintTaskResult:
    """Tests for task result formatting."""

    def test_print_task_result(self, capsys):
        data = {
            "id": "task-123",
            "type": "seedream.images",
            "request": {"prompt": "test"},
            "response": {"data": [{"image_url": "https://cdn.example.com/result.png"}]},
        }
        print_task_result(data)
        captured = capsys.readouterr()
        assert "task-123" in captured.out
        assert "result.png" in captured.out


class TestPrintModels:
    """Tests for models display."""

    def test_print_models(self, capsys):
        print_models()
        captured = capsys.readouterr()
        assert "doubao-seedream-5-0-pro-260628" in captured.out
        assert "doubao-seedream-4-5-251128" in captured.out


def test_print_image_result_shows_layer_metadata(capsys):
    print_image_result(
        {
            "task_id": "layer-task",
            "data": [
                {
                    "image_url": "https://cdn.example/layer.png",
                    "size": "512x512",
                    "output_format": "png",
                    "z_index": 2,
                    "name": "Title",
                    "description": "White title text",
                    "bounding_box": {"absolute": [10, 20, 100, 200]},
                }
            ],
        }
    )
    output = capsys.readouterr().out
    assert "Z-index" in output
    assert "Title" in output
    assert "absolute" in output
