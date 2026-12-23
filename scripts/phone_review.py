"""Inspect the final phone hand at equal intervals throughout each loop."""
import numpy as np,bpy,sys,json,time
from mathutils.bvhtree import BVHTree
from pathlib import Path
from functools import lru_cache
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
import contact_fit as grip,sleeve_fit
from drape import coordinates
from sidefit import regions
from bracelets import gather
from collections import Counter
args=sys.argv[sys.argv.index('--')+1:]
def arg(name,default):return next((x.split('=',1)[1]for x in args if x.startswith(name+'=')),default)
out=arg('out','wrist-results')
src=base/'work'/args[0]
assert src.resolve().is_relative_to(base/'work') and out.isalnum()
only={int(x)for x in args if x.isnumeric()}
stride=int(arg('stride',1))
div=int(arg('div',4))
group,nsets=map(int,arg('set','1/1').split('/'))
s=bpy.context.scene
start=time.perf_counter()
kn=grip.knuckle
with np.load(base/'assets/portraits/grip.npz') as g:F=g['faces'].astype(int)
E=np.unique(np.sort(np.c_[F.ravel(),np.roll(F,-1,1).ravel()],axis=1),axis=0)
def wanted(name):
    if not name.startswith('Fan ')or not name.endswith('Phone'):return False
    n=int(name.split()[1])
    return (not only or n in only)and (n-1)%nsets==group-1
with bpy.data.libraries.load(str(src),link=False) as (a,b):
    b.objects=[k for k in a.objects if wanted(k)]
def link(ob):
    while ob:
        if ob.name not in s.objects:s.collection.objects.link(ob)
        ob=ob.parent
for o in b.objects:
    link(o)
    for m in o.modifiers:
        if m.type=='HOOK'and m.object:link(m.object)
        if m.type in ('BEVEL','NODES'):m.show_viewport=False

def sect(key,h):
    P=kn[key+'rest'].astype(float)*1000.
    z=P[:,2]
    keep=E[(z[E].min(1)<=h)&(z[E].max(1)>h)]
    i,j=keep.T
    t=((h-z[i])/(z[j]-z[i]))[:,None]
    v=P[i]+(P[j]-P[i])*t
    c=v[:,:2].mean(0)
    ix=np.arctan2(*((v[:,:2]-c).T)).argsort()
    return i[ix],j[ix],t[ix]
def widths(x):
    x=np.asarray(x)
    mid=x.mean(1)
    x=x-mid[:,None,:]
    cross=np.cross(x,np.roll(x,-1,axis=1)).sum(1)
    area=np.linalg.norm(cross,axis=1)*.5
    _,_,vt=np.linalg.svd(x,full_matrices=False)
    dia=np.ptp(x@vt.transpose(0,2,1),axis=1)[:,:2]
    return area,dia
def code(tri):
    sel,v=np.unique(tri,return_inverse=True)
    return sel,v.reshape(-1,3).tolist()
def surface(p,part):return BVHTree.FromPolygons(p[part[0]].tolist(),part[1],all_triangles=True)
def angles(x,y):
    return np.degrees(np.arccos(np.clip((x*y).sum(1)/(np.linalg.norm(x,axis=1)*np.linalg.norm(y,axis=1)),-1.,1.)))
