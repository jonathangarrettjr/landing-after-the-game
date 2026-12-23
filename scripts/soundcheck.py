"""Stage close-ups. Keep the playing surfaces, finger positions and
instrument pivots in agreement. The grips respond to the independently
animated props, and the piano keys turn on their individual hinges.
The performance is illustrative and the musicians are fictional.
"""
import bpy, math, numpy as np
from mathutils import Quaternion, Vector
from math import sin, cos, pi, tau
from pathlib import Path

# The motions are in the movable stage assembly. Distances below are in mm.
def points(me):
    v=np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',v.ravel())
    return v.astype(float)*1000.

def put(me,q):
    me.vertices.foreach_set('co',(q*.001).astype('f').ravel())
    me.update()

def curves(o):
    a=o.animation_data
    return a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves

def shift_grip(o,offset,fulcrum=0.):
    # Move the shaft slightly into the hollow of the palm. When a tip must
    # land on a specific spot, turn the shaft around that point instead.
    fc={(f.data_path,f.array_index):f for f in curves(o)}
    L=[fc['location',i] for i in range(3)]
    R=[fc['rotation_quaternion',i] for i in range(4)]
    n=len(R[0].keyframe_points)
    step=Vector((offset[0]*.001,offset[1]*.001,0.))
    tilt=Quaternion()
    if fulcrum:
        span=Vector((0,0,fulcrum*.001))
        tilt=span.rotation_difference(span-step)
        step=span-(tilt@span)
    for j in range(n):
        def read(a):return [f.keyframe_points[j].co.y for f in a]
        x=Vector(read(L));q=Quaternion(read(R))
        for fs,v in [(L,x+q@step),(R,q@tilt)]:
            for f,y in zip(fs,v):f.keyframe_points[j].co.y=y
    for f in fc.values():f.update()

def finish_mic(o):
    # Polished collar and bands catch the light without faceted streaks.
    a=o.data
    v=points(a)
    assert len(v)==4998 and np.isclose(v[:,2].max(),137.,atol=.15)
    v[:160,:2]*=.842
    v[4870:,:2]*=.842
    v[160:256,:2]*=.866
    v[160:256,2]=49.3+(v[160:256,2]-52.)*.741
    v[256:4870,2]-=104.
    v[256:4870]*=.928
    v[256:4870,2]+=92.3
    put(a,v)
    # Keep the ring end caps flat. Use the sphere's own normals on the grille.
    for p in a.polygons:
        i=p.vertices[0]
        if 256<=i<478 or (not 478<=i<4870 and abs(p.normal.z)<.93):
            p.use_smooth=True
    for ed in a.edges:
        i,j=ed.vertices
        if not (256<=i<4870) and abs(v[i,2]-v[j,2])<.01:ed.use_edge_sharp=True
    shift_grip(o,(-.72,-4.57))
    o["Capsule height"]=.0923
    o['Fitted prop']='Offset from the grip • jaw clears the basket through the vocal line'

def finish_wood(o,offset):
    a=o.data
    v=points(a)
    assert len(v)==122
    v[:40,:2]*=.915
    v[82:,:2]*=.915
    put(a,v)
    for p in a.polygons:
        if 40<=p.vertices[0]<82 or abs(p.normal.z)<.99:p.use_smooth=True
    for e in a.edges:
        i,j=e.vertices
        if not (40<=i<82) and abs(v[i,2]-v[j,2])<.01:e.use_edge_sharp=True
    shift_grip(o,offset,292.)
    o['Fitted prop']='Balance point adjusted • striking end fixed at 292 mm'

