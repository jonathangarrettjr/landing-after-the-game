"""Live deformation rigs for featured cast members.
The keyed joint transforms provide the body motion. The inverse of
each sampled skinning transform moves secondary changes (including the
coat, fingers, face and hair) back into the armature's rest coordinates.
This keeps the animation editable without applying any modifiers.
"""
import json
from mathutils import Matrix,Vector
def keyed_visibility(ob,keys):
    # Assign a fresh slot explicitly. If the action that used to be on this
    # person is automatically reselected, translation is applied on both
    # travel track and skinned mesh, and the armature rotates around the site.
    ob.animation_data_clear()
    ob.matrix_basis=Matrix.Identity(4)
    if keys:
        act=bpy.data.actions.new('Entrances  |  '+ob.name)
        slot=act.slots.new(id_type='OBJECT',name=ob.name)
        data=ob.animation_data_create()
        data.action=act;data.action_slot=slot
        for t,value in keys:
            ob.hide_render=value;ob.keyframe_insert('hide_render',frame=t)
        assert not any(fc.data_path=='location' for fc in act.layers[0].strips[0].channelbag(slot).fcurves)
def stage_parent(rig,obj0):
    # Keep a separate motion track for people travelling through the set.
    parent=obj0.parent
    location=obj0.location.copy()
    if obj0.animation_data and obj0.animation_data.action:
        base=obj0.animation_data
        prior=base.action
        slot=base.action_slot
        keys=[]
        for fc in prior.layers[0].strips[0].channelbag(slot).fcurves:
            if fc.data_path=='hide_render':
                keys.extend([(k.co.x,k.co.y>.5) for k in fc.keyframe_points])
        driver=bpy.data.objects.new('Track  |  '+obj0.name,None)
        obj0.users_collection[0].objects.link(driver)
        driver.empty_display_type='ARROWS';driver.empty_display_size=.186
        driver.parent=parent
        driver.location=location
        obj0.animation_data_clear()
        driver.animation_data_create()
        driver.animation_data.action=prior
        driver.animation_data.action_slot=slot
        keyed_visibility(obj0,keys)
        rig.parent=driver
    else:
        rig.parent=parent
        rig.location=location
    obj0.parent=rig
    obj0.matrix_basis=Matrix.Identity(4)
    obj0.matrix_parent_inverse=Matrix.Identity(4)
def absolute_bone(frame,tag,ref,reference=False):
    origin,v,r,_=frame[tag]
    y=v.normalized()
    if r is not None:x=(r-y*r.dot(y)).normalized()
    elif reference:
        r=Vector((1,0,0)) if abs(y.x)<.889 else Vector((0,1,0))
        x=(r-y*r.dot(y)).normalized()
    else:
        base=ref[tag]
        q=base.to_3x3().col[1].rotation_difference(y)
        x=q@base.to_3x3().col[0]
    z=x.cross(y).normalized()
    T=Matrix((x,y,z)).transposed().to_4x4()
    T.translation=origin
    return T
def record_bones(rig,rec):
    data=rig.data
    first=rec['frames'][0]
    for tag,(a,v,r,p) in first.items():
        eb=data.edit_bones.new(tag)
        eb.head=a;eb.tail=a+v
        basis=absolute_bone(first,tag,None,True)
        eb.align_roll(basis.to_3x3().col[2])
        eb.use_deform=True
        if p:eb.parent=data.edit_bones[p]
    data.display_type='OCTAHEDRAL'
