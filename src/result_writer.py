"""Write shared OCR results using the project's per-model folder layout."""

import json
from pathlib import Path
from typing import Any

from src.receipt_parser import parse_receipt_text


def save_ocr_result(
    results_dir: Path,
    model_name: str,
    source_image: str,
    language: str,
    text: str,
    metadata: dict[str, Any] | None = None,
) -> Path:
    """Save normalized text and JSON metadata, returning the JSON file path."""
    model_dir = Path(results_dir) / model_name
    txt_dir = model_dir / "txt"
    json_dir = model_dir / "json"
    (model_dir / "visualizations").mkdir(parents=True, exist_ok=True)
    txt_dir.mkdir(parents=True, exist_ok=True)
    json_dir.mkdir(parents=True, exist_ok=True)

    parsed = parse_receipt_text(text)
    (txt_dir / f"{Path(source_image).stem}.txt").write_text(
        parsed["text"] + "\n",
        encoding="utf-8",
    )
    json_path = json_dir / f"{Path(source_image).stem}.json"
    result: dict[str, Any] = {
        "model_name": model_name,
        "source_image": source_image,
        "language": language,
        **parsed,
    }
    if metadata:
        result.update(metadata)
    json_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return json_path
