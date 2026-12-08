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


def test_build_engine_selects_each_supported_model(monkeypatch):
    selected = []

    def fake_tesseract(language, config, tessdata_dir):
        selected.append("tesseract")
        return lambda image_path: ""

    def fake_netra():
        selected.append("netra_ocr")
        return lambda image_path: ""

    def fake_anaksor(device):
        selected.append("anaksor_ocr")
        return lambda image_path: ""

    monkeypatch.setattr(ocr_engine, "build_tesseract_engine", fake_tesseract)
    monkeypatch.setattr(ocr_engine, "build_netra_engine", fake_netra)
    monkeypatch.setattr(ocr_engine, "build_anaksor_engine", fake_anaksor)

    for model_name in ocr_engine.SUPPORTED_MODELS:
        ocr_engine.build_engine(model_name, "khm", "--oem 1 --psm 6")

    assert selected == ["tesseract", "tesseract", "netra_ocr", "anaksor_ocr"]


def test_tesseract_model_uses_its_local_traineddata_directory(tmp_path, monkeypatch):
    model_root = tmp_path / "models" / "tesseract"
    for folder in ("base", "fine_tuned"):
        model_dir = model_root / folder
        model_dir.mkdir(parents=True)
        (model_dir / "khm.traineddata").touch()
    monkeypatch.setattr(ocr_engine, "PROJECT_ROOT", tmp_path)
    selected_dirs = []

    def fake_tesseract(language, config, tessdata_dir):
        selected_dirs.append(tessdata_dir)
        return lambda image_path: ""

    monkeypatch.setattr(ocr_engine, "build_tesseract_engine", fake_tesseract)
    for model_name in ("tesseract_base", "tesseract_finetuned"):
        ocr_engine.build_engine(model_name, "khm", "--oem 1 --psm 6")

    assert selected_dirs == [model_root / "base", model_root / "fine_tuned"]


def test_new_engines_write_model_scoped_outputs_without_loading_weights(tmp_path):
    images_dir = tmp_path / "images"
    images_dir.mkdir()
    Image.new("RGB", (4, 4), "white").save(images_dir / "receipt.png")
    results_dir = tmp_path / "results"

    for model_name in ("netra_ocr", "anaksor_ocr"):
        output_paths = ocr_engine.run_model(
            model_name,
            images_dir=images_dir,
            results_dir=results_dir,
            engine=lambda image_path: "  សរុប  ",
        )
        model_results = results_dir / model_name
        assert (model_results / "txt" / "receipt.txt").read_text(
            encoding="utf-8"
        ) == "សរុប\n"
        assert json.loads(output_paths[0].read_text(encoding="utf-8"))["model_name"] == model_name
        assert (model_results / "visualizations").is_dir()


def test_run_model_logs_failed_receipt_and_continues(tmp_path):
    images_dir = tmp_path / "images"
    images_dir.mkdir()
    for filename in ("failed.png", "success.png"):
        Image.new("RGB", (4, 4), "white").save(images_dir / filename)

    def infer(image_path):
        if image_path.name == "failed.png":
            raise RuntimeError("model failed")
        return "recognized"

    output_paths = ocr_engine.run_model(
        "netra_ocr",
        images_dir=images_dir,
        results_dir=tmp_path / "results",
        engine=infer,
    )

    results_dir = tmp_path / "results" / "netra_ocr"
    failed = json.loads((results_dir / "json" / "failed.json").read_text(encoding="utf-8"))
    assert failed["status"] == "error"
    assert failed["error"] == "RuntimeError: model failed"
    assert (results_dir / "txt" / "failed.txt").is_file()
    assert (results_dir / "txt" / "success.txt").read_text(encoding="utf-8") == "recognized\n"
    assert len(output_paths) == 2