def bind_groups(ob,rec,rest):
    con=rec['frames'][0]
    obj_xyz=np.empty((len(ob.data.vertices),3),'f')
    ob.data.vertices.foreach_get('co',obj_xyz.ravel())
    base=list(con.keys())
    # Quantized joint blends let us compute one inverse matrix per set
    # of like weights, rather than one matrix per point per time sample.
    grp=np.zeros((len(obj_xyz),3),'i')
    def assign(ids,b1,b2=None,k=None):
        if len(ids)==0:return
        if b2 is None:b2=b1
        grp[ids,0]=base.index(b1);grp[ids,1]=base.index(b2)
        grp[ids,2]=np.rint(np.asarray(0 if k is None else k)*48).astype('i')
    def fade(v,a,b):
        w=np.clip((v-a)/(b-a),0,1)
        return w*w*(3-2*w)
    def segment(ids,keys,center,extent,reference=None):
        if not len(ids):return
        a,b=keys
        origin=con[b][0]
        x1=con[a][1].normalized()
        x2=con[b][1].normalized()
        axis=(x1+x2).normalized()
        rel=(obj_xyz[ids]-np.array(origin))@np.array(axis)
        amt=fade(rel,center-extent,center+extent)
        assign(ids,a,b,amt)
    def body_group(ids):
        z=obj_xyz[ids,2]-con['Hips'][0].z
        assign(ids,'Hips','Spine',fade(z,.038,.354))
    def arm(ids,suffix):
        a='Upper arm'+suffix;b='Forearm'+suffix
        shoulder=con[a][0];elbow=con[b][0]
        da=np.linalg.norm(obj_xyz[ids]-np.array(shoulder),axis=1)
        inner=da<.137
        assign(ids[inner],'Spine',a,fade(da[inner],.015,.137))
        segment(ids[~inner],(a,b),0,.111)
    for name,ranges in rec['parts'].items():
        for i,j in ranges:
            ids=np.arange(i,j)
            end=name[-2:]
            if name=='Waist':assign(ids,'Hips')
            elif name.startswith('Leg'):
                at=con['Thigh'+end][0]
                db=np.linalg.norm(obj_xyz[ids]-np.array(at),axis=1)
                near=db<.172
                assign(ids[near],'Hips','Thigh'+end,fade(db[near],.047,.172))
                segment(ids[~near],('Thigh'+end,'Shin'+end),.01,.129)
                if rec['data'].get('Ankle knit'):
                    n=rec['data']['Ankle knit']
                    assign(ids[-2*n:-n],'Shin'+end,'Foot'+end,.276)
                    assign(ids[-n:],'Foot'+end)
            elif name.startswith('Shoe'):assign(ids,'Foot'+end)
            elif name.startswith('Arm'):arm(ids,end)
            elif name.startswith('Fingers'):assign(ids,'Hand'+end)
            elif name=='Face':
                h=obj_xyz[ids,2]-con['Head'][0].z
                assign(ids,'Spine','Head',fade(h,-.072,.006))
            elif name in ['Accessories','Hair']:assign(ids,'Head')
            elif name=='Coat':
                _,arms=rec['panels']
                n=(j-i)-sum(arms.values())
                body_group(ids[:n])
                for side,amount in arms.items():
                    arm(ids[n:n+amount],'.R' if side==1 else '.L')
                    n+=amount
                assert n==len(ids)
            else:body_group(ids)
    # Collapse single influences and create groups matching the rig.
    grp[grp[:,2]==0,1]=grp[grp[:,2]==0,0]
    grp[grp[:,2]==48,0]=grp[grp[:,2]==48,1]
    grp[grp[:,0]==grp[:,1],2]=0
    triples,ind=np.unique(grp,axis=0,return_inverse=True)
    ind=ind.ravel()
    bones=[ob.vertex_groups.new(name=x) for x in base]
    for k,(a,b,w) in enumerate(triples):
        ids=np.flatnonzero(ind==k).tolist()
        bones[a].add(ids,1-w/48,'REPLACE')
        if w:bones[b].add(ids,w/48,'REPLACE')
    return triples,ind,base
def feed_curve(owner,path,index,keys):
    if not owner.animation_data:owner.animation_data_create()
    if not owner.animation_data.action:
        act=bpy.data.actions.new('Performance  |  '+owner.name)
        owner.animation_data.action=act
        slot=act.slots.new(id_type='OBJECT',name=owner.name)
        owner.animation_data.action_slot=slot
    fc=owner.animation_data.action.fcurve_ensure_for_datablock(owner,path,index=index)
    fc.keyframe_points.add(len(keys))
    fc.keyframe_points.foreach_set('co',np.asarray(keys,np.float32).ravel())
    for pt in fc.keyframe_points:
        pt.interpolation='BEZIER'
        pt.handle_left_type='AUTO_CLAMPED';pt.handle_right_type='AUTO_CLAMPED'
    fc.modifiers.new('CYCLES');fc.update()
