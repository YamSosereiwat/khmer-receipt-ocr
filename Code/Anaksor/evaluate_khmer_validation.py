import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORRECTED = ROOT / "Predictions/Anaksor/Validation/validation_khmer_corrected.csv"
OUTPUT = ROOT / "Metrics/Anaksor/val_khmer_metrics.txt"
ORIGINAL = ROOT / "Predictions/Anaksor/Validation/validation_predictions.csv"
INPUT = ROOT / "Predictions/Anaksor/Validation/validation_khmer_corrected.csv"


def normalize(text):
    return " ".join(text.split())

def edit_distance(reference, prediction):
    previous = list(range(len(prediction) + 1))

    for i, ref_char in enumerate(reference, start=1):
        current = [i]

        for j, pred_char in enumerate(prediction, start=1):
            cost = 0 if ref_char == pred_char else 1
            current.append(min(
                current[-1] + 1,
                previous[j] + 1,
                previous[j - 1] + cost
            ))

        previous = current

    return previous[-1]

def evaluate(path):
    total_errors = 0
    total_chars = 0
    total_word_errors = 0
    total_words = 0

    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    for row in rows:
        truth = normalize(row["ground_truth"])
        prediction = normalize(row["prediction"])

        total_errors += edit_distance(truth, prediction)
        total_chars += len(truth)

        truth_words = truth.split()
        prediction_words = prediction.split()

        total_word_errors += edit_distance(
            truth_words, prediction_words
        )
        total_words += len(truth_words)

    cer = total_errors / total_chars if total_chars else 0
    wer = total_word_errors / total_words if total_words else 0

    return len(rows), cer, wer

original_count, original_cer, original_wer = evaluate(ORIGINAL)
corrected_count, corrected_cer, corrected_wer = evaluate(CORRECTED)

if original_count != corrected_count:
    raise RuntimeError("Original and corrected receipt counts do not match.")

metrics = (
    "KHMER NLP VALIDATION EVALUATION\n"
    + "=" * 45 + "\n"
    + f"Validation receipts: {original_count}\n\n"
    + f"Original CER:  {original_cer:.4f} ({original_cer*100:.2f}%)\n"
    + f"Corrected CER: {corrected_cer:.4f} ({corrected_cer*100:.2f}%)\n\n"
    + f"Original WER:  {original_wer:.4f} ({original_wer*100:.2f}%)\n"
    + f"Corrected WER: {corrected_wer:.4f} ({corrected_wer*100:.2f}%)\n\n"
    + f"CER improvement: {(original_cer-corrected_cer)*100:.2f} percentage points\n"
    + f"WER improvement: {(original_wer-corrected_wer)*100:.2f} percentage points\n"
)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(metrics, encoding="utf-8")

print(metrics)
print("Metrics saved:", OUTPUT)
