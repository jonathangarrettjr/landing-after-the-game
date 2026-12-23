"""Continuity at the hand, elbow and prop on every supporting toast."""
from pathlib import Path
import bpy
import sys,json,time
import numpy as np
from collections import Counter
from mathutils.bvhtree import BVHTree
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
import sidefit
args=sys.argv[sys.argv.index('--')+1:]
name=args[0]
step=int(args[1])
div=next((int(q[4:]) for q in args if q.startswith("div=")),1)
start=time.monotonic()
file=next((q[6:] for q in args if q.startswith("scene=")),"Performance Master.blend")
s=bpy.context.scene
s.render.threads_mode='FIXED';s.render.threads=2
chosen={int(i) for i in args[2:] if i.isnumeric()}
for a in args:
    if a.startswith('group='):
        i,n=map(int,a[6:].split(':'))
        chosen.update(range(i+5,1122,n))
    if a.startswith('names='):
        chosen.update(json.loads((base/'work'/a[6:]).read_text(encoding='utf8')))
assert chosen
def include(v):
    return v.startswith('Fan ') and int(v.split()[1]) in chosen
with bpy.data.libraries.load(str(base/'work'/file),link=False) as (a,b):
    b.objects=[v for v in a.objects if include(v.split(' |  ')[-1]) and v.startswith('Fan ')]
def attach(o):
    while o:
        if o.name not in s.objects:s.collection.objects.link(o)
        o=o.parent
actors={}
for o in b.objects:
    if o.name.startswith('Head'):attach(o);continue
    actors[int(o.name.split()[1])]=o
    attach(o)
    hook=o.modifiers.get('Fitted to head')
    if hook:attach(hook.object)
assert set(actors)==chosen, (chosen-set(actors),set(actors)-chosen)
def coords(me):
    pos=np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',pos.ravel())
    return pos
from drape import Pattern

from drape import coordinates,unit
import supporting_grips
def pick(ix):
    a,b=np.unique(ix,return_inverse=True)
    return a,b.reshape(-1,3).tolist()

def at(p,side):
    return BVHTree.FromPolygons(p[side[0]].tolist(),side[1],all_triangles=True)

class Subject:
    def __init__(self,n,o):
        self.n,self.o=n,o
        cut,key,self.d,arm,gear,sl,front,cup=supporting_grips.indices(o)
        self.arm=arm
        self.cup=cup
        self.scale=1000./cut.s
        self.period=int(o['Performance period'])
        self.v=supporting_grips.template(key)[5]
        self.rest=supporting_grips.template(key)[6][:,2]
        tri=np.zeros((len(o.data.loop_triangles),3),'i')
        o.data.loop_triangles.foreach_get('vertices',tri.ravel())
        skin=tri[(tri.min(1)>=arm.min())&(tri.max(1)<=arm.max())]
        self.j=arm.min()
        self.h=skin[(self.rest[skin-self.j]>-90).all(1)]
        self.hand=pick(self.h)
        self.glass=pick(tri[(tri.min(1)>=cup.min())&(tri.max(1)<=cup.max())])
        self.wrist=np.where((self.v[:,2]>.39)&(self.v[:,2]<.79))[0]
        self.width=(self.v[self.wrist,2]-.53)
        self.rows=[]
        self.side=key
        self.target=sl
        self.role=cut.role
    def test(self,p,f):
        g=p[self.cup]
        h=p[self.arm]
        C,B=supporting_grips.axis(g,self.d)
        R,U,z=B
        W=C+58.*R-83.*U
        palm=h[(self.rest>7.)&(self.rest<32.)].mean(0)
        F=unit(W-h[self.wrist].mean(0))
        alpha=np.degrees(np.arccos(np.clip(F@U,-1,1)))
        hb=at(p,self.hand)
        overlap=hb.overlap(hb)
        folds=[(i,j) for i,j in overlap if i<j and set(self.h[i]).isdisjoint(self.h[j])]
        wt=[k for k in folds if self.rest[self.h[k[0]]-self.j].mean()<39.]
        where=[] if not folds else (self.h[list(folds[0])]-self.j).reshape(-1).tolist()
        cg=at(p,self.glass)
        hits=cg.overlap(hb)
        dr=(h[372:]-C)@B.T
        H=(g.mean(1)-C)@z
        radius=np.linalg.norm(g-g.mean(1,keepdims=True),axis=2).mean(1)
        err=np.interp(dr[:,2],H[:7],radius[:7])-np.linalg.norm(dr[:,:2],axis=1)
        comp=np.max(err[(dr[:,2]>=H[0])&(dr[:,2]<=H[-1])])
        self.rows.append([f,round(float(alpha),2),len(folds),len(wt),len(hits),round(float(comp),3),round(float(z[2]),4),where])
people={n:Subject(n,o) for n,o in actors.items()}
if 'keys' in args:
    for n,g in people.items():
        for j,k in enumerate(g.o.data.shape_keys.key_blocks[:-1]):
            g.test(coordinates(k.data)*g.scale,j)
else:
    for i in range(0,max(j.period for j in people.values())*div,step):
        s.frame_set(1+i//div,subframe=(i%div)/div)
        dg=bpy.context.evaluated_depsgraph_get()
        for g in people.values():
            if i<g.period*div:g.test(coords(g.o.evaluated_get(dg).data)*g.scale,1+i/div)
        if i%(18*div)==0:print(i,round(time.monotonic()-start,1),flush=True)
result={n:g.rows for n,g in people.items()}
q=np.array([x[:7] for r in result.values() for x in r])
print('Rows',len(q),np.percentile(q,[0,50,100],axis=0),flush=True)
(base/'work'/(name+'.json')).write_text(json.dumps(result),encoding='utf8')

if 'require' in args:
    assert all(v[1]<60. and v[2]==v[3]==0 and v[4]>0 and v[5]<.6 and v[6]>.998 for rows in result.values() for v in rows)
