import argparse
import csv
import json
import re
from pathlib import Path

import extract_receipt_fields_v4 as v4
import extract_item_candidates_v2 as v2
import evaluate_item_candidates_v2 as eval_v2

ROOT = Path(__file__).resolve().parents[2]
RQ3_DIR = ROOT / "RQ3_Information_Extraction"
GT_DIR = RQ3_DIR / "01_Dataset" / "Ground_Truth"

TEST_IDS = {
    "receipt_3", "receipt_11", "receipt_18", "receipt_22",
    "receipt_28", "receipt_30", "receipt_38", "receipt_41",
    "receipt_62", "receipt_68", "receipt_74", "receipt_86",
    "receipt_95", "receipt_99",
}

RECEIPT_FIELDS = [
    "merchant_name",
    "date_time",
    "subtotal",
    "discount",
    "tax",
    "total_usd",
    "total_khr",
]


def load_ground_truth_receipts(split_ids):
    candidates = [
        GT_DIR / "enriched_receipts_all_100.json",
        GT_DIR / "receipts_corrected.json",
        GT_DIR / "receipts.json",
        GT_DIR / "development_references86.json",
    ]
    for path in candidates:
        if not path.exists():
            continue
        raw = json.loads(path.read_text(encoding="utf-8"))
        by_id = {}
        for rec in raw:
            rid = rec.get("receipt_id")
            if not rid:
                continue
            info = rec.get("receipt_info") if isinstance(rec.get("receipt_info"), dict) else rec
            by_id[rid] = {f: info.get(f) for f in RECEIPT_FIELDS}
        if split_ids.issubset(by_id.keys()):
            return by_id, path.name
    return None, None


def normalize_field_value(field, value):
    if value is None:
        return None
    s = str(value).strip()
    if not s or s.lower() == "null":
        return None
    if field in {"subtotal", "discount", "tax", "total_usd", "total_khr"}:
        s = re.sub(r"[$៛,\s]", "", s)
        try:
            num = float(s)
            return f"{num:.2f}" if field != "total_khr" else str(int(round(num)))
        except ValueError:
            return s.lower()
    return re.sub(r"\s+", " ", s).lower()


def evaluate_receipt_fields(pred_records, gt_by_id, split_ids):
    metrics = {}
    for field in RECEIPT_FIELDS:
        tp = fp = fn = 0
        for rid in sorted(split_ids, key=lambda x: int(x.split("_")[1])):
            pred_val = normalize_field_value(field, pred_records[rid].get(field))
            gt_val = normalize_field_value(field, gt_by_id[rid].get(field))
            if pred_val is None and gt_val is None:
                continue
            elif pred_val is not None and gt_val is not None and pred_val == gt_val:
                tp += 1
            elif pred_val is not None and gt_val is None:
                fp += 1
            elif pred_val is None and gt_val is not None:
                fn += 1
            else:
                fp += 1
                fn += 1
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        metrics[field] = {
            "TP": tp,
            "FP": fp,
            "FN": fn,
            "precision": round(prec * 100, 2),
            "recall": round(rec * 100, 2),
            "f1": round(f1 * 100, 2),
        }
    return metrics


def load_item_references(split_ids):
    phys_file = GT_DIR / "physical_annotation_records.json"
    records = json.loads(phys_file.read_text(encoding="utf-8"))
    refs = {}
    for receipt in records:
        rid = receipt["receipt_id"]
        if rid not in split_ids:
            continue
        names = []
        for row in receipt.get("physical_rows", []):
            if row.get("label") == "Item Name":
                text = row.get("text", "").strip()
                if text:
                    names.append({
                        "text": text,
                        "annotation_id": row.get("annotation_record_id"),
                    })
        refs[rid] = names
    return refs


