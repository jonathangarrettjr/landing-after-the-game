"""Finishing pass for the five fictional stage players. Alter materials
only on these meshes. A live final modifier rounds long locks in motion.
Assets, shape keys, skinning and per-character UV registration stay intact."""
from pathlib import Path
import bpy
import numpy as np

def one(o,k):
    m=o.data.materials[k]
    if not m.name.startswith('Concert / '):
        m=m.copy()
        m.name='Concert / '+o.get('Role')+' / '+m.name.rsplit('.',1)[0]
        o.data.materials[k]=m
    return m,m.node_tree.nodes.get('Principled BSDF')

def paint(o,h,k):
    me=o.data
    role=o['Role']
    lead=role=='vocal'
    woman=role in ('vocal','bass')
    # The mask follows the actual upper eyelid through the blink keys.
    # Paint under the groom's individual hairs rather than on the eyeballs.
    slot=next(p for p in me.polygons if p.material_index==k)
    base=slot.vertices[0]-int(h['faces'][0,0])
    assert np.all(np.asarray(list(slot.vertices))==h['faces'][0]+base)
    p=h['caucasian-female-young']
    x,y,z=p.T
    x=np.abs(x)
    def clip(a):return np.minimum(1.,np.maximum(0.,a))
    def bell(X,Z,W,H):return np.exp(-((x-X)/W)**2-((z-Z)/H)**2)
    brows=(p[h['brows_i']]*h['brows_w']).sum(2)[1]
    t=np.interp(x,brows[:,0],brows[:,2])
    face=clip((y-46.)*.047)
    eyebrow=clip((x-7.)*.18)*clip((57.-x)*.111)*np.exp(-((z-t+.22)/(3.7+.013*(27-x)))**2)*face
    edge=bell(30,76.5,18,2.32)*face
    q=np.array([57,54,1,0,6,9,12])
    flip=np.array([np.argmin(np.linalg.norm(p-p[i]*np.array([-1,1,1]),axis=1)) for i in q])
    edge[np.r_[q,flip]]=1.
    cheek=bell(47,50,22,14)*face
    lid=bell(33,82,19,6)*face
    under=bell(28,63.7,15,4.5)*face
    mark=bell(0,11.3,25.1,7.32)*face
    part=np.unique(h['faces'][h['regions']==1])
    mark[part]=np.maximum(.977,mark[part])
    mask=np.ones((len(p),3),'f')
    if woman:
        mask*=1.-eyebrow[:,None]*np.array([.805,.794,.72])
        mask*=1.-edge[:,None]*np.array([.872,.827,.812])
        mask*=1.-lid[:,None]*np.array([.122,.198,.106])
        mask*=1.-cheek[:,None]*np.array([-.061,.14,.076])
        mask*=1.-mark[:,None]*np.array([-.39,.393,.179] if lead else [-.144,.17,.064])
    else:
        mask*=1.-eyebrow[:,None]*np.array([.28,.212,.17])
        mask*=1.-edge[:,None]*np.array([.42,.391,.336])
        mask*=1.-under[:,None]*np.array([.119,.164,.134])
        mask*=1.-mark[:,None]*np.array([-.017,.109,.049])
    n=len(me.vertices)
    color=np.ones((n,4),'f')
    color[base:base+len(p),:3]=mask
    cv=me.color_attributes.new(name='Stage portrait',type='FLOAT_COLOR',domain='POINT')
    cv.data.foreach_set('color',color.ravel())
    m,bs=one(o,k);nt=m.node_tree
    bc=bs.inputs['Base Color']
    last=bc.links[0].from_socket
    a=nt.nodes.new('ShaderNodeVertexColor');a.layer_name=cv.name;a.location=(bs.location.x-436,bs.location.y+562)
    tint=nt.nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.label='Brows, lid line, lip pigment'
    tint.inputs[0].default_value=1.;tint.location=(bs.location.x-219,bs.location.y+378)
    nt.links.new(a.outputs[0],tint.inputs[2]);nt.links.new(last,tint.inputs[1]);nt.links.new(tint.outputs[0],bc)
    bs.inputs['Specular IOR Level'].default_value=.276 if woman else .321
    for node in nt.nodes:
        if node.type=='MAP_RANGE':
            node.inputs['To Min'].default_value=.394
            node.inputs['To Max'].default_value=.635
        if node.type=='BUMP':
            node.inputs['Strength'].default_value=min(.47,node.inputs['Strength'].default_value*1.19)

