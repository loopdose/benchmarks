"""Measure complementary successes using the frozen per-table evidence."""
from pathlib import Path
import json

root = Path(__file__).resolve().parents[1] / 'evaluation' / 'tables-pdf-v1'
routes = json.loads((root / 'results.json').read_text())['candidates']
expected = {x['id'] for x in json.loads((root / 'manifest.json').read_text())['items']}

def successes(label):
    route, = [x for x in routes if x['label'] == label]
    job = json.loads((root / 'jobs' / (route['job_id'] + '.json')).read_text())
    rows = job['units']
    if len(rows) != len(expected) or {r['id'] for r in rows} != expected:
        raise ValueError('Mismatched documents')
    return {r['id'] for r in rows if r['accepted']}

a = successes('pdfplumber (ruling lines)')
b = successes('Camelot lattice')
print(json.dumps(dict(documents=len(expected), primary=len(a), alternate=len(b),
                      only_alternate=len(b-a), only_primary=len(a-b),
                      best_possible_whole_table_selection=len(a|b))))
