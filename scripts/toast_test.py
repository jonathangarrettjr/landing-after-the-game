"""Evaluate the cup, finger contacts and wrist in the detailed gesture."""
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
    b.objects=[v for v in a.objects if include(v.split(' |  ')[-1]) and (v.startswith('Fan ') or v.startswith('Head  |'))]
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
from headroom import local
from drape import coordinates,unit
from headroom import local
from pathlib import Path
from math import acos, degrees
from mathutils.bvhtree import BVHTree
from collections import Counter
N=864
o=actors[N]
cut=Pattern(o)
me=o.data
j=np.flatnonzero(cut.z=='Fingers.R')[0]-372
arm=j+np.arange(2021)
cup=j+2021+np.arange(176).reshape(11,16)
sl=cut.sleeves[0]
t=np.zeros((len(me.loop_triangles),3),'i')
me.loop_triangles.foreach_get('vertices',t.ravel())
with np.load(base/'assets/portraits/knuckles.npz') as e:
    r=e["frest"].astype(float)*1000.
body=np.ones(len(me.vertices),bool)
body[np.r_[arm,cup.ravel()]]=False
skin=np.isin(t,arm).all(1)
grip=np.isin(t,cup.ravel()).all(1)
fore=skin&np.isin(t,arm[(r[:,2]>-93.)&(r[:,2]<29.)]).all(1)
hand=skin&np.isin(t,arm[r[:,2]>-82.]).all(1)
rest=t[body[t].all(1)]
shaft=t[fore]
R=t[hand]
liquid=t[grip]
def tree(q,ix):
    pts,links=np.unique(ix,return_inverse=True)
    return BVHTree.FromPolygons(q[pts].tolist(),links.reshape(-1,3).tolist(),all_triangles=True)
def self_hits(q,ix):
    b=tree(q,ix)
    a=b.overlap(b)
    return [(i,j) for i,j in a if i<j and set(ix[i]).isdisjoint(ix[j])]
def external(q,ix,ct):
    pts=q[ix]
    lo=ct.min(0);hi=ct.max(0)
    return ix[((pts.max(1)>=lo)&(pts.min(1)<=hi)).all(1)]
def examine(p):
    g=p[cup]
    A=unit(g[-1].mean(0)-g[0].mean(0))
    H=g.mean(1)@A
    radius=np.linalg.norm(g-g.mean(1,keepdims=True),axis=2)
    fingers=p[arm[372:]]
    pos=fingers@A
    local=fingers-g[0].mean(0)
    dr=local-(local@A)[:,None]*A
    axis_height=H[-1]-H[0]
    kerb=np.interp(pos,H[:7],radius[:7].max(1))
    comp=kerb-np.linalg.norm(dr,axis=1)
    clip=(comp>0)&(pos>H[0])&(pos<H[-1])
    mm=float(comp.max())
    cs=tree(p,liquid)
    cap=external(p,rest,g.reshape(-1,3))
    other=cap[[j for _,j in cs.overlap(tree(p,cap))]] if len(cap) else []
    extrude=Counter(cut.z[other].ravel().tolist()) if len(other) else {}
    wrist_frames=self_hits(p,shaft)
    all_frames=self_hits(p,R)
    x,y,z=p[shaft].transpose(1,0,2)
    area=.5*np.linalg.norm(np.cross(x-y,z-y),axis=1)
    w=p[arm[np.abs(r[:,2])<6.5]]
    _,_,ax=np.linalg.svd(w-w.mean(0),full_matrices=False)
    spans=sorted(np.ptp(w@ax.T,axis=0),reverse=True)
    alpha=unit(p[sl[-1]].mean(0)-p[sl[-6]].mean(0))
    cc=unit(g[0,0]-g[0,8])
    yy=unit(g[0,4]-g[0,12])
    palm=unit(np.cross(A,.94*cc+.126*yy))
    bend=degrees(acos(np.clip(alpha@palm,-1,1)))
    self_at=np.array([r[idx-j,2].mean() for i,h in all_frames for idx in [R[i],R[h]]])
    arc=0 if len(all_frames)==0 else int(np.sum(self_at<36.))
    idx=R[[i for i,h in all_frames]+[h for i,h in all_frames]]-j
    if len(idx):sample=np.unique(idx)[:7].tolist()
    else:sample=[]
    return dict(bend=bend,skin_folds=len(wrist_frames),base_folds=arc,hand_folds=len(all_frames),fold_at=sample,span=spans[:2],area=float(area.min()),contact=len(cs.overlap(tree(p,R))),intrusion=mm,points=int(clip.sum()),tilt=degrees(acos(np.clip(A[2],-1,1))),height=axis_height,radius=float(radius.max()),body=extrude)
records=[]
for tick in range(0,o['Performance period']*div,step):
    s.frame_set(1+tick//div,subframe=(tick%div)/div)
    dg=bpy.context.evaluated_depsgraph_get()
    p=coords(o.evaluated_get(dg).data).astype(float)*(1000./cut.s)
    x=examine(p)
    records.append(dict(frame=1+tick/div,**x))
    if tick%(12*div)==0:print(tick,x,flush=True)
for k in ('skin_folds','base_folds','hand_folds','bend','intrusion','points','span','area','contact','radius','tilt','height'):
    z=np.array([x[k] for x in records])
    print(k,z.min(0),z.max(0),flush=True)
print('cup vs body',sum(bool(x['body']) for x in records),flush=True)
(base/'work'/(name+'.json')).write_text(json.dumps(records),encoding='utf8')

if 'require' in args:
    assert all(not x['hand_folds'] and not x['body'] and x['contact']>0 and x['tilt']<4. and x['bend']<45. and x['intrusion']<.5 for x in records)