def evaluate_items(pred_by_id, split_ids, out_dir, prefix):
    references = load_item_references(split_ids)
    summaries = []
    for threshold in eval_v2.THRESHOLDS:
        total_tp = total_fp = total_fn = 0
        rows = []
        for rid, ref_items in references.items():
            cand_items = pred_by_id.get(rid, [])
            matches = eval_v2.match_receipt(ref_items, cand_items, threshold)
            tp = len(matches)
            fp = len(cand_items) - tp
            fn = len(ref_items) - tp
            total_tp += tp
            total_fp += fp
            total_fn += fn

            matched_refs = {m["reference"]["annotation_id"] for m in matches}
            matched_cands = {m["candidate"]["candidate_id"] for m in matches}

            for m in matches:
                rows.append({
                    "receipt_id": rid,
                    "reference_item_name": m["reference"]["text"],
                    "candidate_id": m["candidate"]["candidate_id"],
                    "candidate_text": m["candidate"]["candidate_text"],
                    "similarity": m["similarity"],
                    "status": "matched",
                })
            for ref in ref_items:
                if ref["annotation_id"] not in matched_refs:
                    rows.append({
                        "receipt_id": rid,
                        "reference_item_name": ref["text"],
                        "candidate_id": "",
                        "candidate_text": "",
                        "similarity": "",
                        "status": "missed_reference",
                    })
            for cand in cand_items:
                if cand["candidate_id"] not in matched_cands:
                    rows.append({
                        "receipt_id": rid,
                        "reference_item_name": "",
                        "candidate_id": cand["candidate_id"],
                        "candidate_text": cand["candidate_text"],
                        "similarity": "",
                        "status": "unmatched_candidate",
                    })

        prec = total_tp / (total_tp + total_fp) if (total_tp + total_fp) else 0.0
        rec = total_tp / (total_tp + total_fn) if (total_tp + total_fn) else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        summaries.append({
            "threshold": threshold,
            "TP": total_tp,
            "FP": total_fp,
            "FN": total_fn,
            "precision": round(prec * 100, 2),
            "recall": round(rec * 100, 2),
            "f1": round(f1 * 100, 2),
        })

        csv_path = out_dir / f"{prefix}_item_matches_v2_{int(threshold * 100)}.csv"
        with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "receipt_id",
                    "reference_item_name",
                    "candidate_id",
                    "candidate_text",
                    "similarity",
                    "status",
                ],
            )
            writer.writeheader()
            writer.writerows(rows)
    return summaries


def validate_outputs(v4_records, v2_records, expected_ids):
    errors = []
    v4_ids = [r.get("receipt_id") for r in v4_records]
    v2_ids = [r.get("receipt_id") for r in v2_records]
    if set(v4_ids) != expected_ids or len(v4_ids) != len(expected_ids):
        errors.append(f"V4 receipt_id mismatch: got {len(v4_ids)}, expected {len(expected_ids)}")
    if set(v2_ids) != expected_ids or len(v2_ids) != len(expected_ids):
        errors.append(f"V2 receipt_id mismatch: got {len(v2_ids)}, expected {len(expected_ids)}")
    required_v4 = {"receipt_id", *RECEIPT_FIELDS, "item_candidates", "source", "extraction_method"}
    for r in v4_records:
        missing = required_v4 - set(r.keys())
        if missing:
            errors.append(f"{r.get('receipt_id')} missing V4 keys: {sorted(missing)}")
    for r in v2_records:
        for cand in r.get("item_candidates", []):
            if cand.get("review_status") != "needs_review":
                errors.append(f"{r.get('receipt_id')} {cand.get('candidate_id')} missing needs_review")
    return {
        "valid": len(errors) == 0,
        "receipt_count": len(v4_records),
        "errors": errors,
    }


