"""Native 3840 x 2160, camera-marker bound. Use in Blender after loading the saved scene."""
import bpy,sys,time,math,os
from pathlib import Path
from math import sqrt
home=Path(__file__).resolve().parents[1]
s=bpy.context.scene
argv=sys.argv[sys.argv.index('--')+1:]
if not any(m.camera for m in s.timeline_markers):
    exec((home/'scripts'/'tour.py').read_text(encoding='utf-8-sig'))
    bind_tour()
data=bpy.context.preferences.addons['cycles'].preferences
chosen='CPU'
if 'cpu' not in argv:
    for acc in ('OPTIX','METAL','HIP','CUDA','ONEAPI'):
        try:
            data.compute_device_type=acc;data.refresh_devices()
            for device in data.devices:device.use=device.type==acc
            if any(dev.use for dev in data.devices):
                chosen=acc
                break
        except (TypeError,AttributeError,RuntimeError):pass
print('Device',chosen,flush=True)
c=s.cycles
r=s.render
c.device='GPU' if chosen!='CPU' else 'CPU';c.use_denoising=True
r.compositor_device=c.device
r.use_sequencer=False
r.use_compositing=True
r.resolution_x=3840;r.resolution_y=2160;r.resolution_percentage=100
r.image_settings.file_format='PNG';r.image_settings.color_depth='8'
r.image_settings.color_mode='RGB';r.image_settings.compression=16  # Light, lossless compression of the native 16-bit plates
r.use_persistent_data=True
r.use_motion_blur='still' not in argv
r.motion_blur_shutter=.371
r.threads_mode='FIXED';r.threads=min(4 if chosen=='CPU' and 'proofcpu' in argv else 12,max(1,os.cpu_count() or 4))
r.use_placeholder=False;r.use_overwrite=True
c.use_adaptive_sampling=True;c.adaptive_min_samples=3
c.use_auto_tile=False;c.tile_size=4096
c.denoiser='OPENIMAGEDENOISE';c.denoising_use_gpu=(chosen!='CPU')
c.denoising_prefilter='FAST';c.denoising_quality='BALANCED'
c.max_bounces=2;c.diffuse_bounces=1;c.glossy_bounces=1;c.transparent_max_bounces=5
c.sample_clamp_indirect=4.0
c.adaptive_threshold=.064
c.samples=16
c.use_animated_seed=False
if 'dense' in argv:
    c.samples=24;c.adaptive_threshold=.046;c.max_bounces=3;c.glossy_bounces=2
if 'lite' in argv:
    c.samples=12;c.adaptive_threshold=.071
for override in argv:
    if override.startswith('samples='):c.samples=int(override.split('=')[1])
    if override.startswith('blur='):r.motion_blur_shutter=float(override.split('=')[1])
    if override.startswith('noise='):c.adaptive_threshold=float(override.split('=')[1])
if 'fast' in argv:c.denoising_quality='FAST'
if 'quality' in argv:c.denoising_quality='HIGH'
if 'prefilter' in argv:c.denoising_prefilter='ACCURATE'
if 'optix' in argv:c.denoiser='OPTIX'
if 'nobrush' in argv:r.use_motion_blur=False
if 'noengineblur' in argv:
    # Frame-by-frame camera blur, excluding per-vertex geometry velocity.
    for ob in s.objects:
        if ob.type=='MESH' and ob.data.shape_keys:ob.cycles.use_deform_motion=False
if 'crop' in argv:
    r.use_border=True;r.use_crop_to_border=True
    r.border_min_x=.21;r.border_max_x=.79;r.border_min_y=.053;r.border_max_y=.947
if 'best' in argv:
    c.max_bounces=5;c.diffuse_bounces=2;c.glossy_bounces=3;c.transparent_max_bounces=8
    c.samples=max(96,c.samples);c.adaptive_threshold=.013;c.adaptive_min_samples=12
    c.denoising_prefilter='ACCURATE';c.denoising_quality='HIGH';r.use_motion_blur=False
    r.image_settings.compression=30
