import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

INPUT = ROOT / "Predictions/Baseline/baseline_predictions.csv"
OUTPUT = ROOT / "Predictions/English/english_predictions.csv"

CORRECTIONS = {
    "numbe": "number",
    "anvoice": "invoice",
    "tota": "total",
    "involce": "invoice",
    "receiv": "received"
}

def correct_english(text):
    corrections_made = []

    def replace_word(match):
        original = match.group(0)
        corrected = CORRECTIONS.get(original.lower())

        if corrected is None:
            return original

        if original.isupper():
            corrected = corrected.upper()
        elif original.istitle():
            corrected = corrected.title()

        corrections_made.append(f"{original} -> {corrected}")
        return corrected

    corrected_text = re.sub(r"[A-Za-z]+", replace_word, text)
    return corrected_text, corrections_made

with open(INPUT, encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fieldnames = reader.fieldnames

correction_count = 0

for row in rows:
    corrected, changes = correct_english(row["prediction"])
    row["prediction"] = corrected
    row["corrections"] = "; ".join(changes)
    correction_count += len(changes)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=fieldnames + ["corrections"]
    )
    writer.writeheader()
    writer.writerows(rows)

print("Receipts processed:", len(rows))
print("English corrections applied:", correction_count)
print("Output:", OUTPUT)

for row in rows:
    if row["corrections"]:
        print(f'{row["receipt"]}: {row["corrections"]}')
