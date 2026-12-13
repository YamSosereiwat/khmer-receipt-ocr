import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL = 'anaksor_ocr'

def write_split_csv(split_name, img_dir, gt_dir, pred_txt_dir, out_csv):
    rows = []
    for gt_path in sorted(gt_dir.glob('*.txt')):
        stem = gt_path.stem
        img_matches = list(img_dir.glob(f'{stem}.*'))
        pred_path = pred_txt_dir / f'{stem}.txt'
        if not img_matches or not pred_path.exists():
            continue
        img_rel = img_matches[0].relative_to(ROOT).as_posix()
        gt_text = gt_path.read_text(encoding='utf-8').strip()
        pred_text = pred_path.read_text(encoding='utf-8').strip()
        rows.append({
            'receipt': stem,
            'image': img_rel,
            'ground_truth': gt_text,
            'prediction': pred_text,
        })
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(out_csv, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['receipt', 'image', 'ground_truth', 'prediction'])
        writer.writeheader()
        writer.writerows(rows)
    print(f'[{MODEL} - {split_name}] Wrote {len(rows)} rows to {out_csv}')

if __name__ == '__main__':
    folder = 'Netra' if MODEL == 'netra_ocr' else 'Anaksor'
    write_split_csv('validation', ROOT / 'data/validation_Full_Receipts/images', ROOT / 'data/validation_Full_Receipts/ground_truth', ROOT / f'results/val_full_receipt_eval/{MODEL}/txt', ROOT / f'Predictions/{folder}/Validation/validation_predictions.csv')
    write_split_csv('test', ROOT / 'data/Test_Full_Receipts/images', ROOT / 'data/Test_Full_Receipts/ground_truth', ROOT / f'Predictions/{folder}', ROOT / f'Predictions/{folder}/Test/test_predictions.csv')