def eye_chart(angles):
    t=np.asarray(angles)[:,None]
    a=np.arange(24)[None]*2.*np.pi/24
    return np.stack([np.cos(t)*np.cos(a),np.sin(t)+0.*a,-np.cos(t)*np.sin(a)],axis=2).reshape(-1,3)

def gaze(o,slots):
    """Rebuild each iris on concentric ellipsoids. Infer the intended glance
    from the keyed pupil centre and rotate the entire lens. Simply sliding
    the pupil can let the eye white cover its edge on a sidelong glance."""
    me=o.data
    index={k:np.unique([v for p in me.polygons if slots[p.material_index].startswith(k) for v in p.vertices])
           for k in ['Eyes • ivory','Eyes • limbal','Iris •','Eyes • pupil','Eyes • reflected','Portrait • enamel']}
    white,ring,iris,pupil,spot,teeth=index.values()
    assert len(white)==432 and len(iris)==288 and len(ring)==240 and len(pupil)==144,(o.name,list(map(len,index.values())))
    scale=np.array([14.78,15.263,14.32])
    ref=eye_chart([-1.39,-.28,.453,.82,1.08,1.156,1.29,1.41,1.568])*scale
    inverse=np.linalg.pinv(np.column_stack([ref,np.ones(len(ref))]))
    shell=eye_chart([1.118,1.192,1.291,1.434,1.568])*1.009
    pigment=eye_chart([1.139,1.192,1.261,1.374,1.456,1.563])*1.016
    aperture=eye_chart([1.353,1.437,1.569])*1.022
    model=np.vstack((shell,pigment,aperture))
    n=len(me.vertices)
    coords=np.empty((n,3),'f')
    max_err=0.
    for block in [me.vertices]+[k.data for k in me.shape_keys.key_blocks]:
        block.foreach_get('co',coords.ravel())
        for j in range(2):
            w=white.reshape(2,-1)[j];r=ring.reshape(2,-1)[j];ir=iris.reshape(2,-1)[j]
            pu=pupil.reshape(2,-1)[j];spec=spot.reshape(2,-1)[j]
            m=inverse@coords[w,:]
            origin=m[3];R=m[:3]
            max_err=max(max_err,abs(ref@R+origin-coords[w,:]).max())
            glance=(coords[pu[-24:]].astype('d').mean(0)-origin)@np.linalg.inv(R)
            direction=np.array([glance[0]*.91,15.263,glance[2]-.19])
            direction/=np.linalg.norm(direction)
            v=np.array([direction[2],0.,-direction[0]])
            V=np.array([[0,-v[2],0],[v[2],0,-v[0]],[0,v[0],0]])
            rot=np.eye(3)+V+V@V/(1.+direction[1])
            target=np.r_[r,ir,pu]
            curved=model@rot.T
            coords[target]=curved*scale@R+origin
            # Set the highlight into the eye surface with a slight reveal.
            shine=direction+np.array([-.108,0.,.091])
            shine*=1.024/np.linalg.norm(shine)
            coords[spec]+=shine*scale@R+origin-coords[spec].astype('d').mean(0)
        if len(teeth)==300:
            # Tuck the interdental gaps and lose some of the perfect symmetry.
            z=coords[teeth].reshape(6,5,10,3).astype('d')
            center=z.mean(2,keepdims=True)
            z=center+(z-center)*np.array([1.029,1.047,1.061,1.063,1.041,1.06])[:,None,None,None]
            z+=np.array([.019,.099,-.124,-.078,.192,.093])[:,None,None,None]*R[2]
            coords[teeth]=z.reshape(-1,3)
        block.foreach_set('co',coords.ravel())
    assert max_err<.000002,(o.name,'unexpected optical coordinate system',max_err)
    o['Glance calibration um']=round(float(max_err)*1.e6,4)

