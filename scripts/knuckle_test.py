"""Check the wrists and fingers of the gallery dancers in the actual poses.
Read each finished surface after the palm has been welded to its forearm.
Check for joined fingers, folded seams or an exposed end above a long sleeve.
"""
from pathlib import Path
from collections import Counter
import sys,time,json,bpy,numpy as np
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import drape
args=sys.argv[sys.argv.index('--')+1:]
def arg(k,d):return next((a[len(k)+1:] for a in args if a.startswith(k+'=')),d)
s=bpy.context.scene
name=arg('out','waving')
file=(root/'work'/arg('scene','Performance Master.blend')).resolve()
assert file.is_relative_to((root/'work').resolve()) and Path(name).name==name
div=int(arg('div',1))
assert 1<=div<=8
start=time.perf_counter()
say=lambda *x:print(round(time.perf_counter()-start,1),*x,flush=True)
ids={int(i) for i in args if i.isnumeric()}
def include(n):
    if not n.startswith('Fan ') or not n.split()[1].isdigit():return False
    i=int(n.split()[1])
    if ids:return i in ids
    return n.split()[-1] in ('Cheer','Dance')
with bpy.data.libraries.load(str(file),link=False) as (origin,pick):
    pick.objects=[n for n in origin.objects if include(n)]
actors={}
for o in pick.objects:
    if o.get('Detail')!='Gallery':continue
    actors[int(o.name.split()[1])]=o
    q=o
    while q:
        if q.name not in s.objects:s.collection.objects.link(q)
        q=q.parent
if 'tailor' in args:
    import fall
    fall.finish(s,False)

import surface_index
from fan_hands import collar
for o in actors.values():
    surface_index.activate(o)
    hook=o.modifiers.get('Fitted to head')
    if hook and hook.object.name not in s.objects:s.collection.objects.link(hook.object)
s.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
def compress(tri):
    ix,faces=np.unique(tri,return_inverse=True)
    return ix,faces.reshape(-1,3).tolist()
def body(p,code):
    ix,t=code
    return BVHTree.FromPolygons(p[ix].tolist(),t,all_triangles=True)
def connected(t,n,ring):
    # The hand and thumb must belong to a single surface. The only
    # boundary runs once around the far end of the wrist.
    edges=np.stack((t.ravel(),np.roll(t,-1,axis=1).ravel()),1)
    undirected,count=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    assert count.max()==2 and np.sum(count==1)==ring
    assert len(np.unique(edges,axis=0))==len(edges)
    lookup=[set()for j in range(n)]
    for u,v in edges:lookup[u].add(v);lookup[v].add(u)
    seen=set();queue=[0]
    while queue:
        i=queue.pop()
        if i in seen:continue
        seen.add(i);queue.extend(lookup[i]-seen)
    assert len(seen)==n
class Cast:
    def __init__(self,n,o):
        self.o=o;self.n=n;self.period=int(o['Performance period'])
        b=drape.Pattern(o)
        ev=o.evaluated_get(dg)
        mesh=ev.data
        owner,side=surface_index.labels(o,ev)
        tri=np.empty((len(mesh.loop_triangles),3),'i')
        mesh.loop_triangles.foreach_get('vertices',tri.ravel())
        self.parts=[]
        for j,tag in enumerate('RL'):
            original=np.flatnonzero(b.z=='Fingers.'+tag)
            assert len(original)==140,(n,tag,len(original))
            fingers=np.flatnonzero(side==j+1)
            arm=np.flatnonzero(b.z=='Arm.'+tag)
            sewn=bool(o.vertex_groups.get('Cuff seam.'+tag))
            assert len(fingers)==(1661 if sewn else 1673)
            if sewn:
                dock,drop=collar({'cut':'short','length':140,'arm':arm,'cap':b.sleeves[j]})
                rim=np.flatnonzero(np.isin(owner,dock))
                assert len(rim)==12 and not np.any(np.isin(owner,drop))
                patch=np.r_[fingers,rim]
                assert np.all(np.isin(owner[rim],dock))
            else:patch=fingers
            top=tri[np.isin(tri,patch).all(1)]
            assert len(patch)==1673 and len(top)==3332,(n,tag,len(patch),len(top))
            index,faces=compress(top)
            assert len(index)==len(patch)
            connected(np.asarray(faces),len(index),12)
            seam=tri[np.isin(tri,patch[-24:]).all(1)]
            assert len(seam)==24
            if sewn:
                # Twelve triangles run out from the last hand ring and
                # twelve from the last ring of the original forearm.
                assert len(np.unique(seam))==24
                edges=tri[np.isin(tri,rim).any(1)]
                i,jj=edges.ravel(),np.roll(edges,-1,axis=1).ravel()
                keep=np.isin(i,rim)&np.isin(jj,rim)
                a,c=np.unique(np.sort(np.stack([i[keep],jj[keep]],axis=1)),axis=0,return_counts=True)
                assert len(a)==12 and np.all(c==2)
            sleeve=None
            if not sewn:
                uc=np.flatnonzero(np.isin(owner,b.sleeves[j].ravel()))
                jacket=tri[np.isin(tri,uc).all(1)]
                sleeve=compress(jacket)
            self.parts.append((tag,patch,(index,faces),seam,sleeve))
    def test(self,dg,time):
        p=drape.coordinates(self.o.evaluated_get(dg).data.vertices)
        for tag,patch,geometry,seam,sleeve in self.parts:
            issues=[]
            pts=p[seam]
            mid=p[patch[-24:]].mean(0)
            v=pts.mean(1)-mid
            normal=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
            if np.min((normal*v).sum(1))<=0:issues.append('fold')
            if np.min(np.linalg.norm(normal,axis=1))<5.e-6:issues.append('area')
            surf=body(p,geometry)
            faces=geometry[1]
            hit=surf.overlap(surf)
            if any(i<j and set(faces[i]).isdisjoint(faces[j])for i,j in hit):issues.append('crossing')
            if sleeve and not surf.overlap(body(p,sleeve)):issues.append('sleeve')
            if issues:
                record=flags.setdefault(str(self.n)+tag,{})
                for k in issues:
                    note=record.setdefault(k,[0,time,time])
                    note[0]+=1;note[2]=time
            counts.update(issues)
models=[Cast(n,o) for n,o in sorted(actors.items())]
flags={}
counts=Counter()
samples=0
say('Loaded',len(models),'arms',sum(len(a.parts) for a in models))
for i in range(max(x.period for x in models)*div):
    s.frame_set(1+i//div,subframe=(i%div)/div)
    dg=bpy.context.evaluated_depsgraph_get()
    for a in models:
        if i<a.period*div:
            a.test(dg,1+i/div)
            samples+=len(a.parts)
    if i%(div*15)==0:say(1+i/div,samples,len(flags))
joined=sum(1 for a in models for q in a.parts if q[4] is None)
d={'finished_hands':True,'joined':joined,'actors':len(models),'hands':sum(len(a.parts) for a in models),'subdivisions':div,'evaluations':samples,'flags':flags,'counts':dict(counts)}
(root/'work'/(name+'.json')).write_text(json.dumps(d,indent=1))
say('Samples',samples,'issues',len(flags),counts)
if 'require' in args:assert not flags