def cushion(o,handle,hand,voice=False):
    """A live pressure correction, in the moving instrument frame.
    Limit it to the gripping hand and within a few mm of the solid.
    A little compression inside the skin keeps the contact continuous.
    """
    from suede import TAG
    tree=bpy.data.node_groups.new('Stage • '+handle.name.split('| ')[-1]+' / '+hand,'GeometryNodeTree')
    for io in ('INPUT','OUTPUT'):
        tree.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
    def add(name,x,y,tag=''):
        n=tree.nodes.new(name)
        n.location=(x,y)
        if tag:n.label=tag
        return n
    def setv(n,i,val):
        if isinstance(val,bpy.types.NodeSocket):tree.links.new(val,n.inputs[i])
        else:n.inputs[i].default_value=val
    def vec(k,a,b,x,y,tag=''):
        n=add('ShaderNodeVectorMath',x,y,tag)
        n.operation=k
        setv(n,0,a)
        if b is not None:setv(n,3 if k=='SCALE' else 1,b)
        return n.outputs['Value' if k in ('LENGTH','DOT_PRODUCT') else 'Vector']
    def m(k,a,b,x,y,tag=''):
        n=add('ShaderNodeMath',x,y,tag)
        n.operation=k;setv(n,0,a);setv(n,1,b)
        return n.outputs[0]
    info=add('GeometryNodeObjectInfo',-1140,284,'Axis of the handle')
    info.transform_space='RELATIVE'
    info.inputs['Object'].default_value=handle
    normal=add('FunctionNodeRotateVector',-882,6)
    setv(normal,'Vector',(0.,0.,1.))
    setv(normal,'Rotation',info.outputs['Rotation'])
    axis=normal.outputs['Vector']
    pos=add('GeometryNodeInputPosition',-1100,446)
    local=vec('SUBTRACT',pos.outputs[0],info.outputs['Location'],-870,326,'From pivot')
    z=vec('DOT_PRODUCT',local,axis,-650,84)
    proj=vec('SCALE',axis,z,-439,198,'Along rod')
    ray=vec('SUBTRACT',local,proj,-205,367,'Outward')
    r=vec('LENGTH',ray,None,2,352)
    direction=vec('NORMALIZE',ray,None,236,483)
    if voice:
        # Follow the very slight taper. The raised lower locking collar
        # under the ring finger is 34.7 mm in diameter.
        taper=m('MULTIPLY',z,.027924,-349,-107)
        shaft=m('ADD',taper,.01629,-132,-80,'Shaft radius')
        delta=m('ADD',z,.0215,-440,-301)
        span=m('ABSOLUTE',delta,0.,-247,-303)
        blend=m('SUBTRACT',.0174,span,-53,-316)
        band=m('MULTIPLY',blend,137.,137,-302,'Locking collar')
        band.node.use_clamp=True
        extra=m('MULTIPLY',band,.0017,323,-233)
        rad=m('ADD',extra,shaft,510,-61)
    else:
        rad=.008785
    inside=m('SUBTRACT',rad,r,680,185,'Contact depth')
    push=m('MAXIMUM',inside,0.,865,227)
    disp=m('MULTIPLY',push,.916 if voice else .719,1065,191,'Skin compression')
    corr=vec('SCALE',direction,disp,1265,426,'Grip')
    group=add('GeometryNodeInputNamedAttribute',850,728,'Palm + fingers')
    group.data_type='FLOAT';group.inputs['Name'].default_value=TAG
    select=m('LESS_THAN' if hand=='R' else 'GREATER_THAN',group.outputs['Attribute'],-1.45 if hand=='R' else 1.45,1085,715)
    begin=add('NodeGroupInput',1296,840)
    deform=add('GeometryNodeSetPosition',1495,735,handle.name)
    end=add('NodeGroupOutput',1740,735)
    setv(deform,'Geometry',begin.outputs[0]);setv(deform,'Selection',select)
    setv(deform,'Offset',corr);setv(end,0,deform.outputs[0])
    mod=o.modifiers.new('Finish / grip • '+hand,'NODES')
    mod.node_group=tree

def rehearsal_hands(s):
    scope={'Band | drumstick snare':('R',(2.28,-2.20)),
           'Band | drumstick hi-hat':('L',(-1.59,-3.81))}
    mic=s.objects.get('Band | wireless handheld')
    if mic and not mic.get('Fitted prop'):
        finish_mic(mic)
        cushion(s.objects['Live • Vocal'],mic,'R',True)
    for name,(side,offset) in scope.items():
        stick=s.objects.get(name)
        if stick and not stick.get('Fitted prop'):
            finish_wood(stick,offset)
            cushion(s.objects['Live • Drums'],stick,side)