def round_locks(o,start,levels=1):
    nt=bpy.data.node_groups.new('Finish hair / '+o['Role'],'GeometryNodeTree')
    nt.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    nt.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def add(t,x,y):
        n=nt.nodes.new(t);n.location=(x,y);return n
    def link(a,i,b,j):nt.links.new(a.outputs[i],b.inputs[j])
    src=add('NodeGroupInput',-700,130);dst=add('NodeGroupOutput',547,105)
    ind=add('GeometryNodeInputIndex',-691,-39)
    comp=add('FunctionNodeCompare',-500,-41);comp.data_type='INT';comp.operation='GREATER_EQUAL'
    comp.inputs['B'].default_value=int(start)
    link(ind,0,comp,'A')
    sel=add('GeometryNodeSeparateGeometry',-280,117)
    sel.domain='POINT';link(src,'Geometry',sel,'Geometry');link(comp,0,sel,'Selection')
    sub=add('GeometryNodeSubdivisionSurface',-53,-71)
    sub.inputs['Level'].default_value=levels
    sub.inputs['Edge Crease'].default_value=.088
    link(sel,'Selection',sub,0)
    join=add('GeometryNodeJoinGeometry',331,105)
    if o['Role']=='drums':
        # Centre lines come from the outside faces of each 7 x 5 curl.
        # Each has five fine fibres with repeatable, individually kinked paths.
        # Keep their roots down in the cap. Position varies with the real head.
        def calc(op,x,y,second=0.):
            m=add('ShaderNodeMath',x,y);m.operation=op
            m.inputs[1].default_value=second
            return m
        index=add('GeometryNodeInputIndex',-1658,-456)
        local=calc('MODULO',-1490,-456,56.);link(index,0,local,0)
        t=calc('DIVIDE',-1302,-456,5.);link(local,0,t,0)
        section=calc('FLOOR',-1114,-456);link(t,0,section,0)
        shift=calc('SUBTRACT',-919,-456,3.);link(section,0,shift,0)
        middle=calc('ABSOLUTE',-736,-456);link(shift,0,middle,0)
        ends=calc('GREATER_THAN',-552,-456,2.5);link(middle,0,ends,0)
        taper=calc('MULTIPLY',-361,-456,.0031);link(ends,0,taper,0)
        length=calc('SUBTRACT',-163,-456);link(taper,0,length,1)
        random=add('FunctionNodeRandomValue',-369,-683);random.data_type='FLOAT'
        random.inputs['Min'].default_value=.00022;random.inputs['Max'].default_value=.00268
        link(random,'Value',length,0)
        vector=add('GeometryNodeInputNormal',-156,-686)
        amt=add('ShaderNodeVectorMath',51,-456);amt.operation='SCALE'
        link(vector,0,amt,0);link(length,0,amt,'Scale')
        pull=add('GeometryNodeSetPosition',250,-464)
        link(sel,'Selection',pull,'Geometry')
        link(amt,0,pull,'Offset')
        edge=add('GeometryNodeInputMeshEdgeVertices',-674,-1009)
        delta=calc('SUBTRACT',-435,-1009)
        link(edge,0,delta,0);link(edge,1,delta,1)
        value=calc('ABSOLUTE',-234,-1009);link(delta,0,value,0)
        test=calc('COMPARE',-22,-1009,5.);test.inputs[2].default_value=.15;link(value,0,test,0)
        strands=add('GeometryNodeMeshToCurve',468,-461)
        link(pull,0,strands,0);link(test,0,strands,'Selection')
        # Blend over the discrete vertices, with the same resolution at each time.
        style=add('GeometryNodeCurveSplineType',658,-461)
        style.spline_type='CATMULL_ROM'
        link(strands,0,style,0)
        resolution=add('GeometryNodeSetSplineResolution',868,-461)
        resolution.inputs['Resolution'].default_value=2
        link(style,0,resolution,0)
        thread=add('GeometryNodeCurvePrimitiveCircle',897,-702)
        thread.inputs['Resolution'].default_value=3
        thread.inputs['Radius'].default_value=.000157
        rod=add('GeometryNodeCurveToMesh',1097,-461)
        link(resolution,0,rod,0);link(thread,0,rod,'Profile Curve')
        finish=add('GeometryNodeSetMaterial',1307,-461)
        ink=next(q for q in o.data.materials if ' / Brushed hair' in q.name)
        finish.inputs['Material'].default_value=ink
        link(rod,0,finish,0);link(finish,0,join,0)
        join.location.x=1531;dst.location.x=1740
    link(sub,0,join,0);link(sel,'Inverted',join,0)
    link(join,0,dst,'Geometry')
    mod=o.modifiers.new('Finish / soften locks','NODES');mod.node_group=nt
    o['Comb start']=int(start)

