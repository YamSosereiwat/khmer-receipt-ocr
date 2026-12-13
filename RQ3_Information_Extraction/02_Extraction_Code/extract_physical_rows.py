
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = ROOT / "Annotation" / "RECEIPTS.json"

OUTPUT_FILE = (
    ROOT
    / "RQ3_Information_Extraction"
    / "Dataset"
    / "Ground_Truth"
    / "physical_annotation_records.json"
)


def extract_receipt_annotations(receipt):
    receipt_id = "receipt_" + str(receipt.get("id"))

    records = []

    for annotation in receipt.get("annotations", []):
        for result in annotation.get("result", []):

            value = result.get("value", {})
            labels = value.get("rectanglelabels", [])

            if not labels:
                continue

            meta = result.get("meta", {})
            text_values = meta.get("text", [])

            # Preserve each annotated box independently.
            for label_index, label in enumerate(labels):

                record = {
                    "annotation_record_id": (
                        str(result.get("id", "unknown"))
                        + "_"
                        + str(label_index + 1)
                    ),
                    "source_annotation_id": result.get("id"),
                    "label": label,
                    "text": (
                        str(text_values[0]).strip()
                        if text_values
                        else ""
                    ),
                    "coordinates": {
                        "x": value.get("x"),
                        "y": value.get("y"),
                        "width": value.get("width"),
                        "height": value.get("height"),
                    },
                }

                records.append(record)

    return {
        "receipt_id": receipt_id,
        "physical_rows": records,
    }


def main():
    with INPUT_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    extracted_receipts = []

    total_records = 0
    blank_text_records = 0

    for receipt in data:
        extracted = extract_receipt_annotations(receipt)

        extracted_receipts.append(extracted)

        total_records += len(extracted["physical_rows"])

        blank_text_records += sum(
            1
            for record in extracted["physical_rows"]
            if record["text"] == ""
        )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            extracted_receipts,
            file,
            ensure_ascii=False,
            indent=2,
        )

    print("Physical annotation extraction completed.")
    print("Receipts processed:", len(extracted_receipts))
    print("Annotation records:", total_records)
    print("Records with blank text:", blank_text_records)
    print("Output:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
