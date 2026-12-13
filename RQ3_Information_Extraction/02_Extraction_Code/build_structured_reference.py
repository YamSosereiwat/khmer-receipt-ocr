import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

BASE = ROOT / "RQ3_Information_Extraction" / "Dataset"

REFERENCE_FILE = (
    BASE / "Corrected_References" / "receipts_corrected.json"
)

CANDIDATE_FILE = (
    BASE / "Ground_Truth" / "numeric_row_candidates_all_100.json"
)

OUTPUT_FILE = (
    BASE / "Ground_Truth" / "structured_reference_candidates_all_100.json"
)


def convert_candidate(candidate, index):
    fields = candidate.get("fields", {})

    def get_text(label):
        field = fields.get(label)
        return field.get("text") if field else None

    source_annotations = []

    for field in fields.values():
        source_annotations.append({
            "annotation_record_id": field.get("annotation_record_id"),
            "source_annotation_id": field.get("source_annotation_id"),
            "label": field.get("label"),
            "text": field.get("text"),
            "coordinates": field.get("coordinates"),
        })

    return {
        "row_id": f"row_{index}",
        "candidate_row_id": candidate["candidate_row_id"],
        "row_type": "numeric_candidate",
        "text": None,
        "quantity": get_text("Quantity"),
        "unit_price": get_text("Unit Price"),
        "total_amount": get_text("Total Amount"),
        "source_annotations": source_annotations,
        "review_status": "needs_review",
    }


def main():
    references = json.loads(
        REFERENCE_FILE.read_text(encoding="utf-8")
    )

    candidates = json.loads(
        CANDIDATE_FILE.read_text(encoding="utf-8")
    )

    candidates_by_receipt = {
        record["receipt_id"]: record["candidate_rows"]
        for record in candidates
    }

    if {
        record["receipt_id"] for record in references
    } != set(candidates_by_receipt):
        raise ValueError("Receipt IDs do not match.")

    output = []

    for reference in references:
        rid = reference["receipt_id"]

        physical_rows = [
            convert_candidate(candidate, index)
            for index, candidate in enumerate(
                candidates_by_receipt[rid], start=1
            )
        ]

        items = []

        for index, item in enumerate(
            reference.get("items", []), start=1
        ):
            items.append({
                "item_id": f"item_{index}",
                "item_name": item.get("item_name"),
                "quantity": item.get("quantity"),
                "unit_price": item.get("unit_price"),
                "total_amount": item.get("total_amount"),
                "physical_row_ids": [],
            })

        record = {
            "receipt_id": rid,

            "receipt_info": {
                "merchant_name": reference.get("merchant_name"),
                "date_time": reference.get("date_time"),
                "subtotal": reference.get("subtotal"),
                "discount": reference.get("discount"),
                "tax": reference.get("tax"),
                "total_usd": reference.get("total_usd"),
                "total_khr": reference.get("total_khr"),
            },

            "physical_rows": physical_rows,

            "items": items,

            "relationships": [],
        }

        output.append(record)

    OUTPUT_FILE.write_text(
        json.dumps(output, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("Structured reference candidate generation completed.")
    print("Receipts:", len(output))
    print(
        "Numeric row candidates:",
        sum(len(r["physical_rows"]) for r in output)
    )
    print(
        "Logical items:",
        sum(len(r["items"]) for r in output)
    )
    print("Confirmed relationships: 0")
    print("Unverified row candidates remain needs_review.")
    print("Output:", OUTPUT_FILE)
    print("Original files unchanged.")


if __name__ == "__main__":
    main()
