"""Lift the featured pair from the saved city for an editable motion study.
Blender background mode. No full scene evaluation or import from the network.
"""
from pathlib import Path
import bpy,sys,math
from math import cos,sin,pi,tau
from mathutils import Vector,Matrix
base=Path(__file__).resolve().parents[1]
source=base/'work'/'Performance Master.blend'
if not source.is_file():source=base/'work'/'Camera Master.blend'
if not source.is_file():source=base/'The Landing After the Game.blend'
directory=base/'Cast'
directory.mkdir(exist_ok=True)
file=directory/'Two Fans.blend'
if '--' in sys.argv:
    name=sys.argv[sys.argv.index('--')+1]
    assert len(Path(name).parts)==1 and name.endswith('.blend')
    file=directory/name
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
s=bpy.context.scene
s.name='Two Fans   |   Walk cycles'
s.render.engine='CYCLES'
s.cycles.samples=64
s.cycles.max_bounces=4
s.cycles.use_denoising=True
s.render.resolution_percentage=100
s.render.resolution_x=2160;s.render.resolution_y=2160
s.render.fps=24;s.render.fps_base=1.
s.render.filepath='//Studies/Pair_'
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_depth='16'
s.render.use_file_extension=True
s.render.use_overwrite=False
s.render.use_stamp_filename=False
s.render.use_stamp_date=False
s.render.use_stamp_hostname=False
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.unit_settings.system='METRIC'
s.world=bpy.data.worlds.new('Steel   |   soft ambient')
s.world.color=(.036,.061,.109)
s.frame_start=1;s.frame_end=1800
s.sync_mode='FRAME_DROP'
def group(label,tag):
    c=bpy.data.collections.new(label)
    c.color_tag='COLOR_'+tag
    s.collection.children.link(c)
    return c
ga=group('01   •   Georgia','01')
fl=group('02   •   Florida','05')
stage=group('03   •   Moving belts','03')
camera=group('04   •   Camera and lights','07')
def link(data,label,point,co=stage):
    o=bpy.data.objects.new(label,data)
    co.objects.link(o);o.location=point
    return o
def aim(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def curves(o):
    ad=o.animation_data
    return ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
def loop(o):
    for f in curves(o):
        for p in f.keyframe_points:p.interpolation='LINEAR'
        f.modifiers.new('CYCLES')
with bpy.data.libraries.load(str(source),link=False) as (src,dst):
    dst.objects=[name for name in src.objects if name.startswith(('Fan  613 ','Fan  614 '))]
    assert len(dst.objects)==2
cast=[]
for ob in dst.objects:
    ix=ob['Performance seed']
    assert ix in ('7801','308')
    rig=ob.parent
    assert rig.type=='ARMATURE' and ob.modifiers[0].object==rig
    co,x,tint=(ga,.505,(.68,.038,.042,1.)) if ix=='7801' else (fl,-.505,(.067,.237,.74,1.))
    n=int(ob['Gait period'])
    assert n==(25 if co==ga else 24)
    # The exchange rigs stand above dedicated belts which move at their
    # measured stride speed. Remove the location-specific floor correction
    # along with the plaza translation. The action on the armature remains.
    for mod in list(ob.modifiers):
        if mod.name.startswith('Footing  |'):ob.modifiers.remove(mod)
    for key in ('Plant.L','Plant.R'):
        vg=ob.vertex_groups.get(key)
        if vg:ob.vertex_groups.remove(vg)
    if 'Shoe planting' in ob:del ob['Shoe planting']
    ob.animation_data_clear()
    ob.hide_viewport=ob.hide_render=False
    ob.matrix_basis=Matrix.Identity(4)
    rig.parent=None;rig.matrix_parent_inverse=Matrix.Identity(4);rig.matrix_basis=Matrix.Identity(4)
    rig.location=(x,0,0)
    co.objects.link(rig);co.objects.link(ob)
    rig.show_in_front=True
    rig['How to pose']='Enable overlays and enter Pose Mode. The mesh still carries secondary movement.'
    rig['Forward']='Local -Y. The floor travels in the +Y direction in this file.'
    cast.append((ix,ob,rig,co,n,x,tint))
    print(ix,ob.name,n,'frames',round(ob['Meter per frame'],6),'m per frame',len(rig.data.bones),'bones',len(ob.data.vertices),'vertices')
bpy.data.orphans_purge(do_recursive=True)
def mat(name,color,rough=.58,metal=0.):
    m=bpy.data.materials.new(name);m.use_nodes=True
    m.diffuse_color=color
    n=m.node_tree.nodes.get('Principled BSDF')
    n.inputs['Base Color'].default_value=color
    n.inputs['Roughness'].default_value=rough;n.inputs['Metallic'].default_value=metal
    return m
def box(name,loc,size,paint,bevel=.0):
    sx,sy,sz=[a*.5 for a in size]
    verts=[(x,y,z) for z in (-sz,sz) for y in (-sy,sy) for x in (-sx,sx)]
    faces=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces);mesh.materials.append(paint)
    ob=link(mesh,name,loc)
    if bevel:
        mod=ob.modifiers.new('Radiused edges','BEVEL');mod.width=bevel;mod.segments=4
    return ob
