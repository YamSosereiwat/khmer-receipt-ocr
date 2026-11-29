"""Run Tesseract OCR over shared PNG receipts and save per-model results."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pytesseract
from PIL import Image

from src.result_writer import save_ocr_result

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_IMAGES_DIR = PROJECT_ROOT / "data" / "test_images"
DEFAULT_RESULTS_DIR = PROJECT_ROOT / "results"
DEFAULT_TESSERACT_CONFIG = "--oem 1 --psm 6"


def validate_model_name(model_name: str) -> str:
    """Ensure the model name is a safe, single results-directory name."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_name):
        raise ValueError(
            "Model names must start with a letter or number and contain only "
            "letters, numbers, dots, underscores, or hyphens."
        )
    return model_name


def run_model(
    model_name: str,
    images_dir: Path = DEFAULT_IMAGES_DIR,
    results_dir: Path = DEFAULT_RESULTS_DIR,
    language: str = "khm",
    config: str = DEFAULT_TESSERACT_CONFIG,
    tessdata_dir: Path | None = None,
) -> list[Path]:
    """OCR every PNG in images_dir and return paths to written JSON results."""
    validate_model_name(model_name)
    images_dir = Path(images_dir)
    if not images_dir.is_dir():
        raise FileNotFoundError(f"Test image directory does not exist: {images_dir}")

    image_paths = sorted(images_dir.glob("*.png"))
    if not image_paths:
        raise FileNotFoundError(f"No .png test images found in: {images_dir}")

    written_json_paths: list[Path] = []
    effective_config = config
    if tessdata_dir is not None:
        effective_config += f' --tessdata-dir "{Path(tessdata_dir)}"'

    for image_path in image_paths:
        with Image.open(image_path) as image:
            ocr_text = pytesseract.image_to_string(
                image,
                lang=language,
                config=effective_config,
            )

        json_path = save_ocr_result(
            results_dir=Path(results_dir),
            model_name=model_name,
            source_image=image_path.name,
            language=language,
            text=ocr_text,
        )
        written_json_paths.append(json_path)
        print(f"Processed {image_path.name} -> {json_path.parent.parent / 'txt' / (image_path.stem + '.txt')} and {json_path}")

    return written_json_paths


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run Khmer receipt OCR on PNGs in the shared test image folder."
    )
    parser.add_argument(
        "--model-name",
        required=True,
        help="Name used for this run's separate results/<model-name>/ folder.",
    )
    parser.add_argument(
        "--images-dir",
        type=Path,
        default=DEFAULT_IMAGES_DIR,
        help=f"Folder containing shared .png receipts (default: {DEFAULT_IMAGES_DIR}).",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=DEFAULT_RESULTS_DIR,
        help=f"Parent results folder (default: {DEFAULT_RESULTS_DIR}).",
    )
    parser.add_argument(
        "--language",
        default="khm",
        help="Tesseract language codes (default: khm; use khm+eng if both data files exist).",
    )
    parser.add_argument(
        "--config",
        default=DEFAULT_TESSERACT_CONFIG,
        help="Tesseract configuration, for example '--oem 1 --psm 6'.",
    )
    parser.add_argument(
        "--tessdata-dir",
        type=Path,
        help="Optional directory containing custom or fine-tuned .traineddata files.",
    )
    return parser


def main() -> int:
    parser = build_argument_parser()
    args = parser.parse_args()

    try:
        run_model(
            model_name=args.model_name,
            images_dir=args.images_dir,
            results_dir=args.results_dir,
            language=args.language,
            config=args.config,
            tessdata_dir=args.tessdata_dir,
        )
    except ValueError as error:
        parser.error(str(error))
    except FileNotFoundError as error:
        parser.error(str(error))
    except pytesseract.TesseractNotFoundError as error:
        parser.exit(1, f"Tesseract was not found. Install it and add it to PATH.\n{error}\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