# Keyboard assembly. The red body and X-stand remain separate from
# the action. Material assignments come from the original stage.
def soften(o,mm,n=3):
    a=o.modifiers.new('Finish / edge radius','BEVEL')
    a.width=mm*.001;a.segments=n;a.limit_method='ANGLE'
    a.angle_limit=.59;a.harden_normals=True
    a.use_clamp_overlap=True

def pair_row(body,side,table):
    # Apply the traverse to skin, cuff, piping and buttons together.
    # The elbow stays on the player's existing upper-arm rig.
    g=body.vertex_groups.new(name='Keyboard | traverse.'+side)
    bone=body.parent.data.bones['Forearm.'+side]
    a=np.asarray(bone.head_local)
    D=np.asarray(bone.tail_local)-a
    x=points(body.data)*.001
    t=np.clip(((x-a)@D/(D@D)+.043)/.835,0.,1.)
    t=t*t*(3.-2.*t)
    fa=body.vertex_groups['Forearm.'+side].index
    hand=body.vertex_groups['Hand.'+side].index
    eligible=np.zeros(len(x))
    for v in body.data.vertices:
        for j in v.groups:
            if j.group==hand:eligible[v.index]=1.
            elif j.group==fa:eligible[v.index]=t[v.index]
    w=np.round(eligible,3)
    for value in np.unique(w):
        if value>0:g.add(np.flatnonzero(w==value).tolist(),float(value),'REPLACE')
    for dim,axis in zip('XY',(cos(.45),sin(.45))):
        mod=body.modifiers.new('Play / traverse '+side+' '+dim,'DISPLACE')
        mod.direction=dim;mod.mid_level=0.;mod.vertex_group=g.name
        mod.strength=axis*table[0][1]*.001
        key_motion(body,mod.path_from_id('strength'),0,[(f,a*axis*.001) for f,a in table])

def key_motion(o,path,ix,ws):
    # Native, repeating action. Keep the original channels when present.
    if not o.animation_data:o.animation_data_create()
    if not o.animation_data.action:
        act=bpy.data.actions.new('Stage | '+o.name)
        o.animation_data.action=act
        slot=act.slots.new(id_type='OBJECT',name=o.name)
        o.animation_data.action_slot=slot
    fc=o.animation_data.action.fcurve_ensure_for_datablock(o,path,index=ix)
    pts=fc.keyframe_points
    if len(pts):pts.clear()
    assert ws[0][0]==1.
    ws=ws+[(49.,ws[0][1])]
    pts.add(len(ws));pts.foreach_set('co',np.asarray(ws,'f').ravel())
    for k in pts:k.interpolation='LINEAR'
    if not any(m.type=='CYCLES' for m in fc.modifiers):fc.modifiers.new('CYCLES')
    fc.update()

