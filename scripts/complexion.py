"""Packed portrait UVs. A single stable seam layout survives turn, speech and blink keys."""
import json
facepath=root/'assets'/'portraits'
portrait_uv=np.load(facepath/'dermis.npz')['uv']
atlas_colors=json.loads((facepath/'colors.json').read_text())
loadfile('projection.py')
def uv_sheet(me):
    layer=me.uv_layers.new(name='Tailoring',do_init=False)
    return layer,np.zeros((len(me.loops),2),np.float32)
def map_head(me,poly0,uvs):
    offset=me.polygons[poly0].loop_start
    count=len(portrait_uv)*4
    assert me.polygons[poly0+len(portrait_uv)-1].loop_start+4==offset+count
    uvs[offset:offset+count]=portrait_uv.reshape((-1,2))
def dress_uv(ob):
    me=ob.data
    if 'face_origin' not in record and 'panels_uv' not in record:return
    layer,uvs=uv_sheet(me)
    if 'face_origin' in record:map_head(me,record['face_origin'],uvs)
    for offset,coords in record.get('panels_uv',[]):
        start=me.polygons[offset].loop_start
        uvs[start:start+len(coords)]=coords
    layer.data.foreach_set('uv',uvs.ravel())
    if record.get('plate'):plate_uvs(me,record['face_origin'],record['plate'])
def facial_albedo(seed,female,m,pose,beard=False,concert=False):
    chooser=random.Random(seed^235433)
    base=np.array(m.diffuse_color[:3])
    deep=base[0]<.28
    if deep:which=5 if seed%8==0 else 2
    elif seed%8==0:which=4
    else:which=chooser.choice([1,3,6,6,1,1])
    if pose=='guitar':which=4 if not deep else 5
    if pose=='vocal':which=6 if not deep else 2
    tag=('f' if female else 'm')+str(which)
    short=m.name.split('•')[-1].strip()
    texkey=tag+('b' if beard and not female else '')
    name=('Stage' if concert else 'Fans')+' • Dermis '+texkey.upper()+' • '+short
    if name in bpy.data.materials:return bpy.data.materials[name]
    face=mat(name,base,.498)
    nt=face.node_tree
    bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Specular IOR Level'].default_value=.305
    bs.inputs['Subsurface Weight'].default_value=.117 if concert else .081
    bs.inputs['Subsurface Radius'].default_value=(1.,.486,.252)
    bs.inputs['Subsurface Scale'].default_value=.0033
    bs.inputs['Sheen Weight'].default_value=.013
    im=bpy.data.images.load(str(facepath/(texkey+'.jpg')),check_existing=True)
    im.colorspace_settings.name='sRGB'
    tex=node(nt,'ShaderNodeTexImage',-1180,281)
    tex.image=im;tex.label='hm08 • face only'
    med=np.array(atlas_colors[tag]['cheek'])*.63+np.array(atlas_colors[tag]['neck'])*.37
    ref=np.power((med/255+.055)/1.055,2.4)
    gain=(base/ref)**.88
    # Body and face share undertone but retain the rouge, pores, and capillaries
    # of the diffuse maps. Keep dark creases under the nose and round the lips.
    tint=node(nt,'ShaderNodeVectorMath',-801,323);tint.operation='MULTIPLY'
    tint.inputs[1].default_value=tuple(gain*np.array([.959,.963,.963]))
    tint.label='Match undertone';link(nt,tex,'Color',tint,0)
    a=node(nt,'ShaderNodeVertexColor',-794,612)
    a.layer_name='Skin tone'
    final=node(nt,'ShaderNodeMixRGB',-420,361)
    final.blend_type='MULTIPLY';final.inputs[0].default_value=.90
    link(nt,tint,0,final,1);link(nt,a,'Color',final,2)
    fade=node(nt,'ShaderNodeMixRGB',-103,524)
    fade.inputs[1].default_value=(*base,1.)
    link(nt,a,'Alpha',fade,0);link(nt,final,0,fade,2);link(nt,fade,0,bs,'Base Color')
    # Pore signal follows the UV rather than a bounding box that changes shape.
    uv=node(nt,'ShaderNodeTexCoord',-1336,-253)
    noise=node(nt,'ShaderNodeTexNoise',-1096,-183)
    noise.inputs['Scale'].default_value=721.
    noise.inputs['Detail'].default_value=2.29
    noise.inputs['Roughness'].default_value=.71
    link(nt,uv,'UV',noise,'Vector')
    shine=node(nt,'ShaderNodeMapRange',-395,76)
    shine.inputs['From Min'].default_value=.21
    shine.inputs['From Max'].default_value=.79
    shine.inputs['To Min'].default_value=.355
    shine.inputs['To Max'].default_value=.613
    link(nt,noise,'Fac',shine,0);link(nt,shine,'Result',bs,'Roughness')
    mix=node(nt,'ShaderNodeMixRGB',-677,-205)
    mix.inputs[0].default_value=.464
    link(nt,noise,'Fac',mix,1);link(nt,tex,'Color',mix,2)
    normal=node(nt,'ShaderNodeBump',-335,-262)
    normal.inputs['Strength'].default_value=.186
    normal.inputs['Distance'].default_value=.000173
    link(nt,mix,0,normal,'Height');link(nt,normal,'Normal',bs,'Normal')
    return face
def gallery_uvs(me):
    layer,uvs=uv_sheet(me)
    map_head(me,0,uvs)
    layer.data.foreach_set('uv',uvs.ravel())
    atr=me.color_attributes.new(name='Skin tone',type='BYTE_COLOR',domain='POINT')
    atr.data.foreach_set('color',np.ones(len(me.vertices)*4,'f'))
