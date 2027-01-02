"""Reflow crowded text, preserving references and seeds. Check before OCR, never use its output."""
import build as b
from PIL import ImageDraw, ImageFont, Image
from functools import lru_cache
import json
from pathlib import Path
from multiprocessing import Pool
ImageFont.truetype=lru_cache(256)(ImageFont.truetype)
text=ImageDraw.ImageDraw.text
drawing=[]
widths={}
mode='preview'
@lru_cache(120000)
def bbox(font,s):
    return font.getbbox(s)
def fit(self,xy,s,*args,**kw):
    if self._image.size!=(1240,1754):
        if mode=='preview':return
        return text(self,xy,s,*args,**kw)
    x,y=xy
    font=kw['font']
    if mode=='preview':
        a,b,c,d=bbox(font,s)
        drawing.append((x+a,y+b,x+c,y+d))
        return
    if xy in widths:
        cap=widths[xy]
        for size in range(font.size-1,5,-1):
            smaller=ImageFont.truetype(font.path,size)
            a,b,c,d=smaller.getbbox(s)
            if c<=cap and b>=0 and y+d<=1754:
                kw['font']=smaller
                break
        else: raise ValueError((xy,s,cap))
    a,b,c,d=kw['font'].getbbox(s)
    drawing.append((x+a,y+b,x+c,y+d))
    return text(self,xy,s,*args,**kw)
def limits(boxes):
    problems={}
    for i,(x,y,X,Y) in enumerate(boxes):
        cap=1236
        for j,(u,v,U,V) in enumerate(boxes):
            if i!=j and u>x and min(Y,V)>max(y,v)+3:
                cap=min(cap,u-3)
        if X>cap or Y>1754 or x<0:
            problems[i]=cap
    return problems
positions=[]
def track(self,xy,s,*args,**kwargs):
    if self._image.size==(1240,1754):positions.append(xy)
    return fit(self,xy,s,*args,**kwargs)
ImageDraw.ImageDraw.text=track