class Workshop:
    """Small solids, in millimetres. Defined around the pianist's feet."""
    def __init__(self):
        self.v=[];self.f=[];self.m=[]
    def face(self,ids,mat):
        self.f.append(tuple(ids));self.m.append(mat)
    def profile(self,path,lo,hi,mat):
        n=len(path);k=len(self.v)
        self.v.extend((x,y,z) for z in (lo,hi) for x,y in path)
        self.face(reversed(range(k,k+n)),mat)
        self.face(range(k+n,k+2*n),mat)
        for i in range(n):
            a=k+i;b=k+(i+1)%n
            self.face([a,b,b+n,a+n],mat)
    def box(self,x,y,z,w,d,h,mat):
        self.profile([(x+i*w*.5,y+j*d*.5) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],z-.5*h,z+.5*h,mat)
    def round(self,x,y,z,r,h,mat,n=24):
        self.profile([(x+r*cos(i*tau/n),y+r*sin(i*tau/n)) for i in range(n)],z-.5*h,z+.5*h,mat)
    def natural(self,n,moving=False):
        def sharp(i):return 0<=i<51 and i%7 in (0,2,3,5,6)
        # Whites are cut around neighbouring black notes. Keep a reveal
        # at the shoulder, including at full key travel.
        w=10.95
        v=[(-w,-186.),(w,-186.)]
        a=sharp(n-1);b=sharp(n-2)
        if a:v.extend([(w,-84.5),(4.55,-84.5)])
        v.extend([(4.55 if a else w,0.),(-4.55 if b else -w,0.)])
        if b:v.extend([(-4.55,-84.5),(-w,-84.5)])
        dx,dy,dz=(0,0,0) if moving else ((n-26.5)*23.,537.5,995.6)
        self.profile([(x+dx,y+dy) for x,y in v],dz-11.5,dz+11.5,'ivory')
    def accident(self,x):
        self.box(x,495.5,1000.45,11.98,78.6,42.5,'rubber')
    def blend(self,o,mats,local=False,retain=0):
        me=o.data
        assert me.users==1
        points0=points(me)
        v=np.asarray(self.v)
        if not local:
            c,s=cos(.45),sin(.45)
            v=v@np.array([[c,s,0],[-s,c,0],[0.,0.,1.]])+np.array([4450.,-14280.,1150.])
        old=[];materials=[]
        if retain:
            old=[tuple(f.vertices) for f in me.polygons if max(f.vertices)<retain]
            materials=[f.material_index for f in me.polygons if max(f.vertices)<retain]
            v=np.vstack([points0[:retain],v])
        faces=old+[tuple(idx+retain for idx in q) for q in self.f]
        slots={m.name:i for i,m in enumerate(me.materials)}
        for key in self.m:
            m=mats[key]
            if m.name not in slots:
                slots[m.name]=len(me.materials);me.materials.append(m)
            materials.append(slots[m.name])
        me.clear_geometry()
        me.from_pydata((v*.001).tolist(),[],faces)
        me.polygons.foreach_set('material_index',np.asarray(materials,'i'))
        me.update()
        assert not me.validate(verbose=False)