if 'sixteen' in argv:r.image_settings.color_depth='16'
if 'half' in argv:r.resolution_percentage=50
if 'small' in argv:r.resolution_percentage=25
if 'tiny' in argv:r.resolution_percentage=15
for m in bpy.data.materials:m.cycles.emission_sampling='NONE'
for lamp in bpy.data.lights:
    lamp.use_custom_distance=True
    lamp.cutoff_distance=min(149,max(5.7,2.4*sqrt(lamp.energy)))
def before(ss,*args):
    global stamp
    stamp=time.perf_counter()
    print('Frame',ss.frame_current,ss.camera.name,'samples',ss.cycles.samples,'blur',int(ss.render.use_motion_blur),flush=True)
def after(ss,*args):
    print('Written',ss.frame_current,round(time.perf_counter()-stamp,2),time.strftime('%H.%M.%S'),flush=True)
# Match the final hardware fitted in the self-contained project.
if 'earlier_hardware' not in argv:
    import hashlib
    build_hardware=(home/'scripts'/'deck.py').read_bytes()
    exec(compile(build_hardware,'deck.py','exec'))
    finish_stage(s)
    print('Fitted stage',hashlib.sha256(build_hardware).hexdigest(),flush=True)
bpy.app.handlers.render_pre.append(before)
bpy.app.handlers.render_write.append(after)
directory=next((v[1:] for v in argv if v.startswith('@')),'frames')
folder=home/'work'/directory
folder.mkdir(exist_ok=True,parents=True)
r.filepath=str(folder/'JAX_####')
# Retain the animated hair guides in the long shots. The close grooming
# modifiers add surface rounding and individual strands only the concert
# cameras can resolve. This switch is temporary and never saved.
if 'scalpguides' in argv:
    for ob in s.objects:
        if ob.get("Hand contour") and not ob.get("Fretwork"):
            mod=ob.modifiers.get('Finish / playing hands')
            if mod:mod.show_render=mod.show_viewport=False
        if ob.get('Comb start') is not None:
            mod=ob.modifiers.get('Finish / soften locks')
            if mod:mod.show_render=mod.show_viewport=False
assert folder.resolve().is_relative_to(home/'work')
ranges=[tuple(map(int,v.split('-'))) for v in argv if v[0].isdigit()]
if 'instances' in argv:exec((home/'scripts'/'instances.py').read_text(encoding='utf-8-sig'))
if 'plates' in argv:
    exec((home/'scripts'/'folio.py').read_text(encoding='utf-8-sig'))
    plates(s,folder,argv)
    ranges=[]
exec((home/'scripts'/'cast_visibility.py').read_text(encoding='utf-8-sig'))
for rg in ranges:
    start,end=rg[0],rg[-1]
    s.frame_start=1;s.frame_end=end;s.frame_start=start
    s.frame_set(start)
    if 'match' in argv:
        # A proof from each camera can use production sampling in a single session.
        import json
        shots=json.loads((home/'scripts'/'shots.json').read_text(encoding='utf-8-sig'))
        shot=next(q for q in shots if q['start']<=start<=q['end'])
        assert end<=shot['end']
        c.samples=shot['spp']
        c.adaptive_threshold=.064
        r.motion_blur_shutter=.371
        for setting in shot['options']:
            if setting.startswith('noise='):c.adaptive_threshold=float(setting[6:])
            if setting.startswith('blur='):r.motion_blur_shutter=float(setting[5:])
    hidden=mask_visitors(s,start,end) if 'visibility' in argv else []
    distant=distant_deformation(s,start,end) if 'distant' in argv else []
    print('Range',start,end,flush=True)
    bpy.ops.render.render(animation=True)
    for ob in hidden:ob.hide_render=False
    for ob in distant:ob.cycles.use_deform_motion=True
print('Complete',ranges,flush=True)
