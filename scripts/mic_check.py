"""Inspect the mic grip on the evaluated meshes in microphone space.

Use an unmodified process. Append only the vocal and microphone and
their parents. Auxiliary labels are never saved back to the source.
The original vertices along the stem may compress slightly on contact.
Grille and fingertip distances are vertex-to-triangle surface samples.
"""
from pathlib import Path
import json,sys,time,math,bpy
import numpy as np
from mathutils.bvhtree import BVHTree
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from suede import tag
arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
source=base/'work'/(arg[0] if arg else 'Performance Master.blend')
s=bpy.context.scene
src=('Live • Vocal','Band | wireless handheld')
with bpy.data.libraries.load(str(source),link=False) as (a,b):
    b.objects=[name for name in a.objects if name.startswith(src)]
for artist in b.objects:
    o=artist
    while o:
        if o.name not in s.objects:s.collection.objects.link(o)
        o=o.parent
s.frame_set(2689)
def coords(e):
    p=np.empty((len(e.data.vertices),3),'f')
    e.data.vertices.foreach_get('co',p.ravel())
    M=np.asarray(e.matrix_world)
    return (p@M[:3,:3].T+M[:3,3])*1000
def faces(e):
    tr=np.empty((len(e.data.loop_triangles),3),'i')
    e.data.loop_triangles.foreach_get('vertices',tr.ravel())
    return tr
def tree(v,t):
    return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
mic=s.objects['Band | wireless handheld']
o=s.objects['Live • Vocal']
assert o.get('Opposition')
id0=np.flatnonzero(tag(o.data)<-.5)
with np.load(base/'assets/portraits/knuckles.npz') as k:
    rest=k['frest']*1000.;joints=k['fjoints']*1000.
    weights=k['fbind'][:,:60].reshape(-1,5,3,4)[:,:, :,2:4].sum((2,3))
assert len(id0)==len(rest)==len(weights)+372
w=np.zeros((len(rest),5));w[372:]=weights
def station(p,b):
    step=np.diff(b,axis=0)
    q=p[:,None]-b[:-1]
    t=np.clip((q*step).sum(2)/(step*step).sum(1),0.,1.)
    span=q-step*t[:,:,None]
    closest=(span**2).sum(2).argmin(1)
    return closest+t[np.arange(len(t)),closest]
T=station(rest,joints[0])
def paint(name,values):
    level=np.zeros((len(o.data.vertices),3),'f')
    level[id0]=values
    field=o.data.attributes.new(name=name,type='FLOAT_VECTOR',domain='POINT')
    field.data.foreach_set('vector',level.ravel())
paint('MetricThumb',np.stack([w[:,0],T,w[:,1]],1))
paint('MetricPalm',np.stack([w[:,2],w[:,3],w[:,4]],1))

o.data.update()
def snapshot(f):
    s.frame_set(int(f),subframe=f%1)
    dg=bpy.context.evaluated_depsgraph_get()
    M=mic.evaluated_get(dg)
    EV=o.evaluated_get(dg)
    inv=np.linalg.inv(np.array(M.matrix_world))
    def local(e):return coords(e)@inv[:3,:3].T+inv[:3,3]*1000.
    v=local(EV); handle=local(M)
    return EV,M,v,handle
def data(ev,key):
    st=np.empty((len(ev.data.vertices),3),'f')
    ev.data.attributes[key].data.foreach_get('vector',st.ravel())
    return st
def unwrap(v):
    x,y,z=v.T
    r=np.hypot(x,y);theta=np.degrees(np.arctan2(y,x))
    width=.842*(15.+6.5*(z+131.)/196.)
    width=np.maximum(width,np.where((z>=-33.)&(z<=-10.),20.6*.842,0.))
    return z,r,theta,r-width
from collections import Counter
ev,m,v,h=snapshot(2833)
I,T,J=data(ev,"MetricThumb").T
K=data(ev,"MetricPalm")
wvals=np.column_stack([I,J,K])
zone=tag(ev.data)
tri=faces(ev)
groups=tri[(zone[tri]<-1.45).all(1)]
def track(sel):
    wanted=groups[sel[groups].all(1)]
    ids,local=np.unique(wanted,return_inverse=True)
    return ids,local.reshape(-1,3)
