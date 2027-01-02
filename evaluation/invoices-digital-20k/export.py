"""Audit every recorded result before producing the public per-invoice table."""
import csv
from collections import Counter
import hashlib
import json
from pathlib import Path
from run import N, FIELDS, invoice

rows = [json.loads(line) for line in Path('items.jsonl').read_text().splitlines()]
assert [r['id'] for r in rows] == list(range(N))
assert len({r['pdf_sha256'] for r in rows}) == len({r['expected'][0] for r in rows}) == N
assert Counter(r['layout'] for r in rows) == dict.fromkeys(['Helvetica', 'Courier', 'Times-Roman', 'Helvetica-Bold'], 5000)
for r in rows:
    pdf, font, expected = invoice(r['id'])
    assert hashlib.sha256(pdf).hexdigest() == r['pdf_sha256']
    assert font == r['layout'] and list(expected) == r['expected']
    assert r['text_pass'] == (r['text'] == r['expected'])
    assert r['ocr_pass'] == (r['ocr'] == r['expected'])
    assert r['total_pass'] == (r['ocr'][2] == r['expected'][2])

with open('invoices-20k.csv', 'w', newline='') as f:
    out = csv.writer(f, lineterminator='\n')
    out.writerow(['id', 'layout', 'ref', 'date', 'amount_eur', 'text_pass', 'ocr_pass', 'ocr_total_pass'])
    for r in rows:
        out.writerow([r['id'], r['layout'], *r['expected'], int(r['text_pass']), int(r['ocr_pass']), int(r['total_pass'])])
print('All PDF hashes in ID order, concatenated lowercase hex, no separators:',
      hashlib.sha256(''.join(r['pdf_sha256'] for r in rows).encode()).hexdigest())
print('CSV SHA256:', hashlib.sha256(Path('invoices-20k.csv').read_bytes()).hexdigest())
print({k: sum(r[k] for r in rows) for k in ('text_pass', 'ocr_pass', 'total_pass')})
