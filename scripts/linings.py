"""Check that the exterior of skirts and shorts covers the upper leg.
The normal openings of each garment are excluded, as are the inner
drawn hem, ankle socks and shoes.
"""
from pathlib import Path
from collections import Counter
import bpy,numpy as np,sys,time,json
from mathutils.bvhtree import BVHTree
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
import drape,sidefit
args=sys.argv[sys.argv.index('--')+1:]
def arg(k,d):return next((v.split('=',1)[1] for v in args if v.startswith(k+'=')),d)
s=bpy.context.scene
label=arg('out','linings')
file=base/'work'/next((v for v in args if v.endswith('.blend')),'Performance Master.blend')
assert file.is_file() and file.resolve().is_relative_to(base/'work') and Path(label).name==label
numbers={int(n) for n in args if n.isnumeric()}
step=int(arg('step',1))
div=int(arg('div',1))
assert step>=1 and 1<=div<=8
start=time.perf_counter()
say=lambda *x:print(round(time.perf_counter()-start,1),*x,flush=True)
def accept(n):
    return n.startswith('Fan ') and n.split()[1].isdigit() and (not numbers or int(n.split()[1]) in numbers)
with bpy.data.libraries.load(str(file),link=False) as (src,set0):
    set0.objects=[n for n in src.objects if accept(n)]
fans={int(o.name.split()[1]):o for o in set0.objects if o.get('Bottom cut')!='jeans'}
for o in fans.values():
    p=o
    while p:
        if p.name not in s.objects:s.collection.objects.link(p)
        p=p.parent
say("Loaded",len(fans))
if "tailor" in args:
    import fall
    fall.finish(s,False)
class Piece:
    def __init__(self,tris):
        self.indices=tris
        assert len(tris)>0
        self.used,mapped=np.unique(tris,return_inverse=True)
        self.faces=mapped.reshape(-1,3).tolist()
    def tree(self,r):
        return BVHTree.FromPolygons(r[self.used].tolist(),self.faces,all_triangles=True)
class Guest:
    def __init__(self,n,o):
        self.number=n
        self.o=o
        self.d=int(o['Performance period'])
        self.short=o.get('Bottom cut')=='shorts'
        m=o.data
        z=sidefit.regions(o)
        count=len(m.loop_triangles)
        tri=np.empty((count,3),'i')
        m.loop_triangles.foreach_get('vertices',tri.ravel())
        face=np.empty(count,'i')
        m.loop_triangles.foreach_get('polygon_index',face)
        sizes=np.empty(len(m.polygons),'i')
        m.polygons.foreach_get('loop_total',sizes)
        leg=np.isin(z,('Leg.R','Leg.L'))[tri].all(1)
        if self.short:
            twill=[i for i,v in enumerate(m.materials) if v.name.startswith('Twill')]
            mat=np.empty(count,'i')
            m.loop_triangles.foreach_get('material_index',mat)
            cloth=leg & np.isin(mat,twill)
            bare=leg & ~cloth
        else:
            cloth=(z[tri[:,0]]=='Waist')&(sizes[face]<=4)
            bare=leg
        assert bare.any() and cloth.any(),(o.name,[a.name for a in m.materials])
        self.cover=Piece(tri[cloth])
        self.bare=Piece(tri[bare])
    def visit(self,dg,t):
        p=drape.coordinates(self.o.evaluated_get(dg).data.vertices)
        m=self.cover.tree(p).overlap(self.bare.tree(p))
        if not m:return
        i,j=np.array(m).T
        aa=self.cover.indices[i]
        bb=self.bare.indices[j]
        points=p[np.unique(aa)]
        hits.setdefault(self.number,[]).append([t,len(m),points.mean(0).round(4).tolist(),np.unique(aa).tolist()[:16],np.unique(bb).tolist()[:16]])
models=[Guest(i,o) for i,o in sorted(fans.items())]
say("Prepared",len(models))
tested=Counter()
hits={}
for k in range(0,max(q.d for q in models)*div,step):
    s.frame_set(1+k//div,subframe=(k%div)/div)
    dg=bpy.context.evaluated_depsgraph_get()
    for q in models:
        if k<q.d*div:
            q.visit(dg,1+k/div)
            tested["shorts" if q.short else "skirts"]+=1
    if k%(24*div)==0:say("Pose",1+k/div,dict(tested),len(hits))
report={"people":len(models),"samples":tested,"div":div,"stride":step,"contacts":hits}
for n,h in hits.items():print(n,len(h),max(h,key=lambda x:x[1])[:3])
(base/'work'/(label+'.json')).write_text(json.dumps(report),encoding='utf8')
say('People',len(models),'poses',sum(tested.values()),'review',len(hits))
if 'require' in args:
    if not numbers:assert len(models)==473
    assert not hits

