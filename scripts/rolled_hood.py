"""Sew the contrast binding to the top two rows of each rolled hood.
Match all poses in the garment's collar frame. Keep it below the jaw.
"""
from drape import Pattern,coordinates
from headroom import local
import numpy as np

def hood(p,cut,rows):
    c,a=local(p,cut)
    h=(p[rows]-c)@a.T*(1000./cut.s)
    ang=np.arange(16)*(np.pi/8.)
    x,y=np.cos(ang),np.sin(ang)
    back=np.maximum(0.,-y)
    curve=1.81*np.cos(3.*ang+cut.phase)+1.04*np.cos(5.*ang+cut.phase)
    z=-7.75+14.42*back-7.46*x*x-7.*np.maximum(y,0.)
    # The front falls away below the actual ribbed collar.
    h[3,:,2]=.29*h[3,:,2]+.71*(-55.+5.78*back+np.sin(4*ang+cut.phase)*4.)
    h[4,:,0]=.3*h[4,:,0]+.7*(117.+curve)*x
    h[4,:,1]=.26*h[4,:,1]+.74*(63.*y-63.+curve)
    h[4,:,2]=z-6.26+curve
    h[5,:,0]=.21*h[5,:,0]+.79*(102.+curve)*x
    h[5,:,1]=.26*h[5,:,1]+.74*(58.*y-62.+curve)
    h[5,:,2]=z+2.29+curve
    # Lay both edges on the same sloping fold, just proud of the knit.
    h[6]=.945*h[4]+.055*h[5]
    h[7]=.184*h[4]+.816*h[5]
    h[6:,:,:2]+=np.stack([x,y],axis=1)*.74
    h[6:,:,2]+=.79
    p[rows]=c+h@a*(cut.s*.001)

def finish(scene,whole=True):
    count=0
    for o in scene.objects:
        if not o.name.startswith('Fan ') or o.get('Detail')!='Portrait' or o.get('Jersey no.') is not None:continue
        if o.get('Hood binding'):continue
        cut=Pattern(o)
        if not cut.hood or len(cut.extras) not in (472,600):continue
        start=cut.n*2
        rows=cut.extras[start:start+128].reshape(8,16)
        test=coordinates(o.data.vertices)[rows].mean(1)
        assert test[0,2]+.17<test[4,2] and test[4,2]<test[5,2],(o.name,test[:,2])
        for b in [o.data.vertices,*[k.data for k in o.data.shape_keys.key_blocks]]:
            p=coordinates(b)
            hood(p,cut,rows)
            b.foreach_set('co',p.ravel())
        o.data.update()
        o['Hood binding']='Binding sewn to rolled edge'
        count+=1
    if whole:assert count==34,count
    print('Hood bindings',count,flush=True)