def tuck(o,idx):
    # The dark return at the top of each lapel can project above the
    # shoulder. Keep its seam inside the outer panel through every pose.
    me=o.data
    a=np.array([[v.co[0],v.co[1],v.co[2]] for v in me.vertices])
    ids=np.unique([v for p in me.polygons if p.material_index==idx for v in p.vertices])
    high=ids[a[ids,2]>1.402]
    for key in [me.vertices]+[k.data for k in me.shape_keys.key_blocks]:
        # Small adjustment along the outer edge of the collar.
        for i in high:
            key[int(i)].co.z-=.007*min(1.,(a[i,2]-1.402)/.018)


def tooth(m,kind):
    """Fine normal and albedo variation anchored to the undeformed geometry."""
    nt=m.node_tree
    bs=nt.nodes.get('Principled BSDF')
    def node(key,x,y,name=''):
        a=nt.nodes.new('ShaderNode'+key);a.location=(x,y);a.label=name
        return a
    def connect(a,b):nt.links.new(a,b)
    color=bs.inputs['Base Color'];normal=bs.inputs['Normal']
    fiber=kind=='curl'
    hand=kind=='arm'
    uv=node('TexCoord',-1780,-727)
    v=node('VectorMath',-1560,-719,'Rest coordinates')
    v.operation='MULTIPLY'
    factor=482. if fiber else 818. if hand else 578.
    v.inputs[1].default_value=(.802*factor,.775*factor,1.791*factor)
    connect(uv.outputs['Generated'],v.inputs[0])
    noise=node('TexNoise',-1337,-728,'Short curls' if fiber else 'Skin grain' if hand else 'Yarn')
    noise.inputs['Scale'].default_value=1.
    noise.inputs['Detail'].default_value=3.2 if fiber else 1.873
    noise.inputs['Roughness'].default_value=.661
    noise.inputs['Distortion'].default_value=.417 if fiber else .13
    connect(v.outputs[0],noise.inputs[0])
    bump=node('Bump',-385,-749,'Secondary relief')
    bump.inputs['Strength'].default_value=.672 if fiber else .212 if hand else .29
    bump.inputs['Distance'].default_value=.00124 if fiber else .000228 if hand else .000549
    if normal.is_linked:connect(normal.links[0].from_socket,bump.inputs['Normal'])
    connect(noise.outputs[0],bump.inputs['Height'])
    connect(bump.outputs[0],normal)
    rgb=node('MixRGB',-238,532,'Hair pigment' if fiber else 'Tonal variation')
    rgb.blend_type='MULTIPLY';rgb.inputs[0].default_value=1.
    if color.is_linked:connect(color.links[0].from_socket,rgb.inputs[1])
    else:rgb.inputs[1].default_value=color.default_value
    theme=node('MapRange',-878,-746)
    theme.inputs['From Min'].default_value=.255;theme.inputs['From Max'].default_value=.743
    theme.inputs['To Min'].default_value=.152 if fiber else .843 if hand else .737
    theme.inputs['To Max'].default_value=2.22 if fiber else 1.147 if hand else 1.16
    connect(noise.outputs[0],theme.inputs[0])
    connect(theme.outputs[0],rgb.inputs[2]);connect(rgb.outputs[0],color)
    if hand:
        at=node('VertexColor',-695,691,'Knuckles and palms');at.layer_name='Stage portrait'
        mix=node('MixRGB',-451,671,'Warmth');mix.blend_type='MULTIPLY'
        mix.inputs[0].default_value=1.
        connect(rgb.inputs[1].links[0].from_socket,mix.inputs[1])
        connect(at.outputs[0],mix.inputs[2]);connect(mix.outputs[0],rgb.inputs[1])
        bs.inputs['Specular IOR Level'].default_value=.224
        bs.inputs['Subsurface Weight'].default_value=.094
    if fiber:
        bs.inputs['Sheen Weight'].default_value=.093
        bs.inputs['Sheen Roughness'].default_value=.631
    if kind=='jacket':
        bs.inputs['Specular IOR Level'].default_value=.287
        bs.inputs['Sheen Weight'].default_value=.167
        bs.inputs['Sheen Roughness'].default_value=.559

