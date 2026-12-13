# RQ3 Final Structured JSON Schema Design

## Research Question

How effectively can important receipt information be extracted and organized into structured JSON?

## 1. Objective

Develop and evaluate a system that extracts important receipt information
and organizes it into a consistent structured JSON representation.

The representation separates receipt-level information, individual
physical receipt rows, logical purchased items, and their relationships.

## 2. Top-Level Structure

Each receipt contains:

- receipt_id
- receipt_info
- physical_rows
- items
- relationships

## 3. Receipt Information

Fields:

- merchant_name
- date_time
- subtotal
- discount
- tax
- total_usd
- total_khr

Preserve the original extracted text and use null when a field is missing.

## 4. Physical Rows

Each physical row contains:

- row_id
- row_type
- text
- quantity
- unit_price
- total_amount
- source_annotations
- review_status

Physical rows represent individual printed receipt lines.

Source annotations preserve original annotation IDs, labels, text,
and coordinates.

A row may have missing fields. Do not invent or calculate values.

## 5. Logical Items

Each logical item contains:

- item_id
- item_name
- quantity
- unit_price
- total_amount
- physical_row_ids

Logical items represent purchased products rather than every printed line.

## 6. Relationships

Each relationship contains:

- relationship_id
- source_row_id
- target_item_id
- relationship_type
- review_status

Supported relationship types:

- item
- topping
- add_on
- modifier
- continuation
- parent
- unknown

Review statuses:

- verified
- needs_review
- rejected

Geometric overlap is evidence for a possible relationship, not proof
of a correct semantic relationship.

## 7. Data Integrity Rules

1. Preserve original annotation text and coordinates.
2. Preserve original annotation identifiers.
3. Use null for genuinely missing information.
4. Do not invent or calculate ground-truth values.
5. Keep original annotations unchanged.
6. Keep corrected references separate from original references.
7. Keep uncertain relationships marked needs_review.
8. Every relationship must reference existing row and item IDs.
9. Every physical_row_ids entry must reference an existing physical row.
10. Validate JSON structure and references before evaluation.

## 8. Evaluation

Evaluate:

- Receipt-level field extraction
- Logical item extraction
- Physical-row extraction
- Row-to-item relationships where reliable references exist
- JSON syntax and schema validity
- Completeness of extracted information

Use appropriate precision, recall, F1-score, and exact-match measures.
Report uncertain reference relationships separately.

## 9. Dataset

The project uses 100 annotated receipts.

Difficult receipt layouts include receipts 15, 20, 23, 24, 64,
76, 80, 98, and 100.

The original and enriched ground-truth files must remain unchanged.