ground=mat('Ink   |   cyclorama',(.028,.046,.074,1.))
body=mat('Rail   |   anodized',(.085,.13,.193,1.),.29,.68)
side=mat('Steel   |   brushed',(.285,.321,.431,1.),.42,.79)
def cyclorama():
    count=144
    pts=[(0.,0.,-.163)];faces=[]
    for j,(r,z) in enumerate([(2.7+2.6*math.sin(pi*i/40),-.163+2.6*(1-math.cos(pi*i/40))) for i in range(21)]+[(5.3,14.)]):
        start=len(pts)
        pts.extend((r*cos(tau*i/count),r*sin(tau*i/count),z) for i in range(count))
        for i in range(count):
            a=start+i;b=start+(i+1)%count
            faces.append((a-count,a,b,b-count) if j else (0,a,b))
    mesh=bpy.data.meshes.new('Midnight  |  continuous cove')
    mesh.from_pydata(pts,[],faces);mesh.materials.append(ground)
    for face in mesh.polygons:face.use_smooth=True
    link(mesh,'Midnight   |   cyclorama',(0,0,0))
cyclorama()
for ix,ob,rig,col,n,x,shade in cast:
    label=ob['Team palette']
    edge=mat('Side marker   |   '+label,shade,.28,.43)
    box(label+'  |  base',(x,0,-.09),(.925,2.014,.163),body,.029)
    for k in [-1,1]:
        box(label+'  |  side rail',(x+k*.424,0,-.024),(.067,1.98,.053),side,.012)
        box(label+'  |  side stripe',(x+k*.423,0,.0022),(.028,1.88,.003),edge,.0014)
    # A repeating shader on the upper surface travels one physical stride in one loop.
    m=mat('Tread   |   '+label,(.087,.121,.161,1.),.71)
    belt=box(label+'  |  belt',(x,0,-.018),(.804,1.992,.036),m,.015)
    nt=m.node_tree;nodes=nt.nodes
    def node(kind,a,b):
        q=nodes.new(kind);q.location=(a,b);return q
    tc=node('ShaderNodeTexCoord',-1160,50)
    sep=node('ShaderNodeSeparateXYZ',-971,50)
    nt.links.new(tc.outputs['Object'],sep.inputs[0])
    def mathnode(prev,op,val,u):
        a=node('ShaderNodeMath',u,50);a.operation=op
        nt.links.new(prev,a.inputs[0]);a.inputs[1].default_value=val
        return a
    shift=mathnode(sep.outputs[1],'SUBTRACT',0.,-813)
    shift.label='Stride length'
    stride=ob['Meter per frame']*n
    for f,y in [(1,0.),(1+n,stride)]:
        inp=shift.inputs[1];inp.default_value=y
        inp.keyframe_insert('default_value',frame=f)
    loop(nt)
    factor=mathnode(shift.outputs[0],'MULTIPLY',12./stride,-640)
    frac=mathnode(factor.outputs[0],'FRACT',0.,-470)
    seam=mathnode(frac.outputs[0],'LESS_THAN',.028,-288)
    ramp=node('ShaderNodeValToRGB',-104,100)
    ramp.color_ramp.elements[0].color=(.098,.137,.165,1.)
    ramp.color_ramp.elements[1].color=(.045,.055,.066,1.)
    nt.links.new(seam.outputs[0],ramp.inputs[0])
    shader=nodes.get('Principled BSDF');shader.location=(228,280)
    nodes.get('Material Output').location=(609,280)
    nt.links.new(ramp.outputs[0],shader.inputs['Base Color'])
