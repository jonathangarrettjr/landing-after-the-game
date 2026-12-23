loadfile('nape.py')
"""Full anatomical face library. Background faces share meshes while their animation,
hair, posture, expression choice, movement and costumes remain individual."""
def patron_model(seed,female,skin,role):
    global head_prototype
    chooser=random.Random(seed+2719)
    win=role in ('cheer','dance','chat')
    alt=chooser.randrange(3)
    k=(skin.name,bool(female),win,alt)
    if k in linked_portraits:return linked_portraits[k]
    ref=32112+int(50*float(skin.diffuse_color[1]))*33+alt*79+int(female)*569
    v0,M,E,B=portrait_rest(ref,female,skin,'watch',.72 if win else .314)
    v=v0+M*(.356 if win and alt==2 else .174 if win else .02)+B*(.19 if win else .12)+E*(.061 if alt!=2 else .149)
    v=jawline(v,female)
    F=seams['faces'][:]
    V=v[seams['unique']].tolist()
    which=headzones[skin_surface][seams['head']].tolist()
    hairtone=mat('Street • brow %d'%alt,('#402820','#35271f','#211c1c')[alt],.61)
    dermis=facial_albedo(ref,female,skin,role)
    colors=[dermis,dermis,
        mat('Street • mouth','#311c21'),shadeof(skin,'Outer ear',(.367,.296,.25)),hairtone,
        mat('Street • enamel','#d2c7b3'),mat('Street • sclera','#ab9c88',.31),
        mat('Street • iris %d'%alt,('#523420','#4c4b42','#403529')[alt],.234),
        mat('Street • pupil','#170f13',.187),
        mat('Street • eye light','#f4d9a0',.246,.14,.161)]
    def skin_rows(rows,color,cap=True):
        x0=len(V);n=len(rows[0])
        V.extend([list(p) for row in rows for p in row])
        for j in range(len(rows)-1):
            a=x0+j*n
            for i in range(n):
                F.append((a+i,a+(i+1)%n,a+(i+1)%n+n,a+i+n));which.append(color)
        if cap:
            F.extend([tuple(reversed(range(x0,x0+n))),tuple(range(len(V)-n,len(V)))])
            which.extend((color,color))
    brows=(v[HeadInputs['brows_i']]*HeadInputs['brows_w']).sum(axis=2)
    for j,d in enumerate([-1,1]):
        xy=29.16 if female else 29.63
        sq=-.438*d+.482*(alt-1)
        # Nested small spheres at the true eye openings. Skin and lids share
        # the cheek mesh. Crease and brow stay at the surface as a unit.
        def eye(r,depth,shift,lo,hi,offset,height,cnt):
            return [[(d*xy+shift+r*cos(q)*cos(a*tau/12),73.61+depth+r*1.027*sin(q),
                      72.03+height-r*.974*cos(q)*sin(a*tau/12)) for a in range(12)]
                         for q in np.linspace(lo,hi,cnt)]
        for c0,z1,delta,t0 in [(6,.0,.0,-1.32),(7,.282,.633,1.148),(8,.444,.644,1.331)]:
            skin_rows(eye(14.839,z1,delta*sq,t0,1.562,0,0.,7 if c0==6 else 4),c0)
        x=d*xy+sq*.63-1.53
        skin_rows([[(x+.62*cos(a*tau/6)*fac,y,73.46+.59*sin(a*tau/6)*fac) for a in range(6)]
                for y,fac in [(88.94,.65),(89.39,1.),(89.66,.556)]],9)
        line=brows[j]
        skin_rows([[(x,y+.438+1.166*cos(tau*i/6),z+q*sin(tau*i/6)) for i in range(6)]
              for (x,y,z),q in zip(line,(1.29,2.14,2.67,2.32,1.98,1.69,1.14,.4))],4)
        if win:
            _,y,z=v[520]
            for a in range(3):
                x=d*(3.+6*a)
                skin_rows([[(x+2.998*cos(tau*q/8),y-5.67-x*x*.019+1.961*sin(tau*q/8),z+dz) for q in range(8)] for dz in [-3.244,4.]],5)
    meshname='Patron  |  %03d  •  '%(len(linked_portraits)+1)+('Open' if win else 'Listening')
    me=bpy.data.meshes.new(meshname)
    me.from_pydata((np.asarray(V)*.001).tolist(),[],F)
    for m in colors:me.materials.append(m)
    me.polygons.foreach_set('use_smooth',np.ones(len(F),'?'))
    me.polygons.foreach_set('material_index',np.asarray(which,dtype='i'))
    gallery_seam_uv(me,v[seams['unique']])
    me.update()
    linked_portraits[k]=(me,v)
    return me,v
def patron_sample(seed,female,skin,pose,W,H):
    if record['basis']:
        me,v=patron_model(seed,female,skin,pose)
        record['portrait']=(me,v)
    pos=Vector(W(H(0,0,0)))
    basis=Matrix([Vector(W(H(*a)))-pos for a in [(1000,0,0),(0,1000,0),(0,0,1000)]]).transposed()
    q=basis.to_quaternion().normalized()
    sc=basis.to_scale()
    record['frames'][-1]['portrait']=(pos,q,sc)
def add_linked_portrait(actor,rec):
    me,_=rec['portrait']
    c=actor.users_collection[0]
    o=bpy.data.objects.new('Head  |  '+actor.name,me);c.objects.link(o)
    o.parent=actor;o.rotation_mode='QUATERNION'
    o['Linked portrait']=True
    previous=None
    for i,shot in enumerate(rec['frames']):
        pos,quat,scale=shot['portrait']
        if previous is not None:quat.make_compatible(previous)
        previous=quat.copy()
        frame=1+rec['period']*i/(len(rec['frames'])-1)
        o.location=pos;o.rotation_quaternion=quat;o.scale=scale
        for k in ('location','rotation_quaternion'):o.keyframe_insert(k,frame=frame)
    timetrack(o,None,'BEZIER',True)
    actor['Portrait']=me.name
    o.animation_data.action.name='Glance  |  '+actor.name
    return o
def follow_visibility():
    # Only moving extras with a shared head need to mirror timed render switches.
    for body in list(s.objects):
        if not body.get('Portrait') or not body.animation_data:continue
        act=body.animation_data
        for fc in act.action.layers[0].strips[0].channelbag(act.action_slot).fcurves:
            if fc.data_path!='hide_render':continue
            for head in body.children:
                if not head.get('Linked portrait'):continue
                for pt in fc.keyframe_points:
                    head.hide_render=pt.co.y>.5;head.keyframe_insert('hide_render',frame=pt.co.x)
