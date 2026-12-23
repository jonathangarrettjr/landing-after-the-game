"""Sample the occupied cafe tables against the seated performances.

Use the output of census.py for the collection list. Limit the check to
mesh surfaces in a 1.96 m square around each seat, above floor level. The
body and outfit are one mesh. Separate linked heads are not included.
"""
import bpy,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
from collections import Counter
import sys,time,json
here=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(here/'scripts'))
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
s=bpy.context.scene
s.render.threads_mode='FIXED';s.render.threads=2
import sidefit,surface_index
started=time.monotonic()
root=here/'work'
source=root/(args[0] if args else 'Performance Master.blend')
tables=args[1] if len(args)>1 else 'census-rows'
report=args[2] if len(args)>2 else 'cafe'
names=json.loads((root/(tables+'.json')).read_text(encoding='utf8'))
cast=set(range(1023,1039)) | set(range(1068,1081)) | set(range(1091,1098))
assert len(cast)==36
# Three tables on the river and an upstairs table needed a second fitting.
fine=len(args)>3 and args[3]=='rim'
if fine:cast={1029,1070,1078,1097}
div=4 if fine or 'allseats' in args else 1
props=set()
for name,k,*x in names:
    if k[:2] not in ('01','02','03','04','05','06','07','08','10','18'):continue
    if name.startswith(('Head  |','Fan ','Patron  |','Live ','Band  /','Canary palm • crown','Sleiman  /  05','Palm • fronds','Wavering in','Rain ')):continue
    props.add(name)
with bpy.data.libraries.load(str(source),link=False) as (a,b):
    b.objects=[name for name in a.objects if (name.startswith('Fan ') and int(name.split()[1]) in cast) or name in props]
actors={}
for o in b.objects:
    if o.name.startswith('Fan '):
        actors[int(o.name.split()[1])]=o
        surface_index.activate(o)
        hook=o.modifiers.get('Fitted to head')
        if hook and hook.object.name not in s.objects:s.collection.objects.link(hook.object)
    t=o
    while t:
        if t.name not in s.objects:s.collection.objects.link(t)
        t=t.parent
assert set(actors)==cast
class Wall:
    def __init__(self,o,dg):
        self.o=o
        self.alive=False
        e=o.evaluated_get(dg)
        m=e.data
        if not m.loop_triangles or e.hide_render:return
        M=np.array(e.matrix_world,dtype=np.float32)
        box=np.array(e.bound_box)@M[:3,:3].T+M[:3,3]
        self.lo=box.min(0);self.hi=box.max(0)
        self.alive=self.lo[2]<=7.6 and self.hi[2]>.02 and self.lo[1]<51 and self.hi[1]>-42
        self.data=None
    def nearby(self,lo,hi):
        if not self.alive or np.any(self.lo>hi) or np.any(self.hi<lo):return
        if self.data is None:
            e=self.o.evaluated_get(dg)
            p,tri=mesh(e)
            box=p[tri]
            self.data=p,tri,box.min(1),box.max(1)
        p,tri,low,high=self.data
        ids=tri[((low<=hi)&(high>=lo)).all(1)]
        if not len(ids):return
        used,new=np.unique(ids.ravel(),return_inverse=True)
        return p[used],new.reshape(-1,3)
def mesh(e):
    M=np.array(e.matrix_world,dtype=np.float32)
    m=e.data
    p=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('co',p.ravel())
    t=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get('vertices',t.ravel())
    return p@M[:3,:3].T+M[:3,3],t
s.frame_set(841)
dg=bpy.context.evaluated_depsgraph_get()
walls=[Wall(o,dg) for o in b.objects if o.name in props and o.type=='MESH']
print('Stage pieces',len(walls),len(actors),round(time.monotonic()-started,2),flush=True)
boxes={}
tests=Counter()
for n,o in actors.items():
    p=o.evaluated_get(dg).matrix_world.translation[:]
    print('PERSON',n,p,list(o.matrix_world.col[1])[:3],o.get('Performance period'),flush=True)
    p=np.array(p)
    lo=p+[-.98,-.98,.025]
    hi=p+[.98,.98,2.3]
    parts=[];tris=[];labels=[];v=0
    for t in walls:
        block=t.nearby(lo,hi)
        if block is None:continue
        x,f=block;parts.extend(x.tolist());tris.extend((v+f).tolist());v+=len(x);labels.extend([t.o.name]*len(f))
    tests[n]=len(tris)
    if not tris:continue
    p=np.array(parts)
    w=BVHTree.FromPolygons(parts,tris,all_triangles=True)
    count=o.get('Performance period',0)
    boxes[n]=w,labels,p.min(0),p.max(0),int(count)
    print(n,o.get('Role'),len(labels),len(parts),boxes[n][-1],Counter(labels).most_common(2),flush=True)
del walls
times=Counter()
clips={}
zones={n:sidefit.regions(o) for n,o in actors.items()}
for u in range(max((x[4] for x in boxes.values()),default=0)*div):
    s.frame_set(841+u//div,subframe=(u%div)/div)
    dg=bpy.context.evaluated_depsgraph_get()
    for n,(wall,names,lo,hi,num) in boxes.items():
        if u>=num*div:continue
        e=actors[n].evaluated_get(dg)
        if e.hide_render:continue
        times[n]+=1
        p,tri=mesh(e)
        if np.any(p.min(0)>hi) or np.any(p.max(0)<lo):continue
        keep=((p>=lo-.131)&(p<=hi+.131)).all(1)
        tri=tri[keep[tri].any(1)]
        if not len(tri):continue
        used,idx=np.unique(tri.ravel(),return_inverse=True)
        body=BVHTree.FromPolygons(p[used].tolist(),idx.reshape(-1,3).tolist(),all_triangles=True)
        contact=body.overlap(wall)
        if contact:
            visible=surface_index.zones(actors[n],e,zones[n])
            assert len(visible)==len(p)
            contact=[(i,j) for i,j in contact if not ('chair' in names[j] and str(visible[tri[i,0]]).startswith('Leg'))]
        if not contact:continue
        a,b=np.array(contact).T
        pair=Counter([names[j] for j in b])
        pos=p[tri[a].ravel()].mean(0)
        entry=clips.setdefault(n,[])
        counts=Counter([names[j]+' : '+str(visible[tri[i,0]]) for i,j in contact])
        ctr={}
        for label,nn in counts.most_common(24):
            sel=np.array([names[j]+' : '+str(visible[tri[i,0]])==label for i,j in contact])
            q=p[tri[a[sel]].ravel()]
            ctr[label]=(nn,np.round(q.mean(0).astype(float),4).tolist(),np.round(q.min(0).astype(float),4).tolist(),np.round(q.max(0).astype(float),4).tolist())
        entry.append((841+u/div,len(contact),pair.most_common(4),np.round(pos.astype(float),4).tolist(),ctr))
    if u%30==0:print('Time',841+u/div,sum(times.values()),len(clips),round(time.monotonic()-started,2),flush=True)
for k,q in clips.items():print('Inspect',k,len(q),max(q,key=lambda v:v[1])[:4],flush=True)
(root/(report+'.json')).write_text(json.dumps(dict(finished_hands=True,tests=tests,frames=times,contacts=clips,samples_per_frame=div)),encoding='utf8')
assert len(times)==len(cast)
assert all(times[k]==div*actors[k]['Performance period'] for k in actors)
assert not clips
print('Checked',len(actors),len(boxes),sum(times.values()),'contacts',len(clips),round(time.monotonic()-started,2),flush=True)
