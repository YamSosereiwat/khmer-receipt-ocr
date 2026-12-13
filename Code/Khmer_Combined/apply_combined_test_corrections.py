
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Original bilingual Tesseract predictions
INPUT = ROOT / "RQ2_NLP/Baseline/baseline_predictions.csv"

# Frozen Khmer correction dictionary
KHMER_DICTIONARY = (
    ROOT / "RQ2_NLP/NLP_Combined/khmer_corrections_frozen.json"
)

# Combined output
OUTPUT = (
    ROOT / "RQ2_NLP/NLP_Combined/"
    "test_combined_corrected_predictions.csv"
)

# Same English rules used in the English-only experiment
ENGLISH_CORRECTIONS = {
    "numbe": "number",
    "anvoice": "invoice",
    "tota": "total",
    "involce": "invoice",
    "receiv": "received"
}


def correct_english(text):
    changes = []

    def replace_word(match):
        original = match.group(0)
        corrected = ENGLISH_CORRECTIONS.get(original.lower())

        if corrected is None:
            return original

        if original.isupper():
            corrected = corrected.upper()
        elif original.istitle():
            corrected = corrected.title()

        changes.append(f"{original} -> {corrected}")
        return corrected

    corrected_text = re.sub(r"[A-Za-z]+", replace_word, text)

    return corrected_text, changes


# Load frozen Khmer rules
with open(KHMER_DICTIONARY, encoding="utf-8") as f:
    khmer_corrections = json.load(f)


# Load original baseline predictions
with open(INPUT, encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fieldnames = list(reader.fieldnames)


total_english = 0
total_khmer = 0

for row in rows:

    original = row["prediction"]

    # Step 1: English corrections
    english_text, english_changes = correct_english(original)

    # Step 2: Khmer exact-word corrections
    words = english_text.split()
    corrected_words = []

    khmer_changes = []

    for word in words:
        if word in khmer_corrections:
            corrected_words.append(khmer_corrections[word])
            khmer_changes.append(
                f"{word} -> {khmer_corrections[word]}"
            )
        else:
            corrected_words.append(word)

    final_text = " ".join(corrected_words)

    row["prediction"] = final_text
    row["english_corrections"] = "; ".join(english_changes)
    row["khmer_corrections"] = "; ".join(khmer_changes)

    total_english += len(english_changes)
    total_khmer += len(khmer_changes)


# Save combined predictions separately
output_fields = fieldnames + [
    "english_corrections",
    "khmer_corrections"
]

with open(OUTPUT, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=output_fields)
    writer.writeheader()
    writer.writerows(rows)


print("COMBINED NLP CORRECTION COMPLETED")
print("=" * 45)
print("Receipts processed:", len(rows))
print("English corrections:", total_english)
print("Khmer corrections:", total_khmer)
print("Total corrections:", total_english + total_khmer)
print("\nOutput:", OUTPUT)

for row in rows:
    if row["english_corrections"] or row["khmer_corrections"]:
        print("\n", row["receipt"])

        if row["english_corrections"]:
            print("English:", row["english_corrections"])

        if row["khmer_corrections"]:
            print("Khmer:", row["khmer_corrections"])