def main():
    parser = argparse.ArgumentParser(description="Run RQ3 V4+V2 extraction and evaluation.")
    parser.add_argument("--model", required=True, help="Model name")
    parser.add_argument("--split", choices=["dev", "test"], required=True, help="Dataset split: dev (86) or test (14)")
    parser.add_argument("--input", required=True, help="Path to OCR layout JSON file")
    parser.add_argument("--eval-test", action="store_true", help="Allow evaluation against sealed test ground truth")
    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    ocr_records = json.loads(input_path.read_text(encoding="utf-8"))

    all_ids = {
        r["receipt_id"]
        for r in json.loads((GT_DIR / "physical_annotation_records.json").read_text(encoding="utf-8"))
        if r.get("receipt_id")
    }
    expected_ids = TEST_IDS if args.split == "test" else (all_ids - TEST_IDS)

    out_dir = RQ3_DIR / "Results" / args.model
    out_dir.mkdir(parents=True, exist_ok=True)
    prefix = "development" if args.split == "dev" else "test"

    v4_results = []
    v2_results = []
    for rec in ocr_records:
        rid = rec["receipt_id"]
        if rid not in expected_ids:
            continue
        text = rec.get("ocr_text", "")
        engine = rec.get("ocr_engine", args.model)
        v4_results.append({
            "receipt_id": rid,
            **v4.extract_fields(text),
            "item_candidates": v4.extract_item_candidates(text),
            "source": engine,
            "extraction_method": "rule_based_v4",
            "original_ocr_text": text,
        })
        v2_results.append({
            "receipt_id": rid,
            "source": engine,
            "extraction_method": "item_line_grouping_v2",
            "item_candidates": v2.extract_candidates(text),
        })

    v4_out = out_dir / f"{prefix}_predictions_v4.json"
    v2_out = out_dir / f"{prefix}_item_candidates_v2.json"
    v4_out.write_text(json.dumps(v4_results, ensure_ascii=False, indent=2), encoding="utf-8")
    v2_out.write_text(json.dumps(v2_results, ensure_ascii=False, indent=2), encoding="utf-8")

    validation = validate_outputs(v4_results, v2_results, expected_ids)
    val_out = out_dir / f"{prefix}_json_validation.json"
    val_out.write_text(json.dumps(validation, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{args.model} | {args.split}] Validation passed: {validation['valid']} ({validation['receipt_count']} receipts)")

    if args.split == "test" and not args.eval_test:
        print("Test extraction saved. Pass --eval-test only after pipeline is frozen to run test evaluation.")
        return

    v4_by_id = {r["receipt_id"]: r for r in v4_results}
    v2_by_id = {r["receipt_id"]: r["item_candidates"] for r in v2_results}

    gt_by_id, gt_source = load_ground_truth_receipts(expected_ids)
    field_metrics = evaluate_receipt_fields(v4_by_id, gt_by_id, expected_ids) if gt_by_id else None
    item_metrics = evaluate_items(v2_by_id, expected_ids, out_dir, prefix)

    eval_summary = {
        "model": args.model,
        "split": args.split,
        "ground_truth_source": gt_source,
        "receipt_field_metrics": field_metrics,
        "item_candidate_metrics": item_metrics,
    }
    eval_out = out_dir / f"{prefix}_evaluation_summary.json"
    eval_out.write_text(json.dumps(eval_summary, ensure_ascii=False, indent=2), encoding="utf-8")

    if field_metrics:
        print(f"\n--- Receipt-Level Field Metrics (GT: {gt_source}) ---")
        for f_name, m in field_metrics.items():
            print(f"{f_name:15s} | TP={m['TP']:2d} FP={m['FP']:2d} FN={m['FN']:2d} | P={m['precision']:6.2f}% R={m['recall']:6.2f}% F1={m['f1']:6.2f}%")
    else:
        print("\n--- Receipt-Level Field Metrics: Skipped (no GT file covering all split IDs) ---")

    print("\n--- Item Candidate Metrics ---")
    for m in item_metrics:
        print(f"Threshold {m['threshold']:.2f} | TP={m['TP']:3d} FP={m['FP']:3d} FN={m['FN']:3d} | P={m['precision']:6.2f}% R={m['recall']:6.2f}% F1={m['f1']:6.2f}%")


if __name__ == "__main__":
    main()
