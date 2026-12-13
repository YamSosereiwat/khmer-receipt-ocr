import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RQ3_DIR = ROOT / "RQ3_Information_Extraction"
DATASET_DIR = RQ3_DIR / "01_Dataset"

TEST_IDS = {
    "receipt_3", "receipt_11", "receipt_18", "receipt_22",
    "receipt_28", "receipt_30", "receipt_38", "receipt_41",
    "receipt_62", "receipt_68", "receipt_74", "receipt_86",
    "receipt_95", "receipt_99",
}


def extract_receipt_id(name: str):
    m = re.search(r"(receipt_\d+)", name, re.IGNORECASE)
    return m.group(1).lower() if m else None


def collect_split_images(split: str):
    folder = DATASET_DIR / ("Test_Receipts" if split == "test" else "Development_Receipts")
    if not folder.exists():
        raise FileNotFoundError(f"Missing folder: {folder}")
    image_exts = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}
    items = {}
    for p in sorted(folder.rglob("*")):
        if p.is_file() and p.suffix.lower() in image_exts:
            rid = extract_receipt_id(p.name)
            if rid:
                items[rid] = p
    return items


def load_ocr_text_map(source_path: Path):
    data = json.loads(source_path.read_text(encoding="utf-8"))
    text_by_id = {}

    if isinstance(data, list):
        for entry in data:
            rid = extract_receipt_id(str(entry.get("receipt_id", "") or entry.get("image", "") or entry.get("filename", "")))
            if not rid:
                continue
            txt = entry.get("ocr_text")
            if txt is None:
                txt = entry.get("text") or entry.get("full_text") or ""
            if isinstance(txt, list):
                txt = "\n".join(str(x) for x in txt)
            text_by_id[rid] = str(txt)
    elif isinstance(data, dict):
        for k, v in data.items():
            rid = extract_receipt_id(str(k))
            if not rid:
                continue
            if isinstance(v, dict):
                txt = v.get("ocr_text") or v.get("text") or ""
            elif isinstance(v, list):
                txt = "\n".join(str(x) for x in v)
            else:
                txt = str(v)
            text_by_id[rid] = txt
    else:
        raise ValueError("Unsupported OCR source JSON format; expected list or dict.")

    return text_by_id


def main():
    parser = argparse.ArgumentParser(description="Build RQ3 layout JSONs for Netra or Anaksor.")
    parser.add_argument("--model", required=True, help="Model name (e.g. Netra or Anaksor)")
    parser.add_argument("--engine-label", default=None, help="Value stored in ocr_engine field")
    parser.add_argument("--split", choices=["dev", "test"], required=True)
    parser.add_argument("--ocr-json", required=True, help="Path to raw/exported OCR JSON for this split")
    parser.add_argument("--out", default=None, help="Output layout JSON path")
    args = parser.parse_args()

    split_images = collect_split_images(args.split)
    expected_ids = TEST_IDS if args.split == "test" else (set(split_images.keys()) - TEST_IDS)
    ocr_map = load_ocr_text_map(Path(args.ocr_json).resolve())

    engine = args.engine_label or args.model
    records = []
    missing = []

    for rid in sorted(expected_ids, key=lambda x: int(x.split("_")[1])):
        img_path = split_images.get(rid)
        if rid not in ocr_map:
            missing.append(rid)
        rel_image = str(img_path.relative_to(RQ3_DIR)).replace("\\", "/") if img_path else f"01_Dataset/{rid}.png"
        records.append({
            "receipt_id": rid,
            "image": rel_image,
            "ocr_engine": engine,
            "ocr_text": ocr_map.get(rid, ""),
        })

    prefix = "development" if args.split == "dev" else "test"
    suffix = "86" if args.split == "dev" else "14"
    out_path = Path(args.out).resolve() if args.out else (
        RQ3_DIR / "OCR_Predictions" / args.model / f"{args.model.lower()}_{suffix}_layout.json"
        if args.split == "test"
        else RQ3_DIR / "OCR_Predictions" / args.model / f"{args.model.lower()}_development{suffix}_layout.json"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[{args.model} | {args.split}] Wrote {len(records)} receipts -> {out_path}")
    if missing:
        print(f"Warning: {len(missing)} receipts had no OCR text match: {missing}")


if __name__ == "__main__":
    main()
