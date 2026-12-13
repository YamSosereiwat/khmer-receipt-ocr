import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RQ3_DIR = ROOT / "RQ3_Information_Extraction"

TEST_IDS = [
    "receipt_3", "receipt_11", "receipt_18", "receipt_22",
    "receipt_28", "receipt_30", "receipt_38", "receipt_41",
    "receipt_62", "receipt_68", "receipt_74", "receipt_86",
    "receipt_95", "receipt_99",
]


def build_for_model(model_folder: str, engine_label: str, out_name: str):
    src_dir = ROOT / "Predictions" / model_folder
    records = []
    missing = []
    for rid in TEST_IDS:
        txt_path = src_dir / f"{rid}.txt"
        if not txt_path.exists():
            missing.append(rid)
            text = ""
        else:
            text = txt_path.read_text(encoding="utf-8", errors="replace")
        records.append({
            "receipt_id": rid,
            "image": f"01_Dataset/Test_Receipts/{rid}.png",
            "ocr_engine": engine_label,
            "ocr_text": text,
        })
    out_path = RQ3_DIR / "OCR_Predictions" / model_folder / out_name
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{engine_label}] Wrote {len(records)} test receipts -> {out_path} (missing={missing})")


def main():
    build_for_model("Netra", "Netra-OCR", "netra_test14_layout.json")
    build_for_model("Anaksor", "Anaksor-OCR", "anaksor_test14_layout.json")


if __name__ == "__main__":
    main()
