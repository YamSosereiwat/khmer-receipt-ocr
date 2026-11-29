import json

from PIL import Image

from src import ocr_engine


def test_run_model_writes_separate_text_and_json_outputs(tmp_path, monkeypatch):
    images_dir = tmp_path / "shared-images"
    images_dir.mkdir()
    Image.new("RGB", (4, 4), "white").save(images_dir / "receipt.png")
    results_dir = tmp_path / "results"

    def fake_image_to_string(image, lang, config):
        assert image.size == (4, 4)
        assert lang == "khm"
        assert config == "--oem 1 --psm 6"
        return "  សរុប  \n"

    monkeypatch.setattr(ocr_engine.pytesseract, "image_to_string", fake_image_to_string)

    base_output_paths = ocr_engine.run_model(
        "tesseract_base",
        images_dir=images_dir,
        results_dir=results_dir,
    )
    fine_tuned_output_paths = ocr_engine.run_model(
        "tesseract_finetuned",
        images_dir=images_dir,
        results_dir=results_dir,
    )

    base_results = results_dir / "tesseract_base"
    fine_tuned_results = results_dir / "tesseract_finetuned"
    assert (base_results / "txt" / "receipt.txt").read_text(encoding="utf-8") == "សរុប\n"
    assert json.loads(base_output_paths[0].read_text(encoding="utf-8")) == {
        "model_name": "tesseract_base",
        "source_image": "receipt.png",
        "language": "khm",
        "text": "សរុប",
        "lines": ["សរុប"],
    }
    assert json.loads(fine_tuned_output_paths[0].read_text(encoding="utf-8"))[
        "model_name"
    ] == "tesseract_finetuned"
    assert (fine_tuned_results / "txt" / "receipt.txt").exists()
    assert (base_results / "visualizations").is_dir()


def test_run_model_rejects_directory_traversal_model_name(tmp_path):
    try:
        ocr_engine.run_model("../outside", images_dir=tmp_path, results_dir=tmp_path)
    except ValueError as error:
        assert "Model names" in str(error)
    else:
        raise AssertionError("Unsafe model name should be rejected.")
