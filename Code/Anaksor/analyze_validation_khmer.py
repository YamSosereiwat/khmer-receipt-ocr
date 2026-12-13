
import csv
import re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "Predictions/Anaksor/Validation/validation_predictions.csv"

KHMER = re.compile(r"[\u1780-\u17FF]+")

substitutions = Counter()
missing = Counter()
extra = Counter()

total_gt = 0
total_pred = 0
skipped = []

with open(INPUT, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

print("VALIDATION KHMER ERROR ANALYSIS")
print("=" * 55)

for row in rows:
    receipt = row["receipt"]

    truth = "".join(KHMER.findall(row["ground_truth"]))
    prediction = "".join(KHMER.findall(row["prediction"]))

    total_gt += len(truth)
    total_pred += len(prediction)

    print(f"\n{receipt}")
    print("Ground truth:", " ".join(KHMER.findall(row["ground_truth"])))
    print("Prediction:  ", " ".join(KHMER.findall(row["prediction"])))

    if not truth or not prediction:
        skipped.append(receipt)
        continue

    matcher = SequenceMatcher(
        None, truth, prediction, autojunk=False
    )

    for operation, i1, i2, j1, j2 in matcher.get_opcodes():

        if operation == "replace":
            a = truth[i1:i2]
            b = prediction[j1:j2]

            for x, y in zip(a, b):
                substitutions[(x, y)] += 1

            if len(a) > len(b):
                missing.update(a[len(b):])
            elif len(b) > len(a):
                extra.update(b[len(a):])

        elif operation == "delete":
            missing.update(truth[i1:i2])

        elif operation == "insert":
            extra.update(prediction[j1:j2])

print("\n" + "=" * 55)
print("COMMON CHARACTER SUBSTITUTIONS")

for (a, b), count in substitutions.most_common(20):
    print(f"{a} -> {b}: {count}")

print("\nCOMMON MISSING CHARACTERS")

for char, count in missing.most_common(20):
    print(f"{char}: {count}")

print("\nCOMMON EXTRA CHARACTERS")

for char, count in extra.most_common(20):
    print(f"{char}: {count}")

print("\nTotal GT Khmer characters:", total_gt)
print("Total predicted Khmer characters:", total_pred)
print("Receipts skipped:", skipped)
