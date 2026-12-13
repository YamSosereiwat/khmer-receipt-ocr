import argparse
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DEFAULT_INPUT_FILE = (
    ROOT
    / "RQ3_Information_Extraction"
    / "Dataset"
    / "OCR_Predictions"
    / "bilingual_development86_layout.json"
)

DEFAULT_OUTPUT_FILE = (
    ROOT
    / "RQ3_Information_Extraction"
    / "Results"
    / "Rule_Based"
    / "development_item_candidates_v2.json"
)

TEST_IDS = {
    "receipt_3", "receipt_11", "receipt_18", "receipt_22",
    "receipt_28", "receipt_30", "receipt_38", "receipt_41",
    "receipt_62", "receipt_68", "receipt_74", "receipt_86",
    "receipt_95", "receipt_99",
}

NUMBERED_ITEM = re.compile(r"^\s*(\d{1,2})[.)]?\s+(.+)$")
MODIFIER_LINE = re.compile(r"^\s*\+\s*(.+)$")

NUMBER_PATTERN = re.compile(
    r"(?<![A-Za-z\u1780-\u17FF])\d+(?:[.,]\d+)?(?![A-Za-z\u1780-\u17FF])"
)

TRAILING_PRICE_OR_NUM_RE = re.compile(
    r"(?:\s+(?:\$|៛|រ)?\s*\d[\d,]*(?:\.\d{1,3})?\s*(?:៛|រ|KHR|USD)?|\s+\d+%)+$"
    r"|(?<=\s)\d+(?:\.\d{1,3})?\s*$"
)

EXCLUDED = re.compile(
    r"\b(?:invoice|customer|cashier|date|time|subtotal|sub-total|"
    r"grand\s+total|total|discount|disc|vat|tax|exchange\s+rate|"
    r"amount\s+received|cash\s+receive|change\s+due|change|payment|method|address|"
    r"telephone|hotline|receipt\s+no|receipt\s+number|"
    r"thanks|thank\s+you|powered\s+by|member\s+id|description|"
    r"item\s+name|unit\s+price|quantity|qty|price|amount|"
    r"scan\s+here|khqr|seller|location|table|order\s+type|"
    r"vat\s+tin|tel|website|facebook|instagram|wi-fi|password)\b"
    r"|វិក្កយបត្រ|អតិថិជន|កាលបរិច្ឆេទ|ថ្ងៃលក់|សរុប|បញ្ចុះតម្លៃ|ពន្ធអាករ|"
    r"អត្រាប្តូរប្រាក់|សូមអរគុណ|ទីតាំង|លេខតុ|អ្នកដឹក",
    re.IGNORECASE,
)


def normalize_nfc(value):
    if value is None:
        return ""
    return unicodedata.normalize("NFC", str(value))


def has_text(value):
    return bool(re.search(r"[A-Za-z\u1780-\u17FF]", normalize_nfc(value)))


def clean_item_name_text(raw_line):
    cleaned = re.sub(r"\s+", " ", normalize_nfc(raw_line)).strip()
    m_num = NUMBERED_ITEM.match(cleaned)
    if m_num:
        cleaned = m_num.group(2).strip()
    prev = None
    while cleaned and cleaned != prev:
        prev = cleaned
        cleaned = TRAILING_PRICE_OR_NUM_RE.sub("", cleaned).strip()
    return cleaned


def is_noise(line):
    norm_line = re.sub(r"\s+", " ", normalize_nfc(line)).strip()
    if not norm_line or len(norm_line) < 2:
        return True
    if EXCLUDED.search(norm_line):
        return True
    if re.fullmatch(r"[\d\s./:#\-+$៛រ%]+", norm_line):
        return True
    if re.fullmatch(r"[-_=*~.\s]+", norm_line):
        return True
    return False


def extract_numeric_tokens(line, line_number):
    tokens = []
    for match in NUMBER_PATTERN.finditer(normalize_nfc(line)):
        tokens.append({
            "value": match.group(),
            "source_line_number": line_number,
            "source_line_text": line,
            "field_type": None,
            "review_status": "needs_review",
        })
    return tokens


