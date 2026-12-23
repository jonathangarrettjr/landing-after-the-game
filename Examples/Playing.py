"""Study ten seconds of guitar and bass playing with six camera angles.

Run through Blender in a fresh background process. Only two musicians,
their instruments and their controls enter the studio. The source file
is read through Blender's append API. It is never saved or changed.

Use f=2691,2794 for two frames, or start=2641 end=2880 for the whole study.
The examples in BUILD.md use the shot timings in the finished edit.
"""
from pathlib import Path
import bpy, sys, math, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion
studio=Path(__file__).resolve().parents[1]
work=studio/'work'
sys.path.insert(0,str(studio/'scripts'))
from string_links import binding
from fingerboard import instrument
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def option(name,default=None):
    return next((q[len(name)+1:] for q in args if q.startswith(name+'=')),default)

src=work/option('scene','Performance Master.blend')
if not src.is_file():
    raise FileNotFoundError('Build the camera master or supply scene=PATH as described in BUILD.md')
folder=work/'playing'
preset=option('label','concert')
if not preset or Path(preset).name!=preset or preset in ('.','..'):
    raise ValueError('Choose a single folder name for label.')
target=folder/preset
target.mkdir(exist_ok=True,parents=True)
if not (0.<float(option('scale','1'))<=2.):
    raise ValueError('Set scale above 0 and no higher than 2.')

def setframe(pos):
    scene.frame_set(math.floor(pos),subframe=float(pos%1))
    return bpy.context.evaluated_depsgraph_get()
def norm(x):return x/np.maximum(1.e-9,np.linalg.norm(x,axis=-1,keepdims=True))
scene=bpy.context.scene
if bpy.data.filepath:raise RuntimeError('Start from Blender --factory-startup with no project loaded.')
for o in list(scene.objects):bpy.data.objects.remove(o,do_unlink=True)
roles=option('who','guitar,bass').split(',')
with bpy.data.libraries.load(str(src),link=False) as (data,got):
    got.objects=[name for name in data.objects if (name.startswith('Live • ') or (name.startswith('Phrasing  /  ')) or name.startswith('Band  /  '))and any(r in name.lower()for r in roles)]
for o in got.objects:
    p=o
    while p:
        if p.name not in scene.objects:scene.collection.objects.link(p)
        p=p.parent
artists={o['Role']:o for o in got.objects if o.get('Role') in roles}
assert set(artists)==set(roles)

def camera_setup():
    sc=scene
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=int(option('spp','10'))
    sc.cycles.use_denoising=True
    sc.render.use_persistent_data=True
    sc.render.resolution_percentage=100
    sc.render.use_compositing=False
    sc.render.image_settings.file_format='PNG'
    sc.render.film_transparent=False
    sc.render.use_file_extension=True
    canvas=bpy.data.worlds.new('Soft grey')
    sc.world=canvas
    if not canvas.node_tree:canvas.use_nodes=True
    cam=bpy.data.objects.new('Fret study',bpy.data.cameras.new('Detail camera'))
    sc.collection.objects.link(cam)
    sc.camera=cam
    cam.data.type='PERSP'
    cam.data.clip_start=.01
    cam.data.clip_end=50.
    return cam

for name,ob in artists.items():
    print(name,len(binding(scene,name)),'indexed offsets',flush=True)
    assert ob.modifiers.get('Finish / playing hands').show_render
    lock=ob.modifiers.get('Finish / soften locks')
    if lock:lock.show_render=lock.show_viewport=False
