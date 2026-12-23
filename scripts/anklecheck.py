"""Check that the animated knit actually enters the sneaker.
Both groups are in the actor mesh. Intersect a patch of the shoe lining and
insole with the sock, and check that the cuff top lies inside the denim.
"""
from mathutils.bvhtree import BVHTree
import numpy as np
class Socks:
    def __init__(self, ob, ids):
        self.n=int(ob['Ankle knit'])
        self.m={8:12,16:16,20:28}[self.n]
        end={8:10,16:15,20:18}[self.n]*self.m
        self.ids=[]
        ob.data.calc_loop_triangles()
        all_tris=np.empty((len(ob.data.loop_triangles),3),np.int32)
        ob.data.loop_triangles.foreach_get("vertices",all_tris.ravel())
        def ref(q):
            assert np.all(np.diff(q)==1)
            rel=all_tris-int(q[0])
            sel=rel[(rel>=0).all(1)&(rel<len(q)).all(1)]
            return sel.tolist()
        for side in ('L','R'):
            shoe=ids(ob,'Select | Shoe.'+side)
            leg=ids(ob,'Select | Leg.'+side)
            jeans=leg[-4*self.n:]
            rim=shoe[end-3*self.m:end]
            cuff_faces=ref(jeans[self.n:])
            sole_faces=ref(rim)
            assert len(cuff_faces)==6*self.n-4 and len(sole_faces)==5*self.m-2, (ob.name,len(cuff_faces),len(sole_faces))
            self.ids.append((jeans,rim,cuff_faces,sole_faces))
        self.contacts=0
        self.stretch=1.
        self.missed=[]

    def check(self, points, frame):
        for side,(a,b,x,y) in enumerate(self.ids):
            cuff=points[a]
            sole=points[b]
            denim,top,angle,heel=cuff.reshape(4,self.n,3).mean(axis=1)
            axis=top-angle
            under=float(np.dot(top-denim,axis)/max(1.e-9,np.linalg.norm(axis)))
            self.stretch=min(self.stretch,under)
            sock=BVHTree.FromPolygons(cuff[self.n:].tolist(),x,all_triangles=True)
            foot=BVHTree.FromPolygons(sole.tolist(),y,all_triangles=True)
            if not sock.overlap(foot) or under<.008:
                self.missed.append((frame,side,under))
            self.contacts+=1

    def record(self):
        return {'contact_tests':self.contacts,'min_tuck_mm':round(self.stretch*1000,4),
                'misses':self.missed}