class Test:
    def __init__(self,o):
        self.o=o
        self.n=int(o.name.split()[1])
        self.period=int(o['Performance period'])
        assert o['Palm heel'] and o['Screen grip']
        tag,arm,screen,k=grip.device(o)
        self.tag=tag;self.arm=arm;self.k=k;self.scale=1000./(o['Height m']/1.78)
        self.d=d=next(a for a in sleeve_fit.anatomy(o) if a['tag']==tag)
        self.bands=[]
        self.face=[]
        self.bad={}
        m=o.data
        tri=np.empty((len(m.loop_triangles),3),'i')
        m.loop_triangles.foreach_get('vertices',tri.ravel())
        skin=tri[(tri.min(1)>=arm[0])&(tri.max(1)<=arm[-1])]
        z=kn[k+'rest'][:,2]*1000
        depth=z[skin-arm[0]]
        changed=(depth.max(1)> (-76 if d['cut']=='long' else -35))&(depth.min(1)<50)
        self.patch=code(skin[changed])
        self.areas=skin[changed]
        self.pairs=tuple(map(set,self.patch[1]))
        close=(depth.max(1)>-85)&(depth.min(1)<95)
        self.near=code(skin[close&~changed])
        self.others=skin[close&~changed]
        self.off=tuple(map(set,self.others.tolist()))
        self.nearby=tuple(map(set,self.areas.tolist()))
        self.far=code(skin[~close])
        self.cuff_skin=code(skin[depth.max(1)>-162])
        self.cuff_depth=depth[depth.max(1)>-162]
        self.case=code(tri[(tri.min(1)>=screen[0])&(tri.max(1)<=screen[-1])])
        for band in gather(o):
            if band.skin.start!=arm[0]:continue
            self.bands.append(code(tri[np.isin(tri,band.tape[1:5]).all(1)]))
            if len(band.metal):self.face.append(code(tri[np.isin(tri,band.metal).all(1)]))
        self.cuff=None
        if d['cut']=='long':
            assert o['Covered wrist']
            sleeve=d['cap']
            self.cuff=code(tri[np.isin(tri,sleeve[-3:]).all(1)])
        self.sc=sect(k,0.)
        self.heel=[];self.points=[]
        self.samples=[];self.seams=Counter()
        self.sizes={}
    def test(self,f,dg):
        mesh=self.o.evaluated_get(dg).data
        p=coordinates(mesh.vertices)
        assert len(p)==len(self.o.data.vertices)
        pts=p[self.arm]
        a,b,t=self.sc
        self.heel.append((pts[a]+t*(pts[b]-pts[a]))*self.scale)
        points=self.d['st']@p[self.d['ix']]
        self.points.append(points[[0,4,9]]*1000.)
        self.samples.append(f)
        def bad(k,q):
            if k not in self.bad:self.bad[k]=[f,0,str(q)[:180]]
            self.bad[k][1]+=1
        tree=surface(p,self.patch)
        pairs=self.pairs
        own=next(((i,j)for i,j in tree.overlap(tree) if i<j and pairs[i].isdisjoint(pairs[j])),None)
        if own:bad('fold',own)
        off=surface(p,self.near)
        cross=next(((i,j)for i,j in tree.overlap(off)if self.nearby[i].isdisjoint(self.off[j])),None)
        if cross:bad('roll',cross)
        # The heel meets a sleeve through its open end. Record the number
        # of intersections with the three fabric rows leading into the hem.
        if self.cuff:
            touches=surface(p,self.cuff_skin).overlap(surface(p,self.cuff))
            self.seams[len(touches)]+=1
            if not touches:bad("open end",f)
            if touches:
                z=self.cuff_depth[[i for i,j in touches]]
                self.sizes['limit']=max(self.sizes.get('limit',-999),float(z.max()))
        for j,band in enumerate(self.bands+self.face):
            if tree.overlap(surface(p,band)):bad('band',j)
        if tree.overlap(surface(p,self.case)):bad('screen',f)
        # Include the distal fingers and upper arm in a second test.
        loc=p[self.patch[0]]
        low=loc.min(0);high=loc.max(0)
        far=p[self.far[0]]
        if ((far>=low)&(far<=high)).all(1).any():
            if tree.overlap(surface(p,self.far)):bad('other',f)
    def report(self):
        p=np.array(self.points)
        X=p[:,0]-p[:,1];Y=p[:,2]-p[:,1]
        A,D=widths(self.heel)
        P=kn[self.k+'rest'].astype(float)*1000
        a,b,t=self.sc;R=widths((P[a]+t*(P[b]-P[a]))[None])[0][0]
        ang=angles(X,Y)
        def bounds(q):return np.round(np.stack((np.min(q,axis=0),np.max(q,axis=0))),5).tolist()
        return dict(frames=len(p),period=self.period,side=self.tag,key=self.k,cut=self.d['cut'],rig=self.d['rig'],sleeve=self.seams,sizes=self.sizes,
            width=bounds(D),ratio=bounds(A/R),bands=len(self.bands),watches=len(self.face),
            upper=bounds(np.linalg.norm(X,axis=1)),lower=bounds(np.linalg.norm(Y,axis=1)),joint=bounds(ang),
            worst=self.samples[int(A.argmin())],errors=self.bad)
tests=[Test(o)for o in b.objects]
print('Visitors',len(tests),flush=True)
assert tests
for frame in range(0,max(t.period for t in tests)*div,stride):
    f=1+frame/div;s.frame_set(int(f),subframe=f%1)
    dg=bpy.context.evaluated_depsgraph_get()
    for t in tests:
        if frame<t.period*div:t.test(f,dg)
    if frame%(20*div)==0:print('Tested',f,sum(len(t.samples)for t in tests),round(time.perf_counter()-start,2),flush=True)
rows={t.n:t.report()for t in tests}
issues=[(n,r['errors'])for n,r in rows.items()if r['errors']]
(base/'work'/(out+'.json')).write_text(json.dumps(rows),encoding='utf8')
print('Wrist loops',len(rows),sum(v['frames']for v in rows.values()),'problems',len(issues),issues[:3],flush=True)
if 'require' in args:
    assert not issues
    assert all(r['sizes']['limit']<-15. for r in rows.values() if r['cut']=='long')
    assert min(x['ratio'][0] for x in rows.values())>.765
    assert max(x['ratio'][1]for x in rows.values())<1.1