def setup():
    cam=camera_setup()
    sc=scene
    sc.render.fps=24
    sc.cycles.max_bounces=3
    sc.cycles.diffuse_bounces=1
    sc.cycles.glossy_bounces=2
    sc.frame_start=1
    sc.frame_end=3072
    sc.render.use_motion_blur=True
    sc.render.motion_blur_shutter=.164
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.use_animated_seed=False
    sc.cycles.use_light_tree=True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.024,.043,.091,1.)
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=.43
    for role in roles:
        xyz,A,L=instrument(role)
        u,v,t=A
        rig=[(-.47,1.11,1.74,(1.,.632,.389),71.,.98),
             (1.42,.61,.58,(.42,.724,1.),47.,.84),
             (.54,.65,-.72,(.29,.65,1.),80.,.89),
             (-.14,-.68,.64,(1.,.446,.275),9.,.74)]
        for i,(x,y,z,c,power,width) in enumerate(rig):
            name=role+str(i)
            lamp=bpy.data.lights.new(name,'AREA')
            lamp.shape='DISK'
            light=bpy.data.objects.new(name,lamp)
            sc.collection.objects.link(light)
            light.location=xyz+x*u+y*v+z*t
            light.rotation_euler=(Vector(xyz+.256*u)-light.location).to_track_quat('-Z','Y').to_euler()
            light.data.energy=power*(.772 if role=='guitar' else (.95 if i==1 else 1.09))
            light.data.color=c;light.data.size=width
            if i==2:light.data.shape='RECTANGLE';light.data.size_y=.23
        # Soft low fill on the neck, flagged away from the white pickguard.
        light=bpy.data.lights.new(role+' bounce','AREA')
        bounce=bpy.data.objects.new('Fingerboard fill',light)
        scene.collection.objects.link(bounce)
        bounce.location=xyz+.634*u-.398*v+.415*t
        bounce.rotation_euler=(Vector(xyz+.52*u)-bounce.location).to_track_quat('-Z','Y').to_euler()
        light.energy=2.11 if role=='guitar' else 8.16
        light.shape='DISK';light.size=.38;light.color=(.779,.859,1.)
        light.use_custom_distance=True
        light.cutoff_distance=.985
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure=-.48
    cam.data.sensor_width=36
    cam.data.sensor_fit='HORIZONTAL'
    return cam
def views(f):
    if 2689<=f<2833:
        return [('guitar' if f<2761 else 'bass',k) for k in ('pluck','fret')]
    return [(role,'both')for role in ('guitar','bass')]
def film(cam,f,role,view):
    g=role=='guitar'
    key=str(f)+'_'+role[0]+'_'+view
    dest=target/(key+'.png')
    mode=float(option('scale','1'))
    w,h=(1800,424) if view=='both' else (892,850)
    w=int(w*mode);h=int(h*mode)
    if 'resume' in args and dest.is_file() and dest.stat().st_size>10000:
        with dest.open('rb')as stream:hdr=stream.read(24)
        if int.from_bytes(hdr[16:20],'big')==w and int.from_bytes(hdr[20:24],'big')==h and dest.read_bytes()[-8:-4]==b'IEND':return
    xyz,A,L=instrument(role)
    u,v,t=A
    if view=='both':
        # Roll to keep both hands, the full bridge and the fingerboard in view.
        x=(f-2641)/47. if f<2689 else (f-2833)/47.
        delta=x if f<2689 else 1.-x
        P=np.array([.177 if g else .289,-.014,.046])
        D=norm(t+u*(-.055+.099*delta)+.142*v)
        ext=(.851 if g else 1.052)-.031*delta
        roll=.055 if g else .048
        focal=82.
    elif view=='pluck':
        delta=(f-(2689 if g else 2761))/71.
        P=np.array([.022 if g else .012,.0 if g else .025,.072])
        D=norm(t+(.814+.244*delta)*u+(-.97+.217*delta)*v)
        ext=.255-.012*delta
        roll=.054 if g else .108
        focal=76.
    else:
        delta=(f-(2689 if g else 2761))/71.
        P=np.array([.378 if g else .514,-.041,.024])
        D=norm(t+((.54-.29*delta) if g else (-.386-.15*delta))*u-v*((.286-.097*delta) if g else (.172+.061*delta)))
        ext=(.255 if g else .291)-.009*delta
        roll=.181 if g else .206
        focal=84.
    C=xyz+P@A
    dist=ext*focal/36.
    cam.data.lens=focal
    cam.location=C+dist*D
    # A positive roll raises the neck in the frame.
    z=D
    x=norm(u-z*(z@u))
    y=np.cross(z,x)
    camera=Matrix(np.stack([x,y,z],1).tolist())
    cam.rotation_mode='QUATERNION'
    cam.rotation_quaternion=camera.to_quaternion() @ Quaternion((0.,0.,1.),-roll)
    sc=scene
    sc.render.resolution_x=w
    sc.render.resolution_y=h
    sc.render.filepath=str(dest)
    t0=time.time()
    bpy.ops.render.render(write_still=True)
    print('Shot',key,round(time.time()-t0,2),'seconds',flush=True)
if __name__=='__main__':
    cam=setup()
    positions=option('f','')
    for frame in (list(map(int,positions.split(','))) if positions else range(int(option('start','2641')),1+int(option('end','2880')))):
        if not 2641<=frame<=2880:raise ValueError('Use frames 2641 through 2880')
        setframe(frame)
        for name,how in views(frame):
            if name in artists:film(cam,frame,name,how)
