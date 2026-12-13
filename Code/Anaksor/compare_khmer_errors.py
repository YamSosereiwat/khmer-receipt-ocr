
import csv
import re
from pathlib import Path
from collections import Counter
from difflib import SequenceMatcher

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "Predictions/Anaksor/Test/test_predictions.csv"

KHMER_PATTERN = re.compile(r"[\u1780-\u17FF]+")

substitutions = Counter()
missing_chars = Counter()
extra_chars = Counter()
skipped = []

with open(INPUT, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

for row in rows:
    truth = "".join(KHMER_PATTERN.findall(row["ground_truth"]))
    prediction = "".join(KHMER_PATTERN.findall(row["prediction"]))

    if not truth or not prediction:
        skipped.append(row["receipt"])
        continue

    matcher = SequenceMatcher(None, truth, prediction, autojunk=False)

    for operation, i1, i2, j1, j2 in matcher.get_opcodes():

        if operation == "replace":
            for a, b in zip(truth[i1:i2], prediction[j1:j2]):
                substitutions[(a, b)] += 1

            if i2 - i1 > j2 - j1:
                missing_chars.update(truth[i1 + (j2-j1):i2])

            elif j2 - j1 > i2 - i1:
                extra_chars.update(prediction[j1 + (i2-i1):j2])

        elif operation == "delete":
            missing_chars.update(truth[i1:i2])

        elif operation == "insert":
            extra_chars.update(prediction[j1:j2])

print("COMMON CHARACTER SUBSTITUTIONS")
for (a, b), count in substitutions.most_common(20):
    print(f"{a} -> {b}: {count}")

print("\nCOMMON MISSING CHARACTERS")
for char, count in missing_chars.most_common(20):
    print(f"{char}: {count}")

print("\nCOMMON EXTRA CHARACTERS")
for char, count in extra_chars.most_common(20):
    print(f"{char}: {count}")

print("\nSKIPPED RECEIPTS:", skipped)
print("\nAnalysis completed.")

