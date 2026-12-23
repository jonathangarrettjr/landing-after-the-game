"""Stage costume fittings. Fit each coat above the musician's own belt.
Drape the two leather straps across the animated shoulder and back.
All adjustments live in ordinary mesh and shape-key data.
"""
import numpy as np
from sidefit import regions,section
from drape import coordinates,unit,smooth
from buttons import Jacket
from suede import patterns

class Lining:
    def __init__(self,o):
        self.o=o
        self.role=o['Role']
        self.z=z=regions(o)
        me=o.data
        t,s=section(me,z=='Coat')
        assert len(t)==638
        self.rows=t[:360].reshape(9,40)
        self.t=t
        self.sleeves=s
        self.tape=np.where(z=='Harness')[0]
        self.belt=np.where(z=='Layers')[0][-236:-188]
        self.details=None
        if self.role in ('guitar','vocal'):
            _,sides=patterns(me,z)
            self.details=np.r_[sides[0]:sides[0]+48,sides[1]:sides[1]+48]
        self.phase=dict(vocal=-.57,guitar=1.8,keys=3.34,bass=.7,drums=5.2)[self.role]
        self.theta=np.arange(40)*np.pi/20.
        self.angle=np.stack((np.cos(self.theta),np.sin(self.theta)),0)
        self.narrow=self.role in ('vocal','bass')
        self.jacket=Jacket(o)
        self.start=None
    def hem(self,p):
        r=p[self.rows].astype(float)
        centre=r.mean(1)
        a=centre[:,2]
        u=np.clip((a-a[0])/(a[-1]-a[0]),0.,1.)[:,None]
        X=unit(self.angle[0]@r[0,:,:2])
        Y=unit(self.angle[1]@r[0,:,:2])
        c,d=self.angle
        # Keep the edge over the leather belt. Lose the short fold that
        # used to flare out and then turn inward just above the buckle.
        heel=r[0,:,:2]-centre[0,:2]
        waist=self.angle@heel/20
        m=np.linalg.norm(waist,axis=1)
        L=(.96 if self.narrow else .965)*m[0]
        target=np.array([L,.128])
        first=centre[0,:2]+((self.angle.T*target)@np.stack((X,Y)))+.26*(heel-self.angle.T@waist)
        # Slight asymmetric tension as the jacket rises to the first rib.
        # The shirt panel and the narrow piping move with the same surface.
        upper=r[-1,:,:2]
        sides=u[:,:,None]
        edge=(1.-sides)*first+sides*upper
        dy=np.sin(u*np.pi)**1.7
        depth=(.0028 if self.narrow else .0018)
        shape=dy*(-depth-.0066*c[None,:]**2+.0016*np.sin(4*self.theta+u*4.6+self.phase))
        direction=c[:,None]*X+d[:,None]*Y
        edge+=shape[:,:,None]*direction
        edge+=.128*(r[:,:,:2]-edge)*np.sin(u[:,:,None]*np.pi)
        diff=edge-r[:,:,:2]
        # Keep the minimum vertical separation at folds in the short jacket.
        out=r.copy()
        out[:,:,:2]=edge
        out[:,:,2]=centre[:,None,2]+(r[:,:,2]-centre[:,None,2])*(1.-.38*dy)
        p[self.rows]=out
        if self.details is not None:
            ii=self.details
            row=p[ii].astype(float)
            z=row[:,2]
            levels=np.clip(np.searchsorted(a,z)-1,0,len(r)-2)
            blend=np.clip((z-a[levels])/(a[levels+1]-a[levels]),0.,1.)
            mid=centre[levels,:2]*(1.-blend[:,None])+blend[:,None]*centre[levels+1,:2]
            x=((row[:,:2]-mid)@X)/m[0]
            angle=np.arccos(np.clip(x,-.96,.96))*20./np.pi
            j=angle.astype(int)
            frac=angle-j
            def step(k):
                return (1.-frac)[:,None]*diff[k,j]+frac[:,None]*diff[k,j+1]
            slope=step(levels)*(1.-blend[:,None])+step(levels+1)*blend[:,None]
            p[ii,:2]+=slope
        if self.tape.size:self.harness(p)
        self.jacket.place(p)
    def harness(self,p):
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        if self.start is None:
            me=self.o.data
            tr=np.empty((len(me.loop_triangles),3),'i')
            me.loop_triangles.foreach_get('vertices',tr.ravel())
            mask=np.zeros(len(p),bool)
            mask[self.t]=True
            self.start=np.searchsorted(self.t,tr[mask[tr].all(1)]).tolist()
        tree=BVHTree.FromPolygons(p[self.t].tolist(),self.start,all_triangles=True)
        tape=self.tape
        lead=tape[:188].reshape(47,4)
        pins=tape[1844:].reshape(4,2,8)
        edges=tape[188:1844].reshape(46,36)
        band=p[lead].astype(float)
        normal=unit((band[:,2]+band[:,3])-(band[:,0]+band[:,1]))
        # Work from the inside edge on both sides. Sample the span across
        # the shoulder as well as each edge at the turns around the back.
        def lift(x,n):
            q,face,_,d=tree.ray_cast(Vector(x+n*.062),Vector(-n),.067)
            if q is None:return .0
            return max(0.,.062-d+.0026)
        offset=np.zeros(47)
        for j in range(2,45):
            for u in np.linspace(.0,1.,5):
                a=band[j,0]*(1.-u)+band[j,1]*u
                offset[j]=max(offset[j],lift(a,normal[j]))
        # Fair the profile across short gaps. The thread, leather binding
        # and buckle each use the same motion as their attachment points.
        for _ in range(3):
            offset[1:-1]=np.maximum(offset[1:-1],(offset[:-2]+offset[2:])*.5)
        # The crossbar extends slightly past the leather. Leave room for
        # its endcaps, which rest above the outside of the strap.
        offset[2:10]+=np.array([.0005,.00125,.00235,.0026,.0026,.00235,.00125,.0005])
        shift=normal*offset[:,None]
        for j in range(2,45):
            if j>=33 or j<7:
                for u in (.25,.5,.75):
                    n=unit((1.-u)*normal[j]+u*normal[j+1])
                    for v in (.0,.5,1.):
                        a=band[j,0]*(1.-v)+band[j,1]*v
                        b=band[j+1,0]*(1.-v)+band[j+1,1]*v
                        q=(1.-u)*(a+shift[j])+u*(b+shift[j+1])
                        d=lift(q,n)
                        if d>0:
                            shift[j]+=d*n
                            shift[j+1]+=d*n
        assert np.linalg.norm(shift,axis=1).max()<.04
        p[lead]+=shift[:,None]
        for a,b in [(0,5),(10,14),(18,23),(28,32)]:
            width=b-a
            p[edges[:,a:b]]+=shift[:-1,None]
            p[edges[:,b:b+width]]+=shift[1:,None]
        p[pins[0]]+=shift[4]
        p[pins[1]]+=shift[7]
        p[pins[2:,0]]+=shift[4]
        p[pins[2:,1]]+=shift[7]
    def apply(self):
        o=self.o
        m=o.data
        assert 'Stage hem' not in o
        for block in [m.vertices]+[k.data for k in m.shape_keys.key_blocks]:
            p=coordinates(block)
            self.hem(p)
            block.foreach_set('co',p.ravel())
        for poly in m.polygons:
            if len(poly.vertices)==40 and poly.vertices[0] in self.rows[0]:poly.use_smooth=False
        m.update()
        o['Stage hem']='Lower coat, trim and fasteners'
def refit(o):
    if not o.get('Stage hem'):Lining(o).apply()

def dress(scene):
    cast=[o for o in scene.objects if o.type=='MESH' and o.name.startswith('Live ') and o.get('Hand contour')]
    assert len(cast)==5
    for o in cast:refit(o)

