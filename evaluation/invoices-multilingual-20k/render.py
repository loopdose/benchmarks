"""Reproduce synthetic JPEG inputs locally, indexed independently of OCR."""
import hashlib,json,os
from pathlib import Path
from multiprocessing import Pool
from PIL import ImageDraw
import alternative
import safeguard as safety
r=safety.r
b=r.b

def invoice(i):
    if i%5==4:
        ImageDraw.ImageDraw.text=r.text
        return alternative.render(i)
    ImageDraw.ImageDraw.text=r.track
    r.mode='preview'
    r.drawing.clear()
    r.positions.clear()
    r.widths.clear()
    rng=b.Draw(202701020000+i)
    rng.lang=b.langs[i//4%6]
    _,ref,traits=b.g.make(i,b.tiers[i%4],rng)
    for j,cap in r.limits(r.drawing).items():
        xy=r.positions[j]
        r.widths[xy]=cap-xy[0]-2
    r.mode='render'
    r.drawing.clear()
    r.positions.clear()
    safety.stamped=safety.moved=False
    row=b.one(i)
    assert row['reference']==ref and row['traits']==traits and not r.limits(r.drawing)
    return dict(row,series='classic',stamp=safety.stamped,relocated=safety.moved)

if __name__=='__main__':
    Path('images').mkdir(exist_ok=True)
    with Pool(int(os.environ.get('WORKERS','6'))) as pool,open('generated.jsonl','w') as f:
        for i,row in enumerate(pool.imap(invoice,range(20000),chunksize=8),1):
            print(json.dumps(row,ensure_ascii=False,sort_keys=True),file=f)
            if i%500==0:f.flush();print(i,flush=True)
    digest=hashlib.sha256(Path('generated.jsonl').read_bytes()).hexdigest()
    if digest!=Path('manifest.sha256').read_text().split()[0]:
        raise ValueError('Render mismatch. Check fonts, Pillow and OpenCV versions.')
    os.replace('generated.jsonl','frozen.jsonl')
