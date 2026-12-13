import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "RQ3_Information_Extraction/Dataset/Ground_Truth/receipts.json"

data = json.loads(FILE.read_text(encoding="utf-8"))

receipt_fields = [
    "merchant_name",
    "date_time",
    "subtotal",
    "discount",
    "tax",
    "total_usd",
    "total_khr",
]

item_fields = [
    "item_name",
    "quantity",
    "unit_price",
    "total_amount",
]

ids = [r["receipt_id"] for r in data]
missing_receipt_fields = Counter()
missing_item_fields = Counter()
item_counts = Counter()
total_items = 0
empty_item_receipts = []

for receipt in data:
    for field in receipt_fields:
        if not receipt.get(field):
            missing_receipt_fields[field] += 1

    items = receipt.get("items", [])
    item_counts[len(items)] += 1
    total_items += len(items)

    if not items:
        empty_item_receipts.append(receipt["receipt_id"])

    for item in items:
        for field in item_fields:
            if not item.get(field):
                missing_item_fields[field] += 1

print("========== DATASET AUDIT ==========")
print("Total receipts:", len(data))
print("Unique receipt IDs:", len(set(ids)))
print("Duplicate receipt IDs:", len(ids) - len(set(ids)))
print("Total detected items:", total_items)
print("Receipts with zero items:", len(empty_item_receipts))

print("\n--- Missing receipt-level fields ---")
for field in receipt_fields:
    print(f"{field}: {missing_receipt_fields[field]}")

print("\n--- Missing item-level fields ---")
for field in item_fields:
    print(f"{field}: {missing_item_fields[field]}")

print("\n--- Items per receipt distribution ---")
for count in sorted(item_counts):
    print(f"{count} items: {item_counts[count]} receipts")

if empty_item_receipts:
    print("\nReceipts with zero items:", empty_item_receipts)
