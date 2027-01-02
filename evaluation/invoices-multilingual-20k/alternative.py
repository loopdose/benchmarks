"""Generate independent service statements and compact bills. Shared vocabulary and capture model."""
import random,hashlib,json
from datetime import date,timedelta
from pathlib import Path
from multiprocessing import Pool
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
import build as b

@lru_cache(120)
def font(size,bold):
    return ImageFont.truetype(b.g.F+b.g.FONTS[0][int(bold)],size)
def render(i):
    seed=7813200000+i
    rng=random.Random(seed)
    lang=b.langs[i//4%6]
    tier=b.tiers[i%4]
    t=b.g.L[lang]
    compact=(i//24)%2==1
    supplier=rng.choice(['Asteron','Nordline','Elmshore','Vireo','Solmare','Rivoria'])+' '+rng.choice(b.g.TRADES[lang])+' '+rng.choice(t['forms'])
    vat=b.g.vat_id(lang,rng)
    number=f'SV-{i+100000}'
    issued=date(2025,1,1)+timedelta(days=rng.randrange(700))
    lines=[(s,rng.randrange(1,7),rng.randrange(499,55200)) for s in rng.sample(t['items'],3)]
    cents=sum(q*p for _,q,p in lines)
    rate=b.g.RATES[lang][0]
    tax=(cents*rate+50)//100
    total=cents+tax
    def money(v):
        s=f'{v//100}.{v%100:02}'
        return (s if lang=='en' else s.replace('.',','))+' EUR'
    img=Image.new('RGB',(1240,1754),'white')
    d=ImageDraw.Draw(img)
    boxes=[]
    def put(x,y,text,width,size=28,bold=False,ink='#101820'):
        while size>=18:
            f=font(size,bold)
            a,c,e,h=d.textbbox((x,y),text,font=f)
            if e<=x+width:break
            size-=1
        assert size>=18 and a>=0 and c>=0 and e<1240 and h<1754
        assert all(e<=l or u<=a or h<=z or v<=c for l,z,u,v in boxes)
        boxes.append((a,c,e,h))
        d.text((x,y),text,font=f,fill=ink)
    labels=[(t['num'][0],number),(t['date'][0],str(issued)),(t['due'][0],str(issued+timedelta(days=30)))]
    if compact:
        left=212
        d.rectangle([170,64,1070,1610],outline='#555555',width=3)
        put(left,100,t['title'][0],810,48,True)
        put(left,199,supplier,810,34,True)
        put(left,259,t['vat'][0]+': '+vat,810)
        for k,(label,value) in enumerate(labels):
            put(left,360+k*64,label+':',415,26)
            put(638,360+k*64,value,370,28,True)
        put(left,575,t['to'][0]+': Delta  '+str(i+100),808)
        d.line((left,652,1018,652),fill='black',width=3)
        for k,(name,q,p) in enumerate(lines):
            put(left,694+120*k,name,800,28,True)
            put(left,740+120*k,f'{q} × {money(p)}',390)
            put(660,740+120*k,money(q*p),350)
        x=left
        offset=430
    else:
        d.rectangle([62,62,444,1690],fill='#e8f0f3')
        put(85,99,t['title'][0],340,40,True)
        for k,(label,value) in enumerate(labels):
            put(85,255+k*182,label,337,26)
            put(85,310+k*182,value,337,32,True)
        put(85,942,t['to'][0],337)
        put(85,1000,'Delta '+str(i+100),337,28,True)
        put(490,104,supplier,670,34,True)
        put(490,182,t['vat'][0]+': '+vat,670)
        put(490,375,t['desc'],650,32,True)
        for k,(name,q,p) in enumerate(lines):
            y=485+172*k
            d.line((490,y-20,1165,y-20),fill='black',width=2)
            put(490,y,name,670,27,True)
            put(490,y+60,f'{q} × {money(p)}',310,24)
            put(850,y+60,money(q*p),310,24)
        x=490
        offset=352
    for j,(label,val) in enumerate([(t['sub'],cents),(f"{t['tax']} {rate}%",tax),(t['total'][0],total)]):
        y=1140+110*j
        if j==2:d.line((x,y-18,x+offset+300,y-18),fill='black',width=3)
        put(x,y,label,offset-8,28,j==2)
        put(x+offset,y,money(val),300,29,j==2)
    a,q=b.g.degrade(img,tier,rng)
    ok,encoded=b.g.cv2.imencode('.jpg',a,[b.g.cv2.IMWRITE_JPEG_QUALITY,q])
    assert ok
    body=encoded.tobytes()
    name=f'images/{i:05}.jpg'
    Path(name).write_bytes(body)
    series='compact' if compact else 'sidebar'
    ref=dict(supplier=supplier,vat_id=vat,invoice_number=number,invoice_date=str(issued),total=total/100)
    traits=dict(lang=lang,layout=series,grid_meta=False,partial_payment=False,vat_in_footer=False,withholding=False,vat_rates=1)
    return dict(id=f'alt-{i:05}',seed=seed,tier=tier,lang=lang,series=series,file=name,traits=traits,reference=ref,sha256=hashlib.sha256(body).hexdigest(),stamp=False,relocated=False)