def console(box):
    # Key stops and a dark strip across the mechanism. The felt at the
    # back of the action is visible between the white, notched keys.
    box.box(0.,508.,981.,1203.,58.4,6.32,'rubber')
    box.box(0.,550.,993.9,1206.,23.8,31.6,'black')
    box.box(0.,550.,1009.41,1194.,6.,2.37,'lacquer')
    box.box(0.,348.3,985.,1202.,9.7,13.5,'black')
    for side in (-1.,1.):
        box.box(639.2*side,454.2,991.,79.8,217.4,31.2,'black')
        box.box(691.*side,538.3,990.,27.9,388.,36.,'lacquer')
        box.box(667.1*side,446.,1006.8,4.3,187.,2.5,'aluminum')
        # Capture the rubber feet on both sides of the X-stand.
        for y in (344.,710.):
            box.box(422.*side,y,9.35,48.4,43.,18.7,'rubber')
        for y in (368.,533.):
            box.round(654.*side,y,1007.2,3.3,1.3,'aluminum',12)
        for i in range(8):
            box.box(632.*side,413.+9.*i,1006.8,43.,2.91,1.2,'rubber')
    # Display, two banks of rotary encoders, fader slots and button surrounds.
    box.box(-76.,642.,1013.,209.,89.,3.8,'rubber')
    box.box(-77.,642.,1015.4,186.,69.,1.3,'black')
    for i in range(13):
        h=7.2+26.*(.5+.5*cos(i*4.253))
        box.box(-161.+i*6.31,620.+h*.5,1016.31,3.62,h,.73,'led')
    for i in range(3):
        box.box(-23.,622.+i*14.,1016.3,57.-i*10.,2.2,.71,'aluminum')
    for i in range(8):
        x=-565.+45.*i
        box.box(x,601.,1013.,35.,24.,4.,'rubber')
        box.box(x,601.,1016.,25.,10.,5.,'led' if i in (1,7) else 'black')
        box.round(x,668.,1013.,17.,4.,'rubber')
        box.round(x,668.,1023.,11.6,19.,'black')
        box.round(x,668.,1033.,9.7,1.6,'aluminum')
        ang=.55+sin(i*1.377)*1.13
        box.round(x+6.6*cos(ang),668.+6.6*sin(ang),1034.1,1.5,.8,'rubber',12)
    for i in range(8):
        x=143.+58.*i
        box.box(x,674.,1012.7,5.3,72.,2.,'rubber')
        box.box(x,674.+20.*cos(i*3.63),1016.,24.,10.,9.,'black')
        box.box(x,674.+20.*cos(i*3.63),1020.7,13.4,2.15,.84,'aluminum')
    # Output lead. Join the lead to the stage-floor connection.
    box.box(694.,674.,926.,34.,28.,33.,'rubber')
    box.box(765.,919.,13.,54.,48.,26.,'rubber')
    box.box(765.,919.,26.2,35.,34.,1.6,'black')

    # Downstage side. Keep the unbranded panel readable at oblique angles.
    # An acoustic vent, two pairs of line outputs and the same meter motif
    # as the kick head distinguish this surface from the playing side.
    box.box(0.,735.2,952.4,1389.,2.8,5.,'black')
    box.box(0.,735.6,946.8,1389.,2.4,1.57,'aluminum')
    box.box(0.,735.3,881.7,1388.,2.2,7.62,'black')
    def stud(x,z,y=739.9,r=2.7,h=2.41,material='aluminum',n=12):
        i=len(box.v)
        box.round(0.,0.,0.,r,h,material,n)
        box.v[i:]=[(x+p,y+w,z-q) for p,q,w in box.v[i:]]
    for sd in (-1.,1.):
        box.box(sd*691.,735.8,926.5,18.,4.8,97.,'rubber')
        box.box(sd*702.,725.,926.5,8.,24.,96.,'rubber')
        for z in (894.,963.):stud(691.*sd,z,738.45)
        box.box(sd*262.,735.2,916.,229.,3.8,46.5,'black')
        for i in range(23):box.box(sd*(168.+8.48*i),737.8,917.,4.,1.81,34.,'rubber')
        for i in (154.,369.):stud(sd*i,916.,737.3,2.27)
    box.box(527.,736.,915.,244.,4.9,52.,'rubber')
    for x in (417.,633.):
        for z in (895.,934.):stud(x,z)
    for x in (444.,470.,542.,566.,590.):
        stud(x,913.,739.28,8.62,3.91,'aluminum',6)
        stud(x,913.,741.45,6.9,2.02,'rubber',24)
        stud(x,913.,742.67,4.5,1.3,'black',24)
        box.box(x,738.9,929.,14.5,1.54,1.93,'aluminum')
    for x in (496.,515.):stud(x,913.,740.,8.,6.5,'black',24)
    stud(617.,914.,739.6,3.4,3.84,'led',16)
    box.box(-517.,735.5,916.,224.,4.,41.,'black')
    for i in range(6):
        box.box(-569.,738.,902.+5.8*i,78.6,1.15,2.36,'aluminum')
    for x in (-617.,-419.):stud(x,916.,737.8)
    for i in range(16):
        box.box(-498.+3.33*i,737.8,916.,1.36,1.11,17.25+8.71*(i%2),'aluminum')
    for i,h in enumerate((28.,13.,39.,19.,31.,48.,22.,35.,12.,44.,23.)):
        box.box(-55.+11.*i,735.8,916.,5.34,3.53,h,'aluminum')
    # Friction covers at the two crossings and rubber rail tips.
    for y in (397.,640.):
        stud(0.,479.,y,44.,69.,'rubber',32)
        stud(0.,479.,y+35.,25.,6.,'black',24)
        stud(0.,479.,y+38.4,11.,7.,'aluminum',6)
    for x in (-422.,422.):
        stud(x,39.,733.,31.5,21.,'rubber',24)
        stud(x,39.,744.,21.,4.,'black',20)
        stud(x,39.,322.,31.5,21.,'rubber',24)


