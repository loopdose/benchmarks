import generate as g
import json, random, hashlib
from pathlib import Path
from multiprocessing import Pool
g.cv2.setNumThreads(1)
g.FONTS=[p for p in g.FONTS if 'Narrow' not in p[0]]
langs=['es','de','fr','it','pt','en']
tiers=['clean','scan','photo','fax']
class Draw(random.Random):
    def choice(self,seq):
        if seq==['es']*4+['de']*2+['fr']*2+['it','pt','en']:return self.lang
        return super().choice(seq)
def one(i):
    seed=202701020000+i
    tier=tiers[i%4]
    lang=langs[(i//4)%6]
    rng=Draw(seed)
    rng.lang=lang
    img,ref,traits=g.make(i,tier,rng)
    assert traits['lang']==lang
    a,q=g.degrade(img,tier,rng)
    ok,encoded=g.cv2.imencode('.jpg',a,[g.cv2.IMWRITE_JPEG_QUALITY,q])
    assert ok
    body=encoded.tobytes()
    name=f'images/{i:05}.jpg'
    Path(name).write_bytes(body)
    return dict(id=f'v3-{i:05}',seed=seed,tier=tier,lang=lang,file=name,traits=traits,reference=ref,sha256=hashlib.sha256(body).hexdigest())
