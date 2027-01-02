"""Generate the root index from published evidence. No network or extraction."""
from pathlib import Path
import hashlib
import json
import os
import sys
import duckdb

ROOT = Path(__file__).resolve().parents[1]
MAIN = 'invoices-multilingual-20k'
HUB = 'https://huggingface.co/datasets/Loopdose/document-tool-benchmarks'
LEGACY = ('invoices-pdf-v1','tables-pdf-v1','docs-to-text-v1','receipts-cord-v1')

def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def build():
    entries = []
    for name in (MAIN, *LEGACY):
        folder = Path('evaluation') / name
        contract = folder / 'contract.json'
        task = load(contract)
        paired = name == MAIN
        result = folder / ('paired.parquet' if paired else 'results.json')
        record = dict(id=name, task=task['task'], unit=task['unit'],
                      synthetic=name!='receipts-cord-v1',
                      guide=str(folder/'README.md'), contract=str(contract),
                      contract_sha256=digest(contract), evidence=str(result),
                      evidence_sha256=digest(result), full_cost_per_accepted_usd=None)
        if paired:
            n, a, b = duckdb.execute("SELECT count(*), countif(v1_pass), countif(v2_pass) "
                                 "FROM 'evaluation/invoices-multilingual-20k/paired.parquet'").fetchone()
            record.update(viewer=HUB+'/viewer/invoices-20k', manifest=str(folder/'manifest.sha256'),
                          rows='one per invoice', units=n, candidates=[
                              dict(label='Simple parser (v1)',accepted=a,attempted=n),
                              dict(label='Layout-aware parser (v2)',accepted=b,attempted=n)])
        else:
            manifest = folder/'manifest.json'
            record.update(manifest=str(manifest), units=len(load(manifest)['items']),
                          rows='candidate summaries', candidates=[
                              {k:c[k] for k in ('label','accepted','attempted','seconds')}
                              for c in load(result)['candidates']])
            if name=='invoices-pdf-v1':
                extra=folder/'comparison-tesseract-5.5.0.json'
                record['separate_run'] = dict(evidence=str(extra), evidence_sha256=digest(extra),
                    same_sample=True, candidates=[{k:c[k] for k in ('label','accepted','attempted')}
                                                    for c in load(extra)['candidates']])
        entries.append(record)
    return dict(schema_version=1, paths_relative_to='repository root',
                comparison_scope='Same sample, contract and cost scope. Null cost means unknown.',
                guides=['QUICKSTART.md','METHODOLOGY.md','CONTRIBUTING.md'],
                queries='queries/decision.sql', benchmarks=entries,
                examples=[dict(id='ticket-routing',kind='fictional',input='evaluation/ticket-routing/batch.json',
                               command='node examples/decision.mjs')])

if __name__ == '__main__':
    os.chdir(ROOT)
    data = json.dumps(build(),ensure_ascii=False,indent=2)+'\n'
    path = ROOT/'benchmarks.json'
    if sys.argv[1:]==['--write']:
        path.write_text(data,encoding='utf-8')
    elif path.read_text(encoding='utf-8')!=data:
        raise SystemExit('Catalog drift. Inspect evidence before regenerating with --write.')
    else:
        print('Catalog matches the five published sets.')
