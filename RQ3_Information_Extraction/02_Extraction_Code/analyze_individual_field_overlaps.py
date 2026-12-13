
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

ANNOTATION_FILE = (
    ROOT
    / "RQ3_Information_Extraction"
    / "Dataset"
    / "Ground_Truth"
    / "annotation_records.json"
)

CANDIDATE_FILE = (
    ROOT
    / "RQ3_Information_Extraction"
    / "Dataset"
    / "Ground_Truth"
    / "numeric_row_candidates.json"
)

OUTPUT_FILE = (
    ROOT
    / "RQ3_Information_Extraction"
    / "Results"
    / "individual_field_overlap_report.csv"
)

TARGET_RECEIPTS = {
    "receipt_15",
    "receipt_20",
    "receipt_23",
    "receipt_24",
    "receipt_64",
    "receipt_76",
    "receipt_80",
    "receipt_98",
    "receipt_100",
}

NUMERIC_FIELDS = {
    "Quantity",
    "Unit Price",
    "Total Amount",
    "Subtotal",
}


def get_interval(annotation):
    coordinates = annotation.get("coordinates", {})

    top = coordinates.get("y")
    height = coordinates.get("height")

    if top is None or height is None:
        return None

    return float(top), float(top) + float(height)


def compare_intervals(name_annotation, numeric_annotation):
    name_interval = get_interval(name_annotation)
    numeric_interval = get_interval(numeric_annotation)

    if name_interval is None or numeric_interval is None:
        return None

    name_top, name_bottom = name_interval
    numeric_top, numeric_bottom = numeric_interval

    overlap = max(
        0.0,
        min(name_bottom, numeric_bottom)
        - max(name_top, numeric_top),
    )

    name_height = name_bottom - name_top
    numeric_height = numeric_bottom - numeric_top

    name_coverage = (
        overlap / name_height * 100
        if name_height > 0
        else 0
    )

    field_coverage = (
        overlap / numeric_height * 100
        if numeric_height > 0
        else 0
    )

    name_center = (name_top + name_bottom) / 2
    numeric_center = (numeric_top + numeric_bottom) / 2

    center_distance = abs(name_center - numeric_center)

    return {
        "overlap": overlap,
        "name_coverage": name_coverage,
        "field_coverage": field_coverage,
        "center_distance": center_distance,
    }


def main():
    with ANNOTATION_FILE.open("r", encoding="utf-8") as file:
        annotation_data = json.load(file)

    with CANDIDATE_FILE.open("r", encoding="utf-8") as file:
        candidate_data = json.load(file)

    annotations_by_receipt = {
        receipt["receipt_id"]: receipt.get("annotations", [])
        for receipt in annotation_data
    }

    candidates_by_receipt = {
        receipt["receipt_id"]: receipt.get("candidate_rows", [])
        for receipt in candidate_data
    }

    report_rows = []

    for receipt_id in sorted(
        TARGET_RECEIPTS,
        key=lambda value: int(value.split("_")[1]),
    ):
        annotations = annotations_by_receipt.get(receipt_id, [])
        candidates = candidates_by_receipt.get(receipt_id, [])

        name_annotations = [
            annotation
            for annotation in annotations
            if annotation.get("label") == "Item Name"
        ]

        numeric_annotations = []

        for candidate in candidates:
            candidate_id = candidate.get("candidate_row_id")

            for field_name, annotation in candidate.get(
                "fields", {}
            ).items():

                if field_name not in NUMERIC_FIELDS:
                    continue

                numeric_annotations.append({
                    "candidate_id": candidate_id,
                    "field_name": field_name,
                    "annotation": annotation,
                })

        print("\n" + "=" * 75)
        print(receipt_id)
        print("Item-name boxes:", len(name_annotations))
        print("Individual numeric fields:", len(numeric_annotations))

        for name_index, name in enumerate(name_annotations, start=1):
            name_text = name.get("text", "")
            name_id = name.get("annotation_record_id", "unknown")

            print("\nName box", name_index, "|", repr(name_text))
            print("Annotation ID:", name_id)

            comparisons = []

            for numeric in numeric_annotations:
                result = compare_intervals(
                    name,
                    numeric["annotation"],
                )

                if result is None:
                    continue

                row = {
                    "receipt_id": receipt_id,
                    "name_box": name_index,
                    "name_annotation_id": name_id,
                    "name_text": name_text,
                    "candidate_row_id": numeric["candidate_id"],
                    "numeric_field": numeric["field_name"],
                    "numeric_text": numeric["annotation"].get("text", ""),
                    "numeric_annotation_id": numeric["annotation"].get(
                        "annotation_record_id", ""
                    ),
                    "vertical_overlap_percent_of_name": round(
                        result["name_coverage"], 2
                    ),
                    "vertical_overlap_percent_of_field": round(
                        result["field_coverage"], 2
                    ),
                    "vertical_overlap_height": round(
                        result["overlap"], 4
                    ),
                    "center_distance": round(
                        result["center_distance"], 4
                    ),
                }

                comparisons.append(row)
                report_rows.append(row)

            overlapping = [
                row for row in comparisons
                if row["vertical_overlap_height"] > 0
            ]

            if overlapping:
                overlapping.sort(
                    key=lambda row: (
                        -row["vertical_overlap_percent_of_name"],
                        row["center_distance"],
                    )
                )

                print("Overlapping individual fields:")

                for row in overlapping:
                    print(
                        " ",
                        row["candidate_row_id"],
                        "|",
                        row["numeric_field"],
                        "| text:",
                        repr(row["numeric_text"]),
                        "| name coverage:",
                        str(row["vertical_overlap_percent_of_name"]) + "%",
                        "| field coverage:",
                        str(row["vertical_overlap_percent_of_field"]) + "%",
                        "| center distance:",
                        row["center_distance"],
                    )
            else:
                closest = sorted(
                    comparisons,
                    key=lambda row: row["center_distance"],
                )[:3]

                print("No vertical overlap.")
                print("Three closest individual fields:")

                for row in closest:
                    print(
                        " ",
                        row["candidate_row_id"],
                        "|",
                        row["numeric_field"],
                        "| text:",
                        repr(row["numeric_text"]),
                        "| center distance:",
                        row["center_distance"],
                    )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "receipt_id",
        "name_box",
        "name_annotation_id",
        "name_text",
        "candidate_row_id",
        "numeric_field",
        "numeric_text",
        "numeric_annotation_id",
        "vertical_overlap_percent_of_name",
        "vertical_overlap_percent_of_field",
        "vertical_overlap_height",
        "center_distance",
    ]

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(report_rows)

    print("\n" + "=" * 75)
    print("Individual field comparison completed.")
    print("Receipts analyzed:", len(TARGET_RECEIPTS))
    print("Name-to-field comparisons:", len(report_rows))
    print("CSV report:", OUTPUT_FILE)
    print("Original annotation and candidate files unchanged.")


if __name__ == "__main__":
    main()
