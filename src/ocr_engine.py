"""Run supported OCR engines over shared receipt images."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Callable

import pytesseract
from PIL import Image

from src.result_writer import save_ocr_result

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_IMAGES_DIR = PROJECT_ROOT / "data" / "test_images"
DEFAULT_RESULTS_DIR = PROJECT_ROOT / "results"
DEFAULT_TESSERACT_CONFIG = "--oem 1 --psm 6"
SUPPORTED_MODELS = (
    "tesseract_base",
    "tesseract_finetuned",
    "netra_ocr",
    "anaksor_ocr",
)
SUPPORTED_IMAGE_EXTENSIONS = (
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".bmp",
    ".tif",
    ".tiff",
)

InferenceEngine = Callable[[Path], str]


def validate_model_name(model_name: str) -> str:
    """Ensure the model name is a safe, single results-directory name."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_name):
        raise ValueError(
            "Model names must start with a letter or number and contain only "
            "letters, numbers, dots, underscores, or hyphens."
        )
    return model_name


def build_tesseract_engine(
    language: str,
    config: str,
    tessdata_dir: Path | None = None,
) -> InferenceEngine:
    """Build the Tesseract inference function."""
    effective_config = config
    if tessdata_dir is not None:
        effective_config += f' --tessdata-dir "{Path(tessdata_dir)}"'

    def infer(image_path: Path) -> str:
        with Image.open(image_path) as image:
            return pytesseract.image_to_string(
                image,
                lang=language,
                config=effective_config,
            )

    return infer


def build_netra_engine() -> InferenceEngine:
    """Build Netra-OCR's page pipeline, importing its optional dependency lazily."""
    model_dir = PROJECT_ROOT / "models" / "netra_ocr"
    model_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("HF_HOME", str(model_dir))

    try:
        from netra_ocr.ocr_engine import KhmerOCRPipeline
    except ImportError as error:
        raise RuntimeError(
            "Netra-OCR dependencies are missing. Run scripts/netra_ocr/setup.ps1 or setup.sh."
        ) from error

    pipeline = KhmerOCRPipeline(detector="yolo")

    def infer(image_path: Path) -> str:
        return pipeline.process_image(
            image_path=str(image_path),
            save_debug=False,
        )

    return infer


def build_anaksor_engine(device: str | None = None) -> InferenceEngine:
    """Build Anaksor's OCR engine, using the project's downloaded model directory."""
    model_dir = PROJECT_ROOT / "models" / "anaksor_ocr"
    model_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("ANAKSOR_WEIGHTS_DIR", str(model_dir))

    try:
        import anaksor
    except ImportError as error:
        raise RuntimeError(
            "Anaksor OCR dependencies are missing. Run scripts/anaksor_ocr/setup.ps1 or setup.sh."
        ) from error

    ocr = anaksor.OCR(device=device or "auto", backend="torch")

    def infer(image_path: Path) -> str:
        return ocr(str(image_path))["text"]

    return infer


def build_engine(
    model_name: str,
    language: str,
    config: str,
    tessdata_dir: Path | None = None,
    device: str | None = None,
) -> InferenceEngine:
    """Select and build the inference function for a supported model."""
    if model_name in ("tesseract_base", "tesseract_finetuned"):
        if tessdata_dir is None:
            model_folder = "base" if model_name == "tesseract_base" else "fine_tuned"
            local_tessdata_dir = PROJECT_ROOT / "models" / "tesseract" / model_folder
            if any(local_tessdata_dir.glob("*.traineddata")):
                tessdata_dir = local_tessdata_dir
        return build_tesseract_engine(language, config, tessdata_dir)
    if model_name == "netra_ocr":
        return build_netra_engine()
    if model_name == "anaksor_ocr":
        return build_anaksor_engine(device)
    raise ValueError(f"Unsupported model name: {model_name}")


def run_model(
    model_name: str,
    images_dir: Path = DEFAULT_IMAGES_DIR,
    results_dir: Path = DEFAULT_RESULTS_DIR,
    language: str = "khm",
    config: str = DEFAULT_TESSERACT_CONFIG,
    tessdata_dir: Path | None = None,
    device: str | None = None,
    engine: InferenceEngine | None = None,
) -> list[Path]:
    """OCR every supported image and write one result per image, continuing after errors."""
    validate_model_name(model_name)
    if model_name not in SUPPORTED_MODELS:
        raise ValueError(f"Unsupported model name: {model_name}")
    images_dir = Path(images_dir)
    if not images_dir.is_dir():
        raise FileNotFoundError(f"Test image directory does not exist: {images_dir}")

    image_paths = sorted(
        path
        for path in images_dir.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
    )
    if not image_paths:
        supported_list = ", ".join(SUPPORTED_IMAGE_EXTENSIONS)
        raise FileNotFoundError(
            f"No supported receipt images ({supported_list}) found in: {images_dir}"
        )

    engine_error: Exception | None = None
    if engine is None:
        try:
            engine = build_engine(
                model_name=model_name,
                language=language,
                config=config,
                tessdata_dir=tessdata_dir,
                device=device,
            )
        except Exception as error:
            engine_error = error

    written_json_paths: list[Path] = []
    for image_path in image_paths:
        try:
            if engine_error is not None:
                raise engine_error
            if engine is None:
                raise RuntimeError(f"Could not initialize OCR engine for {model_name}.")
            ocr_text = engine(image_path)
            if not isinstance(ocr_text, str):
                raise TypeError(
                    f"{model_name} returned {type(ocr_text).__name__}; expected OCR text."
                )
        except Exception as error:
            error_message = f"{type(error).__name__}: {error}"
            json_path = save_ocr_result(
                results_dir=Path(results_dir),
                model_name=model_name,
                source_image=image_path.name,
                language=language,
                text="",
                metadata={"status": "error", "error": error_message},
            )
            print(
                f"Failed {image_path.name} with {model_name}: {error_message}; "
                f"wrote error record to {json_path}",
                file=sys.stderr,
            )
        else:
            json_path = save_ocr_result(
                results_dir=Path(results_dir),
                model_name=model_name,
                source_image=image_path.name,
                language=language,
                text=ocr_text,
            )
            print(
                f"Processed {image_path.name} -> "
                f"{json_path.parent.parent / 'txt' / (image_path.stem + '.txt')} and {json_path}"
            )
        written_json_paths.append(json_path)

    return written_json_paths


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run Khmer receipt OCR on images in the shared test image folder."
    )
    parser.add_argument(
        "--model-name",
        required=True,
        choices=SUPPORTED_MODELS,
        help="OCR engine and results/<model-name>/ folder to use.",
    )
    parser.add_argument(
        "--images-dir",
        type=Path,
        default=DEFAULT_IMAGES_DIR,
        help=f"Folder containing shared receipt images (default: {DEFAULT_IMAGES_DIR}).",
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
    parser.add_argument(
        "--device",
        help="Optional device for Anaksor OCR, such as cpu, cuda, or mps.",
    )
    return parser


def main() -> int:
    parser = build_argument_parser()
    args = parser.parse_args()

    try:
        output_paths = run_model(
            model_name=args.model_name,
            images_dir=args.images_dir,
            results_dir=args.results_dir,
            language=args.language,
            config=args.config,
            tessdata_dir=args.tessdata_dir,
            device=args.device,
        )
    except (ValueError, FileNotFoundError) as error:
        parser.error(str(error))

    has_errors = any(
        json.loads(path.read_text(encoding="utf-8")).get("status") == "error"
        for path in output_paths
    )
    return 1 if has_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
