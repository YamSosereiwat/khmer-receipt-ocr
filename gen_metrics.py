import json
import pathlib

models = ["tesseract_base", "tesseract_finetuned", "netra_ocr", "anaksor_ocr"]
exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
test_dir = pathlib.Path("data/test_images")
total_test_images = (
sum(1 for p in test_dir.iterdir() if p.is_file() and p.suffix.lower() in exts)
if test_dir.exists()
else 0
)

for m in models:
model_dir = pathlib.Path("results") / m
eval_path = model_dir / "evaluation.json"
if not eval_path.exists():
    print(f"Skipping {m}: evaluation.json not found")
    continue

ev = json.loads(eval_path.read_text(encoding="utf-8"))
json_files = list((model_dir / "json").glob("*.json"))
error_count = sum(
    1
    for p in json_files
    if json.loads(p.read_text(encoding="utf-8")).get("status") == "error"
)
evaluated = ev["num_images"] - error_count
unprocessed = max(0, total_test_images - evaluated)

report = (
    "Crop-level CER: N/A\n"
    "Crop-level WER: N/A\n"
    f"Full-receipt CER: {ev['cer']:.4f}\n"
    f"Full-receipt WER: {ev['wer']:.4f}\n"
    f"Number of successfully evaluated samples: {evaluated}\n"
    f"Number of failed or unprocessed samples: {unprocessed}\n"
)
out_path = model_dir / "metrics.txt"
out_path.write_text(report, encoding="utf-8")
print(f"=== {out_path} ===\n{report}")