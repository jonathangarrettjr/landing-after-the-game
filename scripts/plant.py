"""Heel strikes on the Riverwalk, gallery and courtyard.

The root keeps the original measured speed. In the old pose interpolation
the trailing foot began to move a little before the sole came free. Sample
the keyed, skinned shoe in world units. Hold the sole in place through
stance and blend into toe-off. The correction travels up the trouser cuff
and fades before the knee. The walkers retain all their rig controls.
"""
from pathlib import Path
import bpy,numpy as np

def region(o,key):
    j=o.vertex_groups['Select | '+key].index
    return np.array([v.index for v in o.data.vertices if any(g.group==j for g in v.groups)])

def curve(o,mod,points):
    data=o.animation_data_create()
    if not data.action:
        a=bpy.data.actions.new('Riverwalk  |  Shoe contact for '+o.name)
        data.action=a
        data.action_slot=a.slots.new(id_type='OBJECT',name=o.name)
    fc=data.action.fcurve_ensure_for_datablock(o,mod.path_from_id('strength'))
    assert not fc.keyframe_points
    fc.keyframe_points.add(len(points))
    fc.keyframe_points.foreach_set('co',np.asarray(points,'f').ravel())
    for k in fc.keyframe_points:
        k.interpolation='BEZIER'
        k.handle_left_type=k.handle_right_type='AUTO_CLAMPED'
    fc.modifiers.new('CYCLES')
    fc.update()

def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)

BATCHES=[
    (841,(83168,42167)),
    (2041,(7801,308)),
    (2041,(2335,1462)),
    (2041,(6817,9961)),
    (1081,(87366,3423)),
    (1041,(94710,4761)),
    (937,(1864,1865)),
    (1081,(7219,7220)),
    (1081,(76001,76002))]
# Passers who enter on the sloping concourse get a horizontal correction.
# Keep the vertical profile and contacts recorded for the change of grade.
RAMPS=(87366,3423,94710,4761,1864,1865)

def fit(o,first,n,k,poses,rots,origin):
    period=o['Gait period']
    seed=int(o['Performance seed'])
    ticks=np.arange(n*k)/k
    dp=(origin[-1]-origin[0])/ticks[-1]
    if seed not in RAMPS:assert abs(dp[2])<1e-6
    assert abs(np.linalg.norm(dp[:2])-o['Meter per frame'])<.00002
    assert np.max(abs(rots-rots[0]))<.0001
    raw=poses-origin[:,None,:]
    for a,side in enumerate(['.L','.R']):
        shoe=region(o,'Shoe'+side)
        jeans=region(o,'Leg'+side)
        # Carry the whole sock and keep the lower half of the calf supple.
        group=o.vertex_groups.new(name='Plant'+side)
        group.add(shoe.tolist(),1.,'REPLACE')
        w=smooth((.526-np.min(raw[:,jeans,2],axis=0))/.269)
        for b in np.unique(np.rint(w*255.).astype(int)):
            if b<1:continue
            vv=jeans[np.rint(w*255.)==b].tolist()
            group.add(vv,b/255.,'REPLACE')
        # Phase zero is initial loading. Each stance lasts half a cycle.
        stage=(ticks+(first-1+7*seed)+(.5*period if not a else 0.))%period
        stage=np.where(stage>.75*period,stage-period,stage)
        fixed=(.117*period<stage)&(stage<.401*period)
        center=raw[:,shoe,:2].mean(1)
        ref=center+stage[:,None]*dp[:2]
        anchor=np.median(ref[fixed],axis=0)
        lowest=raw[:,shoe,2].min(1)
        # Ease in from heel strike and back out into the swing.
        tau=np.maximum(0.,np.maximum(-stage,stage-.5*period))
        weight=1.-smooth(tau/2.51)
        dxy=(anchor-ref)*weight[:,None]
        lift=.00116+.00482*tau**1.58
        dz=(lift-lowest)*weight
        if seed in RAMPS:dz[:]=0.
        world=np.column_stack([dxy,dz])
        assert np.max(np.linalg.norm(world,axis=1))<.045,(side,world.tolist())
        correction=np.linalg.solve(rots[0],world.T).T
        for j,axis in enumerate('XYZ'):
            if np.abs(correction[:,j]).max()<.00001:continue
            mod=o.modifiers.new('Footing  |  '+side[-1]+'  '+axis,'DISPLACE')
            mod.vertex_group=group.name
            mod.direction=axis
            mod.mid_level=0.
            mod.strength=0.
            points=list(zip(first+ticks,correction[:,j]))
            points.append((first+n,correction[0,j]))
            curve(o,mod,points)
        print(o.name,side,'max adjustment mm',np.round(1000.*abs(world).max(axis=0),2),flush=True)
    o['Shoe planting']='The Footing modifiers control contact at mid-stance. One curve per axis.'

def settle(scene):
    for first,seeds in BATCHES:
        actors=[o for o in scene.objects if o.get('Performance seed') in set(map(str,seeds)) and not o.get('Shoe planting')]
        assert len(actors)==2,(first,seeds)
        tackle(scene,first,actors)

def tackle(scene,first,actors):
    preview=bpy.data.scenes.new('Riverwalk  |  Footfall check')
    preview.render.threads_mode='FIXED';preview.render.threads=3
    for o in actors:
        q=o
        while q:
            if q.name not in preview.objects:preview.collection.objects.link(q)
            q=q.parent
    bpy.context.window.scene=preview
    k=4
    ns={o:int(o.get('Performance period',o['Gait period'])) for o in actors}
    n=max(ns.values())
    origin={o:[] for o in actors};rots={o:[] for o in actors};poses={o:[] for o in actors}
    try:
        for t in range(n*k):
            preview.frame_set(first+t//k,subframe=(t%k)/k)
            dg=bpy.context.evaluated_depsgraph_get()
            for o in actors:
                ev=o.evaluated_get(dg)
                M=np.array(ev.matrix_world)
                p=np.empty((len(ev.data.vertices),3),'f')
                ev.data.vertices.foreach_get('co',p.ravel())
                poses[o].append(p@M[:3,:3].T+M[:3,3])
                rots[o].append(M[:3,:3])
                origin[o].append(M[:3,3])
        for o in actors:
            end=k*ns[o]
            fit(o,first,ns[o],k,np.array(poses[o][:end]),np.array(rots[o][:end]),np.array(origin[o][:end]))
    finally:
        bpy.context.window.scene=scene
        bpy.data.scenes.remove(preview)
    scene.frame_set(scene.frame_current)
