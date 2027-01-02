"""Resumable paired local comparison. Key by SHA so stale results cannot score."""
import os
os.environ['OMP_THREAD_LIMIT']='1'
import hashlib, json, sys, io
from pathlib import Path
from multiprocessing import Pool
from functools import lru_cache
import tesserocr
from PIL import Image
import extract,extract_v2

@lru_cache(2)
def engine(lang):
    return tesserocr.PyTessBaseAPI(path='lang',lang=lang,psm=3,oem=1)
def run(item):
    path=item['file']
    data=Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest()!=item['sha256']:raise ValueError(path)
    lang=dict(es='spa',de='deu',fr='fra',it='ita',pt='por',en='eng')[item['lang']]
    api=engine(lang)
    api.Clear()
    api.ClearAdaptiveClassifier()
    with Image.open(io.BytesIO(data)) as img:
        api.SetImage(img)
        s=api.GetUTF8Text()
    return dict(id=item['id'],sha256=item['sha256'],lang=item['lang'],tier=item['tier'],text_sha256=hashlib.sha256(s.encode()).hexdigest(),v1=extract.extract(s),v2=extract_v2.extract(s))
if __name__=='__main__':
    rows=[json.loads(line) for line in open(sys.argv[1])]
    cache=Path('paired.jsonl')
    done={json.loads(l)['sha256'] for l in cache.open()} if cache.exists() else set()
    todo=sorted([x for x in rows if x['sha256'] not in done],key=lambda x:x['lang'])
    print('pending',len(todo),flush=True)
    with Pool(int(os.environ.get('WORKERS','8'))) as p,cache.open('a') as f:
        for i,row in enumerate(p.imap_unordered(run,todo,chunksize=4),1):
            print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
            if i%250==0:print(i,flush=True)
