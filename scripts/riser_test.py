"""Check throne, knee, boot and drum contacts on native geometry."""
from pathlib import Path
import bpy,numpy as np,sys,time,json
from mathutils.bvhtree import BVHTree
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from sidefit import regions
from downbeats import hits
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def opt(k,d):
    return next((x.split('=',1)[1] for x in args if x.startswith(k+'=')),d)
s.render.threads=2;s.render.threads_mode='FIXED'
src=base/opt('scene','work/Performance Master.blend')
with bpy.data.libraries.load(str(src),link=False) as (inventory,loaded):
    loaded.objects=[n for n in inventory.objects if n.startswith(('Live • Drums','Band  /  Drum riser','Band | drum shells','Backline  |  Riser textile','Band  /  Lathed cymbal','Band | hat pedal','Band | kick pedal','Band  /  Pedal','Band | felt beater','Band | chain','Band | foot'))]
for actor in loaded.objects:
    o=actor
    while o:
        if o.name not in s.objects:s.collection.objects.link(o)
        o=o.parent
artist=s.objects['Live • Drums']
for m in artist.modifiers:
    if m.type=='NODES':m.show_viewport=False
if 'fit' in args:
    import welt
    welt.tailor(s)
    import kitroom
    kitroom.setup(s)
t0=time.perf_counter()
centre=np.array([-625.,-22307.,1433.])
def points(o):
    p=np.empty((len(o.data.vertices),3),'f')
    o.data.vertices.foreach_get('co',p.ravel());M=np.asarray(o.matrix_world)
    return (p@M[:3,:3].T+M[:3,3])*1000.
def faces(me):
    a=np.empty((len(me.loop_triangles),3),'i')
    me.loop_triangles.foreach_get('vertices',a.ravel())
    return a
def material(me):
    a=np.empty(len(me.loop_triangles),'i');me.loop_triangles.foreach_get('material_index',a)
    return a,np.asarray([q.name for q in me.materials])
def tree(p,ix):
    v,re=np.unique(ix,return_inverse=True)
    return BVHTree.FromPolygons(p[v].tolist(),re.reshape(-1,3).tolist(),all_triangles=True)

# Test the original construction surfaces. Upper-body grooming and grip
# modifiers are disabled in memory; the two heel pivots stay active.
s.frame_set(2689)
dg=bpy.context.evaluated_depsgraph_get()
ev=artist.evaluated_get(dg)
zone=regions(artist)
v=points(ev)-centre
n=faces(ev.data);m,names=material(ev.data)
select=v[n,2].min(1)<701.
n=n[select];m=m[select]
obstacles=[];mechanisms={};seat=None
for item in s.objects:
    if not item.name.startswith(('Band','Backline')) or item==artist or item.type!='MESH':continue
    p=points(item)-centre
    idx=faces(item.data);idx=idx[p[idx,2].min(1)<718.]
    if not len(idx):continue
    if item.name.startswith('Band  /  Drum riser'):
        # The cushion is compressible. Require continuous support and keep
        # every other face of the riser in the rigid-surface check.
        assert np.allclose(p[214:262,2].max(),403.5,atol=.01)
        seat=tree(p,idx[idx[:,0]>=214])
        idx=idx[idx[:,0]<214]
    if item.get('Drive'):mechanisms[item['Drive']]=item
    obstacles.append((item,idx,None if item.animation_data else tree(p,idx)))
assert set(mechanisms)=={'hat','kick','beater'} and seat is not None
soles={}
for k,side in [('kick','R'),('hat','L')]:
    # The first flat sole ring lies at the tread line. The plate's high
    # spots are on z = 0 in each heel's own moving coordinates.
    ix=np.flatnonzero((zone==('Shoe.'+side))&(v[:,2]<16.38))
    assert len(ix)==20,(k,len(ix))
    soles[k]=ix
div=int(opt('div','2'))
assert 1<=div<=12
label=opt('label','risers.json')
path=base/'work'/label
start=int(opt('start','2689'));end=int(opt('end','3072'))
gaps={'hat':[],'kick':[]};support=0;issues=[];errors=[];strokes={}
npoints=(end-start+1)*div
for it in range(npoints):
    frame=start+it//div;frac=(it%div)/div
    s.frame_set(frame,subframe=frac)
    dg=bpy.context.evaluated_depsgraph_get()
    p=points(artist.evaluated_get(dg))-centre
    body=tree(p,n)
    support+=bool(body.overlap(seat))
    for item,idx,t in obstacles:
        rigid=t or tree(points(item.evaluated_get(dg))-centre,idx)
        pairs=body.overlap(rigid)
        if pairs:
            sel=sorted(set(str(names[m[j]]) for j,_ in pairs))
            issues.append([frame+frac,item.name,len(pairs),sel])
    for mode,ix in soles.items():
        inv=np.linalg.inv(np.asarray(mechanisms[mode].evaluated_get(dg).matrix_world))
        dist=(p[ix]+centre)@inv[2,:3]+inv[2,3]*1000.
        gaps[mode].append((float(min(dist)),float(max(dist))))
    beater=mechanisms['beater'].evaluated_get(dg)
    heel=mechanisms['kick'].evaluated_get(dg)
    errors.append(abs(float(beater.rotation_euler.x)-.585*float(heel.rotation_euler.x)/.0928))
    if frac==0. and frame in hits():
        strokes[frame]=800.5-float(np.max((points(beater)-centre)[:,1]))
    if it%(div*48)==0:print(frame,'of',end,len(issues),support,round(time.perf_counter()-t0,2),flush=True)
print('Riser',npoints,len(issues),len(strokes),max(errors),flush=True)
report={'start':start,'end':end,'subdivisions':div,'samples':npoints,
 'cushion_top_mm':403.5,'tested_hardware_groups':len(obstacles),'seat_supported':support,
 'contacts_with_rigid_surfaces':issues,'score_attacks_in_shot':len(strokes),
 'nominal_beater_gap_mm':[min(strokes.values()),max(strokes.values())],
 'max_drive_error_radians':max(errors),
 'shoe_to_pedal_mm':{k:[float(np.min(r)),float(np.max(r))] for k,r in gaps.items()}}
path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
assert support==npoints and not issues
assert np.max(np.abs(list(strokes.values())))<.1 and max(errors)<.001
assert all(.01<np.min(sole) and np.max(sole)<.11 for sole in gaps.values())
print('Verified',npoints,report['shoe_to_pedal_mm'],flush=True)
