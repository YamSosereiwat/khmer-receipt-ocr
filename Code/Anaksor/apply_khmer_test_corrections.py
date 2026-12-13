
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Original bilingual Tesseract test predictions
INPUT = ROOT / "Predictions/Anaksor/Test/test_predictions.csv"

# Frozen Khmer correction dictionary
DICTIONARY = ROOT / "Code/Anaksor/khmer_corrections_frozen.json"

# Save corrected test predictions separately
OUTPUT = ROOT / "Predictions/Anaksor/Test/test_khmer_corrected_predictions.csv"


# Load frozen correction dictionary
with open(DICTIONARY, encoding="utf-8") as f:
    corrections = json.load(f)


# Load original test predictions
with open(INPUT, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))


total_corrections = 0
correction_counts = {word: 0 for word in corrections}


# Apply exact word-level corrections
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


# Save corrected test predictions
fieldnames = list(rows[0].keys())

if "correction_count" not in fieldnames:
    fieldnames.append("correction_count")

Path(OUTPUT).parent.mkdir(parents=True, exist_ok=True)
with open(OUTPUT, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)


# Display results
print("TEST KHMER NLP CORRECTION COMPLETED")
print("=" * 45)

print("Receipts processed:", len(rows))
print("Total corrections:", total_corrections)

print("\nCorrections by word:")

for wrong, count in correction_counts.items():
    if count > 0:
        print(f"{wrong} -> {corrections[wrong]}: {count}")

print("\nOutput:", OUTPUT)
