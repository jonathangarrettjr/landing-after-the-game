"""Measure watch cases and wristbands against the posed forearms and wrists."""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import bpy,sys,collections,json,time
import numpy as np
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
import drape
import bracelets
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:]
out=args[0]
def arg(name,default):
    return next((a.split('=',1)[1] for a in args if a.startswith(name+'=')),default)
sub=int(arg('div',1))
step=int(arg('step',1))
source=arg('scene','')
start=time.perf_counter()
if source:
    part,count=map(int,arg('group','1:1').split(':'))
    limit=set(map(int,[a for a in args[1:] if a.isdigit()]))
    def selected(name):
        if not name.startswith('Fan '):return False
        k=int(name.split()[1])
        if limit:return k in limit
        return (k-1)%count+1==part
    with bpy.data.libraries.load(str(base/'work'/source)) as (a,b):
        b.objects=[n for n in a.objects if selected(n)]
    for ob in b.objects:
        if not ob.get('Performance seed'):continue
        while ob:
            if ob.name not in s.objects:s.collection.objects.link(ob)
            ob=ob.parent
    assert not any(o.get('Detail')=='Concert' for o in s.objects)
actors=[o for o in s.objects if o.get('Anatomical reach') and o.get('Detail')!='Concert']
if 'adapt' in args:
    for ob in actors:
        if not ob.get('Lower panels'):drape.Pattern(ob).apply()
        if not ob.get('Wrist fitting'):bracelets.fit(ob)
s.render.threads_mode='FIXED';s.render.threads=2

class Strip:
    def __init__(self,band,mesh):
        self.b=band
        n=band.tape.shape[1]
        self.polys=[[k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i] for k in range(3) for i in range(n)]
        self.label='watch' if len(band.metal) else 'ribbon'
        self.touches=0;self.metal_hits=0;self.unseated=0;self.case_gap=0
        self.worst=[0,0];self.best=[1e6,0]
        self.floating=[0,0]
        if self.label=='watch':
            p=band.metal
            tri=np.empty((len(mesh.loop_triangles),3),'i')
            mesh.loop_triangles.foreach_get('vertices',tri.ravel())
            case=tri[(tri.min(1)>=p[0])&(tri.max(1)<=p[-1])]-p[0]
            self.case=case.tolist()
            self.body=case[case.max(1)<28].tolist()
            self.window=(case[case.min(1)>=28]-28).tolist()
    def test(self,p,frame):
        b=self.b
        skin=BVHTree.FromPolygons(p[b.skin].tolist(),b.polys,all_triangles=True)
        rim=p[b.tape[1:5]]
        strip=BVHTree.FromPolygons(rim.reshape((-1,3)).tolist(),self.polys)
        hit=len(strip.overlap(skin))
        if hit:
            self.touches+=1
            if hit>self.worst[0]:self.worst=[hit,frame]
        case=None
        if len(b.metal):
            case=BVHTree.FromPolygons(p[b.metal].tolist(),self.case,all_triangles=True)
            if len(case.overlap(skin)):self.metal_hits+=1
            if not len(case.overlap(strip)):self.unseated+=1
            body=BVHTree.FromPolygons(p[b.metal[:28]].tolist(),self.body,all_triangles=True)
            window=BVHTree.FromPolygons(p[b.metal[28:]].tolist(),self.window,all_triangles=True)
            if not body.overlap(window):self.case_gap+=1
        # Each inner lip should touch or closely surround the wrist.
        inner=p[b.tape[[0,5]]].reshape((-1,3))
        clearance=min(float(skin.find_nearest(v)[-1]) for v in inner)*1000./b.s
        if clearance>self.floating[0]:self.floating=[clearance,frame]
        if clearance<self.best[0]:self.best=[clearance,frame]
        return [strip,case] if case is not None else [strip]
    def report(self):
        return dict(style=self.label,skin=self.touches,glass=self.metal_hits,detached=self.unseated,crystal=self.case_gap,worst=self.worst,max_gap=self.floating,min_gap=self.best)

class Test:
    def __init__(self,o):
        self.o=o
        self.items=[Strip(b,o.data) for b in bracelets.gather(o)]
        if 'require' in args:assert len(self.items)==o.get('Wrist fitting',0)
        self.period=int(o.get('Performance period',o['Gait period']))
        self.count=0;self.crossings=[]
    def visit(self,frame,dg):
        if not self.items:return
        self.count+=1
        p=drape.coordinates(self.o.evaluated_get(dg).data.vertices)
        parts=[]
        for b in self.items:
            current=b.test(p,frame)
            if any(q.overlap(w) for q in current for w in parts):self.crossings.append(frame)
            parts.extend(current)
    def data(self):
        return dict(name=self.o.name,seed=self.o['Performance seed'],samples=self.count,crossings=self.crossings,period=self.period,bands=[q.report() for q in self.items])

tests=[Test(o) for o in actors]
last=max((q.period for q in tests if q.items),default=0)
print('Watch or wristband',len(tests),flush=True)
for i in range(0,last*sub,step):
    f=1+i//sub
    subframe=i%sub/sub
    s.frame_set(f,subframe=subframe)
    dg=bpy.context.evaluated_depsgraph_get()
    for t in tests:
        if f<=t.period:t.visit(f+subframe,dg)
    if i%(24*sub)==0:print('At',f,'seconds',round(time.perf_counter()-start,1),flush=True)
report=[t.data() for t in tests]
for d in report:
    if d['crossings'] or any(b['skin'] or b['glass'] or b['detached'] or b['crystal'] for b in d['bands']) or len(tests)<5:print(d,flush=True)
(base/'work'/(out+'.json')).write_text(json.dumps(report,ensure_ascii=False),encoding='utf8')
print('Wrists',len(report),'visitors',sum(v['samples'] for v in report),'samples,',sum(len(v['bands']) for v in report),'bands,',round(time.perf_counter()-start,1),'s',flush=True)