for name,loc,c,power,spread in [('Key',(-2.75,-3.3,4.4),(1,.829,.66),338.,3.3),
            ('Fill',(3.1,-1.8,2.62),(.67,.801,1),186.,3.1),
            ('Edge',(1.45,1.7,3.81),(1.,.782,.551),341.,2.1),
            ('Downlight',(0,.195,4.112),(.84,.905,1.),169.,1.23),
            ('Skylight',(-3,2,3.4),(.51,.69,1.),253.,2.8)]:
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.color=c;d.shape='DISK';d.size=spread
    o=link(d,name,loc,camera);aim(o,(0.,0.,1.07))
cam=link(bpy.data.cameras.new('Portrait   |   60 mm'),'Portrait',(0,-4.28,1.624),camera)
cam.data.clip_end=400.;cam.data.lens=60;cam.data.passepartout_alpha=1.;aim(cam,(0,0,.906));s.camera=cam
orbit=link(None,'Turntable  |  one circuit in 25 seconds',(0,0,0),camera);cam.parent=orbit
for frame,v in [(1,-.102),(601,tau-.102)]:
    orbit.rotation_euler.z=v
    orbit.keyframe_insert('rotation_euler',index=2,frame=frame)
loop(orbit)
for name,frame in [('Front',1),('Right',151),('Back',301),('Left',451)]:
    s.timeline_markers.new(name,frame=frame)
guide=bpy.data.texts.new('01  •  Walking pair')
guide.write("""Two Fans    /    The Landing After the Game
These two spectators lead the audience through the courtyard. The original
characters, clothes, armatures and secondary movement are shared here as
an editing example. Bodies move in place above a pair of treadmill belts.
Each belt uses keyed shader coordinates. The camera circles every 600
frames. The two performances and the camera repeat together after 1800
frames, or 75 seconds at 24 frames per second.

In the Outliner, select either Rig. Enable overlays. Use Pose Mode to change
a joint. To adjust individual details, select the Fan mesh and inspect its
shape keys. Use the Select | groups in Edit Mode to isolate the face, hands
or shoes. Each character's rest pose and per-pose residual keys work together
with the live rig. The first and last keys match.

The Georgia fan strides every 25 frames and the Florida fan every 24.
Their glances and expressions repeat over three strides (75 and 72 frames).
For forward motion, slide the rig along -Y by Meter per frame each tick.
Use linear interpolation. Move both characters by moving their rigs.
 The corresponding GLB files are demonstrations with simpler
materials and relative morph targets for integer-frame playback.

Head, limb and morph data from MakeHuman Community MPFB. Remapped skin
textures from the CC0 MakeHuman system assets. Fictional facial references
made with OpenAI image generation. See Sources.md for the full credits.
https://github.com/makehumancommunity/mpfb2
""")
guide.use_fake_user=True;guide.cursor_set(0)
for scr in bpy.data.screens:
    for a in scr.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active;sp.overlay.show_overlays=False
            sp.shading.color_type='MATERIAL';sp.shading.type='SOLID'
            sp.camera=cam;sp.region_3d.view_perspective='CAMERA'
            sp.region_3d.view_camera_zoom=4.
            sp.region_3d.view_distance=3.;sp.region_3d.view_location=(0,0,.91)
        elif a.type=='TEXT_EDITOR':a.spaces.active.text=guide
s.frame_set(1)
bpy.context.view_layer.update()
print('Library entries after append',[(lib.name,lib.users) for lib in bpy.data.libraries],flush=True)
assert all(o.library is None and (not o.data or o.data.library is None) for o in s.objects)
for lib in list(bpy.data.libraries):
    assert not any(item.library==lib for item in bpy.data.user_map().keys())
    bpy.data.libraries.remove(lib)
assert not bpy.data.libraries
# Appending keeps weak references for reuse. Local copies prevent even weak
# path references from pointing back at the working scene in the sample.
for kind in ['Material','Armature','Mesh','Image']:
    for ref in list(bpy.data.user_map().keys()):
        if type(ref).__name__!=kind or not ref.library_weak_reference:continue
        prev=ref.name
        copy=ref.copy()
        ref.name='Imported | '+prev;copy.name=prev
        ref.user_remap(copy)
bpy.data.orphans_purge(do_recursive=True)
assert not bpy.utils.blend_paths(absolute=True,packed=False)
share_location=directory
exec((base/'scripts'/'portability.py').read_text(encoding='utf-8-sig'))
bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True,relative_remap=False)
print('Saved',file.name,file.stat().st_size,len(s.objects),'objects')
