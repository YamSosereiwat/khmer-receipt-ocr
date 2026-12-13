
import csv
import re
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]

INPUT = ROOT / "Predictions/Anaksor/Test/test_predictions.csv"

KHMER_PATTERN = re.compile(r"[\u1780-\u17FF]+")

with open(INPUT, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

ground_truth_words = Counter()
prediction_words = Counter()

print("KHMER TEXT ANALYSIS")
print("=" * 50)

for row in rows:
    receipt = row["receipt"]
    truth = row["ground_truth"]
    prediction = row["prediction"]

    gt_words = KHMER_PATTERN.findall(truth)
    pred_words = KHMER_PATTERN.findall(prediction)

    ground_truth_words.update(gt_words)
    prediction_words.update(pred_words)

    print(f"\n{receipt}")
    print("Ground-truth Khmer:", " ".join(gt_words))
    print("Predicted Khmer:   ", " ".join(pred_words))

print("\n" + "=" * 50)
print("MOST COMMON KHMER GROUND-TRUTH WORDS")

for word, count in ground_truth_words.most_common(30):
    print(f"{word}: {count}")

print("\nMOST COMMON KHMER PREDICTED WORDS")

for word, count in prediction_words.most_common(30):
    print(f"{word}: {count}")

print("\nTotal Khmer ground-truth tokens:", sum(ground_truth_words.values()))
print("Total Khmer predicted tokens:", sum(prediction_words.values()))
