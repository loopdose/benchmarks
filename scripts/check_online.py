"""Public network checks for a trusted checkout. No credentials or uploads."""
import concurrent.futures
import json
import re
import subprocess
from urllib.parse import urlsplit
from catalog import ROOT, HUB, MAIN, digest, load
import hashlib

def fetch(url):
    if urlsplit(url).hostname not in {'github.com', 'loopdose.com', 'huggingface.co',
                                     'creativecommons.org', 'datasets-server.huggingface.co'}:
        raise ValueError(f'Review external domain before fetching {url}')
    return subprocess.check_output(['curl','-q','--proto','=https','-fsSL','--max-time','45',
                                    '--retry','1',url])

def check(url):
    try:
        body = fetch(url)
        if not body:
            raise ValueError('empty response')
        if url.endswith('.parquet') and hashlib.sha256(body).hexdigest() != expected:
            raise ValueError('Parquet checksum mismatch')
        if '#check-your-own-runs' in url and b'check-your-own-runs' not in body:
            raise ValueError('SDK section missing')
        print('OK',url)
    except Exception as exc:
        return f'{url} {exc}'

catalog = load(ROOT / 'benchmarks.json')['benchmarks']
expected = digest(ROOT / 'evaluation' / MAIN / 'paired.parquet')
urls = {url for p in ROOT.rglob('*.md') if 'runs' not in p.parts
        for url in re.findall(r'\]\((https://[^)]+)\)',p.read_text())}
urls.add(HUB+'/resolve/main/paired.parquet')
with concurrent.futures.ThreadPoolExecutor(5) as pool:
    failures = list(filter(None,pool.map(check,sorted(urls))))
size = json.loads(fetch('https://datasets-server.huggingface.co/size?dataset=Loopdose%2Fdocument-tool-benchmarks'))
splits = {(s['config'],s['split']):(s['num_rows'],s['num_columns']) for s in size['size']['splits']}
for split, shape in [(('default','train'),(13,16)),(('invoices-20k','test'),(20000,21))]:
    if splits.get(split)!=shape:
        failures.append(f'Viewer drift {split} {splits}')
rows = [json.loads(row) for row in fetch(HUB+'/resolve/main/results.jsonl').splitlines()]
local = sorted((s['id'],c['label'],c['accepted'],c['attempted']) for s in catalog
               if s['id']!=MAIN for c in s['candidates'] if c['label']!='Tesseract OCR (single column, psm 4)')
# The historical export includes the separate OCR run and only one CORD mode.
extra = load(ROOT / 'evaluation/invoices-pdf-v1/comparison-tesseract-5.5.0.json')
local.extend((extra['id'],c['label'],c['accepted'],c['attempted']) for c in extra['candidates'])
local.sort()
remote = sorted((c['benchmark_id'],c['label'],c['accepted'],c['attempted']) for c in rows)
if local!=remote:
    failures.append(f'Historical score drift {set(local)^set(remote)}')
if failures:
    raise SystemExit('\n'.join(failures))
print(len(urls),'public resources, both viewer splits and 13 historical scores verified.')
