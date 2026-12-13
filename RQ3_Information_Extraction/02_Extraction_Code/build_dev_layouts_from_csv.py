import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RQ3_DIR = ROOT / "RQ3_Information_Extraction"
GT_DIR = RQ3_DIR / "01_Dataset" / "Ground_Truth"

TEST_IDS = {
    "receipt_3", "receipt_11", "receipt_18", "receipt_22",
    "receipt_28", "receipt_30", "receipt_38", "receipt_41",
    "receipt_62", "receipt_68", "receipt_74", "receipt_86",
    "receipt_95", "receipt_99",
}


def load_csv_predictions(csv_path: Path):
    by_id = {}
    if not csv_path.exists():
        return by_id
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rid = (row.get("receipt") or row.get("receipt_id") or "").strip().lower()
            pred = row.get("prediction")
            if rid and pred is not None and rid not in by_id:
                by_id[rid] = str(pred)
    return by_id


def build_dev_for_model(model_folder: str, engine_label: str, out_name: str):
    all_ids = {
        r["receipt_id"]
        for r in json.loads((GT_DIR / "physical_annotation_records.json").read_text(encoding="utf-8"))
        if r.get("receipt_id")
    }
    dev_ids = sorted(all_ids - TEST_IDS, key=lambda x: int(x.split("_")[1]))

    pred_map = load_csv_predictions(ROOT / "Predictions" / model_folder / "Validation" / "validation_predictions.csv")
    records = []
    missing = []

    for rid in dev_ids:
        if rid in pred_map:
            text = pred_map[rid]
        else:
            txt_fallback = ROOT / "Predictions" / model_folder / f"{rid}.txt"
            if txt_fallback.exists():
                text = txt_fallback.read_text(encoding="utf-8", errors="replace")
            else:
                missing.append(rid)
                text = ""
        records.append({
            "receipt_id": rid,
            "image": f"01_Dataset/Development_Receipts/{rid}.png",
            "ocr_engine": engine_label,
            "ocr_text": text,
        })

    out_path = RQ3_DIR / "OCR_Predictions" / model_folder / out_name
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{engine_label}] Wrote {len(records)} dev receipts -> {out_path} (missing_from_csv={len(missing)}: {missing[:10]})")


def main():
    build_dev_for_model("Netra", "Netra-OCR", "netra_development86_layout.json")
    build_dev_for_model("Anaksor", "Anaksor-OCR", "anaksor_development86_layout.json")


if __name__ == "__main__":
    main()
