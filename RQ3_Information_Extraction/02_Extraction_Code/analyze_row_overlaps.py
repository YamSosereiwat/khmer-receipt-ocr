
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT / "RQ3_Information_Extraction"
    / "Dataset" / "Ground_Truth"
    / "annotation_records.json"
)

TARGET_RECEIPTS = {
    "receipt_15", "receipt_20", "receipt_23",
    "receipt_24", "receipt_64", "receipt_76",
    "receipt_80", "receipt_98", "receipt_100",
}

NUMERIC_LABELS = {
    "Quantity",
    "Unit Price",
    "Total Amount",
    "Subtotal",
}


def vertical_overlap(a, b):
    a_top = a["coordinates"]["y"]
    a_bottom = a_top + a["coordinates"]["height"]

    b_top = b["coordinates"]["y"]
    b_bottom = b_top + b["coordinates"]["height"]

    overlap = max(
        0,
        min(a_bottom, b_bottom) - max(a_top, b_top)
    )

    return overlap


def overlap_ratio(a, b):
    overlap = vertical_overlap(a, b)

    if overlap == 0:
        return 0

    a_height = a["coordinates"]["height"]
    b_height = b["coordinates"]["height"]

    return overlap / min(a_height, b_height)


def main():
    with INPUT_FILE.open("r", encoding="utf-8") as file:
        receipts = json.load(file)

    for receipt in receipts:
        receipt_id = receipt["receipt_id"]

        if receipt_id not in TARGET_RECEIPTS:
            continue

        records = [
            record
            for record in receipt["annotations"]
            if record["label"] in NUMERIC_LABELS
        ]

        print("\n" + "=" * 75)
        print(receipt_id)

        for record in records:
            matches = []

            for other in records:
                if record is other:
                    continue

                if record["label"] == other["label"]:
                    continue

                ratio = overlap_ratio(record, other)

                if ratio > 0:
                    matches.append((ratio, other))

            matches.sort(key=lambda x: x[0], reverse=True)

            print(
                "\n",
                record["label"],
                "| Text:", repr(record["text"]),
                "| Y:", round(record["coordinates"]["y"], 2)
            )

            for ratio, other in matches[:3]:
                print(
                    "  Candidate:",
                    other["label"],
                    "| Text:", repr(other["text"]),
                    "| Overlap:", round(ratio * 100, 1), "%"
                )


if __name__ == "__main__":
    main()
