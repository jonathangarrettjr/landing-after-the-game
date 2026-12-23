"""Compare moving locks against the clothes, upper arms, hands and bags
of the same wearer. Uses the evaluated vertices, in the actor's space.
The singer and bassist have a separate check in shoulder.py.
"""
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
    if a=='fitted':
        import headroom
        import crown_grain, forelocks
        chosen.update(headroom.SUBJECTS | crown_grain.leading | forelocks.SUBJECTS | {613,614})
assert chosen
def include(v):
    return v.startswith('Fan ') and int(v.split()[1]) in chosen
with bpy.data.libraries.load(str(base/'work'/file),link=False) as (a,b):
    b.objects=[v for v in a.objects if include(v)]
def attach(o):
    while o:
        if o.name not in s.objects:s.collection.objects.link(o)
        o=o.parent
actors={}
for o in b.objects:
    actors[int(o.name.split()[1])]=o
    attach(o)
    hook=o.modifiers.get('Fitted to head')
    if hook:attach(hook.object)
assert set(actors)==chosen, (chosen-set(actors),set(actors)-chosen)
def coords(me):
    pos=np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',pos.ravel())
    return pos
def tri(me):
    t=np.empty((len(me.loop_triangles),3),'i')
    me.loop_triangles.foreach_get('vertices',t.ravel())
    return t
def tree(p,tri):
    points,j=np.unique(tri,return_inverse=True)
    return BVHTree.FromPolygons(p[points].tolist(),j.reshape(-1,3).tolist(),all_triangles=True)
def near(t,p,lo,hi):
    # Remove triangles if all three corners lie to the same side of an axis-aligned box.
    for axis in (2,1,0):
        x=p[:,axis]
        ok=(x[t]>=lo[axis]).any(1)&(x[t]<=hi[axis]).any(1)
        t=t[ok]
        if not len(t):break
    return t
class Locks:
    def __init__(self,o):
        self.o=o
        self.period=int(o['Performance period'])
        self.parts=sidefit.regions(o)
        ix=tri(o.data)
        h=self.parts=='Hair'
        cl=np.isin(self.parts,['Coat','Layers','Harness','Satchel','Fingers.L','Arm.L','Fingers.R','Arm.R'])
        self.hair=ix[h[ix].all(1)]
        self.fab=ix[cl[ix].all(1)]
        self.ids=np.flatnonzero(h)
        self.mid=np.flatnonzero(cl)
        self.covered=0
        assert len(self.fab) and len(self.hair),o.name
        self.summary=dict(name=o.name,style=o['Hair'],rig=bool(o.get('Rig')),detail=o['Detail'],seed=str(o['Performance seed']),period=self.period,hits=[],samples=0)
    def check(self,frame,dg):
        me=self.o.evaluated_get(dg).data
        p=coords(me)
        assert len(p)==len(self.parts),self.o.name
        rec=self.summary
        rec['samples']+=1
        hp=p[self.ids]
        cloth=p[self.mid]
        if hp[:,2].min()>cloth[:,2].max():return
        fc=near(self.fab,p,hp.min(0),hp.max(0))
        if not len(fc):return
        cp=p[fc.reshape(-1)]
        hc=near(self.hair,p,cp.min(0),cp.max(0))
        if not len(hc):return
        self.covered+=1
        overlap=tree(p,hc).overlap(tree(p,fc))
        if not overlap:return
        a,b=np.array(overlap).T
        ctr=Counter(self.parts[fc[b,0]].tolist())
        xyz=p[hc[a].ravel()]
        hit=[frame,len(a),dict(ctr),np.round(xyz.min(0).astype(float),5).tolist(),np.round(xyz.max(0).astype(float),5).tolist()]
        rec['hits'].append(hit)
crowd={n:Locks(o) for n,o in actors.items()}
print('Examining',len(crowd),'people',round(time.monotonic()-start,2),flush=True)
for i in range(0,max(j.period for j in crowd.values())*div,step):
    s.frame_set(1+i//div,subframe=(i%div)/div)
    dg=bpy.context.evaluated_depsgraph_get()
    for q in crowd.values():
        if i<q.period*div:q.check(1+i/div,dg)
    if i%(step*18)==0:
        print('At',round(1+i/div,2),sum(len(q.summary['hits'])>0 for q in crowd.values()),round(time.monotonic()-start,2),flush=True)
result={i:l.summary for i,l in crowd.items()}
(base/'work'/(name+'.json')).write_text(json.dumps(result,ensure_ascii=False),encoding='utf8')
cases={i for i,t in result.items() if t['hits']}
for n in sorted(cases)[:15]:
    r=result[n];print(n,r['style'],len(r['hits']),max(r['hits'],key=lambda q:q[1]))
print('Checked',len(result),sum(r['samples'] for r in result.values()),'contacts',len(cases),round(time.monotonic()-start,2),flush=True)
if 'require' in args:assert not cases
