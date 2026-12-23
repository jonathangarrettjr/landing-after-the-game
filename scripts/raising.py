"""Isolate the fan with the raised cup, including all motion, for a studio orbit.
Run in a factory scene after building the camera master. The optional argument
is the name of a saved film project inside work.
"""
from pathlib import Path
import os,sys,math
import bpy,numpy as np
from mathutils import Vector
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from headroom import local
from drape import Pattern
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
file=args[0] if args else "Performance Master.blend"
assert Path(file).name==file
s=bpy.context.scene
chosen={864}
def include(v):
    return v.startswith('Fan ') and int(v.split()[1]) in chosen
with bpy.data.libraries.load(str(base/'work'/file),link=False) as (a,b):
    b.objects=[v for v in a.objects if include(v.split(' |  ')[-1]) and (v.startswith('Fan ') or v.startswith('Head  |'))]
def attach(o):
    while o:
        if o.name not in s.objects:s.collection.objects.link(o)
        o=o.parent
actors={}
for o in b.objects:
    if o.name.startswith('Head'):attach(o);continue
    actors[int(o.name.split()[1])]=o
    attach(o)
    hook=o.modifiers.get('Fitted to head')
    if hook:attach(hook.object)
assert set(actors)==chosen, (chosen-set(actors),set(actors)-chosen)
def coords(me):
    pos=np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',pos.ravel())
    return pos
s.render.engine="CYCLES"
s.cycles.device='CPU'
s.cycles.samples=10
s.cycles.max_bounces=3
s.cycles.use_denoising=True
s.render.image_settings.file_format='PNG'
s.render.resolution_percentage=100
s.render.resolution_x=s.render.resolution_y=496
s.render.use_motion_blur=False
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world.use_nodes=True
bg=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs[0].default_value=(.105,.124,.169,1.)
bg.inputs[1].default_value=.6
for name in ('Cube','Light'):bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
cam=bpy.data.objects['Camera'];s.camera=cam
cam.data.type='ORTHO';cam.data.ortho_scale=.617
output=base/'Cast';output.mkdir(exist_ok=True)
lights=[]
for i,(color,power,size) in enumerate([((1.,.815,.672),26.,.72),((.533,.725,1.),16.,.97),((1.,.855,.728),28.,.48)]):
    light=bpy.data.lights.new('Box',type='AREA')
    light.energy=power;light.size=size;light.color=color
    o=bpy.data.objects.new('Lamp',light)
    s.collection.objects.link(o)
    lights.append(o)

r=s.render
c=s.cycles
r.use_persistent_data=True
r.image_settings.file_format='PNG'
r.image_settings.color_mode='RGB'
r.image_settings.color_depth='8'
r.image_settings.compression=12
r.use_motion_blur=False
r.use_stamp_filename=False
r.use_stamp_date=False
r.use_stamp_hostname=False
r.use_file_extension=True
r.filepath='//renders/Toast_###'
r.fps=24
r.fps_base=1.
c.use_adaptive_sampling=True
c.use_animated_seed=False
c.sample_clamp_indirect=4.
c.diffuse_bounces=1
c.glossy_bounces=1
c.transparent_max_bounces=5
c.denoiser='OPENIMAGEDENOISE'
r.resolution_x=1920;r.resolution_y=1080
c.adaptive_threshold=.019;c.samples=36;c.adaptive_min_samples=5
c.max_bounces=4;c.denoising_prefilter='ACCURATE';c.denoising_quality='HIGH'
r.use_motion_blur=False
actor=actors[864]
cut=Pattern(actor)
for ob in (actor,*actor.children):ob.hide_render=False;ob.hide_viewport=False
s.render.fps=24
s.frame_set(90)
bpy.context.view_layer.update()
def ev():
    return coords(actor.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
c0,a=local(ev(),cut)
z=a[2]
m=actor.matrix_world.copy()
print('POSE',a,c0,flush=True)
assert actor.get('Hood seam') and actor.get('Cup wrist')
for ob,name in zip([cam,*lights],['Camera  |  A toast','Softbox  |  Key','Softbox  |  Fill','Softbox  |  Rim']):
    ob.name=name
    ob.rotation_mode='QUATERNION'
s.name='The Landing  |  A toast'
s.frame_start=1
s.frame_end=244
last={}
for i in range(1,245):
    s.frame_set(i)
    j=(i-1.)/243.
    h=.43*j+.57*(3.-2.*j)*j*j
    ang=math.radians(-48.+196.*h)
    up=.043+.189*h
    xyz=np.array([np.sin(ang),np.cos(ang),up])
    shift=np.array([np.cos(ang),-np.sin(ang),0.])
    aim=c0+np.array([.062,.048,-.168])@a
    origin=m@Vector(aim)
    cam.data.ortho_scale=1.761-.119*math.sin(math.pi*h)
    for k,obj in enumerate([cam,*lights]):
        offs=[xyz*2.,xyz*.715+shift*.512+[0.,0.,.495],xyz*.421-shift*.80+[0.,0.,.297],-xyz*.551-shift*.422+[0.,0.,.515]][k]
        obj.location=origin+(m.to_3x3()@Vector(offs@a))
        rotation=(origin-obj.location).to_track_quat('-Z','Y')
        if obj in last and rotation.dot(last[obj])<0.:rotation.negate()
        last[obj]=rotation.copy()
        obj.rotation_quaternion=rotation
        obj.keyframe_insert(data_path='location')
        obj.keyframe_insert(data_path='rotation_quaternion')
    cam.data.keyframe_insert(data_path='ortho_scale')

for title,f in [('Rest',21),('Raising the cup',92),('Grip',105),('The cuff',155),('The hood',204),('Across the collar',227)]:
    s.timeline_markers.new(title,frame=f)
s['Subject']='Fan 864 from The Landing After the Game'
s['Action']='Two 122-frame gestures in a 244-frame studio orbit'
s['Editing']='The cup follows Hand.R. The matching edges on the hood and collar use separate points.'
s['Location']='Original site coordinates retained for editing.'
s.frame_set(105)
s.sync_mode='FRAME_DROP'
bpy.context.view_layer.update()
for ob in s.objects:ob.select_set(False)
actor.select_set(True)
bpy.context.view_layer.objects.active=actor
for screen in bpy.data.screens:
    for region in screen.areas:
        if region.type!='VIEW_3D':continue
        space=region.spaces.active
        space.overlay.show_overlays=False
        space.shading.type='SOLID'
        space.shading.color_type='MATERIAL'
        space.shading.show_cavity=True
        space.clip_start=.008
        space.camera=cam
        if space.region_3d:
            space.region_3d.view_location=origin
            space.region_3d.view_distance=1.62
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=9.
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
share_location=output
exec((base/'scripts'/'portability.py').read_text(encoding='utf-8-sig'))
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
out=output/'A Toast.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=False)
print('Saved',out.name,len(bpy.data.objects),'objects,',out.stat().st_size,'bytes')
