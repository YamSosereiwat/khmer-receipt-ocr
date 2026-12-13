import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "Predictions/Anaksor/Validation/validation_predictions.csv"
DICTIONARY = ROOT / "Code/Anaksor/khmer_corrections.json"
KHMER_DICTIONARY = ROOT / "Code/Anaksor/khmer_corrections.json"
OUTPUT = ROOT / "Predictions/Anaksor/Validation/validation_khmer_corrected.csv"


with open(DICTIONARY, encoding="utf-8") as f:
    corrections = json.load(f)

with open(INPUT, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

if not rows:
    raise RuntimeError("No validation predictions found.")

total_corrections = 0
correction_counts = {word: 0 for word in corrections}

for row in rows:
    words = row["prediction"].split()
    corrected_words = []

    for word in words:
        if word in corrections:
            corrected_words.append(corrections[word])
            correction_counts[word] += 1
            total_corrections += 1
        else:
            corrected_words.append(word)

    row["prediction"] = " ".join(corrected_words)
    row["correction_count"] = sum(
        1 for word in words if word in corrections
    )

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

fieldnames = list(rows[0].keys())

if "correction_count" not in fieldnames:
    fieldnames.append("correction_count")

Path(OUTPUT).parent.mkdir(parents=True, exist_ok=True)
Path(OUTPUT).parent.mkdir(parents=True, exist_ok=True)
with open(OUTPUT, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print("Validation Khmer correction completed")
print("=" * 45)
print("Receipts processed:", len(rows))
print("Total corrections:", total_corrections)

print("\nCorrections by word:")
for wrong, count in correction_counts.items():
    if count > 0:
        print(f"{wrong} -> {corrections[wrong]}: {count}")

print("\nOutput:", OUTPUT)
