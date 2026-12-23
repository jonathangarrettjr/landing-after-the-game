"""Measure hem fit in evaluated 3D, after pose keys and armature modifiers.

Run from a library open in Blender, or request a subset with 'group=1:24'
and 'scene=Performance Master.blend'. Integer and subframe samples are supported.
Use 'evaluated' to rebuild both triangle sets at every subframe. The
default test uses one tessellation throughout and also checks the seam.
The underside closing polygon is not a side panel. The trousers pass through
that end of the shirt by design. A finding on the outside IS a contact.
"""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import bpy,sys,collections,json,time
import numpy as np
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
import drape, denim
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
    drape.dress(s)
    for actor in s.objects:
        if actor.get('Performance seed'):denim.sew(actor)
s.render.threads_mode='FIXED'
s.render.threads=2
actors=[o for o in s.objects if o.get('Performance seed') is not None and o.get('Detail')!='Concert']
assert actors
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
        self.o=o
        garment=drape.Pattern(o)
        self.fit=garment
        self.period=int(o.get('Performance period',o['Gait period']))
        mesh=o.data
        n=len(mesh.vertices)
        tri=mesh.loop_triangles
        ij=np.empty((len(tri),3),'i')
        tri.foreach_get('vertices',ij.ravel())
        poly=np.empty(len(tri),'i')
        tri.foreach_get('polygon_index',poly)
        loops=np.empty(len(mesh.polygons),'i')
        mesh.polygons.foreach_get('loop_total',loops)
        small=loops[poly]<=4
        use=garment.rows.ravel()
        panels=(ij.min(1)>=use[0])&(ij.max(1)<=use[-1])&small
        self.outside=Surface(ij[panels])
        pts=drape.coordinates(mesh.vertices)
        low=(pts[garment.rows[0],2].mean()-.182*garment.s)
        lower=np.zeros(n,bool)
        lower[garment.lower]=1
        trousers=lower[ij].all(1)&(pts[ij,2].max(1)>low)
        self.inside=Surface(ij[trousers])
        self.tape=None
        if garment.full:
            tape=garment.tape.ravel()
            self.tape=Surface(ij[(ij.min(1)>=tape[0])&(ij.max(1)<=tape[-1])])
        self.stamps=0
        self.hit=collections.Counter()
        self.worst={}
        self.flat=[]
        self.cuts=[]
        self.first=[]
        self.fold=0
        self.objects=n
        self.name=o.name
        cut=denim.cut(o)
        self.seam=cut[1] if cut is not None else None
        if self.seam is not None and 'require' in args:
            assert o['Centre seam']==self.seam.shape[1]
        self.peak=0.

    def visit(self,frame,dg):
        a=self.o.evaluated_get(dg)
        g=self.fit
        p=drape.coordinates(a.data.vertices)
        assert len(p)==self.objects
        if self.seam is not None:
            edge=p[self.seam]
            gap=np.linalg.norm(edge[0]-edge[1],axis=1).max()
            self.peak=max(self.peak,1000.*float(gap))
        inside=self.inside.at(p)
        for zone,outer in [('side',self.outside),('edge',self.tape)]:
            if not outer:continue
            hits=outer.at(p).overlap(inside)
            if not hits:continue
            self.hit[zone]+=1
            if len(hits)<=self.worst.get(zone,[0])[0]:continue
            ii,jj=np.array(hits).T
            ca=np.unique(outer.index[ii])
            cb=np.unique(self.inside.index[jj])
            pts=p[ca]
            self.worst[zone]=[len(hits),frame,len(ca),len(cb),[int(k) for k in ca[:42]],cb[:42].tolist(),np.round(pts.mean(0)*1000).astype(int).tolist()]
        if self.stamps==0 or 'verbose' in args:
            q=p[g.rows]
            span=np.linalg.norm(q[:,:g.n//2,:2]-q[:,g.n//2:,:2],axis=2)*500.
            measures=span[:,0]
            dm=span[:,g.n//4]
            m=int(len(span)*.56)
            self.cuts.append([frame,*np.round([measures[0],measures[m],measures[-1],dm[0],dm[m],dm[-1]],2).tolist()])
        if 'folds' in args:
            indices=self.outside.index
            xyz=p[indices]
            norm=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
            self.flat.append(float(np.linalg.norm(norm,axis=1).min()))
            p0=p[g.rows].mean(1)
            center=p0[(indices-g.rows[0,0])//g.n].mean(1)
            vec=xyz.mean(1)-center
            prod=(norm[:,:2]*vec[:,:2]).sum(1)
            if prod.min()<0:
                self.fold=max(self.fold,int(np.sum(prod<0)))
        self.stamps+=1
    def data(self):
        f=self.fit
        return dict(name=self.name,kind=f.class_name,detail=self.o['Detail'],role=f.role,seed=self.o['Performance seed'],frames=self.stamps,seam_peak_mm=self.peak if self.seam is not None else None,period=self.period,samples=sub,contacts=self.hit,worst=self.worst,measurements=self.cuts,flips=self.fold,minimum=min(self.flat,default=None))

def evaluated():
    class Fabric:
        """Use the current pose's triangles for the folds and the shorts."""
        def __init__(self,o):
            self.o=o
            self.n=int(o.name.split()[1])
            self.fit=a=drape.Pattern(o)
            self.d=int(o.get("Performance period",o["Gait period"]))
            self.raw=len(o.data.vertices)
            self.done=0
            self.hit=[]
            mesh=o.data
            tri=mesh.loop_triangles
            ix=np.empty((len(tri),3),'i')
            tri.foreach_get('vertices',ix.ravel())
            poly=np.empty(len(tri),'i')
            tri.foreach_get('polygon_index',poly)
            loops=np.empty(len(mesh.polygons),'i')
            mesh.polygons.foreach_get('loop_total',loops)
            side=(ix.min(1)>=a.rows.min())&(ix.max(1)<=a.rows.max())&(loops[poly]<=4)
            if a.full:
                side|=(ix.min(1)>=a.tape.min())&(ix.max(1)<=a.tape.max())
            skin=np.zeros(self.raw,bool);skin[a.lower]=True
            leg=skin[ix].all(1)
            # Only test the top part of the leg, down to a cut well below
            # the moving edge of the shirt. Read the cut in the current pose.
            self.side=np.flatnonzero(side)
            self.leg=np.flatnonzero(leg)
            self.nt=len(tri)
            self.rest=ix
            self.changed=0
            assert side.any() and leg.any()
        def visit(self,dg,t):
            ev=self.o.evaluated_get(dg).data
            assert len(ev.vertices)==self.raw and len(ev.loop_triangles)==self.nt
            p=drape.coordinates(ev.vertices)
            all_tri=np.empty((self.nt,3),'i')
            ev.loop_triangles.foreach_get('vertices',all_tri.ravel())
            outer=all_tri[self.side]
            trousers=all_tri[self.leg]
            low=p[self.fit.rows[0],2].min()-.001
            inside=trousers[p[trousers,2].max(1)>low]
            self.done+=1
            if len(inside)==0:return
            if not (np.array_equal(outer,self.rest[self.side]) and np.array_equal(trousers,self.rest[self.leg])):self.changed+=1
            hit=Surface(outer).at(p).overlap(Surface(inside).at(p))
            if not hit:return
            i,j=np.array(hit).T
            self.hit.append([t,len(hit),np.unique(outer[i]).tolist(),np.unique(inside[j]).tolist()])
    checks=[Fabric(o) for o in actors]
    print('Loaded',len(checks),round(time.perf_counter()-start,1),flush=True)
    for j in range(0,max(q.d for q in checks)*sub,step):
        s.frame_set(j//sub+1,subframe=(j%sub)/sub)
        dg=bpy.context.evaluated_depsgraph_get()
        for q in checks:
            if j<q.d*sub:q.visit(dg,1+j/sub)
        if j%(24*sub)==0:print('Pose',j/sub+1,sum(q.done for q in checks),sum(bool(q.hit)for q in checks),round(time.perf_counter()-start,1),flush=True)
    assert all(q.done*step>=q.d*sub for q in checks)
    hits={q.n:q.hit for q in checks if q.hit}
    report=dict(people={q.n:q.done for q in checks},subdivisions=sub,contacts=hits,switched=sum(q.changed for q in checks))
    for k,v in hits.items():
        print("Inspect",k,len(v),max(v,key=lambda x:x[1]),flush=True)
    (base/'work'/(out+'.json')).write_text(json.dumps(report,ensure_ascii=False),encoding="utf8")
    print("Hems",len(checks),sum(q.done for q in checks),"contacts",len(hits),"switched",report["switched"],round(time.perf_counter()-start,1),flush=True)
    if 'require' in args:assert not hits

if 'evaluated' in args:
    evaluated()
else:
    tests=[Test(o) for o in actors]
    print('Test',len(tests),'visitors,',round(time.perf_counter()-start,1),'s to prepare',flush=True)
    if 'stairs' in args:
        assert len(tests)==5 and sub==4
        for t in tests:
            assert t.o.get('Seat ease')
            a,b,c=t.o.parent['Stair contacts']
            n=t.o['Gait period']
            moments=list(range(sub,sub*n+sub+1))
            moments.extend(range(int(a*sub)-sub*n,int(c*sub)+sub*n+1))
            for moment in moments:
                f,div=divmod(moment,sub)
                s.frame_set(f,subframe=div/sub)
                t.visit(moment/sub,bpy.context.evaluated_depsgraph_get())
    else:
        last=max(q.period for q in tests)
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
        if d['contacts'] or d['flips'] or len(tests)<10:
            print(d['name'],d['role'],d['seed'],d['frames'],d['contacts'],d['flips'],d['measurements'][0],flush=True)
    (base/'work'/(out+'.json')).write_text(json.dumps(report,ensure_ascii=False),encoding='utf8')
    print('Hem test',len(report),'visitors',sum(v['frames'] for v in report),'samples',sum(bool(v['contacts']) for v in report),'touches,',round(time.perf_counter()-start,1),'s',flush=True)
    if 'require' in args:
        assert not any(q['contacts'] or q['flips'] or (q['seam_peak_mm'] or 0)>.01 for q in report)
