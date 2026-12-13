import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RQ3_DIR = ROOT / "RQ3_Information_Extraction"
RESULTS_DIR = RQ3_DIR / "Results"

FIELDS = [
    "merchant_name",
    "date_time",
    "subtotal",
    "discount",
    "tax",
    "total_usd",
    "total_khr",
]


def load_summary(model: str, split: str):
    prefix = "development" if split == "dev" else "test"
    path = RESULTS_DIR / model / f"{prefix}_evaluation_summary.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing evaluation summary: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description="Compare RQ3 models on dev or test.")
    parser.add_argument("--split", choices=["dev", "test"], default="test")
    parser.add_argument("--models", nargs="+", default=["Tesseract_Baseline_Bilingual", "Netra", "Anaksor"])
    args = parser.parse_args()

    summaries = {m: load_summary(m, args.split) for m in args.models}

    print(f"\n=== RQ3 RECEIPT-LEVEL FIELD METRICS ({args.split.upper()}) ===")
    header = f"{'Field':15s} | " + " | ".join(f"{m:28s}" for m in args.models)
    print(header)
    print("-" * len(header))
    for f in FIELDS:
        row_parts = []
        for m in args.models:
            fm = summaries[m]["receipt_field_metrics"][f]
            row_parts.append(f"P={fm['precision']:5.1f}% R={fm['recall']:5.1f}% F1={fm['f1']:5.1f}%")
        print(f"{f:15s} | " + " | ".join(f"{p:28s}" for p in row_parts))

    print(f"\n=== RQ3 ITEM CANDIDATE METRICS ({args.split.upper()}) ===")
    for idx in range(3):
        t_val = summaries[args.models[0]]["item_candidate_metrics"][idx]["threshold"]
        print(f"\nThreshold {t_val:.2f}:")
        for m in args.models:
            im = summaries[m]["item_candidate_metrics"][idx]
            print(
                f"  {m:28s} | TP={im['TP']:3d} FP={im['FP']:3d} FN={im['FN']:3d} "
                f"| P={im['precision']:6.2f}% R={im['recall']:6.2f}% F1={im['f1']:6.2f}%"
            )

    out_path = RESULTS_DIR / f"rq3_comparison_{args.split}.json"
    out_path.write_text(json.dumps(summaries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved combined comparison JSON -> {out_path}")


if __name__ == "__main__":
    main()
