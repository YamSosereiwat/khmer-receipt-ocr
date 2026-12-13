import json
import re
import csv
from pathlib import Path
from difflib import SequenceMatcher
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[2]

REFERENCE_FILE = (
    ROOT / "RQ3_Information_Extraction"
    / "Dataset/Ground_Truth/physical_annotation_records.json"
)

PREDICTION_FILE = (
    ROOT / "RQ3_Information_Extraction"
    / "Results/Rule_Based/development_item_candidates_v2.json"
)

OUTPUT_DIR = (
    ROOT / "RQ3_Information_Extraction"
    / "Results/Rule_Based"
)

TEST_IDS = {
    "receipt_3", "receipt_11", "receipt_18", "receipt_22",
    "receipt_28", "receipt_30", "receipt_38", "receipt_41",
    "receipt_62", "receipt_68", "receipt_74", "receipt_86",
    "receipt_95", "receipt_99"
}

THRESHOLDS = [0.75, 0.85, 0.90]


def normalize(text):
    """Normalize text for approximate comparison."""
    text = str(text or "").lower()
    text = re.sub(r"\s+", "", text)
    text = re.sub(r"[^\w\u1780-\u17FF]", "", text)
    return text


def similarity(reference, candidate):
    a = normalize(reference)
    b = normalize(candidate)

    if not a or not b:
        return 0.0

    return SequenceMatcher(None, a, b).ratio()


def candidate_text(candidate):
    parts = []

    for line in candidate.get("item_text_lines", []):
        parts.append(line.get("text", ""))

    # Include the complete grouped text as another comparison option.
    parts.append(candidate.get("candidate_text", ""))

    return parts


def load_development_references():
    records = json.loads(
        REFERENCE_FILE.read_text(encoding="utf-8")
    )

    result = {}

    for receipt in records:
        receipt_id = receipt["receipt_id"]

        if receipt_id in TEST_IDS:
            continue

        names = []

        for row in receipt.get("physical_rows", []):
            if row.get("label") == "Item Name":
                text = row.get("text", "").strip()

                if text:
                    names.append({
                        "text": text,
                        "annotation_id": row.get(
                            "annotation_record_id"
                        )
                    })

        result[receipt_id] = names

    return result


def load_predictions():
    records = json.loads(
        PREDICTION_FILE.read_text(encoding="utf-8")
    )

    return {
        receipt["receipt_id"]: receipt.get(
            "item_candidates", []
        )
        for receipt in records
        if receipt["receipt_id"] not in TEST_IDS
    }


def match_receipt(references, candidates, threshold):
    edges = []

    for ref_index, reference in enumerate(references):
        for candidate_index, candidate in enumerate(candidates):

            scores = [
                similarity(reference["text"], text)
                for text in candidate_text(candidate)
            ]

            score = max(scores, default=0.0)

            if score >= threshold:
                edges.append((
                    score,
                    ref_index,
                    candidate_index
                ))

    # Highest similarity first; each reference and candidate
    # can be matched only once.
    edges.sort(reverse=True)

    used_references = set()
    used_candidates = set()
    matches = []

    for score, ref_index, candidate_index in edges:
        if (
            ref_index in used_references
            or candidate_index in used_candidates
        ):
            continue

        used_references.add(ref_index)
        used_candidates.add(candidate_index)

        matches.append({
            "reference": references[ref_index],
            "candidate": candidates[candidate_index],
            "similarity": round(score, 4)
        })

    return matches


def main():
    references = load_development_references()
    predictions = load_predictions()

    total_references = sum(
        len(items) for items in references.values()
    )

    total_candidates = sum(
        len(items) for items in predictions.values()
    )

    print("\nITEM NAME CANDIDATE EVALUATION")
    print("=" * 55)
    print("Development receipts:", len(references))
    print("Reference item-name annotations:", total_references)
    print("Predicted candidate groups:", total_candidates)

    all_reports = []

    for threshold in THRESHOLDS:
        total_tp = 0
        total_fp = 0
        total_fn = 0
        match_records = []

        for receipt_id, receipt_references in references.items():
            receipt_candidates = predictions.get(
                receipt_id, []
            )

            matches = match_receipt(
                receipt_references,
                receipt_candidates,
                threshold
            )

            tp = len(matches)
            fp = len(receipt_candidates) - tp
            fn = len(receipt_references) - tp

            total_tp += tp
            total_fp += fp
            total_fn += fn

            for match in matches:
                match_records.append({
                    "receipt_id": receipt_id,
                    "reference_item_name":
                        match["reference"]["text"],
                    "candidate_id":
                        match["candidate"]["candidate_id"],
                    "candidate_text":
                        match["candidate"]["candidate_text"],
                    "similarity":
                        match["similarity"],
                    "status": "matched"
                })

            matched_reference_ids = {
                match["reference"]["annotation_id"]
                for match in matches
            }

            matched_candidate_ids = {
                match["candidate"]["candidate_id"]
                for match in matches
            }

            for reference in receipt_references:
                if reference["annotation_id"] not in matched_reference_ids:
                    match_records.append({
                        "receipt_id": receipt_id,
                        "reference_item_name": reference["text"],
                        "candidate_id": "",
                        "candidate_text": "",
                        "similarity": "",
                        "status": "missed_reference"
                    })

            for candidate in receipt_candidates:
                if candidate["candidate_id"] not in matched_candidate_ids:
                    match_records.append({
                        "receipt_id": receipt_id,
                        "reference_item_name": "",
                        "candidate_id": candidate["candidate_id"],
                        "candidate_text": candidate["candidate_text"],
                        "similarity": "",
                        "status": "unmatched_candidate"
                    })

        precision = (
            total_tp / (total_tp + total_fp)
            if total_tp + total_fp else 0
        )

        recall = (
            total_tp / (total_tp + total_fn)
            if total_tp + total_fn else 0
        )

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0
        )

        print(f"\nSIMILARITY THRESHOLD: {threshold:.2f}")
        print("-" * 45)
        print(f"Matched (TP): {total_tp}")
        print(f"Unmatched candidates (FP): {total_fp}")
        print(f"Missed references (FN): {total_fn}")
        print(f"Precision: {precision * 100:.2f}%")
        print(f"Recall:    {recall * 100:.2f}%")
        print(f"F1-score:  {f1 * 100:.2f}%")

        all_reports.append({
            "threshold": threshold,
            "TP": total_tp,
            "FP": total_fp,
            "FN": total_fn,
            "precision": round(precision * 100, 2),
            "recall": round(recall * 100, 2),
            "f1": round(f1 * 100, 2)
        })

        csv_file = OUTPUT_DIR / (
            f"item_name_matches_v2_{int(threshold * 100)}.csv"
        )

        with csv_file.open(
            "w", newline="", encoding="utf-8-sig"
        ) as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "receipt_id",
                    "reference_item_name",
                    "candidate_id",
                    "candidate_text",
                    "similarity",
                    "status"
                ]
            )
            writer.writeheader()
            writer.writerows(match_records)

        print("Detailed matches saved:", csv_file.name)

    report_file = OUTPUT_DIR / "item_name_evaluation_v2_summary.json"

    report_file.write_text(
        json.dumps(all_reports, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("\nSummary saved to:", report_file)


if __name__ == "__main__":
    main()

