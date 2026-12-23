"""Inspect the tabletop architecture and optionally render its 24 second orbit.
Use after building the study via scripts/landing.py -- tabletop.
"""
import bpy,sys,math,json,time,zlib,struct
from pathlib import Path
from mathutils import Vector
from itertools import product
import numpy as np
root=Path(__file__).resolve().parents[1]
arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
s=bpy.context.scene
print('Reading',Path(bpy.data.filepath).name,flush=True)
assert len(bpy.data.scenes)==1 and not bpy.data.libraries
assert not bpy.utils.blend_paths(absolute=True,packed=False)
assert all(i.packed_file for i in bpy.data.images if i.source=='FILE')
assert all(f.packed_file or f.filepath=='<builtin>' for f in bpy.data.fonts)
assert len(bpy.data.texts)==4
assert not s.render.use_stamp_filename and not s.render.use_stamp_hostname
assert s.render.resolution_x==1920 and s.render.resolution_y==1280
assert s.frame_end==576 and s.render.fps==24
assert all(k.get('Performance seed') is None for k in s.objects)
root_part=next(o for o in s.objects if o.name.startswith('02    Model scale'))
hoist=next(o for o in s.objects if o.name.startswith('01    Lift'))
roof=[m for o in hoist.children for m in o.modifiers if m.type=='ARRAY' and m.count==48]
telescopes=[o for o in s.objects if o.name.startswith('Extend  /')]
assert len(roof)==6 and all(v.offset_object.parent==hoist for v in roof)
assert len(telescopes)==4 and len(hoist.children)>42
assert max(abs(z-.004) for z in root_part.scale)<.00001
assert not any('performance' in ob.name.lower() for ob in s.objects)
meta=dict(objects=len(s.objects),meshes=len(bpy.data.meshes),crown_components=len(hoist.children),materials=len(bpy.data.materials),cameras=len(bpy.data.cameras),total=Path(bpy.data.filepath).stat().st_size)
print(meta,flush=True)
def coords(obj):
    mat=np.asarray(obj.matrix_world)
    return np.array(list(obj.bound_box))@mat[:3,:3].T+mat[:3,3]
s.frame_set(1)
camera=s.camera
# Check every projected frame of the 1/250 model including the contact feet.
if 'check' in arg:
    lifts=[o for o in hoist.children if o.type in ('MESH','FONT')]
    fixed=[o for o in root_part.children_recursive if o.type in ('MESH','FONT') and o.parent!=hoist and o not in telescopes]
    moving=np.vstack([coords(o) for o in lifts])
    still=np.vstack([coords(o) for o in fixed])
    locs=[];size=[];peak=0.;pin=0.
    for i in range(1,578):
        s.frame_set(i)
        z=hoist.matrix_world.translation.z
        assert -1.e-6<=z<=.144001
        cam=np.asarray(camera.matrix_world.inverted())
        scale=camera.data.ortho_scale
        p=moving.copy();p[:,2]+=z
        u=np.vstack([p,still])@cam[:3,:3].T+cam[:3,3]
        q=float((np.abs(u[:,:2])*[2,3]/scale).max())
        peak=max(peak,q)
        locs.append(np.asarray(camera.matrix_world).copy())
        size.append(scale)
        assert (u[:,2]<-.05).all() and (u[:,2]>-10.).all()
        for o in telescopes:
            top=o.matrix_world@Vector((0.,0.,1.))
            pin=max(pin,abs(top.z-z-.004*10.38))
    vel=np.diff(locs,axis=0)
    print('Aperture',round(peak,5),'max, scale change',max(abs(np.diff(size))),'curvature',max(abs(np.diff(size,n=2))),'closure',np.abs(locs[0]-locs[-1]).max(),'guide error',pin,flush=True)
    assert peak<1. and pin<.00001
    assert np.max(np.abs(locs[0]-locs[-1]))<.0001 and abs(size[0]-size[-1])<.0001
    assert abs(hoist.location.z)<1.e-5
    s.frame_set(1)

def valid(p):
    if not p.exists() or p.stat().st_size<100000:return False
    with p.open('rb') as f:
        if f.read(8)!=b'\x89PNG\r\n\x1a\n':return False
        while True:
            a=f.read(8)
            if len(a)!=8:return False
            n,tag=struct.unpack('>I4s',a)
            if n>100000000:return False
            data=f.read(n)
            check=f.read(4)
            if len(check)!=4 or struct.unpack('>I',check)[0]!=zlib.crc32(tag+data):return False
            if tag==b'IHDR' and struct.unpack('>II',data[:8])!=(1920,1280):return False
            if tag==b'IEND':return True
def render(folder,frames,limit,prefix,width=1920):
    s.render.use_overwrite=True
    s.cycles.samples=limit
    if 'gpu' in arg:
        pref=bpy.context.preferences.addons['cycles'].preferences
        pref.compute_device_type='OPTIX';pref.refresh_devices()
        for d in pref.devices:d.use=d.type=='OPTIX'
        assert any(d.use for d in pref.devices)
        s.cycles.device='GPU';s.cycles.denoising_use_gpu=True
    else:s.cycles.device='CPU'
    s.render.resolution_x=width;s.render.resolution_y=2*width//3
    s.render.use_persistent_data=True
    folder.mkdir(parents=True,exist_ok=True)
    for i in frames:
        path=folder/(prefix+'_%04d.png'%i)
        if width==1920 and 'replace' not in arg and valid(path):continue
        s.frame_set(i)
        t=time.perf_counter()
        s.render.filepath=str(path)
        bpy.ops.render.render(write_still=True,scene=s.name)
        if width==1920:assert valid(path)
        print('Turntable',i,'samples',limit,'seconds',round(time.perf_counter()-t,3),flush=True)
frames=[int(x) for x in arg if x.isdigit()]
if 'proof' in arg:render(root/'work'/'table-study',frames or [1,212,349,506],8,'Detail',960)
if 'prints' in arg:render(root/'Study',frames or [1,506],84,'Table')
if 'orbit' in arg:
    s.render.image_settings.color_mode='RGB'
    samples=next((int(a.split('=')[1]) for a in arg if a.startswith('spp=')),20)
    render(root/'work'/'table-roll',range(frames[0],frames[1]+1) if frames else range(1,577),samples,'Table')
print('Checked',s.name,flush=True)
