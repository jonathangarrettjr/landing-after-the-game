"""Check the taper of the trouser panels from calf to hem.

In each section compare each pair of opposing vertices. The widening is 
the largest increase in that distance anywhere farther down the shin.
Measure turned edges as angles between successive courses on the same
thread. Check for crossing shins using the evaluated garment triangles.
"""
from pathlib import Path
import sys,bpy,numpy as np,json,time
from mathutils.bvhtree import BVHTree
base=Path(__file__).resolve().parents[1];sys.path.insert(0,str(base/'scripts'))
from drape import coordinates,unit
from sidefit import regions
from anklecheck import Socks
from trouser import Cloth,finish
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
choose=lambda k,d:next((a.split('=',1)[1] for a in args if a.startswith(k+'=')),d)
output=args[0] if args else 'drape-legs'
source=choose('scene','')
sub=int(choose('div',4))
start=time.perf_counter()
if source:
    section,total=map(int,choose('group','1:1').split(':'))
    selected={int(a) for a in args[1:] if a.isdigit()}
    def accept(name):
        if not name.startswith('Fan '):return False
        index=int(name.split()[1])
        if selected:return index in selected
        return (index-1)%total+1==section
    with bpy.data.libraries.load(str(base/'work'/source)) as (a,b):
        b.objects=[n for n in a.objects if accept(n)]
    for ob in b.objects:
        if ob.get('Bottom cut')!='jeans': continue
        while ob:
            if ob.name not in s.objects:s.collection.objects.link(ob)
            ob=ob.parent
s.render.threads_mode='FIXED'
s.render.threads=2
class Subject:
    def __init__(self,o):
        self.o=o
        self.cycle=int(o.get('Performance period',o['Gait period']))
        self.seed=o['Performance seed']
        data=Cloth(o)
        self.n=data.n
        self.rows=data.rows
        parts=regions(o)
        take=lambda obj,part:np.flatnonzero(parts==part[9:])
        self.knit=Socks(o,take)
        self.periods=0
        self.peak={}
        self.conflicts={}
        self.names=('right','left')
        self.test=('contacts' in args or bool(o.get('Rig')))
        self.tests=0
        # Prepare actual, indexed Blender triangles for both lower legs,
        # the two socks and their shoes. Avoid the deliberate hip seam.
        tri=np.empty((len(o.data.loop_triangles),3),'i')
        o.data.loop_triangles.foreach_get('vertices',tri.ravel())
        self.geo=[]
        for j,z in enumerate(['.R','.L']):
            def surface(ids):
                use=np.zeros(len(o.data.vertices),bool);use[ids]=True
                q=tri[use[tri].all(1)]
                assert len(q)
                indices,inv=np.unique(q,return_inverse=True)
                faces=inv.reshape(-1,3).tolist()
                return lambda p:BVHTree.FromPolygons(p[indices].tolist(),faces,all_triangles=True)
            shoe=np.flatnonzero(parts=='Shoe'+z)
            self.geo.append([surface(self.rows[j,:-3]),surface(self.rows[j,-3:]),surface(shoe)])
    def eval(self,frame,dg):
        mesh=self.o.evaluated_get(dg).data
        p=coordinates(mesh.vertices)
        self.knit.check(p,frame)
        self.periods+=1
        xyz=p[self.rows[:,:-3]].astype(float)
        width=1000*np.linalg.norm(xyz[:,:,:self.n//2]-xyz[:,:,self.n//2:],axis=3)
        flare=width-np.minimum.accumulate(width,axis=1)
        length=np.diff(xyz,axis=1)
        warp=unit(length)
        corner=np.arccos(np.clip(np.sum(warp[:,1:]*warp[:,:-1],axis=3),-1.,1.))*180./np.pi
        # Check that sections remain ordered along the leg.
        direction=unit((xyz[:,-1]-xyz[:,0]).mean(1))
        dist=np.sum(length*direction[:,None,None],axis=-1)*1000.
        def record(key,z):
            value=float(z.max())
            if key not in self.peak or value>self.peak[key][0]:
                leg,at,k=np.unravel_index(z.argmax(),z.shape)
                self.peak[key]=[value,frame,self.names[leg],int(at),int(k)]
        record('widening_mm',flare)
        record('turn_deg',corner)
        record('rearward_mm',-dist)
        if self.test:
            denim=[clothes[0](p) for clothes in self.geo]
            def hit(label,a,b):
                self.tests+=1
                if a.overlap(b):self.conflicts.setdefault(label,[]).append(frame)
            hit('panels',denim[0],denim[1])
            shoes=[g[2](p) for g in self.geo]
            hit('shoes',shoes[0],shoes[1])
            for j,g in enumerate(self.geo):
                hit('sock at '+self.names[j],denim[j],g[1](p))
                # A shoe may rest against its own hem at toe-off.
                hit('other shoe at '+self.names[j],denim[j],shoes[1-j])
    def report(self):
        return dict(seed=self.seed,name=self.o.name,frames=self.periods,levels=self.rows.shape[1]-3,
            n=self.n,fitted=bool(self.o.get('Shin cut')),peak=self.peak,tests=self.tests,
            conflicts=self.conflicts,knit=self.knit.record())

people=[o for o in s.objects if o.get('Bottom cut')=='jeans' and o.get('Detail')!='Concert']
assert people
if 'adapt' in args:
    for o in people:finish(o)
if 'require' in args:assert all(o.get('Shin cut') for o in people)
items=[Subject(o) for o in people]
for j in range(max(o.cycle for o in items)*sub):
    frame,offset=divmod(j,sub)
    s.frame_set(frame+1,subframe=offset/sub)
    dg=bpy.context.evaluated_depsgraph_get()
    for o in items:
        if o.cycle>frame:o.eval(1+j/sub,dg)
result=[o.report() for o in items]
(base/'work'/(output+'.json')).write_text(json.dumps(result,ensure_ascii=False),encoding='utf-8')
for q in result:
    if q['conflicts'] or q['knit']['misses'] or len(items)<5:print(q,flush=True)
print('Leg checks',len(result),sum(q['frames'] for q in result),sum(q['tests'] for q in result),'seconds',round(time.perf_counter()-start,2),flush=True)
if 'require' in args:
    assert all(q['peak']['rearward_mm'][0]<0. and not q['conflicts'] and not q['knit']['misses'] for q in result)
