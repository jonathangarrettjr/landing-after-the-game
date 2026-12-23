"""Attach the buttons of the supporters' polo shirts to the moving fabric.

The folded tabs have three pairs of vertices each. The free corners on the
older cut were too far forward for the button backs to meet the chest.
Use the actual triangles of the upper shirt as the backing surface.
"""
from mathutils.bvhtree import BVHTree
import numpy as np
from drape import Pattern, coordinates, smooth, unit

def maybe(o):
    if not o.name.startswith('Fan ') or not o.get('Top design','').endswith('/25'):return False
    n=int(o['Performance seed'])
    return (n%4==1 or n%9==2) and o.get('Detail')=='Portrait'

def parts(o,b,p):
    # Each rounded button has a lower pole, three loops of six, and a top pole.
    dist=np.linalg.norm(p[19:]-p[:-19],axis=1)
    close=(abs(dist-.009*b.s)<.0007)&(b.z[:-19]=='Layers')
    possible=np.flatnonzero(close[:-40]&close[20:-20]&close[40:])
    for k in possible:
        if k<60 or k+60>len(p):continue
        dots=np.arange(k,k+60).reshape(3,20)
        shape=p[dots]
        rise=np.linalg.norm(np.diff(shape.mean(1),axis=0),axis=1)
        if np.all(rise>.025) and np.all(rise<.079) and np.max(np.ptp(shape,axis=1))<.015:
            return dots,np.arange(k-60,k).reshape(2,30)
    return None,None

def triangles(me):
    tr=np.empty((len(me.loop_triangles),3),'i')
    me.loop_triangles.foreach_get('vertices',tr.ravel())
    return tr

class Surface:
    def __init__(self,tr,indices):
        self.ids,ix=np.unique(tr[np.isin(tr,indices).all(1)],return_inverse=True)
        self.tri=ix.reshape(-1,3).tolist()
        assert self.tri
    def tree(self,pos):
        return BVHTree.FromPolygons(pos[self.ids].tolist(),self.tri,all_triangles=True)

def sleeve(p,rows,s):
    # For the seated guest who speaks with the right hand, soften the
    # bend on the outside of the sleeve as the elbow swings forward.
    # Distribute the extension over the three panels above the cuff.
    q=p[rows].astype(float)
    v=q[5]-q[4]
    gap=np.linalg.norm(v,axis=1)/s
    t=smooth((gap-.027)/.032)
    f=(np.roll(t,1)+2*t+np.roll(t,-1))*.25
    step=v*f[:,None]
    for k,weight in [(2,.038),(3,.13),(4,.315)]:
        p[rows[k]]=q[k]+weight*step

def place(p,b,dots,fold,surface):
    tree=surface.tree(p)
    v=p[dots].astype(float)
    c=v.mean(1)
    shirt=p[b.rows[-1]]
    outward=unit(shirt[len(shirt)//4]-shirt.mean(0))
    across=unit(p[fold[1,1]]-p[fold[0,1]])
    s=b.s
    def seat(q,d):
        m,n,_,_=tree.find_nearest(q)
        n=np.array(n)
        if n@outward<0:n=-n
        return np.array(m)+n*(s*d)
    run=unit(c[-1]-c[0])
    # At each end of the strip keep a narrow margin beyond the buttons.
    for i in range(3):
        q=c[i]+s*run*[-.013,0.,.012][i]
        centre=seat(q,.00142)
        for j in range(2):
            border=q+(2*j-1)*s*.0164*across
            p[fold[j,2*i]]=centre
            p[fold[j,2*i+1]]=seat(border,-.00088)
        p[dots[i]]=v[i]+(seat(c[i],.00115)-c[i])

def tailor(o):
    if not maybe(o) or o.get('Placket fitted'):return False
    b=Pattern(o)
    me=o.data
    dots,fold=parts(o,b,coordinates(me.vertices))
    if dots is None:return False
    surface=Surface(triangles(me),b.torso)
    for row in [me.vertices]+[k.data for k in me.shape_keys.key_blocks]:
        p=coordinates(row)
        place(p,b,dots,fold,surface)
        if int(o['Performance seed'])==16401:
            sleeve(p,b.sleeves[0],b.s)
        assert np.isfinite(p).all()
        row.foreach_set('co',p.ravel())
    me.update()
    o['Placket fitted']='Folded edge with three sewn buttons'
    return True

def finish(s):
    number=sum(tailor(o) for o in s.objects)
    print('Polo shirts',number,flush=True)
    assert sum(bool(o.get('Placket fitted')) for o in s.objects)==55

