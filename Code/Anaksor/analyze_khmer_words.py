
import csv
import re
from pathlib import Path
from difflib import SequenceMatcher

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "Predictions/Anaksor/Validation/validation_predictions.csv"

KHMER = re.compile(r"[\u1780-\u17FF]")

with open(INPUT, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

print("KHMER WORD ERROR CONTEXT")
print("=" * 65)

for row in rows:
    truth_words = [
        word for word in row["ground_truth"].split()
        if KHMER.search(word)
    ]

    predicted_words = [
        word for word in row["prediction"].split()
        if KHMER.search(word)
    ]

    matcher = SequenceMatcher(
        None, truth_words, predicted_words, autojunk=False
    )

    for operation, i1, i2, j1, j2 in matcher.get_opcodes():

        if operation != "replace":
            continue

        gt_group = truth_words[i1:i2]
        pred_group = predicted_words[j1:j2]

        print(f"\nReceipt: {row['receipt']}")
        print("Ground truth:", " ".join(gt_group))
        print("OCR output:  ", " ".join(pred_group))
        print("GT context:  ", " ".join(
            truth_words[max(0, i1-3):min(len(truth_words), i2+3)]
        ))
        print("OCR context: ", " ".join(
            predicted_words[max(0, j1-3):min(len(predicted_words), j2+3)]
        ))
