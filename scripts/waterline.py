"""Read the actual timeline through the river pass. Check hoists, the
eight-second cloth loops and the velocity of the six boardwalk walkers.
Blender background. Only the inspected props, actors and parents are loaded.
"""
import sys,bpy,json,numpy as np,math
from pathlib import Path
base=Path(__file__).resolve().parents[1]
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
source=base/'work'/(args[0] if args else 'Performance Master.blend')
s=bpy.context.scene
intervals={607:(553,840),609:(553,840),860:(841,936),861:(841,936),862:(1,840),863:(1,840)}
with bpy.data.libraries.load(str(source),link=False) as (src,dest):
    dest.objects=[k for k in src.objects if k.startswith('River breeze | flag ') or (k.startswith('Fan ') and k.split()[1].isdigit() and int(k.split()[1]) in intervals)]
for o in dest.objects:
    q=o
    while q:
        if q.name not in s.objects:s.collection.objects.link(q)
        q=q.parent
flags=sorted([o for o in s.objects if o.get('River staff')],key=lambda x:x['River staff'])
actors={int(o.name.split()[1]):o for o in dest.objects if o.get('Performance seed')}
assert len(flags)==5 and actors.keys()==intervals.keys()
def location(o,dg):
    return np.asarray(o.evaluated_get(dg).matrix_world)[:3,3]
def coords(o,dg):
    ev=o.evaluated_get(dg)
    me=ev.data
    out=np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',out.ravel())
    M=np.asarray(ev.matrix_world)
    return out@M[:3,:3].T+M[:3,3]
order={j:[] for j in actors}
curves=[[] for o in flags]
for f in range(1,937):
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    for i,o in actors.items():
        if intervals[i][0]<=f<=intervals[i][1]:
            assert not o.evaluated_get(dg).hide_render,(i,f)
            order[i].append(location(o,dg))
    if f<=193:
        for i,o in enumerate(flags):
            curves[i].append(coords(o,dg))
    if f%120==0:print('Evaluated frame',f,flush=True)
result={'foot_traffic':{},'fabric':{}}
for ident,track in order.items():
    p=np.array(track)
    velocity=24*np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1)
    w=dict(frames=list(intervals[ident]),minimum_m_s=round(float(velocity.min()),5),
           mean_m_s=round(float(velocity.mean()),5),maximum_m_s=round(float(velocity.max()),5),
           vertical_m_s=round(float(24.*np.abs(np.diff(p[:,2])).max()),5))
    result['foot_traffic'][str(ident)]=w
    print(ident,w,flush=True)
traces=[]
for k,points in enumerate(curves):
    a=np.array(points)
    assert np.isfinite(a).all()
    # After subdivision, find the edges of the stitched fabric by geometry
    # at the fixed heading, using all samples that meet the halyard.
    target=np.array([(k-2)*3.1-.078,-23.91])
    hoist=(np.linalg.norm(a[0,:,:2]-target,axis=1)<.0006)
    assert int(hoist.sum())==45,(k,hoist.sum())
    drift=float(np.linalg.norm(a[:,hoist,:2]-target,axis=2).max())
    loop=float(np.linalg.norm(a[-1]-a[0],axis=1).max())
    d=np.linalg.norm(np.diff(a,axis=0),axis=2)
    # Track the material point at the free upper corner.
    uv=flags[k].evaluated_get(dg).data.uv_layers.active.data
    mesh=flags[k].evaluated_get(dg).data
    u=np.empty((len(uv),2),'f');uv.foreach_get('uv',u.ravel())
    high=mesh.loops[int(np.sum((u-1.)**2,axis=1).argmin())].vertex_index
    trace=a[:-1,high]
    traces.append(trace[:,2])
    row=dict(period_frames=192,hoist_points=int(hoist.sum()),max_hoist_mm=round(drift*1000,5),
        max_closure_mm=round(loop*1000,5),fly_height_range_m=round(float(np.ptp(trace[:,2])),4),
        min_peak_mm_per_frame=round(float(d.max(1).min())*1000,3),
        max_step_mm=round(float(d.max())*1000,3))
    result['fabric'][str(k+1)]=row;print(k+1,row,flush=True)
pair=np.corrcoef(traces)
result['peak_absolute_pearson_fly_height']=round(float(abs(pair[np.triu_indices(5,k=1)]).max()),5)
print('Largest height correlation',result['peak_absolute_pearson_fly_height'],flush=True)
(base/'work'/'river-check.json').write_text(json.dumps(result,indent=2),encoding='utf8')
for row in result['foot_traffic'].values():assert row['minimum_m_s']>.81 and row['maximum_m_s']<1.23,row
for row in result['fabric'].values():
    assert row['max_hoist_mm']<.3 and row['max_closure_mm']<.01,row
    assert row['fly_height_range_m']>.25 and row['min_peak_mm_per_frame']>1.,row
