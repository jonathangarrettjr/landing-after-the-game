"""Track all 1,600 double-layer short sleeve hems on the finished cast."""
from pathlib import Path
import bpy,json,sys,time,numpy as np
from mathutils.bvhtree import BVHTree
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from sidefit import regions,section
from drape import coordinates
from suede import anchors
work=base/'work'
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def opt(name,d):
    return next((v.split('=',1)[1] for v in args if v.startswith(name+'=')),d)
div=int(opt('div','4'))
source=work/opt('scene','Performance Master.blend')

assert 1<=div<=8
out=work/(opt('out','hems')+'.json')
assert all(p.resolve().is_relative_to(work.resolve()) for p in (source,out))
requested=set(int(j) for j in args if j.isnumeric())
start=time.perf_counter()
with bpy.data.libraries.load(str(source),link=False) as (a,b):
    b.objects=[q for q in a.objects if q.startswith('Fan ') and (not requested or int(q.split()[1]) in requested)]
sewn=[o for o in b.objects if o.get('Inside turn')]
links=set()
def join(q):
    while q and q.name not in links:
        s.collection.objects.link(q);links.add(q.name)
        q.hide_viewport=False
        if q.animation_data and q.animation_data.action:
            act=q.animation_data
            for fc in act.action.layers[0].strips[0].channelbag(act.action_slot).fcurves:
                if fc.data_path=='hide_viewport':fc.mute=True
        q=q.parent
for o in sewn:
    join(o)
    for m in o.modifiers:
        if m.type=='HOOK':join(m.object)
        if m.name.startswith(('Finish / fingers.','Finish / case radius','Finish / soften')):m.show_viewport=False
def dist(a):
    return np.linalg.norm(a,axis=-1)
def compile_face(m):
    tri=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get('vertices',tri.ravel())
    face=np.empty(len(m.polygons),'i')
    m.polygons.foreach_get('loop_total',face)
    return tri[np.repeat(face,face-2)<6]

class Hem:
    def __init__(self,o):
        self.o=o
        self.count=int(o['Performance period'])*div+1
        self.hem=[]
        self.lookup=None
        _,panels=section(o.data,regions(o)=='Coat')
        tris=compile_face(o.data)
        for side,sl in zip('RL',panels):
            # The N-gon end of the buried layer is a closure, not cloth.
            # Include both sides of the folded fabric and all outer panels.
            q=tris[np.isin(tris,sl).all(1)]
            inside=np.isin(q,sl[-2:]).any(1)
            idx,local=np.unique(q,return_inverse=True)
            faces=local.reshape(-1,3)
            a=faces[inside]
            b=faces[~inside]
            assert len(a)==4*len(sl[-1]) and len(b)
            focus=a.tolist()
            adj=[{i for i,u in enumerate(focus) if j<i and set(u).isdisjoint(v)} for j,v in enumerate(focus)]
            area=dict(side=side,keys=len(o.data.shape_keys.key_blocks)-1,
                      samples=0,first=None,crossings=0)
            self.hem.append((idx,b.tolist(),focus,adj,area))
    def test(self,dg,t):
        ob=self.o
        ev=ob.evaluated_get(dg)
        q=coordinates(ev.data.vertices)
        if len(q)!=len(ob.data.vertices):
            if self.lookup is None:self.lookup=anchors(ob,ev)[0]
            q=q[self.lookup]
        for ids,faces,inside,adj,r in self.hem:
            x=q[ids].tolist()
            cloth=BVHTree.FromPolygons(x,faces,all_triangles=True)
            fold=BVHTree.FromPolygons(x,inside,all_triangles=True)
            hits=[(i,j) for i,j in cloth.overlap(fold) if set(faces[i]).isdisjoint(inside[j])]
            bad=[(i,j) for i,j in fold.overlap(fold) if j in adj[i]]
            if hits or bad:
                r['crossings']+=1
                if r['first'] is None:r['first']=[t,hits[:2],bad[:2]]
            r['samples']+=1
    def stats(self):return [x[-1] for x in self.hem]

s.frame_set(1)
models=[Hem(o) for o in sewn]
print('Fitted',len(sewn),round(time.perf_counter()-start,1),flush=True)
for i in range(max(m.count for m in models)):
    t=1+i/div
    s.frame_set(int(t),subframe=t-int(t))
    dg=bpy.context.evaluated_depsgraph_get()
    for m in models:
        if i<m.count:m.test(dg,t)
    if i%(div*12)==0:print('Pose',t,round(time.perf_counter()-start,1),flush=True)
parts={m.o.name:m.stats() for m in models}
allrows=[p for v in parts.values() for p in v]
miss=[(k,x['side'],x['first']) for k,v in parts.items() for x in v if x['crossings']]
report=dict(sleeves=len(allrows),subdivisions=div,samples=sum(q['samples'] for q in allrows),
            crossings=sum(q['crossings'] for q in allrows),people=parts)
out.write_text(json.dumps(report,indent=1,ensure_ascii=False),encoding='utf-8')
print('Sleeves',report['sleeves'],'samples',report['samples'],'crossings',report['crossings'],miss[:4],flush=True)
if 'require' in args:
    assert requested or report['sleeves']==1600
    assert all(x['samples']>1 for x in allrows) and not miss
