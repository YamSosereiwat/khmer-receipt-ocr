import json
from contextlib import nullcontext
from types import SimpleNamespace

from PIL import Image

from src.trocr_engine import run_trocr


class FakeTensor:
    def to(self, device):
        assert device == "cpu"
        return self


class FakeProcessor:
    def __call__(self, image, return_tensors):
        assert image.mode == "RGB"
        assert return_tensors == "pt"
        return SimpleNamespace(pixel_values=FakeTensor())

    def batch_decode(self, generated_ids, skip_special_tokens):
        assert generated_ids == ["generated"]
        assert skip_special_tokens is True
        return ["  សរុប  \n"]


class FakeModel:
    def to(self, device):
        assert device == "cpu"
        return self

    def eval(self):
        return self

    def generate(self, pixel_values):
        assert isinstance(pixel_values, FakeTensor)
        return ["generated"]


def test_trocr_smoke_saves_results_in_its_model_directory(tmp_path):
    images_dir = tmp_path / "images"
    images_dir.mkdir()
    Image.new("RGBA", (4, 4), "white").save(images_dir / "receipt.png")
    results_dir = tmp_path / "results"
    fake_torch = SimpleNamespace(inference_mode=nullcontext)

    output_paths = run_trocr(
        model_name="trocr",
        checkpoint="team/khmer-trocr",
        images_dir=images_dir,
        results_dir=results_dir,
        processor=FakeProcessor(),
        model=FakeModel(),
        torch_module=fake_torch,
    )

    result_dir = results_dir / "trocr"
    assert (result_dir / "txt" / "receipt.txt").read_text(encoding="utf-8") == "សរុប\n"
    assert json.loads(output_paths[0].read_text(encoding="utf-8")) == {
        "model_name": "trocr",
        "source_image": "receipt.png",
        "language": "khm",
        "text": "សរុប",
        "lines": ["សរុប"],
        "checkpoint": "team/khmer-trocr",
    }
    assert (result_dir / "visualizations").is_dir()