def joint_color(o,k):
    # Measure each knuckle against the rest posture, independent of the
    # instrument space used to bend it. Redden knuckles and the fingertip
    # pads, give the back of the hand slightly cooler middle tones.
    with np.load(Path(__file__).resolve().parents[1]/'assets'/'portraits'/'knuckles.npz') as h:
        p=h[k+'rest'][372:]*1000
        fingers=h[k+'joints']*1000
        fw=h[k+'bind'][:,:60].reshape(-1,5,3,4)[:,:,:,2:].sum(3)
    x,y,z=p.T
    n=len(o.data.vertices)
    attr=o.data.color_attributes['Stage portrait']
    colors=np.empty((n,4),'f')
    attr.data.foreach_get('color',colors.ravel())
    pigment=np.ones_like(p)
    for j in range(5):
        bones=fingers[j]
        w=fw[:,j].sum(1)
        for jn,h in enumerate(bones):
            u=bones[min(3,jn+1)]-bones[max(jn-1,0)]
            u/=np.linalg.norm(u)
            along=(p-h)@u
            radius=np.linalg.norm((p-h)-along[:,None]*u,axis=1)
            roll=np.exp(-(along/(9.1 if jn else 12.))**2-(radius/17.2)**2)*w
            crease=np.exp(-((along-.64)/1.86)**2-(radius/12.)**2)*w
            pigment*=1.+roll[:,None]*np.array([.043,-.162,-.12])-crease[:,None]*.247
    veins=(np.exp(-((x+4.1+z*.17+1.9*np.sin(z*.19))/3.92)**2)+.653*np.exp(-((x-6.-z*.225+1.1*np.sin(z*.16))/3.)**2))
    veins*=np.clip((-y-1.)*.111,0.,1.)*np.exp(-((z-53.)/47.)**2)
    pigment*=1.-veins[:,None]*np.array([.16,.078,.023])
    for side in 'RL':
        g=o.vertex_groups['Select | Fingers.'+side].index
        ids=np.array([v.index for v in o.data.vertices if any(j.group==g for j in v.groups)])[:len(p)]
        assert len(ids)==len(p)
        colors[ids,:3]=pigment
    attr.data.foreach_set('color',colors.ravel())

