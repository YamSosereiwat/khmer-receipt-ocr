# Instructions for the OCR Model Comparison

## 1. Objective
Evaluate a different OCR model against the Tesseract bilingual baseline for RQ3 only: Information Extraction from Receipts.

Do not work on RQ1 OCR model training or RQ2 NLP post-processing.

## 2. Dataset
Use the same receipt images:
- Development: 86 receipts
- Test: 14 receipts

Keep the development and test sets separate.

Use development data for implementation, debugging, and any rule adjustments.

Do not inspect or use test annotations for tuning, rule changes, or model selection. Only use test references after the pipeline is frozen, for final evaluation.

The ground-truth files contain records for all 100 receipts. Treat test annotations as sealed evaluation data.

## 3. OCR Requirements
Run your selected OCR model on the same receipt images.

Record:
- OCR model and version
- Language settings
- Configuration and preprocessing
- Whether bounding boxes are available
- Whether line breaks and reading order are preserved

Preserve line breaks and layout as much as possible. Item candidate grouping depends on line structure.

Save development and test OCR predictions separately.

## 4. Extraction Requirements
Keep the extraction task consistent with the baseline.

Receipt-level fields:
- merchant_name
- date_time
- subtotal
- discount
- tax
- total_usd
- total_khr

Item extraction:
- Generate item-name candidates from OCR text.
- Preserve source line information.
- Keep uncertain values marked needs_review.
- Do not invent missing values or assign numeric values to items without evidence.

Use the same V4 receipt-field extraction logic and V2 item-candidate grouping logic as the baseline. Adapt file paths and input formats only when necessary. Do not silently change extraction rules.

## 5. Evaluation
For item-name candidates, use similarity thresholds:
- 0.75
- 0.85
- 0.90

Report:
- True positives (TP)
- False positives (FP)
- False negatives (FN)
- Precision
- Recall
- F1-score

For receipt-level fields, use the same reference data and evaluation definitions as the baseline. Document any evaluation implementation differences.

If bounding boxes are available, evaluate numeric-field localization using the same coordinate definitions. If unavailable, report this limitation rather than inventing equivalent results.

## 6. JSON Output
Keep the same receipt-level field names and item-candidate structure as the baseline.

Use null for missing values. Preserve OCR text and source-line information. Keep uncertain candidates marked needs_review.

Validate JSON syntax, receipt IDs, and required fields for both development and test outputs.

## 7. Fair Comparison Rules
- Use identical receipt IDs and images.
- Keep development and test sets separate.
- Do not tune on test data.
- Keep extraction logic and evaluation thresholds consistent.
- Change the OCR model, not multiple parts of the pipeline at once.
- Record all adaptations and limitations.
- Report results separately for development and test.

## 8. Expected Deliverables
1. OCR predictions for 86 development receipts.
2. OCR predictions for 14 test receipts.
3. Development extraction JSON.
4. Test extraction JSON.
5. Evaluation metrics and detailed matching results.
6. JSON validation results.
7. A short report documenting model, configuration, limitations, and comparison with Tesseract bilingual.
