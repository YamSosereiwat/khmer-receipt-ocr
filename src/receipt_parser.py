"""Small text-normalization helpers for OCR output."""


def normalize_ocr_text(text: str) -> str:
    """Normalize line endings and remove surrounding whitespace and NULs."""
    without_nuls = text.replace("\x00", "")
    normalized_lines = [
        line.strip()
        for line in without_nuls.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    ]
    return "\n".join(normalized_lines).strip()


def parse_receipt_text(text: str) -> dict[str, str | list[str]]:
    """Return normalized OCR text and its non-empty lines for later field parsing."""
    normalized = normalize_ocr_text(text)
    return {
        "text": normalized,
        "lines": [line for line in normalized.splitlines() if line],
    }