def skin_and_pose(ob,rig,rec):
    rest={b.name:b.matrix_local.copy() for b in rig.data.bones}
    inv={n:T.inverted() for n,T in rest.items()}
    triples,ind,names=bind_groups(ob,rec,rest)
    frames=rec['frames']
    sample=ob.data.shape_keys.key_blocks
    assert len(frames)==len(sample)
    av={}
    contact={}
    n=len(ob.data.vertices)
    coords=np.empty((n,3),'f')
    outcoords=np.empty_like(coords)
    # Compare evaluated vertices to pre-skinning target samples at several points later.
    for f,frm in enumerate(frames):
        tick=1+f*rec['period']/(len(frames)-1)
        skin={}
        for key in names:
            target=absolute_bone(frm,key,rest)
            parent=frm[key][-1]
            skin[key]=target@inv[key]
            src=skin[parent]@rest[key] if parent else rest[key]
            bas=src.inverted()@target
            q=bas.to_quaternion().normalized()
            p=bas.to_translation()
            av.setdefault(key,[])
            if av[key]:q.make_compatible(av[key][-1][-1])
            av[key].append((tick,p,q))
        mats=np.array([np.asarray(skin[key]) for key in names])
        a,b,w=triples.T
        pct=w[:,None,None]/48.
        m=np.linalg.inv(mats[a]*(1-pct)+mats[b]*pct)
        sample[f].data.foreach_get('co',coords.ravel())
        if f in {0,len(frames)//4,len(frames)//2,len(frames)*3//4,len(frames)-1}:
            ii=np.linspace(0,n-1,211,dtype=int)
            contact[tick]=[ii.tolist(),coords[ii].tolist()]
        if f:
            outcoords[:]=np.einsum('nij,nj->ni',m[ind,:3,:3],coords)+m[ind,:3,3]
            if f==len(frames)-1:sample[0].data.foreach_get('co',outcoords.ravel())
            sample[f].data.foreach_set('co',outcoords.ravel())
            sample[f].name='Secondary %02d'%f
    for name,pairs in av.items():
        prefix='pose.bones["'+name+'"].'
        for path,slot,nc in [('location',1,3),('rotation_quaternion',2,4)]:
            for j in range(nc):feed_curve(rig,prefix+path,j,[(p[0],p[slot][j]) for p in pairs])
    mod=ob.modifiers.new('Performance  |  adjustable joints','ARMATURE')
    mod.object=rig;mod.use_vertex_groups=True;mod.use_deform_preserve_volume=False
    ob['Rig']=rig.name;ob['Rig rest']='Key 1. Joint animation on parent, cloth and expression residuals in the shape keys.'
    rig['Frames per cycle']=rec['period']
    rig['Role on stage']=rec['role']
    rig['Edit']='Pose Mode for joints. Use the adjacent shape keys for secondary movement.'
    rig.show_in_front=True
    rig.data.show_names=False
    for bone in rig.data.bones:
        bone.color.palette='THEME04' if bone.name.endswith('.L') else 'THEME03' if bone.name.endswith('.R') else 'THEME09'
    return contact
def rig_all():
    follow_visibility()
    if not rig_queue:return
    ready=[]
    lib=bpy.data.collections.new('08a  •   Joint controls   |   featured cast')
    s.collection.children.link(lib)
    for ob,rec in rig_queue:
        tag='Rig  |  '+ob.name
        rig=bpy.data.objects.new(tag,bpy.data.armatures.new(tag))
        lib.objects.link(rig)
        stage_parent(rig,ob)
        ready.append((ob,rig,rec))
    bpy.context.view_layer.update()
    for o in bpy.context.selected_objects:o.select_set(False)
    for _,rig,_ in ready:rig.select_set(True)
    bpy.context.view_layer.objects.active=ready[0][1]
    bpy.ops.object.mode_set(mode='EDIT')
    for _,rig,rec in ready:record_bones(rig,rec)
    bpy.ops.object.mode_set(mode='OBJECT')
    portfolio={}
    for ob,rig,rec in ready:
        tests=skin_and_pose(ob,rig,rec)
        portfolio[ob.name]=tests
        rig.select_set(False)
        print('SKIN',ob.name,len(rig.data.bones),'bones',len(rec['frames']),'samples',flush=True)
    bpy.context.view_layer.objects.active=None
    (root/'work'/'skin-validation.json').write_text(json.dumps(portfolio),encoding='utf8')
    print('Linked portraits',len(linked_portraits),'featured cast',len(ready),flush=True)
    s.frame_set(1)
    rig_queue.clear()
