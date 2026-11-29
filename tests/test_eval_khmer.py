import json

from src.eval_khmer import evaluate_model


def test_evaluate_model_writes_cer_wer_report(tmp_path):
    manifest = tmp_path / "manifest.csv"
    manifest.write_text(
        'image,text\n"receipt.png","សរុប ១០០"\n',
        encoding="utf-8",
    )
    prediction_dir = tmp_path / "results" / "tesseract_base" / "json"
    prediction_dir.mkdir(parents=True)
    (prediction_dir / "receipt.json").write_text(
        json.dumps(
            {
                "model_name": "tesseract_base",
                "source_image": "receipt.png",
                "text": "សរុប ១០០",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    report = evaluate_model(
        "tesseract_base",
        manifest_path=manifest,
        results_dir=tmp_path / "results",
    )

    assert report["num_images"] == 1
    assert report["cer"] == 0
    assert report["wer"] == 0
    assert report["per_image"] == [{"image": "receipt.png", "cer": 0, "wer": 0}]
    assert (tmp_path / "results" / "tesseract_base" / "evaluation.json").is_file()
