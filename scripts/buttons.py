"""Attach the stage jacket buttons, shirt studs and belt rivets to the
triangles of their own cloth. The shape keys keep the attachment during
performance. No constraints, hidden stand-ins or Python callbacks are used.
"""
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from sidefit import regions
from suede import patterns

def unit(v):
    return v/max(1.e-9,np.linalg.norm(v))

class Swatch:
    def __init__(self,tri,pts):
        self.idx=np.unique(tri)
        self.tri=np.asarray(tri)
        bare=np.searchsorted(self.idx,tri)
        self.tree=BVHTree.FromPolygons(pts[self.idx].tolist(),bare.tolist(),all_triangles=True)

    def locate(self,p,ids,radius,style):
        # Record a triangle once, and use the same triangle in each pose.
        centre=p[ids].mean(0)
        point,normal,index,distance=self.tree.find_nearest(Vector(centre))
        verts=self.tri[index]
        a,b,c=p[verts].astype('d')
        uv=np.linalg.lstsq(np.stack([b-a,c-a],1),np.array(point)-a,rcond=None)[0]
        weights=np.clip([1.-uv.sum(),*uv],.0,1.)
        weights/=weights.sum()
        face=unit(np.cross(b-a,c-a))
        sign=1 if face@(centre-np.array(point))>=0 else -1
        if style in ('Lapel','Shirt'):sign=1 if face[1]>=0 else -1
        return ids,verts,weights,sign,radius,style

class Jacket:
    def __init__(self,o):
        self.o=o
        m=o.data
        zone=regions(o)
        pts=np.empty((len(m.vertices),3),'f')
        m.vertices.foreach_get('co',pts.ravel())
        tri=np.empty((len(m.loop_triangles),3),'i')
        m.loop_triangles.foreach_get('vertices',tri.ravel())
        self.links=[]
        def sw(*sections):
            sel=np.zeros(len(pts),bool)
            for v in sections:sel[v]=True
            return Swatch(tri[sel[tri].all(1)],pts)
        def bind(surface,start,n,radius,style):
            ids=np.arange(start,start+n)
            assert (zone[ids]=='Layers').all()
            self.links.append(surface.locate(pts,ids,radius,style))
        if o['Role'] in ('vocal','guitar'):
            _,sides=patterns(m,zone)
            broad=sw(zone=='Coat')
            shirt=sw(*[np.arange(j,j+24) for j in sides])
            for panel in sides:
                collar=sw(np.arange(panel+48,panel+58))
                bind(collar,panel+66,26,.00783,'Lapel')
                for j in range(4):
                    bind(broad,panel+92+j*20,20,.00537,'Coat')
            if o['Role']=='guitar':
                for j in range(6):
                    bind(shirt,sides[1]+172+j*14,14,.00474,'Shirt')
        # Belt through the ten studs, immediately above the buckle.
        b=np.where(zone=='Layers')[0][-1]+1-48-140-48
        ids=np.arange(b,b+48)
        assert np.ptp(pts[ids,2])<.068,(o.name,b)
        self.belt=sw(ids)
        for j in range(10):
            bind(self.belt,b+48+j*14,14,.00409,'Belt')

    def place(self,p):
        z=np.array([0.,0.,1.])
        for ids,vertices,bary,sign,radius,style in self.links:
            t=p[vertices].astype('d')
            center=bary@t
            a,b,c=t
            surface=sign*unit(np.cross(b-a,c-a))
            xaxis=unit(np.cross(z,surface))
            yaxis=np.cross(surface,xaxis)
            # Reuse the three rings of the original button. The unseen
            # shank goes through the fabric and the rim has a rolled edge.
            n=(len(ids)-2)//3
            a=np.arange(n)*2.*np.pi/n+.256
            round=np.cos(a)[:,None]*xaxis+np.sin(a)[:,None]*yaxis
            rolled=np.stack([round*.757+surface*.099,
                             round+.371*surface,
                             round*.805+.586*surface])
            p[ids[0]]=center-.00335*surface
            p[ids[1:-1]]=center+radius*rolled.reshape(-1,3)
            p[ids[-1]]=center+radius*.674*surface

    def sew(self):
        o=self.o;m=o.data
        v=np.empty((len(m.vertices),3),'f')
        for block in [m.vertices]+[k.data for k in m.shape_keys.key_blocks]:
            block.foreach_get('co',v.ravel())
            self.place(v)
            block.foreach_set('co',v.ravel())
        m.update()
        o['Fastenings']=len(self.links)
        print('Fastened',o.name,len(self.links),flush=True)

def sew(scene):
    for ob in scene.objects:
        if ob.type=='MESH' and ob.name.startswith('Live ') and ob.get('Hand contour') and not ob.get('Fastenings'):
            Jacket(ob).sew()

def turn_post(c0,c1):
    v=np.cross(c0,c1)
    K=np.array([[0.,-v[2],v[1]],[v[2],0.,-v[0]],[-v[1],v[0],0.]])
    return np.eye(3)+K+K@K/(1.+c0@c1)

def follow_folds(o):
    """Move a button as one piece when a deep underarm fold pulls its base away."""
    if not o.get('Fastenings'):return []
    m=o.data
    if not m.shape_keys:return []
    anchors=Jacket(o).links
    assert len(anchors)==o['Fastenings']
    keys=m.shape_keys.key_blocks
    work=[]
    for j,(ix,tri,bary,sign,r,kind)in enumerate(anchors):
        # The original local coordinate on the garment is preserved. A
        # small amount of give is left in the stitch on ordinary gestures.
        sel=np.r_[ix[0],ix[-1],tri]
        pts=np.array([[k.data[int(t)].co[:]for t in sel]for k in keys[:-1]],dtype=float)
        shank,face,a,b,c=pts.transpose(1,0,2)
        seam=np.einsum('j,ijk->ik',bary,pts[:,2:])
        unit=lambda x:x/np.linalg.norm(x,axis=-1,keepdims=True)
        cloth=unit(np.cross(b-a,c-a))*sign
        dist=np.sum((seam-shank)*cloth,axis=1)
        slide=np.linalg.norm((seam-shank)-dist[:,None]*cloth,axis=1)
        marks=(slide>.0018)|(dist<.0015)
        if not marks.any():continue
        assert not marks[0] and not marks[-1]
        # Carry the rigid button through the fold. Start easing one
        # secondary pose before the pull, and relax one pose after it.
        weight=np.maximum(marks.astype(float),.5*(np.roll(marks,1)|np.roll(marks,-1)))
        for i in np.flatnonzero(weight):
            assert i>0
            normal=cloth[i]
            old=unit(face[i]-shank[i])
            f=weight[i]
            centre=shank[i]+f*(seam[i]-normal*.00335-shank[i])
            axis=unit(old+f*(normal-old))
            rot=turn_post(old,axis)
            src=keys[i].data
            raw=np.array([src[int(v)].co[:]for v in ix])
            out=(raw-shank[i])@rot.T+centre
            shift=float(np.linalg.norm(out-raw,axis=1).max()*1000.)
            assert shift<6. and np.isfinite(out).all()
            work.append(dict(block=int(i),button=j,first=int(ix[0]),count=len(ix),peak_mm=shift))
            for pos,v in zip(ix,out):src[int(pos)].co=v
    if work:m.update()
    print('Fastener fit',o['Role'],len(anchors),len(work),flush=True)
    return work
def final_fitting(scene):
    group=[o for o in scene.objects if o.type=='MESH' and o.get('Fastenings')]
    assert len(group)==5
    return {o['Role']:follow_folds(o) for o in group}

