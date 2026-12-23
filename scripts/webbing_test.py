"""Audit bag assemblies after wardrobe fitting, in the final posed mesh."""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import bpy,sys,collections,json,time
import numpy as np
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
import drape
from webbing import Strap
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
if 'adapt' in args:
    for ob in list(s.objects):
        if ob.vertex_groups.get('Select | Satchel') and ob.get('Performance seed') is not None:drape.Pattern(ob).apply()
s.render.threads_mode='FIXED'
s.render.threads=2
actors=[o for o in s.objects if o.get('Performance seed') is not None and o.get('Detail')!='Concert']
actors=[o for o in actors if o.vertex_groups.get("Select | Satchel")]
if 'require' in args:assert all(o.get('Lower panels') for o in actors)

class Surface:
    def __init__(self,faces):
        self.index=np.asarray(faces)
        self.used,inv=np.unique(faces,return_inverse=True)
        self.data=inv.reshape(-1,3).tolist()
    def at(self,p):
        return BVHTree.FromPolygons(p[self.used].tolist(),self.data,all_triangles=True)


class Test:
    def __init__(self,o):
        self.o=o;self.g=g=drape.Pattern(o)
        self.t=t=Strap(g)
        self.period=int(o.get('Performance period',o['Gait period']))
        m=o.data;n=len(m.vertices)
        tri=np.empty((len(m.loop_triangles),3),'i')
        m.loop_triangles.foreach_get('vertices',tri.ravel())
        def part(ids):
            a=np.zeros(n,bool);a[ids]=True
            return Surface(tri[a[tri].all(1)])
        self.other=[
            ('coat',part(g.torso)),
            ('legs',part(g.lower)),
            ('hands',part(np.flatnonzero(np.isin(g.z,['Fingers.R','Fingers.L','Arm.R','Arm.L'])))),
            ('cuffs',part(g.sleeves)),
            ('trim',part(g.extras))]
        self.bag=part(g.bag)
        # Classify the tiny cylindrical stitches separately.
        self.hit=collections.Counter();self.worst={};self.stamps=0
        self.stiffest=[0,0,0];self.widest=[0,0,0];self.narrowest=[100,0,0]
        self.stretch=[0,0,0];self.clearance=[0,0,0]

    def visit(self,frame,dg):
        g=self.g;t=self.t
        p=drape.coordinates(self.o.evaluated_get(dg).data.vertices)
        strap=self.bag.at(p)
        for name,tree in self.other:
            hits=strap.overlap(tree.at(p))
            if not len(hits):continue
            l,r=np.asarray(hits).T
            v=self.bag.index[l,0]
            label=np.where(v<t.strap[0,0],'case',np.where(v<t.thread[0,0,0,0],'webbing',np.where(v<t.loop[0,0,0],'stitching',np.where(v<t.anchors[0],'buckle','rivets'))))
            for m in np.unique(label):
                hit=m+' vs '+name
                ids=np.where(m==label)[0]
                self.hit[hit]+=1
                self.worst.setdefault(hit,[0])
                if len(ids)<=self.worst[hit][0]:continue
                pts=np.unique(self.bag.index[l[ids]])
                loc=pts-self.g.bag[0]
                if m=='webbing':loc=np.unique((pts-t.strap[0,0])//8)
                if m=='stitching':loc=np.unique((pts-t.thread[0,0,0,0])//6%61)
                self.worst[hit]=[len(ids),round(frame,3),loc[:32].tolist(),np.unique(tree.index[r[ids]])[:12].tolist()]
        q=p[t.strap]
        w=q.mean(1)
        dv=drape.unit(np.diff(w,axis=0))
        turns=np.degrees(np.arccos(np.clip((dv[:-1]*dv[1:]).sum(1),-1.,1.)))
        if turns.max()>self.stiffest[0]:self.stiffest=[float(turns.max()),frame,int(turns.argmax()+1)]
        def update(obj,v,high=True):
            i=int(v.argmax() if high else v.argmin())
            if (v[i]>obj[0] if high else v[i]<obj[0]):obj[:]=[float(v[i]),frame,i]
        width=np.linalg.norm(q[:,4]-q[:,7],axis=1)*1000./g.s
        update(self.widest,width);update(self.narrowest,width,False)
        step=np.linalg.norm(np.diff(w,axis=0),axis=1)*1000./g.s
        update(self.stretch,step)
        pins=p[t.anchors].reshape(2,29,3).mean(1)
        update(self.clearance,np.linalg.norm(w[[0,-1]]-pins,axis=1)*1000./g.s)
        self.stamps+=1
    def data(self):
        return dict(name=self.o.name,role=self.g.role,seed=self.g.seed,samples=self.stamps,period=self.period,hits=self.hit,worst=self.worst,turn=self.stiffest,widths=[self.narrowest,self.widest],separation=self.clearance,maxStep=self.stretch)

tests=[Test(o) for o in actors]
last=max((q.period for q in tests),default=0)
print('Purses',len(tests),flush=True)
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
    if d['hits'] or len(tests)<5:
        print(d['name'],d['hits'],d['turn'],d['separation'],flush=True)
(base/'work'/(out+'.json')).write_text(json.dumps(report,ensure_ascii=False),encoding='utf8')
print('Satchels',len(report),'visitors',sum(v['samples'] for v in report),'samples',sum(bool(v['hits']) for v in report),'touches,',round(time.perf_counter()-start,1),'s',flush=True)