def surf(v,record):return tree(v[record[0]],record[1])
allskin=track(zone< -1.45)
thumb=track((I>.6)&(T>1.09))
tip=track((I>.6)&(T>2.25))
index=track(J>.45)
ts=(T[tip[0]]>2.54)
labels=I>.55
vv=faces(m)
# The lower steel ferrule is its own closed 48-sided mesh. Select its
# connected triangles starting at the shoulder below the wire basket.
hull=vv[(h[vv,2]>49.2).all(1)]
seed=np.unique(hull[h[hull,2].min(1)<49.4])
ring=np.isin(hull,seed).any(1)
ferrule=hull[ring]
# Drop the flat cap of the stem at 65 mm inside the ferrule.
cap=(abs(h[hull,2]-65.)<.05).all(1)
head=hull[~(ring|cap)]
assert len(ferrule)==188 and len(head)>7000
assert h[head,2].min()>61. and h[ferrule,2].max()<73.
name=next((a[4:] for a in arg if a.startswith('out=')),'mic_contact')
step=next((int(a[5:]) for a in arg if a.startswith("step=")),1)
assert 0<step<=192
def loops():
    return range(0,768,step)
clock=time.perf_counter()
results=[]
traces=[]
flags=Counter()
for j,k in enumerate(loops()):
    f=2833+.25*k
    E,M,q,r=snapshot(f)
    rod=tree(r,vv)
    thumbmesh=surf(q,thumb)
    indexmesh=surf(q,index)
    tips=surf(q,tip)
    A=surf(q,allskin);sides=allskin[1]
    hits=[(x,y) for x,y in A.overlap(A) if x<y and not set(sides[x]).intersection(sides[y])]
    if hits:
        bad=np.unique(allskin[0][sides[np.array(hits)]])
        grips=np.unique(np.argmax(wvals[bad],axis=1)).tolist()
        flags[tuple(grips)]+=1
        if len(traces)<7:traces.append([f,len(hits),grips,bad[:7].tolist(),np.round(q[bad].mean(0),2).tolist()])
    dist=min(indexmesh.find_nearest(x)[3] for x in q[tip[0][ts]])
    Z,R,angle,gap=unwrap(q)
    loc=q[labels]
    crown=tree(r,head)
    ring_mesh=tree(r,ferrule)
    clear=min(ring_mesh.find_nearest(x)[3] for x in loc)
    collars=len(A.overlap(ring_mesh))
    basket=len(A.overlap(crown))
    bs=min(crown.find_nearest(x)[3] for x in loc)
    ctrl=[float(np.min(gap[wvals[:,i]>.6])) for i in range(5)]
    def center(selector):
        v=q[selector].mean(0)
        return np.arctan2(v[1],v[0])
    arc=math.degrees(center((I>.33)&(T<1.49))-center((I>.87)&(T>2.81)))
    parts=[int(len(C.overlap(rod))) for C in [A,thumbmesh,tips,indexmesh]]
    body=int(len(tips.overlap(indexmesh)))
    nearest=np.min([rod.find_nearest(x)[3] for x in loc])
    touch=float(np.min(gap[labels&(T>2.2)]))
    results.append([f,dist,arc,*ctrl,touch,bs,*parts,body,len(hits),float(nearest),clear,collars,basket])
    if j%96==0:print('Grip',f,round(time.perf_counter()-clock,2),np.round(results[-1][1:],2).tolist(),flush=True)
a=np.array(results)
for col,i in enumerate('frame to_index_mm arc_deg thumb index middle ring little pad grille hand_touch thumb_touch pad_touch index_touch index_crossings self_pairs nearest_barrel collar_mm collar_crossings grille_crossings'.split()):
    print(i,np.round([a[:,col].min(),np.median(a[:,col]),a[:,col].max()],4),int(np.sum(a[:,col]==0)),flush=True)
print('Review',flags,traces[:2],flush=True)
(base/'work'/(name+'.json')).write_text(json.dumps(dict(results=results,trace=traces)),encoding='utf8')

if 'require' in arg:
    assert np.all((a[:,1]>.55)&(a[:,1]<3.0))
    assert (a[:,9]>1.).all()
    assert (a[:,12]>0).all()
    assert not (a[:,14:16]>0).any()
    assert (a[:,17]>0.).all()
    assert not np.any(a[:,18:20])
    assert a[:,8].min()>-.82
    print(len(a),'grip samples, thumb pad against stem, finger clearance verified')

