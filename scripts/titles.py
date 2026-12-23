"""A single opening credit over the St. Johns. Composite in display RGB after grading."""
import math
from functools import lru_cache
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
ROOT=Path(__file__).resolve().parents[1]
FONTS=ROOT/'assets'/'fonts'
W,H=3840,2160
OFFSET=1370
HGT=H-OFFSET

def smooth(v):
    a=max(0.,min(1.,v))
    return a*a*(3-2*a)

def textline(draw,at,t,name,size,tracking,ink):
    font=ImageFont.truetype(str(FONTS/({'pala':'CrimsonText-Regular','georgia':'CrimsonText-Bold','times':'CrimsonText-Regular','segoeui':'Lato-Regular','segoeuisl':'Lato-Regular'}[name]+'.ttf')),size=size*2)
    adv=[font.getlength(c)+2*tracking for c in t]
    u,v=at
    x=u*2-(sum(adv)-2*tracking)/2
    for a,c in zip(adv,t):
        draw.text((round(x),v*2),c,fill=ink,font=font,anchor='ls')
        x+=a
    return int(round((sum(adv)-2*tracking)/2))

def layer(im):
    a=np.asarray(im.resize((W,HGT),Image.Resampling.LANCZOS)).astype(np.float32)
    opacity=a[:,:,3:4]/255.
    # Offset a duplicate of the type, blurred below the baseline, for bright ripples.
    shade=cv.GaussianBlur(opacity,(0,0),8.)
    shade=np.roll(shade,4,axis=0).clip(0,.77)[:,:,None]
    return np.ascontiguousarray(a[:,:,2::-1]*opacity),opacity+shade*(1.-opacity)

@lru_cache(maxsize=3)
def plate(style=0):
    f=lambda:Image.new('RGBA',(W*2,HGT*2))
    a=f();b=f()
    t=ImageDraw.Draw(a);d=ImageDraw.Draw(b)
    mid=W//2
    cream='#fff4df'
    gild='#efbf83'
    cool='#fbecda'
    if style==0:
        wid=textline(t,(mid,437),'THE LANDING AFTER THE GAME','pala',111,11,cream)
    elif style==1:
        wid=textline(t,(mid,433),'The Landing After the Game','georgia',133,3,cream)
    else:
        wid=textline(t,(mid,437),'THE LANDING AFTER THE GAME','times',118,15,cream)
    y=538
    span=textline(d,(mid,y),'JACKSONVILLE, FLORIDA     •     OCTOBER 27, 2018','segoeuisl' if style==2 else 'segoeui',39,8,cool)
    for side in [-1,1]:
        p0=round(mid+side*(.5*span+64))
        p1=round(mid+side*(.5*wid-10))
        if abs(p1-p0)>32:
            d.line((2*p0,2*(y-14),2*p1,2*(y-14)),fill=gild,width=5)
    x=np.linspace(-1,1,W,dtype=np.float32)
    y=np.arange(HGT,dtype=np.float32)
    falloff=(.47*np.exp(-((y-454.)/222.)**2)+.115*(y/HGT)**.97)
    dens=falloff[:,None,None]*(1.-.77*x[None,:,None]**4)
    return dens,layer(a),layer(b)

def add(frame,k,style=0):
    """k is the 1-based frame at 24 Hz. End the title before crossing the water."""
    t=(k-1)/24.
    if t>=7.52:return frame
    amt=smooth((7.25-t)/1.18)
    b=smooth((t-.96)/1.16)*amt
    c=smooth((t-1.67)/1.18)*amt
    if b<=0:return frame
    dens,(ink,alpha),(more,extra)=plate(style)
    v=frame[OFFSET:].astype(np.float32)
    v+=(np.array([18.,9.,4.],np.float32)-v)*dens*b
    v=v*(1.-b*alpha)+b*ink
    v=v*(1.-c*extra)+c*more
    frame[OFFSET:]=np.clip(v+.5,0,255).astype('uint8') if frame.dtype==np.uint8 else v
    return frame

if __name__=='__main__':
    import sys
    cv.setNumThreads(4)
    source=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'work'/'trial5'/'JAX_0125.png'
    rgb=cv.imread(str(source))
    for typ in range(3):
        view=add(rgb.copy(),114,typ)
        cv.imwrite(str(ROOT/'studies'/f'credit{typ}.png'),cv.resize(view,(1440,810),interpolation=cv.INTER_AREA))
