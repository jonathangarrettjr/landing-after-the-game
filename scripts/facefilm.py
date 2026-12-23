"""Surface response of the stage portraits. The maps use undeformed
measurements on the shared head template. Expression and head rotation
do not pull the highlights away from the lids and lips.
"""
from pathlib import Path
import bpy,numpy as np
def pearl(o,slot,h):
    me=o.data
    m=me.materials[slot]
    role=o['Role']
    nt=m.node_tree;bs=nt.nodes.get('Principled BSDF')
    def node(kind,x,y,label):
        v=nt.nodes.new('ShaderNode'+kind)
        v.location=(x,y);v.label=label
        return v
    def wire(value,socket):
        if hasattr(value,'node'):nt.links.new(value,socket)
        else:socket.default_value=value
    def measure(op,a,b,x,y,tag):
        v=node('Math',x,y,tag)
        v.operation=op
        wire(a,v.inputs[0]);wire(b,v.inputs[1])
        return v.outputs[0]
    def noise(uv,x,y,scale,tag):
        v=node('TexNoise',x,y,tag)
        v.inputs['Scale'].default_value=scale
        v.inputs['Detail'].default_value=2.04
        v.inputs['Roughness'].default_value=.557
        wire(uv,v.inputs['Vector'])
        return v.outputs['Fac']
    # The stage pigment layer already follows the skin. Reserve its
    # alpha channel for a second, independent gloss measurement.
    vpaint=me.color_attributes['Stage portrait']
    assert vpaint.domain=='POINT'
    v=np.empty((len(me.vertices),4),'f');vpaint.data.foreach_get('color',v.ravel())
    p=h['caucasian-female-young']
    x,y,z=p.T;x=np.abs(x)
    clip=lambda q:np.clip(q,0.,1.)
    def patch(X,Z,W,H):return np.exp(-((x-X)/W)**2-((z-Z)/H)**2)
    face=clip((y-48.)*.057)
    mouth=patch(0,11.6,18.9,6.01)
    part=np.unique(h['faces'][h['regions']==1])
    mouth[part]=np.maximum(mouth[part],.96)
    lid=patch(30,70.24,12.3,2.17)
    nose=patch(3,43,11.5,13)
    brow=patch(6,93.7,30.5,20.86)
    cheek=patch(46,55,23.7,9.31)
    gloss=clip((mouth*.91+lid*.85+nose*.63+brow*.39+cheek*.43)*face)
    base=next(t for t in me.polygons if t.material_index==slot).vertices[0]-int(h['faces'][0,0])
    assert base>=0 and base+len(p)<=len(v)
    v[base:base+len(p),3]=gloss
    vpaint.data.foreach_set('color',v.ravel())
    attr=next(v for v in nt.nodes if v.type=='VERTEX_COLOR' and v.layer_name==vpaint.name)
    uv=next(v for v in nt.nodes if v.type=='TEX_COORD').outputs['UV']
    color=bs.inputs['Base Color'].links[0].from_socket
    rough=bs.inputs['Roughness'].links[0].from_socket
    strength=measure('MULTIPLY',attr.outputs['Alpha'],.196 if role=='vocal' else .167,87,-754,'Light at lips, lids and brows')
    shift=measure('SUBTRACT',rough,strength,265,-668,'Dry and wet areas')
    wire(shift,bs.inputs['Roughness'])
    freckles=noise(uv,-968,-799,123.,'Pigment in the cheeks')
    pale=measure('MULTIPLY_ADD',freckles,.336,-735,-797,'Mild colour breakup')
    pale.node.inputs[2].default_value=.846
    fine=noise(uv,-967,-1159,375.,'Fine variation')
    spots=measure('SUBTRACT',.414,fine,-735,-1007,'Darker pores')
    spots.node.use_clamp=True
    light=measure('SUBTRACT',pale,spots,-509,-844,'Skin mottling')
    mix=node('MixRGB',114,871,'Complexion')
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=.913
    wire(color,mix.inputs[1]);wire(light,mix.inputs[2]);wire(mix.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Specular IOR Level'].default_value=.325
    bs.inputs['Sheen Weight'].default_value=.018
    for n in nt.nodes:
        if n.type=='BUMP':n.inputs['Strength'].default_value=.337
    o['Portrait finish']='Local gloss on lips and lids, mottled pigment'
def ring_light(s):
    from mathutils import Vector
    p=bpy.data.lights.new('Show  •  apron bounce','AREA')
    p.shape='RECTANGLE';p.size=1.48;p.size_y=.282
    p.energy=9.75;p.color=(1.,.759,.657)
    p.use_custom_distance=True;p.cutoff_distance=4.1
    o=bpy.data.objects.new(p.name,p)
    o['Function']='Soft return from the front of the stage for eyes and the microphone hand.'
    star=next(t for t in s.objects if t.get('Role')=='vocal')
    star.users_collection[0].objects.link(o)
    o.location=(.427,-16.54,2.413)
    o.rotation_euler=(Vector((-.009,-18.021,2.735))-o.location).to_track_quat('-Z','Y').to_euler()
    return o

def ribbons(o,slot):
    """Layer two scales of relief. The broader streaks survive a camera move.
    The fine painted fibres and the lock's original edge normals remain live.
    """
    m=o.data.materials[slot];nt=m.node_tree
    bs=nt.nodes.get('Principled BSDF')
    uv=next(n for n in nt.nodes if n.type=='TEX_COORD').outputs['UV']
    def node(kind,x,y,label):
        v=nt.nodes.new('ShaderNode'+kind)
        v.location=(x,y);v.label=label
        return v
    def wire(a,b):nt.links.new(a,b)
    along=node('VectorMath',-1272,-546,'Locks and sections')
    along.operation='MULTIPLY'
    along.inputs[1].default_value=(274.,2.47,1.)
    wire(uv,along.inputs[0])
    route=node('TexNoise',-1050,-545,'Growth / medium')
    wire(along.outputs[0],route.inputs['Vector'])
    route.inputs['Scale'].default_value=1.
    route.inputs['Detail'].default_value=2.23
    route.inputs['Roughness'].default_value=.577
    route.inputs['Distortion'].default_value=.125
    colors=node('ValToRGB',-813,-545,'Dark roots and warm glints')
    wire(route.outputs['Fac'],colors.inputs[0])
    ramp=colors.color_ramp
    ramp.elements[0].position=.263;ramp.elements[0].color=(.167,.184,.238,1.)
    ramp.elements[1].position=.764;ramp.elements[1].color=(3.57,2.91,2.451,1.)
    mid=ramp.elements.new(.544);mid.color=(.839,.838,.849,1.)
    use=node('MixRGB',-229,517,'Tonal bands')
    use.blend_type='MULTIPLY';use.inputs[0].default_value=.942
    wire(bs.inputs['Base Color'].links[0].from_socket,use.inputs[1])
    wire(colors.outputs[0],use.inputs[2])
    wire(use.outputs[0],bs.inputs['Base Color'])
    grip=node('Bump',-264,-545,'Growth / depth')
    wire(bs.inputs['Normal'].links[0].from_socket,grip.inputs['Normal'])
    grip.inputs['Distance'].default_value=.001637
    grip.inputs['Strength'].default_value=.506
    wire(route.outputs['Fac'],grip.inputs['Height'])
    wire(grip.outputs[0],bs.inputs['Normal'])
    bright=node('MapRange',-515,-859,'Soft sheen between highlights')
    bright.inputs['From Min'].default_value=.253
    bright.inputs['From Max'].default_value=.754
    bright.inputs['To Min'].default_value=.588
    bright.inputs['To Max'].default_value=.347
    wire(route.outputs['Fac'],bright.inputs[0]);wire(bright.outputs[0],bs.inputs['Roughness'])
    bs.inputs['Anisotropic'].default_value=.589
    bs.inputs['Specular IOR Level'].default_value=.178
    o['Groom finish']='Two scales of longitudinal pigment, gloss and relief'

def dress(s):
    if not any(o.get("Portrait finish") for o in s.objects):ring_light(s)
    h=dict(np.load(Path(__file__).resolve().parents[1]/'assets'/'Heads.npz'))
    for o in s.objects:
        if not o.get('Footlights') or o.get('Portrait finish'):continue
        for i,m in enumerate(o.data.materials):
            if o['Role'] in ('vocal','bass') and m.name.startswith('Concert /') and 'Cuticle ' in m.name:
                ribbons(o,i)
            if m.name.startswith('Concert /') and 'Dermis ' in m.name:
                pearl(o,i,h)
            if m.name.startswith('Concert /') and 'Eyes • ' in m.name:
                bs=m.node_tree.nodes.get('Principled BSDF')
                if 'reflected' in m.name:
                    bs.inputs['Emission Strength'].default_value=1.933
                if 'ivory' in m.name:
                    bs.inputs['Base Color'].default_value=(.266,.219,.192,1.)
                    bs.inputs['Roughness'].default_value=.281
        o.data.update()
        assert o.get('Portrait finish'),o.name
        print('Stage face',o.name,flush=True)
