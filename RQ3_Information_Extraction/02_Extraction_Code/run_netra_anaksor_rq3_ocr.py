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


def find_receipt_images():
    image_exts = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}
    found = {}
    for p in sorted(DATASET_DIR.rglob("*")):
        if p.is_file() and p.suffix.lower() in image_exts:
            rid = extract_receipt_id(p.name)
            if rid and rid not in found:
                found[rid] = p
    return found


def run_netra_on_image(img_path: Path, netra_pipeline):
    if hasattr(netra_pipeline, "process_image"):
        res = netra_pipeline.process_image(image_path=str(img_path))
    else:
        res = netra_pipeline(str(img_path))

    if isinstance(res, dict):
        if "text" in res and isinstance(res["text"], str):
            return res["text"]
        if "lines" in res and isinstance(res["lines"], list):
            return "\n".join(
                str(line["text"] if isinstance(line, dict) else line)
                for line in res["lines"]
            )
    if isinstance(res, list):
        return "\n".join(str(x) for x in res)
    return str(res or "")


def run_anaksor_on_image(img_path: Path, anaksor_ocr):
    res = anaksor_ocr(str(img_path))
    if isinstance(res, dict):
        if isinstance(res.get("text"), str) and res["text"].strip():
            return res["text"]
        if isinstance(res.get("lines"), list):
            return "\n".join(
                str(line.get("text", "") if isinstance(line, dict) else line)
                for line in res["lines"]
            ).strip()
    return str(res or "")


def main():
    parser = argparse.ArgumentParser(description="Run Netra-OCR or Anaksor-OCR on RQ3 splits.")
    parser.add_argument("--model", choices=["netra", "anaksor"], required=True)
    parser.add_argument("--split", choices=["dev", "test"], required=True)
    parser.add_argument("--out", required=True, help="Output layout JSON path")
    args = parser.parse_args()

    all_images = find_receipt_images()
    gt_ids = {
        r["receipt_id"]
        for r in json.loads((DATASET_DIR / "Ground_Truth" / "physical_annotation_records.json").read_text(encoding="utf-8"))
        if r.get("receipt_id")
    }
    target_ids = sorted(
        TEST_IDS if args.split == "test" else (gt_ids - TEST_IDS),
        key=lambda x: int(x.split("_")[1]),
    )

    if args.model == "netra":
        from netra_ocr.ocr_engine import KhmerOCRPipeline
        engine_runner = KhmerOCRPipeline(detector="yolo")
        engine_label = "Netra-OCR"
    else:
        import anaksor
        engine_runner = anaksor.OCR()
        engine_label = "Anaksor-OCR"

    records = []
    for rid in target_ids:
        img_path = all_images.get(rid)
        if not img_path or not img_path.exists():
            print(f"Warning: Image not found for {rid}")
            ocr_text = ""
            rel_img = f"01_Dataset/{rid}.png"
        else:
            rel_img = str(img_path.relative_to(RQ3_DIR)).replace("\\", "/")
            if args.model == "netra":
                ocr_text = run_netra_on_image(img_path, engine_runner)
            else:
                ocr_text = run_anaksor_on_image(img_path, engine_runner)

        records.append({
            "receipt_id": rid,
            "image": rel_img,
            "ocr_engine": engine_label,
            "ocr_text": ocr_text,
        })
        print(f"[{engine_label} | {args.split}] Processed {rid}")

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(records)} records -> {out_path}")


if __name__ == "__main__":
    main()
