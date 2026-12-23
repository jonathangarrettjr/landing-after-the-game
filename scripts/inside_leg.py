"""Check the moving seat, thigh panels and centre seam at quarter frames.
 
Only test pairs of non-adjacent triangles. Treat the matching points sewn
down the centre line as a single edge, first verifying their coincidence.
Use the full animation period, plus the non-repeating three-step climb.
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

report=[]
for o in actors:
    if not o.get('Centre seam'):continue
    n=o['Performance period']
    cycle=list(range(4,4*n+5))
    hits={}
    samples=cycle
    if 'Stair contacts' in o.parent:
        a,b,c=o.parent['Stair contacts']
        samples=cycle+list(range(int(a*4)-4*n,int(c*4)+4*n+1))
    legs,seam=denim.cut(o)
    assert o.get('Inside leg') or o.get('Seat ease')
    translate=np.arange(len(o.data.vertices))
    translate[seam[1]]=seam[0]
    local={j:side+str(z) for line,side in zip(legs,('R','L')) for z,j in enumerate(line)}
    zone=np.zeros(len(translate),bool)
    zone[np.hstack([v[:min(302,len(v))] for v in legs])]=True
    tri=o.data.loop_triangles
    inds=np.empty((len(tri),3),'i')
    tri.foreach_get('vertices',inds.ravel())
    parts=inds[zone[inds].all(1)]
    use=translate[parts]
    assert all(len(set(k))==3 for k in use)
    surf=Surface(use)
    maximum=0
    counter=collections.Counter()
    worst=None
    for t in samples[::step]:
        s.frame_set(t//4,subframe=(t%4)/4.)
        dg=bpy.context.evaluated_depsgraph_get()
        xyz=drape.coordinates(o.evaluated_get(dg).data.vertices)
        assert np.linalg.norm(xyz[seam[0]]-xyz[seam[1]],axis=1).max()<1e-5
        mesh=surf.at(xyz)
        pairs=np.array(mesh.overlap(mesh),int).reshape(-1,2)
        if len(pairs)==0:continue
        unique=pairs[pairs[:,0]<pairs[:,1]]
        x=use[unique[:,0]];y=use[unique[:,1]]
        keep=~(x[:,:,None]==y[:,None,:]).any((1,2))
        if not keep.any():continue
        collisions=unique[keep]
        ids=np.unique(use[collisions])
        pts=xyz[ids]
        center=pts.mean(0).round(4).tolist()
        hits[t]=[len(collisions),center]
        counter.update([local[i] for i in ids])
        if len(collisions)>maximum:
            maximum=len(collisions)
            worst=t/4.,[local[j] for j in ids[:28]],np.round(1000*pts.mean(0),2).tolist(),np.round(np.ptp(pts,axis=0)*1000,2).tolist(),[[[local[j] for j in line] for line in use[pair]] for pair in collisions[:8]]
    data=dict(name=o.name,frames=len(samples[::step]),hits=len(hits),peak=maximum,common=counter.most_common(15),worst=worst)
    print(o.name,'max',maximum,'frames',len(hits),'parts',counter.most_common(7),flush=True)
    report.append(data)
(base/'work'/(out+'.json')).write_text(json.dumps(report,ensure_ascii=False),encoding='utf-8')

print('Inside leg',len(report),'bodies,',sum(d['frames'] for d in report),'poses',flush=True)
if 'require' in args:
    assert report and not any(r['hits'] for r in report)
