"""Offline publication checks. Run with Python, DuckDB and Node.js."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
import duckdb
from catalog import ROOT, MAIN, digest, load

os.chdir(ROOT)
if not __debug__:
    raise SystemExit('Run without -O to enable assertions')
python = sys.executable
subprocess.run([python, 'scripts/catalog.py'],check=True)
index = load('benchmarks.json')
paths = [p for p in Path('.').rglob('*') if p.is_file()
         and not set(p.parts).intersection({'.git','runs','node_modules','.venv','__pycache__'})]
links = 0
for path in paths:
    if path.suffix=='.json':
        load(path)
    if path.suffix!='.md':
        continue
    for target in re.findall(r'\]\(([^)]+)\)',path.read_text()):
        links += 1
        url = urlsplit(target)
        if url.scheme:
            assert url.scheme=='https' and url.hostname and not url.username, target
            continue
        dest = (path.parent / unquote(url.path) if url.path else path).resolve()
        assert dest.is_relative_to(ROOT) and dest.exists(), (path,target)
        if url.fragment:
            if dest.is_dir():
                dest /= 'README.md'
            titles = re.findall(r'^#+ (.+)$',dest.read_text(),re.M)
            assert unquote(url.fragment) in [re.sub(r'[^\w -]','',t.lower()).replace(' ','-')
                                              for t in titles], target
print(links,'Markdown links checked for local targets and URL syntax')
ET.parse('assets/invoice-checks.svg')
studies = index['benchmarks']
subprocess.run(['node','--input-type=module','-e',"""
import {validateContract} from './contract.mjs';
import fs from 'node:fs';
for (const f of process.argv.slice(1)) validateContract(JSON.parse(fs.readFileSync(f)));
""",*[s['contract'] for s in studies]],check=True)
for path in index['guides']+[index['queries'],index['examples'][0]['input']]:
    assert Path(path).is_file(),path
for s in studies:
    for key in ['guide','contract','manifest','evidence']:
        assert Path(s[key]).is_file(),s[key]
    if s['id']==MAIN:
        continue
    folder = Path(s['evidence']).parent
    items = load(s['manifest'])['items']
    ids = {x['id'] for x in items}
    assert len(ids)==len(items)==(20 if s['synthetic'] else 95)
    for x in items:
        if s['synthetic']:
            assert digest(folder/x['file'])==x['sha256'],x['file']
    for candidate in load(s['evidence'])['candidates']:
        if 'job_id' in candidate:
            job = load(folder/'jobs'/(candidate['job_id']+'.json'))
            assert job['job_id']==candidate['job_id']
            units = job['units']
        else:
            job = candidate
            units = candidate['outputs']
        assert {u['id'] for u in units}==ids
        assert len(units)==candidate['attempted']==job['receipt']['attempted']==len(ids)
        assert sum(u['accepted'] for u in units)==candidate['accepted']==job['receipt']['accepted']
    if 'separate_run' in s:
        extra, = load(s['separate_run']['evidence'])['candidates']
        assert {u['id'] for u in extra['items']}==ids
        assert len(extra['items'])==extra['attempted']==20
        assert sum(u['accepted'] for u in extra['items'])==extra['accepted']==17
        assert all(u['fields']['amount'] for u in extra['items'])
print('Contracts, fixtures, document IDs, receipts and separate OCR run verified')

def run(*args):
    return json.loads(subprocess.check_output(args))
assert run('node','examples/decision.mjs')['selected']=='router-b'
assert run('node','examples/decision.mjs','--minimum','0.80')['selected']=='router-a'
assert subprocess.run(['node','examples/decision.mjs','--minimum','1.2'],
                      capture_output=True).returncode!=0
assert run(python,'examples/fallback.py')['best_possible_whole_table_selection']==12
totals, languages, costs = run(python,'queries/run.py')
assert totals[0]['missed']==13130 and totals[0]['total_ok']==14920
by_lang = {r['language']:r for r in languages}
assert len(by_lang)==7 and by_lang['fr']['net']==523
assert (by_lang['all']['gained'],by_lang['all']['lost'])==(645,225)
assert costs==[dict(v1_ok=1370,v2_ok=1790,v1_eligible=False,v2_eligible=False,break_even_ratio=1.3066)]
for value in ['14,920','645','225','523','420']:
    assert value in Path('README.md').read_text(),value

os.chdir(ROOT/'evaluation'/MAIN)
assert digest('paired.parquet')==Path('SHA256SUMS').read_text().split()[0]
db = duckdb.connect()
lines = []
for query in db.extract_statements(Path('queries.sql').read_text()):
    result = db.execute(query)
    values = result.fetchall()
    if values:
        lines.append(' '.join(d[0] for d in result.description))
        lines.extend(' '.join('all' if v is None else str(v) for v in row) for row in values)
assert db.execute('select count(*), count(distinct id), count(distinct sha256) from invoices').fetchone()==(20000,)*3
columns = db.execute('select * from invoices limit 0').description
assert len(columns)==21
for name,*_ in columns:
    assert db.execute(f'SELECT count("{name}") FROM invoices').fetchone()==(20000,),name
fields = ['supplier','vat_id','invoice_number','invoice_date','total']
for version in ('v1','v2'):
    rule = ' AND '.join(version+'_'+field for field in fields)
    assert db.execute(f'SELECT count(*) FROM invoices WHERE {version}_pass != ({rule})').fetchone()==(0,)
for field in fields+['pass']:
    a,b = 'v1_'+field,'v2_'+field
    row = db.execute(f'SELECT countif({a}),countif({b}),countif({a} and not {b}),countif({b} and not {a}) FROM invoices').fetchone()
    lines.append(' '.join([field,*map(str,row)]))
assert lines==Path('results.txt').read_text().splitlines()[:-2], 'Published SQL output differs'
print('Both examples, 20,000 distinct invoices, 21 columns, all pass flags and eight queries verified')