def settle(scene):
    h=dict(np.load(Path(__file__).resolve().parents[1]/'assets'/'Heads.npz'))
    for o in scene.objects:
        if o.type!='MESH' or not o.name.startswith('Live ') or not o.get('Performance seed'):continue
        if o.get('Footlights'):continue
        role=o['Role']
        me=o.data
        slots=[m.name for m in me.materials]
        if role in ('guitar','bass'):
            from fingerboard import perform
            perform(o)
        gaze(o,slots)
        for k,n in enumerate(slots):
            if 'Dermis ' in n:paint(o,h,k)
            elif n.startswith('Arm • '):
                m,bs=one(o,k);tooth(m,'arm')
            elif n.startswith(('Knit •','Twill •','Fans • 354D68')):
                m,bs=one(o,k);tooth(m,'jacket')
            elif n.startswith('Fans • DED3BF'):
                # The head template includes the closed back of the dental
                # arch. Only the separately modelled incisors should read ivory.
                m,bs=one(o,k)
                m.name='Concert / oral cavity / '+role
                bs.inputs['Base Color'].default_value=(.027,.004,.006,1.)
                bs.inputs['Emission Strength'].default_value=0.
                bs.inputs['Roughness'].default_value=.624
                bs.inputs['Specular IOR Level'].default_value=.19
            elif n.startswith('Portrait • enamel'):
                m,bs=one(o,k)
                bs.inputs['Base Color'].default_value=(.462,.399,.316,1.)
                bs.inputs['Specular IOR Level'].default_value=.331
                bs.inputs['Emission Strength'].default_value=.006
            elif n.startswith('Eyes • ivory'):
                m,bs=one(o,k)
                bs.inputs['Base Color'].default_value=(.205,.161,.132,1.)
                bs.inputs['Specular IOR Level'].default_value=.381
            elif n.startswith('Eyes • reflected'):
                m,bs=one(o,k)
                bs.inputs['Emission Strength'].default_value=.414
            elif n.startswith(('Brushed hair','Cuticle •','Groom •','Portrait • Light catch','Portrait • Brow warm','Portrait • Tips')):
                m,bs=one(o,k)
                level=bs.inputs['Specular IOR Level']
                level.default_value=min(.195,level.default_value*.793)
                rough=bs.inputs['Roughness']
                rough.default_value=max(rough.default_value+.042,.493)
                if n.startswith(('Portrait • Brow warm','Portrait • Light catch')):
                    level.default_value=.096
                    if role=='bass':
                        bs.inputs['Base Color'].default_value=(.045,.016,.009,1.)
                if role=='drums':
                    rough.default_value=.611;level.default_value=.153;tooth(m,'curl')
                if n.startswith('Cuticle •'):
                    for q in m.node_tree.nodes:
                        if q.type=='BUMP':q.inputs['Strength'].default_value=.454
                        if q.type=='VECT_MATH' and q.operation=='MULTIPLY':
                            q.inputs[1].default_value=(1014.,4.6,1.)
            elif n.startswith('Fans • 5A1222') and role=='vocal':tuck(o,k)
        if role in ('vocal','bass'):
            start=min(min(p.vertices) for p in me.polygons if len(p.vertices)==7 and slots[p.material_index].startswith('Cuticle •'))
            round_locks(o,start)
        if role=='drums':
            round_locks(o,len(me.vertices)-746*(35+21))
        joint_color(o,'f' if role in ('bass','vocal') else 'm')
        o['Footlights']='Concert portrait, warmer lips, softer overheads'
        me.update()
        print('Footlights',o.name,'hair',o.get('Comb start'),len(me.vertices),flush=True)

def focus(s):
    """Use separate, editable focus marks for the three stage inserts.
    The framing target of the guitar shot is on the torso. The instrument
    is about 27 cm closer to the lens at the beginning of that shot.
    """
    for start,point,stop,label in [
        (2689,(-2.795,-18.550,2.266),5.15,'Guitar • neck and pickups'),
        (2761,(-.63,-22.103,2.646),4.61,'Drums • above the toms'),
        (2833,(-.038,-18.039,2.717),4.17,'Vocal • eye line')]:
        cam=next(o for o in s.objects if o.type=='CAMERA' and o.get('In')==start)
        name='Focus  |  '+label
        target=s.objects.get(name)
        if target is None:
            target=bpy.data.objects.new(name,None)
            cam.users_collection[0].objects.link(target)
        target.empty_display_type='SPHERE';target.empty_display_size=.048
        target.location=point
        target['Use']='Depth of field • move this mark to pull the lens without changing the angle.'
        cam.data.dof.use_dof=True
        cam.data.dof.aperture_fstop=stop
        cam.data.dof.focus_object=target
