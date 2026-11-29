from src.receipt_parser import normalize_ocr_text, parse_receipt_text


def test_normalize_ocr_text_handles_line_endings_nuls_and_whitespace():
    assert normalize_ocr_text("\x00  បង្កាន់ដៃ  \r\n  សរុប  \r") == (
        "បង្កាន់ដៃ\nសរុប"
    )


def test_parse_receipt_text_keeps_text_and_returns_non_empty_lines():
    assert parse_receipt_text(" Shop \n\n Total: 5 \n") == {
        "text": "Shop\n\nTotal: 5",
        "lines": ["Shop", "Total: 5"],
    }
