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
    / "development_predictions_v4.json"
)


def normalize_nfc(value):
    if value is None:
        return ""
    return unicodedata.normalize("NFC", str(value))


def clean_amount(value):
    if value is None:
        return None
    cleaned = normalize_nfc(value).strip()
    cleaned = re.sub(r"^(?:\$|៛|រ|KHR|USD)\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*(?:៛|រ|KHR|USD|Riel|Dollar)$", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", "", cleaned)
    return cleaned or None


def normalize_lines(text):
    norm_text = normalize_nfc(text)
    return [
        re.sub(r"\s+", " ", line).strip()
        for line in norm_text.splitlines()
        if line.strip()
    ]


HEADER_NOISE_RE = re.compile(
    r"^(?:វិក្កយបត្រ|invoice|receipt|vat\s*tin|អត្តសញ្ញាណកម្ម|ទីតាំង|location|"
    r"hotline|tel|phone|date|time|ថ្ងៃលក់|កាលបរិច្ឆេទ|អតិថិជន|customer|cashier|"
    r"table|លេខតុ|លេខរៀង|order\s*no|inv\s*no)\b",
    re.IGNORECASE,
)


def extract_merchant(text):
    norm_text = normalize_nfc(text)
    lines = normalize_lines(norm_text)

    known_merchants = [
        r"\bKOI\s+TH[EÉ]\b",
        r"\bTUBE\s+COFFEE\b",
        r"\bEMART24(?:IFL)?\b",
        r"\bGET\s+COFFEE(?:\s+TOUL\s+KORK)?\b",
        r"\bBESTIE\s+STORE\b",
        r"\bTHE\s+COLLAB\b",
        r"\bMP\s+MEANPECH\s+MART\b|មានពេជ្រ\s*ម៉ាត",
        r"PSC\s+Your\s+Food\s*&\s*Drink\s+Station",
    ]

    for pattern in known_merchants:
        match = re.search(pattern, norm_text, re.IGNORECASE)
        if match:
            return re.sub(r"\s+", " ", match.group(0)).strip()

    for line in lines[:6]:
        if HEADER_NOISE_RE.search(line):
            continue
        if re.fullmatch(r"[\d\s./:#\-+$៛រ%]+", line):
            continue
        if re.search(r"[A-Za-z\u1780-\u17FF]{2,}", line):
            return line[:80].strip()

    return None


def extract_date(text):
    norm_text = normalize_nfc(text)

    patterns = [
        r"\b\d{1,2}/\d{1,2}/\d{2,4}[,\s]+\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)?\b",
        r"\b\d{1,2}-\d{1,2}-\d{2,4}[,\s]+\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)?\b",
        r"\b\d{1,2}-\d{1,2}-\d{4}\s+\d{3,4}\s*(?:AM|PM)?\b",
        r"\b\d{4}-\d{1,2}-\d{1,2}[,\s]+\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)?\b",
        r"\b\d{1,2}/[A-Za-z]{3}/\d{2,4}[,\s]+\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)?\b",
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, norm_text, re.IGNORECASE)
        if match:
            return re.sub(r"\s+", " ", match.group(0)).strip()

    return None


def extract_labeled_amount(
    text,
    label_pattern,
    currency=None,
    excluded_pattern=None,
    allow_next_line_value=False,
):
    amount_pattern = re.compile(
        r"(?:\$|៛|រ)\s*([0-9][0-9,]*(?:\.\d{1,3})?)"
        r"|([0-9][0-9,]*\s*(?:USD|KHR|Riel|Dollar))"
        r"|(?<![\w])([0-9][0-9,]*\.\d{1,3})(?!\d)"
        r"|(?<![\w])([0-9][0-9,]*)(?![\w%])",
        re.IGNORECASE,
    )

    lines = normalize_lines(text)

    for idx, line in enumerate(lines):
        if excluded_pattern and re.search(excluded_pattern, line, re.IGNORECASE):
            continue

        label_match = re.search(label_pattern, line, re.IGNORECASE)
        if not label_match:
            continue

        search_spans = [line[label_match.end():]]
        if allow_next_line_value and idx + 1 < len(lines):
            next_line = lines[idx + 1]
            if not (excluded_pattern and re.search(excluded_pattern, next_line, re.IGNORECASE)):
                search_spans.append(next_line)

        for candidate_span in search_spans:
            for match in amount_pattern.finditer(candidate_span):
                after_match = candidate_span[match.end():]
                if re.match(r"^\s*%", after_match):
                    continue

                has_currency_marker = bool(
                    match.group(1)
                    or match.group(2)
                    or re.search(r"(?:\$|៛|រ|\b(?:USD|KHR|Riel|Dollar)\b)", line, re.IGNORECASE)
                )
                is_decimal = bool(match.group(3))
                is_bare_integer = bool(
                    match.group(4) and not match.group(1) and not match.group(2) and not is_decimal
                )

                if is_bare_integer and currency != "KHR":
                    continue

                if currency == "USD" and not (has_currency_marker or is_decimal):
                    continue

                raw_val = match.group(1) or match.group(2) or match.group(3) or match.group(4)
                cleaned = clean_amount(raw_val)
                if cleaned:
                    return cleaned

    return None


def extract_subtotal(text):
    return extract_labeled_amount(
        text,
        r"(?:\bSub[\s-]*Total\b|\bSubtotal\b|សរុប(?:\s*\(\$?\))?(?!\s*រួម))",
        currency="USD",
        excluded_pattern=r"\b(?:Grand\s+Total|សរុបរួម|Exchange\s+Rate|អត្រាប្តូរប្រាក់)\b",
        allow_next_line_value=True,
    )


def extract_discount(text):
    return extract_labeled_amount(
        text,
        r"(?:\bDiscount\b|\bDisc\.?\b|បញ្ចុះតម្លៃ|បញ្ចុះ)",
        currency=None,
        excluded_pattern=r"\b(?:Exchange\s+Rate|អត្រាប្តូរប្រាក់)\b",
        allow_next_line_value=True,
    )


def extract_tax(text):
    return extract_labeled_amount(
        text,
        r"(?:\b(?:VAT|Tax)\b|ពន្ធអាករ|ពន្ធ)",
        currency=None,
        excluded_pattern=r"\b(?:VAT\s+TIN|Exchange\s+Rate|សរុបរួម|អត្រាប្តូរប្រាក់)\b",
        allow_next_line_value=False,
    )


def extract_total_usd(text):
    return extract_labeled_amount(
        text,
        r"(?:\bGrand\s+Total(?:\s*\((?:USD|\$)\)|\s+Dollar)?\b|\bTotal\s*\((?:USD|\$)\)\b|\bTotal\b(?=\s+\$)|សរុបរួម(?:\s*អាករ)?\s*\(\$?\))",
        currency="USD",
        excluded_pattern=r"\b(?:Cash\s*Receive|Change|Exchange\s+Rate|អត្រាប្តូរប្រាក់)\b",
        allow_next_line_value=True,
    )


def extract_total_khr(text):
    return extract_labeled_amount(
        text,
        r"(?:\b(?:Grand\s+Total|Total)\s*\(\s*KHR\s*\)\b|\bGrand\s+Total\s+Riel\b|សរុបរួម(?:\s*អាករ)?\s*\(\s*(?:៛|រ|KHR)\s*\))",
        currency="KHR",
        excluded_pattern=r"\b(?:Exchange\s+Rate|អត្រាប្តូរប្រាក់|1\s*\$?\s*=)\b",
        allow_next_line_value=True,
    )


def extract_item_candidates(text):
    candidates = []

    price_pattern = re.compile(
        r"(?<!\w)(?:\$|៛|រ)?\s*\d[\d,]*\.\d{1,3}(?!\d)"
    )
    quantity_pattern = re.compile(r"\b\d+\b")
    excluded_keywords = re.compile(
        r"\b(?:sub[\s-]*total|grand\s+total|total|discount|disc|vat|tax|"
        r"amount\s+received|cash\s+receive|change|exchange\s+rate|invoice|date|time)\b"
        r"|សរុប|បញ្ចុះតម្លៃ|ពន្ធអាករ|អត្រាប្តូរប្រាក់|វិក្កយបត្រ|អតិថិជន|សូមអរគុណ",
        re.IGNORECASE,
    )

    for line_number, line in enumerate(normalize_lines(text), start=1):
        if not line or excluded_keywords.search(line):
            continue

        prices = price_pattern.findall(line)
        numbers = quantity_pattern.findall(line)

        if prices:
            candidates.append({
                "line_number": line_number,
                "text": line,
                "possible_prices": [p.strip() for p in prices],
                "possible_quantities": numbers,
                "review_status": "needs_review",
            })

    return candidates


def extract_fields(text):
    norm_text = normalize_nfc(text)
    return {
        "merchant_name": extract_merchant(norm_text),
        "date_time": extract_date(norm_text),
        "subtotal": extract_subtotal(norm_text),
        "discount": extract_discount(norm_text),
        "tax": extract_tax(norm_text),
        "total_usd": extract_total_usd(norm_text),
        "total_khr": extract_total_khr(norm_text),
    }


def parse_args():
    parser = argparse.ArgumentParser(description="Extract RQ3 receipt fields (V4).")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT_FILE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_FILE)
    parser.add_argument("--source", type=str, default="Tesseract_Baseline_Bilingual")
    return parser.parse_args()


def main():
    args = parse_args()
    records = json.loads(args.input.read_text(encoding="utf-8"))
    results = []

    for record in records:
        text = normalize_nfc(record.get("ocr_text", ""))
        fields = extract_fields(text)
        item_candidates = extract_item_candidates(text)

        results.append({
            "receipt_id": record["receipt_id"],
            **fields,
            "item_candidates": item_candidates,
            "source": record.get("ocr_engine") or args.source,
            "extraction_method": "rule_based_v4",
            "original_ocr_text": text,
        })

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print("Version 4 extraction completed.")
    print("Receipts processed:", len(results))
    print("Output:", args.output)


if __name__ == "__main__":
    main()
