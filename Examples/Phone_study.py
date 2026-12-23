"""Two views of a spectator's phone from The Landing After the Game.

Run in a fresh background session from the project source with Blender 5.3.
    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P Examples/Phone_study.py -- 891 preview
For the second example use number 739. 'loop' writes both angles at 24 fps.
No changes are saved to the source file. See gallery/Phones.md for all 127 people.
"""
from pathlib import Path
import sys, math, time
import bpy
import numpy as np
from mathutils import Vector, Matrix

base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
import contact_fit
from drape import coordinates,unit
from sidefit import section,regions
from hinge_test import trace
from surface_index import activate

s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:] if '--'in sys.argv else []
assert not bpy.data.filepath,'Use a fresh background session.'
def option(name,default):
    return next((e.split('=',1)[1]for e in args if e.startswith(name+'=')),default)

selected={int(v) for v in args if v.isdigit()}or {891}
preview='preview'in args
threads=max(1,min(24,int(option('threads','5'))))
source=base/'work/Performance Master.blend'
if not source.exists():
    source=base.parent/'The Landing After the Game.blend'
source=Path(option('source',str(source))).resolve()
assert source.is_file() and source.suffix.lower()=='.blend','Supply source=path or build the camera master.'
directory=base/'work'/'phone_study'
assert (base/'work').resolve().is_relative_to(base) and directory.resolve().is_relative_to(base/'work')
mode='check' if preview else 'full'
def wanted(n):
    if not n.startswith(('Fan ','Head  |  Fan ')):return False
    return int(n.split('Fan')[-1].split()[0]) in selected

with bpy.data.libraries.load(str(source),link=False) as (a,b):
    b.objects=[k for k in a.objects if wanted(k)]
def link(o):
    while o:
        if o.name not in s.objects:s.collection.objects.link(o)
        o=o.parent
for obj in b.objects:link(obj)
people=[o for o in b.objects if o.get('Performance seed') and o.get('Palm heel')]
numbers={int(o.name.split()[1])for o in people}
if selected!=numbers:raise ValueError('Use phone holders from gallery/Phones.md. Check '+str(sorted(selected-numbers)))
for obj in people:
    for m in obj.modifiers:
        if m.type=='HOOK':link(m.object)
s.frame_set(1)
# Remove only the visibility animation from these in-memory copies.
for obj in s.objects:
    curves=obj.animation_data
    if curves and curves.action:
        for layer in curves.action.layers:
            for strip in layer.strips:
                bank=strip.channelbag(curves.action_slot)
                if bank:
                    for fc in bank.fcurves:
                        if fc.data_path in ('hide_render','hide_viewport'):fc.mute=True
    obj.hide_render=True

s.render.engine='CYCLES'
s.cycles.device='CPU'
s.cycles.samples=6 if preview else 18
s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.denoising_use_gpu=False
s.cycles.max_bounces=3;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
s.cycles.use_adaptive_sampling=False
s.cycles.sample_clamp_indirect=3.5
s.render.threads_mode='FIXED';s.render.threads=threads
s.render.use_compositing=False

s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Blue')

def emit(d):
    o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o);return o
def aimLamp(ob,pos,target):
    ob.location=Vector(pos)
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
camera=s.camera=emit(bpy.data.cameras.new("Hand study"))
camera.data.type='ORTHO';camera.data.ortho_scale=.723
camera.data.clip_start=.001;camera.data.clip_end=6.
lights=[]
for rgb,power,size in [((1,.872,.738),10.,.65),((.53,.65,1.),10.,.79),((1.,.56,.33),10.,.32)]:
    D=bpy.data.lights.new('Studio','AREA')
    D.shape='DISK';D.size=size;D.color=rgb;D.energy=power
    lights.append(emit(D))
s.world.color=(.04,.055,.081)

def view(ax,ver,tgt,scale):
    z=unit(ax)
    r=unit(np.cross(ver,z))
    u=unit(np.cross(z,r))
    m=np.eye(4)
    m[:3,:3]=np.stack([r,u,z],axis=1);m[:3,3]=tgt+z*2.
    camera.matrix_world=Matrix(m.tolist())
    camera.data.ortho_scale=scale
    for lamp,p in zip(lights,[.64*z-.44*r+.37*u,.59*z+.72*r+.138*u,-.683*z+.41*r+.44*u]):
        aimLamp(lamp,tgt+p,tgt)

s.render.use_persistent_data=True
s.render.fps=24
s.cycles.seed=364
s.cycles.use_animated_seed=False
s.render.image_settings.compression=12
s.render.resolution_x,s.render.resolution_y=(376,326) if preview else (752,652)
s.render.dither_intensity=.85
s.frame_end=3072
s.render.image_settings.color_depth='8'
s.render.use_stamp=False
t0=time.perf_counter()