def rebuild_candidate_text(item_text_lines):
    cleaned_parts = []
    for entry in item_text_lines:
        part = clean_item_name_text(entry["text"])
        if has_text(part) and part not in cleaned_parts:
            cleaned_parts.append(part)
    return " ".join(cleaned_parts).strip()


def extract_candidates(ocr_text):
    candidates = []
    current = None

    def start_candidate(line_number, raw_line):
        clean_name = clean_item_name_text(raw_line)
        return {
            "candidate_id": None,
            "source_line_numbers": [line_number],
            "item_text_lines": [
                {
                    "line_number": line_number,
                    "text": raw_line,
                }
            ],
            "numeric_support_lines": [],
            "numeric_value_candidates": extract_numeric_tokens(raw_line, line_number),
            "candidate_text": clean_name,
            "raw_candidate_text": raw_line,
            "review_status": "needs_review",
        }

    for line_number, raw_line in enumerate(normalize_nfc(ocr_text).splitlines(), start=1):
        line = re.sub(r"\s+", " ", raw_line).strip()

        if is_noise(line):
            continue

        if MODIFIER_LINE.match(line) and current is not None:
            current["source_line_numbers"].append(line_number)
            current["item_text_lines"].append({"line_number": line_number, "text": line})
            current["numeric_value_candidates"].extend(extract_numeric_tokens(line, line_number))
            current["raw_candidate_text"] += "\n" + line
            current["candidate_text"] = rebuild_candidate_text(current["item_text_lines"])
            continue

        numbered = NUMBERED_ITEM.match(line)
        if numbered:
            item_body = numbered.group(2).strip()
            if has_text(clean_item_name_text(item_body)):
                current = start_candidate(line_number, item_body)
                candidates.append(current)
            continue

        if not has_text(line) and NUMBER_PATTERN.search(line):
            if current is not None:
                current["numeric_support_lines"].append({"line_number": line_number, "text": line})
                current["numeric_value_candidates"].extend(extract_numeric_tokens(line, line_number))
            continue

        if has_text(line):
            if (
                current is not None
                and line_number - current["source_line_numbers"][-1] <= 2
                and len(clean_item_name_text(line)) > 0
            ):
                current["source_line_numbers"].append(line_number)
                current["item_text_lines"].append({"line_number": line_number, "text": line})
                current["numeric_value_candidates"].extend(extract_numeric_tokens(line, line_number))
                current["raw_candidate_text"] += "\n" + line
                current["candidate_text"] = rebuild_candidate_text(current["item_text_lines"])
            else:
                clean_name = clean_item_name_text(line)
                if has_text(clean_name):
                    current = start_candidate(line_number, line)
                    candidates.append(current)

    for index, candidate in enumerate(candidates, start=1):
        candidate["candidate_id"] = f"candidate_{index}"

    return candidates


def parse_args():
    parser = argparse.ArgumentParser(description="Extract RQ3 item candidates (V2).")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT_FILE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_FILE)
    parser.add_argument("--source", type=str, default="Tesseract_Baseline_Bilingual")
    parser.add_argument("--include-test", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()
    records = json.loads(args.input.read_text(encoding="utf-8"))

    output = []
    total_candidates = 0
    total_numeric_candidates = 0

    for receipt in records:
        receipt_id = receipt["receipt_id"]
        if not args.include_test and receipt_id in TEST_IDS:
            continue

        candidates = extract_candidates(receipt.get("ocr_text", ""))
        total_candidates += len(candidates)
        total_numeric_candidates += sum(
            len(c["numeric_value_candidates"]) for c in candidates
        )

        output.append({
            "receipt_id": receipt_id,
            "source": receipt.get("ocr_engine") or args.source,
            "extraction_method": "item_line_grouping_v2",
            "item_candidates": candidates,
        })

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(output, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("\nITEM CANDIDATE EXTRACTION V2")
    print("=" * 45)
    print("Receipts processed:", len(output))
    print("Total item candidates:", total_candidates)
    print("Output saved to:", args.output)


if __name__ == "__main__":
    main()
