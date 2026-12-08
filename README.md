# Khmer Receipt OCR

Workflows for running Tesseract, Netra-OCR, and Anaksor OCR on the same receipt
images, then comparing predictions with ground-truth text.

## Project layout

```text
data/
├── external/
│   └── wildkhmer_st/       # Local benchmark files; not committed
│       ├── annotations/
│       ├── images/
│       └── README.md
├── ground_truth/           # CSV manifests and verified transcriptions
├── processed/              # Preprocessed images
├── raw/                    # Original receipt images
├── sample_receipts/        # Team examples
├── test_images/            # Shared .png inputs for every model
└── training/               # Project training data
models/
├── tesseract/
│   ├── base/               # Place base khm.traineddata here
│   └── fine_tuned/         # Place fine-tuned Tesseract traineddata here
├── netra_ocr/              # Netra-OCR Hugging Face model cache
└── anaksor_ocr/            # Downloaded Anaksor weights
notebooks/
results/
├── tesseract_base/
│   ├── json/
│   ├── txt/
│   └── visualizations/
├── tesseract_finetuned/
│   ├── json/
│   ├── txt/
│   └── visualizations/
├── netra_ocr/
│   ├── json/
│   ├── txt/
│   └── visualizations/
└── anaksor_ocr/
    ├── json/
    ├── txt/
    └── visualizations/
scripts/
├── tesseract/{setup.ps1,setup.sh}
├── netra_ocr/{setup.ps1,setup.sh}
├── anaksor_ocr/{setup.ps1,setup.sh}
└── wildkhmer_st/{setup.ps1,setup.sh}
src/
├── __init__.py
├── eval_khmer.py
├── ocr_engine.py
├── receipt_parser.py
└── result_writer.py
tests/
├── test_eval_khmer.py
├── test_ocr_smoke.py
└── test_parser.py
```

`.gitkeep` files track empty folders. OCR outputs and evaluation reports are
ignored by Git; commit only results the team intentionally wants to share.
Do not commit private receipt images or model weights unless sharing is
permitted.

## Environments and setup

Python 3.10+ is recommended for the project; Anaksor OCR requires Python
3.11+. All setup scripts share the repository `.venv`, creating it when needed.
Run the setup relevant to your task from PowerShell or Bash:

```powershell
.\scripts\tesseract\setup.ps1
.\scripts\netra_ocr\setup.ps1
.\scripts\anaksor_ocr\setup.ps1
.\scripts\wildkhmer_st\setup.ps1
```

```bash
bash scripts/tesseract/setup.sh
bash scripts/netra_ocr/setup.sh
bash scripts/anaksor_ocr/setup.sh
bash scripts/wildkhmer_st/setup.sh
```

Activate it in the current terminal after setup:

```powershell
.\.venv\Scripts\Activate.ps1
```

```bash
source .venv/bin/activate
```

The Tesseract setup installs `pytesseract` and shared requirements, then checks
that the Tesseract executable and Khmer `khm` traineddata are available.
Install the system Tesseract application separately if needed. Netra-OCR setup
installs the upstream GitHub package and its CPU runtime; it uses the Hugging
Face cache under `models/netra_ocr/`. Anaksor setup installs its PyTorch
backend and downloads the model's detector and recognizer weights into
`models/anaksor_ocr/`.
The WildKhmerST setup creates its local data directories and installs jiwer.

## Tesseract inference

Put shared `.png` receipts in `data/test_images/`. The `--model-name` controls
the results folder. The runner automatically uses the corresponding
`models/tesseract/base/` or `models/tesseract/fine_tuned/` directory when it
contains `.traineddata` files; `--tessdata-dir` overrides that selection:

```powershell
python -m src.ocr_engine --model-name tesseract_base `
  --language khm --tessdata-dir models/tesseract/base

python -m src.ocr_engine --model-name tesseract_finetuned `
  --language khm --tessdata-dir models/tesseract/fine_tuned
```

For `--language khm+eng`, both `khm.traineddata` and `eng.traineddata` must be
available in the selected Tesseract data directory. A traineddata file with a
different name requires its matching language code (for example
`khm_finetuned.traineddata` with `--language khm_finetuned`).

## Netra-OCR and Anaksor inference

The shared runner selects each engine by name. Both new engines initialize
their model once per run and reuse it across the PNG receipts:

