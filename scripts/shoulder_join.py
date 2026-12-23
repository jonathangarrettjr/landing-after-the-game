"""Test the sewn deltoid joins for open edges and folded triangles in the actor's space."""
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

import deltoid,supporting_grips
from drape import unit
def join(me,t,arm,cap):
    # Every edge of the new annulus, including both boundaries, should
    # have one triangle on each side, in opposite winding order.
    upper=arm[np.flatnonzero(deltoid.loops()[0][:372]<4)]
    y=np.r_[cap[2:].ravel(),upper]
    region=t[np.isin(t,y).all(1)]
    seam=np.r_[cap[-1],arm[np.where(deltoid.loops()[0][:372]==0)[0]]]
    bridge=np.isin(region,seam).all(1)&(region.min(1)<arm[0])&(region.max(1)>=arm[0])
    assert bridge.sum()==len(seam),(me.name,arm[0],len(seam),bridge.sum(),region.shape)
    pairs=region[bridge]
    links=np.stack([pairs.ravel(),np.roll(pairs,-1,axis=1).ravel()],axis=1)
    edges={}
    for k,triangle in enumerate(region):
        for a,b in zip(triangle,np.roll(triangle,-1)):
            if a in seam or b in seam:
                assert (a,b) not in edges
                edges[a,b]=k
    assert all((b,a) in edges for a,b in edges)
    ab=np.array([[i,edges[b,a]] for (a,b),i in edges.items() if a<b])
    v,ii=np.unique(region,return_inverse=True)
    return v,ii.reshape(-1,3).tolist(),region,ab,bridge
def check(p,data):
    v,ii,r,ab,bridge=data
    b=BVHTree.FromPolygons(p[v].tolist(),ii,all_triangles=True)
    crossings=[(i,j) for i,j in b.overlap(b) if i<j and set(ii[i]).isdisjoint(ii[j])]
    x,y,z=p[r].transpose(1,0,2)
    q=np.cross(y-x,z-x)
    area=np.linalg.norm(q,axis=1)
    normal=q/np.maximum(area[:,None],1.e-8)
    dots=np.sum(normal[ab[:,0]]*normal[ab[:,1]],axis=1)
    angle=np.degrees(np.arccos(np.clip(dots.min(),-1.,1.)))
    lengths=np.linalg.norm(x-y,axis=1)
    return len(crossings),float(angle),float(.5*area[bridge].min()),float(lengths[bridge].max())

people={}
results={}
for n,o in actors.items():
    assert o.get('Armhole')
    cut=Pattern(o)
    t=np.empty((len(o.data.loop_triangles),3),'i')
    o.data.loop_triangles.foreach_get('vertices',t.ravel())
    sides=[]
    for side in 'RL':
        hand=np.flatnonzero(cut.z=='Fingers.'+side)
        if len(hand)!=1649:continue
        j=hand[0]-372
        cap=np.arange(np.flatnonzero(cut.z=='Arm.'+side)[0],j).reshape(5,-1)
        key=str(n)+side
        data=join(o.data,t,np.arange(j,j+372),cap)
        results[key]=dict(name=o.name,samples=0,panels=int(data[-1].sum()),peak=0.,frame=0.,area=1.e8,edge=0.,hits=0,frames=[])
        sides.append((key,data))
    people[n]=(o,sides,int(o['Performance period']),cut.s)
for i in range(0,max(j[2] for j in people.values())*div,step):
    s.frame_set(1+i//div,subframe=(i%div)/div)
    dg=bpy.context.evaluated_depsgraph_get()
    for n,(o,sides,period,sz) in people.items():
        if i>=period*div:continue
        p=coords(o.evaluated_get(dg).data).astype(float)*(1000./sz)
        for key,data in sides:
            r=results[key]
            hits,bend,area,length=check(p,data)
            r['samples']+=1
            r['hits']+=hits
            if hits and len(r['frames'])<4:r['frames'].append(1+i/div)
            if bend>r['peak']:
                r['peak']=bend
                r['frame']=1+i/div
            r['area']=min(r['area'],area)
            r['edge']=max(r['edge'],length)
(base/'work'/(name+'.json')).write_text(json.dumps(results,ensure_ascii=False))
print(len(people),'people',len(results),'arms',sum(r['samples'] for r in results.values()),'poses',sum(r['hits'] for r in results.values()),'intersections')
print('Worst angle',max((round(r['peak'],1),k) for k,r in results.items()),'minimum area',min(r['area'] for r in results.values()))
if 'require' in args:assert all(not r['hits'] and r['peak']<130. and r['area']>1. for r in results.values())
