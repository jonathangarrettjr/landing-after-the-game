"""Inspect cloth around the longer edges identified by meshcheck.

Follow the layers of the moving sleeve, keeping the panel mesh and its
closing cap separate. A long edge near an elbow is a cue to inspect the
motion and does not by itself say whether a fold has turned inside out.
Include the armhole and every adjusted shoulder panel, even when no edge
in that area triggered the length review.
"""
from pathlib import Path
import bpy,json,sys,time,numpy as np
from mathutils.bvhtree import BVHTree
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from sidefit import regions,section
from types import SimpleNamespace
from hinge import get_seams
from drape import coordinates
from suede import anchors
work=base/'work'
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def opt(name,d):
    return next((v.split('=',1)[1] for v in args if v.startswith(name+'=')),d)
div=int(opt('div','4'))
source=work/opt('scene','Performance Master.blend')
report=work/(opt('data','geometry')+'.json')
out=work/(opt('out','sleeve-edges')+'.json')
assert all(p.resolve().is_relative_to(work.resolve()) for p in (source,report,out))
checks=json.loads(report.read_text(encoding='utf-8'))
flags=checks['other'].copy()
relief={r['name']:r['relief'] for r in checks['people'] if r.get('relief')}
if 'edges-only' not in args:
    for name in relief:flags.setdefault(name,[])
requested=[int(j) for j in args if j.isnumeric()]
if requested:
    flags={k:v for k,v in flags.items() if (int(k.split()[1]) if k.startswith('Fan ') else 0) in requested}
print('Inspecting',len(flags),'garments',flush=True)
start=time.perf_counter()
with bpy.data.libraries.load(str(source),link=False) as (a,b):
    b.objects=list(flags)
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
for o in b.objects:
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
def patch(o):
    z=regions(o);m=o.data
    tb,sleeves=section(m,z=='Coat')
    tri=compile_face(m)
    edges=np.array([r[:2] for r in flags[o.name]],int).reshape(-1,2)
    sides=relief.get(o.name,'')
    seam=get_seams(o,SimpleNamespace(torso=tb,sleeves=sleeves))
    ring=np.full(len(z),-1,int)
    for layer,c in enumerate(sleeves):
        for j,row in enumerate(c):ring[row]=layer*100+j
    rows=[]
    for j,cloth in enumerate(sleeves):
        present=np.isin(edges,cloth)
        active='RL'[j] in sides and 'edges-only' not in args
        if not (active or present.any()):continue
        chosen=edges[present.any(1)]
        target=cloth[:5] if active else np.empty(0,int)
        whole=np.r_[seam[j],cloth.ravel()] if active else cloth.ravel()
        faces=tri[np.isin(tri,whole).all(1)]
        hit=np.isin(faces,np.r_[chosen.ravel(),target.ravel()]).any(1)
        if active:assert np.isin(faces,seam[j]).any()
        assert hit.any()
        idx,num=np.unique(faces,return_inverse=True)
        tested=chosen
        if active:
            edges0=o.data.edges
            ref=np.empty((len(edges0),2),'i')
            edges0.foreach_get('vertices',ref.ravel())
            focus=ref[np.isin(ref,target).any(1)&np.isin(ref,whole).all(1)]
            tested=np.unique(np.sort(np.vstack([tested,focus]),axis=1),axis=0)
        rows.append((j,chosen,idx,num.reshape(-1,3).tolist(),hit,ring[chosen],tested,active))
    parts=set(int(i) for a,g,*q in rows for i in g.ravel())
    off=[row for row in flags[o.name] if not set(row[:2])&parts]
    if off:print('Beyond sleeves',o.name,len(off),off[0],flush=True)
    return rows,off
class Cloth:
    def __init__(self,o):
        self.o=o
        self.rows,self.extra=patch(o)
        self.measured=[]
        self.keys=[]
        self.count=int(o['Performance period'])*div+1
        for j,edges,idx,tri,mask,ring,tested,active in self.rows:
            self.measured.append(dict(side='RL'[j],edges=len(edges),sampled_edges=len(tested),shoulder=active,rings=np.unique(ring[ring>=0]%100).tolist(),
                            maximum=0.,time=0,least=1000.,speed=0.,minimum_area=1.,crossings=0,samples=0,first=None))
            self.keys.append(None)
        self.reorder=None
    def test(self,dg,t):
        ob=self.o
        ev=ob.evaluated_get(dg);q=coordinates(ev.data.vertices)
        if len(q)!=len(ob.data.vertices):
            if self.reorder is None:self.reorder=anchors(ob,ev)[0]
            q=q[self.reorder]
        for k,(_,_,idx,tri,mask,_,e,_) in enumerate(self.rows):
            r=self.measured[k]
            ed=q[e];length=dist(ed[:,0]-ed[:,1])*1000
            peak=float(length.max())
            if peak>r['maximum']:r['maximum']=peak;r['time']=t
            r['least']=min(r['least'],float(length.min()))
            if self.keys[k] is not None:r['speed']=max(r['speed'],float(np.abs(length-self.keys[k]).max())*div)
            self.keys[k]=length
            x=q[idx]
            near=x[np.asarray(tri)[mask]]
            area=dist(np.cross(near[:,1]-near[:,0],near[:,2]-near[:,0]))
            r['minimum_area']=min(r['minimum_area'],float(area.min())*.5)
            tree=BVHTree.FromPolygons(x.tolist(),tri,all_triangles=True)
            collisions=[(i,j) for i,j in tree.overlap(tree) if i<j and (mask[i] or mask[j]) and not set(tri[i])&set(tri[j])]
            if collisions:
                r['crossings']+=1
                if r['first'] is None:r['first']=[t,len(collisions),list(collisions[0])]
            r['samples']+=1
    def stats(self):return dict(panels=self.measured,extra=self.extra)
s.frame_set(1)
scan=[Cloth(o) for o in b.objects]
for i in range(max(q.count for q in scan)):
    t=1+i/div;s.frame_set(int(t),subframe=t-int(t));dg=bpy.context.evaluated_depsgraph_get()
    for q in scan:
        if i<q.count:q.test(dg,t)
    if i%(div*24)==0:print('Pose',t,round(time.perf_counter()-start,2),flush=True)
rows={q.o.name:q.stats() for q in scan}
allrows=[r for ob in rows.values() for r in ob['panels']]
print('Edges',sum(r["edges"] for r in allrows),'panels',len(allrows),'samples',sum(r['samples'] for r in allrows))
out.write_text(json.dumps(rows,ensure_ascii=False,indent=1),encoding='utf-8')
print('New shoulders',sum(p['shoulder'] for p in allrows),sum(p['samples'] for p in allrows if p['shoulder']))
print('Outside panels',sum(len(ob['extra']) for ob in rows.values()))
print('Crossings',[(name,p['side'],p['crossings']) for name,ob in rows.items() for p in ob['panels'] if p['crossings']][:18])
print('Speed',max(p['speed'] for p in allrows),'minimum area',min(p['minimum_area'] for p in allrows),flush=True)

if "require" in args:
    assert not any(v['extra'] for v in rows.values())
    assert not any(p['crossings'] for p in allrows)
    assert all(p['minimum_area']>1.e-12 and p['samples']>1 for p in allrows)
    assert sum(p["edges"] for p in allrows)==sum(len(r) for r in flags.values())
    if not requested and 'edges-only' not in args:
        assert sum(p['shoulder'] for p in allrows)==sum(map(len,relief.values()))