def pose(person,steps,handset):
    # Read the shoulder-to-wrist guides from the base mesh. Turn the
    # fingertip and case detail back on before rendering either view.
    for mod in steps:mod.show_viewport=False
    person.update_tag()
    ev=person.evaluated_get(bpy.context.evaluated_depsgraph_get())
    Q=np.array(ev.matrix_world)
    z=regions(person)
    _,sl=section(person.data,z=='Coat')
    xyz=coordinates(ev.data.vertices)
    assert len(xyz)==len(z)
    hand,ids,screen,style=handset
    cut,kind,idex,M=trace(person,z,sl,xyz,hand,style)
    line=(M@xyz[idex])@Q[:3,:3].T+Q[:3,3]
    shoulder,middle,wrist=line[0],line[4],line[-1]
    outside=unit((xyz[sl[1,0]].mean(0)-xyz[sl[0,0]].mean(0))@Q[:3,:3].T)
    if hand=='R':outside*=-1
    case,axes=contact_fit.phone_frame(xyz[screen]@Q[:3,:3].T+Q[:3,3],hand)
    # Separate the camera's rotation from small changes in shape during
    # interpolation. SVD is used for this camera only.
    u,sigma,vt=np.linalg.svd(axes)
    assert np.linalg.norm(axes@axes.T-np.eye(3))<.01
    activate(person)
    assert all(m.show_render and m.show_viewport for m in steps)
    return shoulder,middle,wrist,case,outside,u@vt

def study(person):
    n=int(person.name.split()[1])
    period=int(person['Performance period'])
    start=int(option('start','1136' if n==891 else '1'))
    mid=period//2
    frames=range(period) if 'loop'in args else [mid]
    dst=directory/mode/('fan-%04d-%04d'%(n,start))
    assert dst.resolve().is_relative_to(directory.resolve())
    if 'probe' not in args:dst.mkdir(parents=True,exist_ok=True)
    visible=[person]+[m.object for m in person.modifiers if m.type=='HOOK']
    for ob in visible:
        ob.hide_render=False
        ob.hide_viewport=False
        ob.visible_camera=True
    steps=[m for m in person.modifiers if m.name.startswith(('Finish / fingers.','Finish / case radius'))]
    handset=contact_fit.device(person)
    hand=handset[0]
    sc=person['Height m']/1.78
    up=np.array([0.,0.,1.])
    end=start+period-1
    assert 1<=start<=end<=3072
    print('Fan',n,hand,'frames',start,end,flush=True)
    wide=None
    for i in [mid]+list(frames):
        s.frame_set(start+i)
        shoulder,middle,wrist,case,across,axes=pose(person,steps,handset)
        dg=bpy.context.evaluated_depsgraph_get()
        assert not person.evaluated_get(dg).hide_render
        if wide is None:
            front=unit(np.cross(across,up))
            if hand=='R':front=-front
            if n==891:
                street=np.array([-42.97085189819336,91.92948150634766,1.6799999475479126])
                focus=.36*shoulder+.38*wrist+.26*middle
                wide=unit(.95*unit(street-focus)+.05*up)
            else:
                wide=unit(across*.96+.13*front+.045*up)
            aim=.48*shoulder+.40*case+.12*middle+.047*sc*up
            width=(1.012 if n in (739,891)else 1.22)*sc
            reference=shoulder
            continue
        # In the doorway study the first camera is stationary. On the
        # escalator track the shoulder so the subject stays on the plate.
        fixed=aim+(shoulder-reference)if n in (994,995,997,998) else aim
        v=i/(period-1.)
        travel=.93*v+.07*(.5-.5*math.cos(v*math.pi))
        angle=math.radians(8.+119.*travel+5.*math.sin(v*math.pi))
        if hand=='R':angle=math.radians(132.-125.*travel+3.*math.sin(v*math.pi))
        ex,ey,ez=axes
        orbit=unit(math.sin(angle)*ex+math.cos(angle)*ey+.086*ez+.66*max(0.,-math.cos(angle))**2*up)
        tight=.68*case+.32*wrist-.002*sc*up
        for name,axis,c,span in [('wide',wide,fixed,width),('tight',orbit,tight,.344*sc)]:
            file=dst/(f'{n}_{i:04d}_{name}.png')
            view(axis,up,c,span)
            camera.data.clip_start=.025
            if 'probe'in args:
                assert np.isfinite(np.array(camera.matrix_world)).all()
                continue
            if file.exists() and 'replace' not in args:continue
            assert not file.is_symlink() and file.resolve().parent==dst.resolve()
            s.render.filepath=str(file)
            bpy.ops.render.render(write_still=True)
            print(n,start+i,name,round(time.perf_counter()-t0,2),flush=True)
    for ob in visible:ob.hide_render=True

for obj in sorted(people,key=lambda o:o.name):study(obj)
print('Checked',len(people),'grips',flush=True)

