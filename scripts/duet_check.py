"""Check the two-person motion study apart from the city. Add 'preview' for a CPU proof."""
import bpy,json,sys
import numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[1]
s=bpy.context.scene
bodies=sorted([o for o in s.objects if o.get('Performance seed')],key=lambda x:x.name)
assert len(bodies)==2
if "portable" in sys.argv:
    assert all(not any([s.render.use_stamp_filename, s.render.use_stamp_date, s.render.use_stamp_hostname]) for s in bpy.data.scenes)
    print("Render path and machine stamps switched off",flush=True)
print('Paths',list(bpy.data.libraries),list(set(bpy.utils.blend_paths(absolute=True,packed=False)))[:6])
from collections import Counter
print('Relocation',Counter(type(q).__name__ for q in bpy.data.user_map().keys() if q.library_weak_reference),flush=True)
bpy.ops.file.report_missing_files()
assert not bpy.data.libraries and not bpy.utils.blend_paths(absolute=True,packed=False)
def points(ob,dg):
    p=ob.evaluated_get(dg).data.vertices
    a=np.empty((len(p),3),'f');p.foreach_get('co',a.ravel())
    return a
sys.path.insert(0,str(root/'scripts'))
from anklecheck import Socks
def ids(o,name):
    idx=o.vertex_groups[name].index
    return np.array([v.index for v in o.data.vertices if any(g.group==idx for g in v.groups)])
for ob in bodies:
    rig=ob.parent
    assert len(rig.data.bones)==15 and ob.modifiers[0].object==rig
    n=ob.get('Performance period',ob['Gait period'])
    s.frame_set(1)
    dg=bpy.context.evaluated_depsgraph_get()
    p0=points(ob,dg)
    print(ob.name,n,p0.min(0),p0.max(0))
    s.frame_set(n+1)
    assert np.allclose(p0,points(ob,dg),atol=.0001)
    motion=[]
    socks=Socks(ob,ids)
    for f in range(1,1+n):
        s.frame_set(f)
        motion.append(float(np.linalg.norm(p0-points(ob,dg),axis=1).max()))
        for fraction in (0.,.13,.50,.87):
            s.frame_set(f,subframe=fraction)
            socks.check(points(ob,dg),f+fraction)
    print('Cuffs',socks.record(),flush=True)
    assert not socks.missed and socks.contacts==n*8
    print('Peak excursion',max(motion),'metres')
    assert rig.animation_data and rig.animation_data.action and max(motion)>.24
    assert s.frame_end==1800
    s.frame_set(s.frame_end+1)
    assert np.allclose(p0,points(ob,dg),atol=.0001)
s.frame_set(1)
print('VERIFIED',flush=True)
if 'preview' in sys.argv or 'print' in sys.argv:
    s.render.use_overwrite=True
    s.cycles.device='CPU'
    s.cycles.samples=8 if 'preview' in sys.argv else 48
    s.cycles.denoising_use_gpu=False
    if 'optix' in sys.argv:
        prefs=bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type='OPTIX'
        prefs.refresh_devices()
        for d in prefs.devices:d.use=d.type=='OPTIX'
        assert any(d.use for d in prefs.devices)
        s.cycles.device='GPU'
        s.cycles.samples=128
        s.cycles.use_adaptive_sampling=True
        s.cycles.adaptive_threshold=.008
        s.cycles.adaptive_min_samples=32
        s.cycles.denoiser='OPENIMAGEDENOISE'
        s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
        s.cycles.denoising_quality='HIGH'
        print('OptiX portrait',s.cycles.samples,flush=True)
    s.render.image_settings.color_depth='8' if 'preview' in sys.argv else '16'
    s.render.resolution_percentage=26 if 'preview' in sys.argv else 100
    for f in ([1,227] if 'preview' in sys.argv else [6]):
        s.frame_set(f)
        s.render.filepath=str(root/'Cast'/('Portrait.png' if 'print' in sys.argv else 'Proof-%04d.png'%f))
        bpy.ops.render.render(write_still=True)


