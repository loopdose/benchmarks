"""Protect page text from overlapping stamps."""
from pathlib import Path
import json,os,hashlib
from multiprocessing import Pool
from PIL import Image
import repair as r

paste=Image.Image.paste
def protected(self,im,box=None,mask=None):
    global moved,stamped
    if self.size==(1240,1754) and isinstance(mask,Image.Image) and mask.mode=='RGBA':
        stamped=True
        def free(pos):
            x,y=pos
            return (0<=x<=1240-im.width and 0<=y<=1754-im.height and
                all(x+im.width+6<a or c+6<x or y+im.height+6<b or d+6<y for a,b,c,d in r.drawing))
        if not free(box):
            moved=True
            box=next(pos for y in range(box[1],1450,10) for pos in [(30,y),(1210-im.width,y)] if free(pos))
        assert free(box)
    return paste(self,im,box,mask)
Image.Image.paste=protected

