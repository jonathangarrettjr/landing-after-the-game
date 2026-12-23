"""Settle stationary patrons on the plaza and fit shoes on the vestibule slope."""
def set_supports(scene):
    from pavement import verts,world,trace
    import numpy as np
    seat_riders(scene)
    ramp=[];direct=0;doors=[]
    for o in scene.objects:
        if o.get('Performance seed') in {'13310','13312'}:
            # Stand on the upper landing between the desk and the curved
            # nosing. The middle tread is too narrow for an angled stance.
            o.location.y=79.557
            o.location.z=.4437
            doors.append(o)
    scene.frame_set(1804)
    for o in scene.objects:
        if o.get('Performance seed') is None or o.get('Role') in ('transit','sit') or o.get('Rig'):continue
        if o.hide_render or o.animation_data or o.get('Detail')=='Concert':continue
        if o.get('Footing'):continue
        body=verts(o.data)
        low=body[:,2].min()
        if not -.001<low<.005:continue
        sole=body[body[:,2]<low+.0016]
        if len(sole)<6:continue
        surface=world(sole,o)
        error=[trace(*q) for q in surface]
        E=np.asarray([t for t,k in error],float)
        if np.max(abs(E))>.023 or len({k for t,k in error})!=1:continue
        base=error[0][1]
        if base.startswith('Moving treads'):continue
        if np.ptp(E)<.002 and E.min()>.00374:
            # Vertical shift only. The steps' moving cleats, rigged walkers
            # and people dancing off the ground are excluded.
            dz=float(.00043-E.min())
            o.location.z+=dz
            o['Footing']='Settled to '+base
            direct+=1
        elif base.startswith('Vestibule') and np.ptp(E)>.006:
            mat=np.c_[sole[:,:2],np.ones(len(sole))]
            height=surface[:,2]-E-o.matrix_world.translation.z-low+.00029
            delta=np.linalg.lstsq(mat,height,rcond=None)[0]
            if abs(mat@delta-height).max()>.00072:continue
            if np.linalg.norm(delta[:2])>.19:continue
            def adjust(rows):
                points=np.empty((len(rows),3),'f')
                rows.foreach_get('co',points.ravel())
                w=np.clip((.44-points[:,2])/.319,0.,1.)
                lift=(points[:,:2]@delta[:2]+delta[2])*w*w*(3.-2.*w)
                points[:,2]+=lift
                rows.foreach_set('co',points.ravel())
            adjust(o.data.vertices)
            for block in o.data.shape_keys.key_blocks:adjust(block.data)
            o['Footing']='Soles fitted to '+base
            ramp.append((o.name,round(np.linalg.norm(delta[:2]),4)))
    print('Footing',len(doors),'admission stewards',direct,'static contacts',len(ramp),'on sloping tiles',ramp,flush=True)
    scene.frame_set(1)


def seat_riders(scene):
    """Set a relaxed sole a fraction of a millimetre into the actual rib tops.
    The animated offsets of riders and treads share the same travel curve."""
    import numpy as np
    def positions(o):
        p=np.empty((len(o.data.vertices),3),'f')
        o.data.vertices.foreach_get('co',p.ravel())
        return p
    roster=set(map(str,range(66893,66899)))
    for o in scene.objects:
        if o.get('Performance seed') not in roster or o.get('Footing'):continue
        a=o.animation_data
        tracks=a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves
        x,y,z=sorted([fc for fc in tracks if fc.data_path=='location'],key=lambda fc:fc.array_index)
        f=round(x.keyframe_points[0].co.x)
        assert (f-1)%20==0
        treads=next(r for r in scene.objects if r.name.startswith('Moving treads') and r.type=='MESH' and r.data.vertices[0].co.x*x.evaluate(f)>0)
        comb=positions(treads).reshape(30,-1,8,3)[:,2:98:2]
        j=abs(comb[:,:,:,1].mean((1,2),dtype='float64')-y.evaluate(f)).argmin()
        base=comb[j,:,:,2].max()
        low=positions(o)[:,2].min()
        height=float(base-low-z.evaluate(f))-.00047
        assert abs(height)<.004
        for k in z.keyframe_points:
            k.co.y+=height
            k.handle_left.y+=height
            k.handle_right.y+=height
        z.update()
        o['Footing']='Riding '+treads.name
        print('Step phase',o.name,f,'offset',round(height*1000,3),'mm',flush=True)
