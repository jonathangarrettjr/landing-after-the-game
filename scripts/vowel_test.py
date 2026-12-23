"""Check the internal articulation against the external skin, lip line,
upper enamel and microphone. Lower gum and tongue attachment are internal.
Only imports these three parts and their control hierarchy for the test.
"""
import bpy,sys,time,json,collections,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
home=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(home/'scripts'))
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def get(k,d):return next((x.partition('=')[2] for x in args if x.startswith(k+'=')),d)
s=bpy.context.scene
s.render.threads_mode='FIXED';s.render.threads=2
src=home/get('scene','work/Performance Master.blend')
with bpy.data.libraries.load(str(src),link=False) as (a,b):
    b.objects=[n for n in a.objects if n in ('Live • Vocal','Band | vocal articulation','Band | wireless handheld')]
for item in b.objects:
    o=item
    while o:
        if o.name not in s.objects:s.collection.objects.link(o)
        o=o.parent
voice=s.objects['Live • Vocal']
jaw=s.objects['Band | vocal articulation']
hand=s.objects['Band | wireless handheld']
for mod in voice.modifiers:
    if mod.type=='NODES':mod.show_viewport=False
s.frame_set(2833)
dg=bpy.context.evaluated_depsgraph_get()
def pts(o):
    obj=o.evaluated_get(dg)
    p=np.empty((len(obj.data.vertices),3),'f')
    obj.data.vertices.foreach_get('co',p.ravel());x=np.asarray(obj.matrix_world)
    return (p@x[:3,:3].T+x[:3,3])*1000.
def faces(o):
    mesh=o.evaluated_get(dg).data
    f=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.loop_triangles.foreach_get('vertices',f.ravel())
    slot=np.empty(len(f),'i');mesh.loop_triangles.foreach_get('material_index',slot)
    return f,slot,[m.name for m in mesh.materials]
def tree(p,idx):
    ix,re=np.unique(idx,return_inverse=True)
    return BVHTree.FromPolygons(p[ix].tolist(),re.reshape(-1,3).tolist(),all_triangles=True)
v,vt,vn=faces(voice)
j,jt,jn=faces(jaw)
m,mt,mn=faces(hand)
ix=next(a for a,n in enumerate(vn) if 'Dermis' in n)
base=v[vt==ix].min()
enamel=next(a for a,n in enumerate(vn) if 'enamel' in n)
inside=next(a for a,n in enumerate(vn) if 'oral cavity' in n)
mask=((v.min(1)>=base)&(v.max(1)<base+4388))|(vt==enamel)|(vt==inside)
v=v[mask];vt=vt[mask]
# The template has a continuous face and a folded inner mouth. Classify
# the floor separately from the cheeks and lips. Its centre is landmark
# 642 under the tongue. Three successive rings stay behind the lip line.
with np.load(home/'assets/Heads.npz') as mask_data:
    patches=mask_data["faces"][mask_data["regions"]<4]
    region=np.array([642])
    for _ in range(3):
        region=np.unique(patches[np.isin(patches,region).any(1)])
    assert len(region)==49
    assert not set(region)&set(np.unique(mask_data['faces'][mask_data["regions"]==1]))
floor=np.isin(v-base,region).all(1)
spans=collections.defaultdict(list)
locations={};label=home/'work'/get('label','voice.json')
div=int(get('div','1'));start=int(get('start','2833'))
period=int(voice['Performance period'])
t0=time.perf_counter()
for cycle in range(0,period*div,int(get("step","1"))):
    s.frame_set(start+cycle//div,subframe=(cycle%div)/div)
    dg=bpy.context.evaluated_depsgraph_get()
    a=voice.data.shape_keys.eval_time;b=jaw.data.shape_keys.eval_time
    assert abs(a-b)<.01,(a,b)
    q=pts(jaw);p=pts(voice);cap=pts(hand)
    geom=tree(q,j)
    left=q.min(0);right=q.max(0)
    use=(p[v].min(1)<=right).all(1)&(p[v].max(1)>=left).all(1)
    points=np.flatnonzero(use)
    pairs=geom.overlap(tree(p,v[points]))
    seen=collections.defaultdict(list)
    for ia,ib in pairs:
        face=points[ib]
        mx=vt[face]
        group=vn[mx]
        if floor[face]:group='Floor of mouth'
        elif mx==inside:
            group='Lower arch' if v[face].min()-base<4456 else 'Upper arch'
        key=(jn[jt[ia]],group)
        seen[key].extend((v[face]-base).tolist())
    if (cap.min(0)<right).all() and (cap.max(0)>left).all():
        for ia,ib in geom.overlap(tree(cap,m)):
            seen[(jn[jt[ia]],'Mic')].append(int(m[ib,0]))
    for k,indices in seen.items():
        name=' against '.join(k)
        spans[name].append(start+cycle/div)
        if name not in locations:locations[name]=collections.Counter()
        locations[name].update(indices)
    if cycle%(div*48)==0:print('Vocal',cycle,round(time.perf_counter()-t0,3),flush=True)
out={k:{'count':len(t),'first':t[0],'ids':[int(i) for i,total in locations[k].most_common(25)]} for k,t in spans.items()}
print(json.dumps(out),flush=True)
label.write_text(json.dumps({'samples':period*div,'substeps':div,'overlaps':out},indent=2),encoding='utf8')
if 'require' in args:assert all(k.endswith(('Lower arch','Floor of mouth')) for k in out)
