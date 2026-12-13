
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

INPUT = ROOT / "RQ2_NLP/NLP_Combined/test_combined_corrected_predictions.csv"
OUTPUT = ROOT / "RQ2_NLP/NLP_Combined/combined_test_metrics.txt"


def normalize(text):
    return " ".join(text.split())


def edit_distance(a, b):
    previous = list(range(len(b) + 1))

    for i, x in enumerate(a, 1):
        current = [i]

        for j, y in enumerate(b, 1):
            current.append(min(
                current[-1] + 1,
                previous[j] + 1,
                previous[j - 1] + (x != y)
            ))

        previous = current

    return previous[-1]


total_char_errors = 0
total_chars = 0
total_word_errors = 0
total_words = 0

with open(INPUT, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

for row in rows:
    truth = normalize(row["ground_truth"])
    prediction = normalize(row["prediction"])

    total_char_errors += edit_distance(truth, prediction)
    total_chars += len(truth)

    total_word_errors += edit_distance(
        truth.split(),
        prediction.split()
    )
    total_words += len(truth.split())

cer = total_char_errors / total_chars if total_chars else 0
wer = total_word_errors / total_words if total_words else 0

metrics = (
    f"Test receipts: {len(rows)}\n"
    f"Combined NLP CER: {cer:.4f} ({cer * 100:.2f}%)\n"
    f"Combined NLP WER: {wer:.4f} ({wer * 100:.2f}%)\n"
)

OUTPUT.write_text(metrics, encoding="utf-8")

print(metrics)
print("Metrics saved:", OUTPUT)
