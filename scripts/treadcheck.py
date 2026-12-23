"""Check every rider's two soles against the moving ridges, over the actual take."""
from pathlib import Path
import json,sys,bpy,numpy as np
root=Path(__file__).resolve().parents[1]
s=bpy.context.scene
if not bpy.data.filepath:
    s=bpy.context.scene
    names=tuple('Fan  %03d '%i for i in range(993,999))+('Moving treads',)
    with bpy.data.libraries.load(str(root/'work'/'Performance Master.blend'),link=False) as (source,dest):
        dest.objects=[k for k in source.objects if k.startswith(names)]
    for o in dest.objects:
        while o:
            if o.name not in s.objects:s.collection.objects.link(o)
            o=o.parent
if 'seat' in sys.argv:
    sys.path.insert(0,str(root/'scripts'))
    from footing import seat_riders
    seat_riders(s)
def curves(o):
    act=o.animation_data
    return act.action.layers[0].strips[0].channelbag(act.action_slot).fcurves
def loc(o):
    a=sorted([fc for fc in curves(o) if fc.data_path=='location'],key=lambda fc:fc.array_index)
    assert len(a)==3
    return lambda f:np.array([fc.evaluate(f) for fc in a])
def coords(d):
    v=np.empty((len(d),3),'f')
    d.foreach_get('co',v.ravel())
    return v
moving=[o for o in s.objects if o.name.startswith('Moving treads') and o.type=='MESH']
riders=[o for o in s.objects if int(o.get('Performance seed','0')) in range(66893,66899)]
assert len(moving)==2 and len(riders)==6
stats=[]
for actor in sorted(riders,key=lambda o:o.name):
    xy=loc(actor)
    roller=next(r for r in moving if np.sign(r.data.vertices[0].co.x)==np.sign(xy(1)[0]))
    assert np.max(abs(np.array(actor.parent.matrix_world)-np.array(roller.parent.matrix_world)))<1.e-4
    move=loc(roller)
    # Measure actual rib centres and end faces directly on both step meshes.
    strips=coords(roller.data.vertices).reshape(30,-1,8,3)
    tread=strips[:,2:2+48*2:2]
    centres=tread.mean(axis=(1,2),dtype='float64')
    y0=tread[:,:,:,1].min(axis=(1,2))
    y1=tread[:,:,:,1].max(axis=(1,2))
    h=tread[:,:,:,2].max(axis=(1,2))
    switch=next(fc for fc in curves(actor) if fc.data_path=='hide_render')
    t0,t1=[int(pt.co.x) for pt in switch.keyframe_points if pt.co.y<.5]
    frames=np.arange(t0,t1+1)
    assert all(switch.evaluate(f)<.5 for f in range(t0,t1+1))
    keys=actor.data.shape_keys
    m=[coords(b.data) for b in keys.key_blocks]
    for tag in ('.L','.R'):
        edge=actor.vertex_groups['Select | Shoe'+tag].index
        ids=[v.index for v in actor.data.vertices if any(e.group==edge for e in v.groups)]
        p=m[0][ids]
        assert max(np.max(abs(q[ids]-p)) for q in m)<1.e-5
        relative=np.array([xy(int(f))-move(int(f)) for f in frames])
        j=abs(centres[None,:,1]-(relative[:,1,None]+p[:,1].mean())).argmin(axis=1)
        c=relative[:,2]+p[:,2].min()-h[j]
        margin=np.minimum(relative[:,1]+p[:,1].min()-y0[j],y1[j]-relative[:,1]-p[:,1].max())
        slip=np.ptp(centres[j]-relative,axis=0).max()
        # Contact within the metal cleat pattern also rules out a sole
        # levitating entirely over the slots between metal ridges.
        low=p[p[:,2]<p[:,2].min()+.00152]
        strip=np.stack([tread[0,:,:,0].min(1),tread[0,:,:,0].max(1)],1)
        x=low[:,0,None]+relative[0,0]
        hits=int(((x>=strip[:,0])&(x<=strip[:,1])).any(1).sum())
        def mm(a):return round(float(a)*1000.,4)
        row=dict(actor=actor.name,side=tag,first=t0,last=t1,frames=len(frames),
                 minimum_mm=mm(c.min()),maximum_mm=mm(c.max()),slip_mm=mm(slip),
                 edge_clearance_mm=mm(margin.min()),points_on_ridges=hits)
        print(row,flush=True)
        stats.append(row)
(root/'work'/'treads.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
assert all(-4.1<a['minimum_mm'] and a['maximum_mm']<1.5 and a['edge_clearance_mm']>0 and a['slip_mm']<.1 and a['points_on_ridges']>0 for a in stats)
print('Confirmed',sum(q['frames'] for q in stats),'foot poses on moving steps.')
