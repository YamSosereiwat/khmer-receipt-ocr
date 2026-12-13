
import csv
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SPLIT_FILE = ROOT / "Splits/validation.txt"
MODEL_DIR = ROOT / "Models/Base"
OUTPUT_DIR = ROOT / "Predictions/Anaksor/Validation"

OUTPUT = OUTPUT_DIR / "validation_predictions.csv"

assignments = {}

# Read validation image and ground-truth assignments.
for line in SPLIT_FILE.read_text(encoding="utf-8").splitlines():
    if not line.strip():
        continue

    image_path, gt_path = line.split("\t")

    gt_id = Path(gt_path).stem
    image_id = Path(image_path).stem

    # Keep the image whose ID matches the ground-truth ID.
    if image_id == gt_id:
        assignments[gt_id] = (image_path, gt_path)

if len(assignments) != 14:
    raise RuntimeError(
        f"Expected 14 unique receipts, found {len(assignments)}"
    )

rows = []

for receipt_id, (image_path, gt_path) in sorted(assignments.items()):

    image = ROOT / image_path
    gt_file = ROOT / gt_path

    if not image.exists():
        raise FileNotFoundError(image)

    if not gt_file.exists():
        raise FileNotFoundError(gt_file)

    result = subprocess.run(
        [
            "tesseract",
            str(image),
            "stdout",
            "--tessdata-dir", str(MODEL_DIR),
            "-l", "khm+eng",
            "--oem", "1",
            "--psm", "3"
        ],
        capture_output=True,
        text=True,
        encoding="utf-8"
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"OCR failed for {receipt_id}: {result.stderr}"
        )

    rows.append({
        "receipt": receipt_id,
        "image": image_path,
        "ground_truth": " ".join(
            gt_file.read_text(encoding="utf-8").split()
        ),
        "prediction": " ".join(result.stdout.split())
    })

    print("Processed:", receipt_id)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

with OUTPUT.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

print("\nValidation receipts:", len(rows))
print("Output:", OUTPUT)
