"""Measure how much of the upper arm extends behind the sleeve opening.
For short sleeves and vests use the open edge of the actual skin. On the
short vest strap, include the separate shoulder panel. Long sleeves end
at the wrist and are checked with sleeve_review.py.
"""
from pathlib import Path
import bpy,sys,numpy as np,json,time
from collections import Counter
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from sidefit import regions,section
from drape import coordinates
from deltoid import loops
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
name=next((v for v in args if v.endswith('.blend')),'Performance Master.blend')
path=(root/'work'/name).resolve()
out=next((v[4:] for v in args if v.startswith('out=')),'underlap')
div=next((int(v[4:]) for v in args if v.startswith('div=')),4)
assert 1<=div<=8 and path.is_file() and path.is_relative_to(root/'work') and Path(out).name==out
start=time.perf_counter()
if 'open' in args:
    actors=[o for o in s.objects if o.get('Performance seed') is not None]
else:
    with bpy.data.libraries.load(str(path),link=False) as (a,b):
        b.objects=[q for q in a.objects if q.startswith(('Fan ','Live '))]
    actors=[o for o in b.objects if o.get('Performance seed') is not None]
    def add(q):
        while q:
            if q.name not in s.objects:s.collection.objects.link(q)
            q=q.parent
    for o in actors:
        add(o)
        hook=o.modifiers.get('Fitted to head')
        if hook:add(hook.object)
if 'changed' in args:actors=[o for o in actors if o.get('Underlap') or o.get('Rig')]
print('Loaded',len(actors),round(time.perf_counter()-start,2),flush=True)
def unit(a):return a/np.maximum(1.e-10,np.linalg.norm(a,axis=-1,keepdims=True))
class Shoulder:
    def __init__(self,o):
        self.o=o
        self.frames=int(o['Performance period'])*div
        self.z=regions(o)
        _,sl=section(o.data,self.z=='Coat')
        self.sides=[]
        self.h=0
        points=coordinates(o.data.vertices)
        for i,tag in enumerate('RL'):
            cuff=sl[i]
            n=cuff.shape[-1]
            span=np.linalg.norm(np.diff(points[cuff].mean(1),axis=0),axis=1).sum()
            if len(cuff)>16 or (len(cuff)==12 and span>.36):
                self.h+=1
                continue
            palm=np.flatnonzero(self.z=='Fingers.'+tag)
            arm=np.flatnonzero(self.z=='Arm.'+tag)
            if len(palm)==1649 and len(cuff)>2:
                rim=palm[0]-372+np.flatnonzero(loops()[0][:372]==0)
            else:
                rim=arm[:n]
                assert len(rim)==n
            k=o.name+' '+tag
            axis=cuff[[-3 if len(cuff)>2 else 1,0]]
            self.sides.append((k,cuff[-1],rim,axis))
    def live_skin(self,ev):
        from suede import anchors
        lookup,tags=anchors(self.o,ev)
        m=ev.data
        t=np.empty((len(m.loop_triangles),3),'i')
        m.loop_triangles.foreach_get('vertices',t.ravel())
        for j,(k,ring,edge,direction) in enumerate(self.sides):
            # Select the single open loop on each smoothed upper arm.
            tri=t[(tags[t]*(-1 if k.endswith('R') else 1)>.15).all(1)]
            pairs=np.sort(np.stack([tri,np.roll(tri,1,axis=1)],axis=-1).reshape(-1,2),axis=1)
            ends,count=np.unique(pairs,axis=0,return_counts=True)
            border=np.unique(ends[count==1])
            assert len(border) in (22,44,88),(k,len(border))
            self.sides[j]=(k,lookup[ring],border,lookup[direction])
    def groups(self,dg,visit,groups):
        ev=self.o.evaluated_get(dg)
        if visit==1 and self.o.get('Hand contour'):self.live_skin(ev)
        co=coordinates(ev.data.vertices)
        for k,rim,edge,direction in self.sides:
            key=(len(rim),len(edge))
            blocks=groups.setdefault(key,[[],[],[],[]])
            blocks[0].append(k)
            blocks[1].append(co[rim])
            blocks[2].append(co[edge])
            blocks[3].append(co[direction[0]].mean(0)-co[direction[1]].mean(0))
def measure(groups,visit):
    for names,rings,edges,directions in groups.values():
        a=np.asarray(rings,dtype=float)
        mid=a.mean(1)
        v=a-mid[:,None]
        e=np.roll(v,-1,axis=1)-v
        axis=unit(np.cross(v,e).sum(1))
        normal=unit(np.cross(e,axis[:,None]))
        axis[(axis*np.asarray(directions)).sum(1)<0]*=-1
        # Count an opening as covered only if every point of the skin edge is
        # behind the deepest point of the cuff and inside every side plane.
        b=np.asarray(edges)-mid[:,None]
        deep=(v*axis[:,None]).sum(2).min(1)
        top=(b*axis[:,None]).sum(2).max(1)
        front=(deep-top)*1000.
        clearance=((v*normal).sum(2)-(b@normal.swapaxes(1,2)).max(1)).min(1)*1000.
        for k,face,side,t in zip(names,front.tolist(),clearance.tolist(),top.tolist()):
            r=results.setdefault(k,[1.e4,0.,1.e4,0.,0,1.e4])
            if face<r[0]:r[:2]=[face,visit]
            if side<r[2]:r[2:4]=[side,visit]
            r[4]+=1
            r[5]=min(r[5],-t*1000.)
for o in actors:
    hair=o.modifiers.get('Finish / soften locks')
    if hair:hair.show_viewport=False
models=[Shoulder(o) for o in actors]
long=sum(v.h for v in models)
models=[v for v in models if v.sides]
results={}
print('Ready',len(models),long,round(time.perf_counter()-start,2),flush=True)
for z in range(max(x.frames for x in models)):
    s.frame_set(z//div+1,subframe=z%div/div)
    dg=bpy.context.evaluated_depsgraph_get()
    groups={}
    for x in models:
        if z<x.frames:x.groups(dg,1+z/div,groups)
    measure(groups,1+z/div)
    if z%(20*div)==0:print(1+z/div,len(results),sum(w[4] for w in results.values()),round(time.perf_counter()-start,2),flush=True)
for k,w in results.items():
    results[k]=[round(t,4) for t in w]
print('Tested',len(results),sum(w[4] for w in results.values()),round(time.perf_counter()-start,2),flush=True)
for j in (0,2,5):print(j,sum(w[j]<.5 for w in results.values()),sorted([(w[j],k) for k,w in results.items()])[:4],flush=True)
report={'people':len(actors),'arms':len(results),'long_sleeves':long,'subdivisions':div,'poses':sum(w[4] for w in results.values()),'underlap_mm':min(w[0] for w in results.values()),'side_mm':min(w[2] for w in results.values()),'readings':results}
(root/'work'/(out+'.json')).write_text(json.dumps(report,ensure_ascii=False))
if 'require' in args:
    assert len(actors)==1121 and len(results)+long==2*len(actors)
    assert report['underlap_mm']>.2 and report['side_mm']>.2

