#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$project_root"

if [[ ! -x .venv/bin/python ]]; then
    echo "Creating .venv..."
    python3 -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate
echo "Installing Tesseract OCR Python dependencies..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if command -v tesseract >/dev/null 2>&1; then
    echo "Tesseract executable found."
    if tesseract --list-langs 2>&1 | grep -Eq '^[[:space:]]*khm[[:space:]]*$'; then
        echo "Khmer 'khm' traineddata found."
    else
        echo "Reminder: Tesseract is installed, but 'khm' traineddata is missing." >&2
        echo "Install khm.traineddata into Tesseract's tessdata directory." >&2
    fi
else
    echo "Reminder: Tesseract was not found on PATH. Install the system Tesseract OCR application." >&2
fi

echo "Setup finished. Activate in a new terminal with: source .venv/bin/activate"
