"""Keep a gallery visitor's ball cap rigid on the reusable portrait.
The portrait is driven by quaternion curves. A matching hook avoids shrinking
the millinery when a vertex interpolation would take a short chord on a turn.
"""
def fit_caps_to_heads(scene):
    import bpy,numpy as np,sys
    scene.frame_set(1)
    bpy.context.view_layer.update()
    records=[]
    for ob in list(scene.objects):
        if ob.get('Detail')!='Gallery':continue
        if ob.modifiers.get('Fitted to head'):continue
        head=next(v for v in ob.children if v.get('Linked portrait'))
        assert head.parent==ob and head.rotation_mode=='QUATERNION'
        m=ob.data
        collar=ob.vertex_groups['Select | Neck join']
        seam=[v.index for v in m.vertices if any(g.group==collar.index for g in v.groups)]
        assert len(seam)==len(head.data['Neck join'])
        if ob.get('Cap F') is not None:
            side=ob.vertex_groups['Select | Accessories']
            extra=list(range(int(ob['Cap start']),len(m.vertices)))
            assert all(side.index in [g.group for g in m.vertices[i].groups] for i in extra)
            seam+=extra
        records.append((ob,head,np.array(seam,dtype='i'),None,head.matrix_local.copy()))
    for o,h,ids,groupname,start in records:
        atlas=o.data.shape_keys.key_blocks
        points=np.empty((len(o.data.vertices),3),'f')
        atlas[0].data.foreach_get('co',points.ravel())
        static=points[ids].copy()
        # The linked child uses quaternion animation. Project onto its actual
        # rest matrix after the round trip through Blender's float channels.
        # This makes the boundary agree even on a tilted, scaled parent.
        ring=list(h.data['Neck join'])
        static[:len(ring)]=np.array([start@h.data.vertices[i].co for i in ring])
        points[ids]=static
        atlas[0].data.foreach_set('co',points.ravel())
        o.data.vertices.foreach_set('co',points.ravel())
        for block in list(atlas)[1:]:
            block.data.foreach_get('co',points.ravel())
            points[ids]=static
            block.data.foreach_set('co',points.ravel())
        hook=o.modifiers.new('Fitted to head','HOOK')
        hook.object=h
        hook.vertex_indices_set(ids.tolist())
        hook.strength=1.
        hook.falloff_type='NONE'
        hook.matrix_inverse=start.inverted()
        hook.center=tuple(static.mean(axis=0))
    bpy.context.view_layer.update()
    print('Matched head edges and visors',len(records),flush=True)
    return records
if __name__=='__main__':
    import bpy,sys,numpy as np
    scene=bpy.context.scene
    cohort=fit_caps_to_heads(scene)
    if 'test' in sys.argv:
        rest={};worst=0.
        for time in [1,3,11,14,17,23,24,38,44,47,73,99,119,181,545,1804]:
            scene.frame_set(time)
            graph=bpy.context.evaluated_depsgraph_get()
            for ob,head,ids,group,loc in cohort:
                v=ob.evaluated_get(graph).data.vertices
                u=np.empty((len(v),3),'f');v.foreach_get('co',u.ravel())
                m=np.array(head.evaluated_get(graph).matrix_local.inverted())
                local=u[ids]@m[:3,:3].T+m[:3,3]
                if time==1:rest[ob.name]=local
                difference=np.linalg.norm(local-rest[ob.name],axis=1).max()*1e3
                worst=max(worst,difference)
            print('Local change',time,worst,'mm',flush=True)
        assert worst<.05