```powershell
python -m src.ocr_engine --model-name netra_ocr
python -m src.ocr_engine --model-name anaksor_ocr
```

Netra-OCR downloads its ONNX models on first use to the Hugging Face cache in
`models/netra_ocr/`. Anaksor uses the weights installed by its setup script;
`--device cpu`, `--device cuda`, or `--device mps` can select an inference
device. Both require network access during setup or first model download.

All four model names (`tesseract_base`, `tesseract_finetuned`, `netra_ocr`,
`anaksor_ocr`) read the same `data/test_images/*.png` files and write UTF-8
text and JSON output to `results/<model-name>/txt/` and `json/`. JSON records
the input filename, language, normalized OCR text, and non-empty lines. If an
image fails, its empty text and error details are saved to JSON and processing
continues; the command exits nonzero if any image failed. `visualizations/` is
reserved for future annotated-image outputs.

## Ground truth and benchmark evaluation

Create a UTF-8 CSV manifest with `image,text` columns. The `image` value must
be the image filename (not a path), and each file must have a matching
prediction JSON under the selected model's results folder:

```csv
image,text
receipt_001.png,"ហាង កម្ពុជា"
receipt_002.png,"សរុប ១០០០ រៀល"
```

Save it as `data/ground_truth/manifest.csv`, then run:

```powershell
python -m src.eval_khmer --model-name tesseract_base
python -m src.eval_khmer --model-name tesseract_finetuned
python -m src.eval_khmer --model-name netra_ocr
python -m src.eval_khmer --model-name anaksor_ocr
```

Use `--manifest` and `--results-dir` to select other locations. The evaluator
writes corpus and per-image CER/WER to
`results/<model-name>/evaluation.json`. CER and WER are computed by jiwer;
this WER is whitespace-token based and may be a rough measure for Khmer,
where word boundaries are not always represented by spaces.

### WildKhmerST

WildKhmerST is a Khmer scene-text dataset and benchmark described in
[HAL record hal-05120511](https://hal.science/hal-05120511). The record lists
29,601 annotated text lines from 10,000 images and a CC BY-NC-ND 4.0 license.
Review the [license terms](https://creativecommons.org/licenses/by-nc-nd/4.0/)
and dataset materials before downloading or using the data. In particular,
the license is non-commercial and does not permit distribution of modified
copies. The project keeps the dataset out of Git; see
`data/external/wildkhmer_st/README.md` for local organization guidance.

To compare model predictions with the helper in this repository, convert
annotations to a separate `image,text` CSV manifest and ensure the corresponding
images are the same inputs used for inference. Preserve the source annotations
and record conversion provenance. This generic CER/whitespace-WER workflow is
not a reproduction of any WildKhmerST-specific evaluator or benchmark
protocol; use the official evaluation instructions for paper-level results.

## Tests

Run the lightweight tests with:

```powershell
python -m pytest
```

Smoke tests mock inference, so tests do not download model weights or require
installed system Tesseract, Netra-OCR, or Anaksor OCR. The evaluation test
checks the manifest-to-report workflow.

## Create folders and `.gitkeep` files in PowerShell

Run from the repository root. Existing source files are left untouched; empty
data, model, and result directories receive a `.gitkeep`:

```powershell
$folders = @(
  "data\ground_truth", "data\processed", "data\raw", "data\training",
  "data\test_images", "data\sample_receipts",
  "data\external\wildkhmer_st",
  "data\external\wildkhmer_st\images",
  "data\external\wildkhmer_st\annotations",
  "models\tesseract\base", "models\tesseract\fine_tuned",
  "models\netra_ocr", "models\anaksor_ocr",
  "notebooks",
  "results\tesseract_base\txt", "results\tesseract_base\json",
  "results\tesseract_base\visualizations",
  "results\tesseract_finetuned\txt", "results\tesseract_finetuned\json",
  "results\tesseract_finetuned\visualizations",
  "results\netra_ocr\txt", "results\netra_ocr\json", "results\netra_ocr\visualizations",
  "results\anaksor_ocr\txt", "results\anaksor_ocr\json", "results\anaksor_ocr\visualizations"
)

foreach ($folder in $folders) {
  New-Item -ItemType Directory -Force -Path $folder | Out-Null
  $keepFile = Join-Path $folder ".gitkeep"
  if (-not (Test-Path $keepFile)) {
    New-Item -ItemType File -Path $keepFile | Out-Null
  }
}
```