def keys(s,player,piano):
    import bmesh
    from luthier import pieces
    from tine import NOTES,DIV,shift,Y,Z
    items=[o for o in s.objects if o.name.startswith(('Band | piano','Band | performance keybed','Band  /  Stage piano'))]
    moving={int(o.name.split()[-1]):o for o in items if o.name.startswith('Band | piano note ')}
    assert len(moving)==22 and len(items)==41
    ref=moving[13]
    c,sn=cos(.45),sin(.45)
    B=np.array([[c,sn,0.],[-sn,c,0.],[0.,0.,1.]])
    offset=Vector((Y-537.5)*B[1]*.001)
    origin=np.array([4450.,-14280.,1150.])
    slot={m.name:m for o in items for m in o.data.materials}
    materials={key:next(m for n,m in slot.items() if n.startswith('Stage | '+name))
        for key,name in zip(['black','lacquer','ivory','rubber','aluminum','led'],
            ['Midnight paint','Crimson lacquer','Ivory','Cables and grille','Aluminium','Pilot'])}
    for n in (24,29):
        o=ref.copy();o.data=ref.data.copy();o.animation_data_clear()
        o.name=o.data.name='Band | piano note '+str(n)
        ref.users_collection[0].objects.link(o)
        moving[n]=o
    white=[];black=[]
    for n,o in sorted(moving.items()):
        job=Workshop();job.natural(n,True)
        job.blend(o,materials,True)
        o.location=(origin+np.array([(n-26.5)*23.,Y,Z-11.5])@B)*.001
        o.rotation_euler=(0.,0.,.45)
        table=NOTES.get(n,[(0,0.)])
        key_motion(o,'rotation_euler',0,[(1.+i/DIV,y) for i,y in table])
        o["Key action"]='Hinged white • '+str(n)
        white.append(n)
        soften(o,.77)
    for o in items:
        if o.name.startswith('Band | piano note '):continue
        q=points(o.data)
        o.location+=offset
        job=Workshop()
        if o==piano:
            assert len(q)==144
            console(job)
            job.blend(o,materials,retain=144)
            mask=o.vertex_groups.new(name='Keyboard | casing')
            mask.add(list(range(128,144)),1.,'REPLACE')
            rad=o.modifiers.new('Finish / case radius','BEVEL')
            rad.limit_method='VGROUP';rad.vertex_group=mask.name
            rad.width=.0037;rad.segments=4;rad.harden_normals=True
            soften(o,.28,2)
            continue
        world=(q-origin)@B.T
        bm=bmesh.new();bm.from_mesh(o.data)
        for ids,material in pieces(bm):
            pts=world[ids]
            center=pts.mean(0)
            if center[1]>575.:
                # Original indicator lamps and the routed cable.
                v=len(job.v)
                remap={int(ix):v+j for j,ix in enumerate(ids)}
                job.v.extend(pts.tolist())
                key=next(k for k,m in materials.items() if m==o.data.materials[material])
                for face in bm.faces:
                    if face.verts[0].index in remap:
                        job.face([remap[pt.index] for pt in face.verts],key)
            elif pts[:,2].max()>1010.:
                x=round(float(center[0])/23.)*23.
                black.append(x);job.accident(x)
            else:
                n=round(float(center[0])/23.+26.5)
                if n not in moving:
                    job.natural(n);white.append(n)
        bm.free()
        job.blend(o,materials)
        soften(o,.72)
    assert len(set(black))==36 and sorted(white)==list(range(1,53)),(len(set(black)),white)
    piano['Fitted prop']='88 notes • 52 naturals, 36 sharps, 24 individual hinged keys'
    player['Playing pattern']='24 fps • alternating two-note figures with a 48-frame return'
    for side in ('L','R'):
        pair_row(player,side,[(1.+n/DIV,shift(n/DIV,side)) for n in range(DIV*48)])

def rehearse(s):
    now=s.frame_current
    rehearsal_hands(s)
    piano=s.objects.get('Band  /  Stage piano')
    if piano and not piano.get('Fitted prop'):
        keys(s,s.objects['Live • Keys'],piano)
    s.frame_set(now)
