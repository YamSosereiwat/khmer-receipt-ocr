"""Run Hugging Face TrOCR on shared PNG receipts."""

from __future__ import annotations

import argparse
from contextlib import nullcontext
from pathlib import Path
from typing import Any

from PIL import Image

from src.ocr_engine import DEFAULT_IMAGES_DIR, DEFAULT_RESULTS_DIR, validate_model_name
from src.result_writer import save_ocr_result


def load_trocr(checkpoint: str) -> tuple[Any, Any, Any]:
    """Load a processor, model, and torch module only when inference is requested."""
    try:
        import torch
        from transformers import TrOCRProcessor, VisionEncoderDecoderModel
    except ImportError as error:
        raise RuntimeError(
            "TrOCR dependencies are missing. Run scripts/trocr/setup.ps1 or setup.sh."
        ) from error

    processor = TrOCRProcessor.from_pretrained(checkpoint)
    model = VisionEncoderDecoderModel.from_pretrained(checkpoint)
    return processor, model, torch


def run_trocr(
    model_name: str,
    checkpoint: str,
    images_dir: Path = DEFAULT_IMAGES_DIR,
    results_dir: Path = DEFAULT_RESULTS_DIR,
    language: str = "khm",
    device: str | None = None,
    processor: Any | None = None,
    model: Any | None = None,
    torch_module: Any | None = None,
) -> list[Path]:
    """Recognize every PNG and save outputs under results/<model_name>/."""
    validate_model_name(model_name)
    if not checkpoint.strip():
        raise ValueError("Checkpoint must be a non-empty model ID or local path.")
    if (processor is None) != (model is None):
        raise ValueError("Pass both processor and model for an injected test/custom model.")

    images_dir = Path(images_dir)
    if not images_dir.is_dir():
        raise FileNotFoundError(f"Test image directory does not exist: {images_dir}")
    image_paths = sorted(images_dir.glob("*.png"))
    if not image_paths:
        raise FileNotFoundError(f"No .png test images found in: {images_dir}")

    if processor is None or model is None:
        processor, model, loaded_torch = load_trocr(checkpoint)
        if torch_module is None:
            torch_module = loaded_torch

    selected_device = device or "cpu"
    if torch_module is None:
        try:
            import torch as torch_module
        except ImportError as error:
            raise RuntimeError(
                "TrOCR dependencies are missing. Run scripts/trocr/setup.ps1 or setup.sh."
            ) from error
    if device is None and hasattr(torch_module, "cuda"):
        selected_device = "cuda" if torch_module.cuda.is_available() else "cpu"

    model.to(selected_device)
    if hasattr(model, "eval"):
        model.eval()

    written_json_paths: list[Path] = []
    inference_context = getattr(torch_module, "inference_mode", nullcontext)
    for image_path in image_paths:
        with Image.open(image_path) as source_image:
            image = source_image.convert("RGB")
            inputs = processor(image, return_tensors="pt")
            pixel_values = inputs.pixel_values.to(selected_device)

        with inference_context():
            generated_ids = model.generate(pixel_values)
        recognized_text = processor.batch_decode(
            generated_ids,
            skip_special_tokens=True,
        )[0]
        json_path = save_ocr_result(
            results_dir=Path(results_dir),
            model_name=model_name,
            source_image=image_path.name,
            language=language,
            text=recognized_text,
            metadata={"checkpoint": checkpoint},
        )
        written_json_paths.append(json_path)
        print(f"Processed {image_path.name} -> {json_path}")

    return written_json_paths


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run a Hugging Face TrOCR checkpoint on shared PNG receipts."
    )
    parser.add_argument("--model-name", default="trocr", help="Results folder name.")
    parser.add_argument(
        "--checkpoint",
        required=True,
        help="Hugging Face model ID or local TrOCR checkpoint directory.",
    )
    parser.add_argument("--images-dir", type=Path, default=DEFAULT_IMAGES_DIR)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    parser.add_argument("--language", default="khm", help="Language label for result metadata.")
    parser.add_argument("--device", help="Optional torch device, such as cpu or cuda.")
    return parser


def main() -> int:
    parser = build_argument_parser()
    args = parser.parse_args()
    try:
        run_trocr(
            model_name=args.model_name,
            checkpoint=args.checkpoint,
            images_dir=args.images_dir,
            results_dir=args.results_dir,
            language=args.language,
            device=args.device,
        )
    except (FileNotFoundError, ValueError, RuntimeError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
