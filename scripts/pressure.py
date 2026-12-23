"""Draw shallow folds as a rest-space displacement chart for the ball shirts.
The upper 768 rows wrap the torso, starting at the right seam. Each block
below it maps a sleeve from armhole down to the edge of the cuff. Midgrey
is the rest plane. Dividing by 255 and applying the scale in bias.py gives
the height in metres. Run with ordinary Python and the source dependencies.
"""
from pathlib import Path
import math
import numpy as np
import cv2
out=Path(__file__).resolve().parents[1]/'assets'/'cloth'

def s(v):
    u=np.clip(v,0.,1.)
    return (3.-2*u)*u*u
def hill(v):return np.exp(-v*v)
def fold(v,w=1.):
    # Rolled cloth has a high side, a short dark underside and a long return.
    return hill((v-.41)/w)-.783*hill((v+1.075)/(.775*w))-.168*hill((v-2.384)/(w*1.4))

def shirt():
    t=(np.arange(1280,dtype='f')[None,:]-6)/1267
    dy=np.arange(768,dtype='f')[:,None]
    h=1.51-.71*(dy-6)/755
    p=np.zeros((768,1280),'f')
    phi=math.tau*t
    # Tension across the chest is slight, strongest along the armhole.
    axial=1.69*phi-12.1*h
    p+=.019*np.cos(8*phi+.51*np.sin(axial)+13.*h)
    p+=.014*np.sin(13*phi-9.277*h-.568*np.cos(3*phi+8.*h))
    # Each of four corners pulls up a different set of softer bias folds.
    rng=np.random.default_rng(17296)
    for j,(side,rel) in enumerate([(0,1),(.5,-1),(.5,1),(1,-1)]):
        x=1.02*rel*((t-side+.5)%1-.5)
        for k in range(9):
            ramp=.959+.058*k+rng.uniform(-.022,.022)
            dc=.017 if k<2 else .049 if k>5 else .083
            dc+=rng.uniform(-.043,.044)
            length=rng.uniform(.073,.159)
            slope=rng.uniform(.18,.68)*(1 if k in (0,4,6,7) else -1)
            # Strain from the armpit fans toward the sternum.
            if k in (5,7,8):slope=(.63,.38,-.322)[(5,7,8).index(k)]
            if k==2 and j%2==0:slope=.77
            w=rng.uniform(.006,.0157)
            arc=rng.uniform(-.031,.023)
            u=(x-dc)/length
            live=(h-ramp-(x-dc)*slope-arc*np.sin(u*1.638)-.0039*np.sin(j*4.785+.63*k+61*x))
            mask=hill(u)*s((x+.051)/.047)*s((.264-x)/.084)
            p+=rng.uniform(.092,.212)*fold(live/w)*mask
        for k in range(3):
            orig=.038+k*.024+rng.uniform(-.006,.018)
            length=rng.uniform(.137,.241)
            edge=.965+.129*k+rng.uniform(-.05,.06)
            line=x-orig-(h-edge)*rng.uniform(-.393,.317)+.0117*np.sin(h*19.87+2.613*j+1.895*k)
            p+=.109*fold(line/.0119)*hill((h-edge)/length)
    p*=s((h-.848)/.082)*s((1.454-h)/.076)
    p*=s((dy-1)/4.)*s((765-dy)/5.)
    return p

def cuff(k):
    x=(np.arange(640,dtype='f')[None,:]-6)/627
    t=math.tau*x
    y=(np.arange(320,dtype='f')[:,None]-6)/307
    charge=.019*np.sin(20*t+.28*k-y*5.7)+.014*np.cos(8*t+y*3.4+k*.731)
    for j in range(8):
        b=.213+.079*j+.058*np.sin(k-1.28*j)
        width=.044+.018*np.cos(1.846*j+.31)
        rise=.115*np.sin(1.987*j-2*t+k)+.107*np.cos(t-.835*j)
        g=.5+.5*np.sin(t+.32*j+2.819*k)
        v=y-(b+rise)
        charge+=.163*fold(v/width)*g**3.1
    # Along-grain pull below the shoulder.
    charge+=.041*np.sin(7*t+2.41*y+1.027*k)+.031*np.cos(9.*t-3.1*y+1.61*k)
    charge*=s((y-.002)/.121)*s((.96-y)/.174)
    for h in (.917,.944):
        charge+=.141*fold((y-h)/.0049)*(.76+.24*np.cos(108.*t))
    charge*=s(x*120+1.46)*s((1.-x)*120+1.46)
    return charge

def draw(path):
    a=np.vstack([shirt(),np.hstack([cuff(0),cuff(1)])])
    assert a.shape==(1088,1280) and np.isfinite(a).all()
    field=np.uint8(np.clip(128.+255.*a+.5,0,255))
    field[:3]=128;field[-3:]=128
    assert cv2.imwrite(str(path),field,[cv2.IMWRITE_PNG_COMPRESSION,9])
    print('Folds',path.name,path.stat().st_size,np.percentile(field,[.05,5,50,95,99.95]))
if __name__=='__main__':
    draw(out/'Sewn.png')
