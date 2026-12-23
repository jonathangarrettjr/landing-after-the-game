"""Confirm a continuous join from the collar to the folded hood on
evaluated garment shapes, including shoulder and elbow rotation."""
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

from fleece import seam
wear={}
stats={}
planes={}
def normal(ring):
    # The stitched rings are closed. Fit through all points so the local
    # axis is insensitive to a small wrinkle in the knit on either side.
    centred=ring-ring.mean(0)
    z=np.linalg.svd(centred,full_matrices=False)[2][-1]
    if z[2]<0:z=-z
    assert z[2]>.69
    return z
def drop(seam,lip,chest,collar):
    # A body dip rotates the top of the entire garment. Project the nine
    # offsets onto BOTH the upper chest and the inclined neck rib. Retain
    # vertical measurements too, so the effect of the lean is inspectable.
    d=seam-lip
    return d@normal(chest),d@normal(collar),d[:,2]
for n,o in actors.items():
    assert o.get('Hood seam')
    cut=Pattern(o)
    ix,base_rib=seam(cut)
    planes[n]=cut.rows[-1],cut.torso[-2*cut.n:-cut.n]
    tip=cut.extras[cut.n*2:cut.n*2+128].reshape(8,16)
    corners=tip[5,ix]
    assert (cut.z[base_rib]=='Coat').all()
    assert (cut.z[corners]=='Layers').all()
    period=int(o['Performance period'])
    wear[n]=(o,period,corners,base_rib,tip[4,ix],cut.s)
    stats[n]=dict(name=o.name,samples=0,points=0,error_mm=0.,min_drop=10000.,max_drop=0.,min_neck=10000.,max_neck=0.,min_vertical=10000.,max_vertical=0.,smallest_span=10000.,largest_span=0.)
for i in range(0,max(j[1] for j in wear.values())*div,step):
    s.frame_set(1+i//div,subframe=(i%div)/div)
    dg=bpy.context.evaluated_depsgraph_get()
    for n,(o,period,h,r,lip,sz) in wear.items():
        if i>=period*div:continue
        v=coords(o.evaluated_get(dg).data).astype(float)*1000.
        rec=stats[n]
        delta=np.linalg.norm(v[h]-v[r],axis=1)
        rec['samples']+=1
        rec['points']+=len(h)
        rec['error_mm']=max(rec['error_mm'],float(delta.max()))
        chest,collar=planes[n]
        below,neck,vertical=drop(v[h],v[lip],v[chest],v[collar])
        rec['min_neck']=min(rec['min_neck'],float(neck.min()))
        rec['max_neck']=max(rec['max_neck'],float(neck.max()))
        rec['min_vertical']=min(rec['min_vertical'],float(vertical.min()))
        rec['max_vertical']=max(rec['max_vertical'],float(vertical.max()))
        rec['min_drop']=min(rec['min_drop'],float(below.min()))
        rec['max_drop']=max(rec['max_drop'],float(below.max()))
        w=float(np.linalg.norm(v[r[0]]-v[r[-1]]))
        rec['smallest_span']=min(rec['smallest_span'],w)
        rec['largest_span']=max(rec['largest_span'],w)
print(len(stats),'tops,',sum(rec['samples'] for rec in stats.values()),'samples,',sum(rec['points'] for rec in stats.values()),'individual points',flush=True)
for k in ('min_drop','min_neck','min_vertical','max_drop','error_mm','smallest_span','largest_span'):
    vals=[x[k] for x in stats.values()]
    print(k,min(vals),max(vals))
(base/'work'/(name+'.json')).write_text(json.dumps(stats,ensure_ascii=False),encoding='utf8')
if 'require' in args:
    assert all(x['error_mm']<.1 and min(x['min_drop'],x['min_neck'])>2. and x['smallest_span']>120. for x in stats.values())
