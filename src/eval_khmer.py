"""Evaluate OCR JSON outputs against a simple image/text CSV manifest."""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path
from typing import Any

try:
    from jiwer import cer, wer
except ImportError as error:  # pragma: no cover - depends on optional setup environment
    raise ImportError(
        "Evaluation requires jiwer. Run scripts/wildkhmer_st/setup.ps1 or setup.sh."
    ) from error

from src.receipt_parser import normalize_ocr_text

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RESULTS_DIR = PROJECT_ROOT / "results"
DEFAULT_MANIFEST = PROJECT_ROOT / "data" / "ground_truth" / "manifest.csv"


def _validate_model_name(model_name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_name):
        raise ValueError("Model names must be safe single directory names.")
    return model_name


def read_manifest(manifest_path: Path) -> list[dict[str, str]]:
    """Read an image,text CSV and reject malformed or duplicate image rows."""
    with Path(manifest_path).open(encoding="utf-8-sig", newline="") as manifest_file:
        reader = csv.DictReader(manifest_file)
        if reader.fieldnames is None or not {"image", "text"}.issubset(reader.fieldnames):
            raise ValueError("Ground-truth CSV must have 'image' and 'text' columns.")

        rows: list[dict[str, str]] = []
        seen_images: set[str] = set()
        for row in reader:
            image_name = (row.get("image") or "").strip()
            if not image_name or Path(image_name).name != image_name:
                raise ValueError("Each image value must be a filename, not a path.")
            if image_name in seen_images:
                raise ValueError(f"Duplicate image in ground-truth CSV: {image_name}")
            seen_images.add(image_name)
            rows.append(
                {
                    "image": image_name,
                    "text": normalize_ocr_text(row.get("text") or ""),
                }
            )

    if not rows:
        raise ValueError(f"No ground-truth rows found in: {manifest_path}")
    return rows


def evaluate_model(
    model_name: str,
    manifest_path: Path = DEFAULT_MANIFEST,
    results_dir: Path = DEFAULT_RESULTS_DIR,
) -> dict[str, Any]:
    """Compute per-image and corpus CER/WER and write evaluation.json."""
    _validate_model_name(model_name)
    manifest_rows = read_manifest(Path(manifest_path))
    prediction_dir = Path(results_dir) / model_name / "json"

    references: list[str] = []
    hypotheses: list[str] = []
    per_image: list[dict[str, Any]] = []
    for row in manifest_rows:
        prediction_path = prediction_dir / f"{Path(row['image']).stem}.json"
        if not prediction_path.is_file():
            raise FileNotFoundError(f"Missing prediction JSON: {prediction_path}")
        prediction = json.loads(prediction_path.read_text(encoding="utf-8"))
        if prediction.get("source_image") != row["image"]:
            raise ValueError(
                f"Prediction source mismatch in {prediction_path}: "
                f"expected {row['image']!r}."
            )
        reference = row["text"]
        hypothesis = normalize_ocr_text(str(prediction.get("text", "")))
        references.append(reference)
        hypotheses.append(hypothesis)
        per_image.append(
            {
                "image": row["image"],
                "cer": cer(reference, hypothesis),
                "wer": wer(reference, hypothesis),
            }
        )

    report: dict[str, Any] = {
        "model_name": model_name,
        "manifest": str(Path(manifest_path)),
        "num_images": len(per_image),
        "cer": cer(references, hypotheses),
        "wer": wer(references, hypotheses),
        "per_image": per_image,
    }
    report_path = Path(results_dir) / model_name / "evaluation.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return report


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Evaluate model JSON outputs using CER and whitespace-based WER."
    )
    parser.add_argument("--model-name", required=True, help="Name under results/.")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    return parser


def main() -> int:
    parser = build_argument_parser()
    args = parser.parse_args()
    try:
        report = evaluate_model(args.model_name, args.manifest, args.results_dir)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as error:
        parser.error(str(error))
    print(f"{report['model_name']}: CER={report['cer']:.4f}, WER={report['wer']:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
