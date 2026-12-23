"""Make a 16 s moving study from Cast/Two Fans.blend in Blender background mode.
Use -- proof for an inexpensive contact sheet sequence. Use -- final for 384 film
frames. The library file is read only. All camera tracks are in metres.
"""
import argparse, math, sys, time, os
from pathlib import Path
import bpy
from mathutils import Vector
from math import sin, cos, radians

p=argparse.ArgumentParser()
p.add_argument("mode",choices=["proof","final","print","coverage"])
p.add_argument("--take",default="")
p.add_argument("--first",type=int,default=1)
p.add_argument("--last",type=int,default=384)
p.add_argument("--frames",type=int,nargs="+")
p.add_argument("--samples",type=int)
p.add_argument("--width",type=int)
p.add_argument("--gpu",action="store_true")
p.add_argument("--replace",action="store_true")
args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
base=Path(__file__).resolve().parents[1]
s=bpy.context.scene
assert sum(bool(o.get("Performance seed")) for o in s.objects)==2
assert not bpy.data.libraries and not bpy.utils.blend_paths(absolute=True,packed=False)
if os.name=="nt" and not args.gpu:
    import ctypes
    instance=ctypes.windll.kernel32
    instance.GetCurrentProcess.restype=ctypes.c_void_p
    instance.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
    try:instance.SetPriorityClass(instance.GetCurrentProcess(),0x00004000)
    except OSError:pass
proof=args.mode=="proof"
print_frame=args.mode=="print"
folder=base/'work'/'duet'/(args.take or args.mode)
folder.mkdir(exist_ok=True,parents=True)
if args.gpu:
    prefs=bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type="OPTIX"
    prefs.refresh_devices()
    for d in prefs.devices:d.use=d.type=="OPTIX"
    assert any(d.use for d in prefs.devices)
s.render.engine="CYCLES"
s.cycles.device="GPU" if args.gpu else "CPU"
s.cycles.denoising_use_gpu=args.gpu
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.037 if not print_frame else .018
s.cycles.samples=args.samples or (6 if proof else (96 if print_frame else 18))
s.cycles.adaptive_min_samples=min(s.cycles.samples,8)
s.cycles.max_bounces=4
s.cycles.diffuse_bounces=2
s.cycles.glossy_bounces=3
s.cycles.sample_clamp_indirect=3.
s.cycles.use_denoising=True
s.cycles.denoiser='OPENIMAGEDENOISE'
s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
s.cycles.denoising_prefilter='ACCURATE'
s.cycles.denoising_quality='HIGH'
s.cycles.seed=2028
s.cycles.use_animated_seed=False
s.render.use_persistent_data=True
s.render.use_overwrite=True
s.render.resolution_percentage=100
s.render.resolution_x=args.width or (704 if proof else (3840 if print_frame else 1920))
s.render.resolution_y=round(s.render.resolution_x*9/16)
s.render.image_settings.file_format="PNG"
s.render.image_settings.color_depth="8" if proof else "16"
s.render.image_settings.color_mode="RGB"
s.render.image_settings.compression=8
s.render.use_motion_blur=not print_frame
s.render.motion_blur_shutter=.291
s.view_settings.view_transform="AgX"
s.view_settings.look="AgX - Medium High Contrast"
s.view_settings.exposure=-.847
# A large warm key, blue edge and small eye light. Keep the moving belts legible.
s.world.color=(.011,.021,.047)
for ob in s.objects:
    if ob.type=="LIGHT":ob.hide_render=True
    if 'continuous cove' in getattr(ob.data,'name',''):
        v=ob.data.materials[0].node_tree.nodes.get("Principled BSDF")
        v.inputs['Base Color'].default_value=(.009,.016,.036,1)
        v.inputs['Roughness'].default_value=.83
        v.inputs['Specular IOR Level'].default_value=.177
def spot(name,xyz,target,energy,width,height,color):
    lamp=bpy.data.lights.new(name,'AREA')
    lamp.shape='RECTANGLE';lamp.size=width;lamp.size_y=height
    lamp.energy=energy;lamp.color=color
    ob=bpy.data.objects.new(name,lamp)
    s.collection.objects.link(ob)
    ob.location=xyz
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob
spot('K  |  gold',(-2.35,-1.876,3.37),(-.07,0,1.26),262.,1.34,1.69,(1.,.829,.715))
spot('F  |  bounce',(2.68,-1.74,1.918),(.13,0,1.4),48.,1.43,2.2,(.467,.632,1.))
spot('B  |  blue silk',(1.7,1.44,2.2),(.2,0,1.4),215.,.24,1.78,(.239,.461,1.))
spot('R  |  amber',(-1.68,.884,2.14),(-.53,0,1.44),124.,.287,1.41,(1.,.407,.128))
spot('Top',(0,.21,3.242),(0,0,.7),61.,1.91,.588,(.731,.838,1))
spot('Eye light',(.148,-1.986,1.803),(0,0,1.50),28.,.314,.146,(1.,.938,.892))
spot('Backdrop',(0,2.17,2.06),(0,4.92,1.16),211.,2.82,1.274,(.235,.482,1.))
cam=s.camera
cam.parent=None
cam.data.dof.aperture_blades=9
cam.data.clip_start=.025
# Each entry has an inclusive end frame, starting and ending camera parameters.
# aim xyz, azimuth, distance, elevation above aim, focal length, f-stop, focus offset.
shots=[
('Walk',96,(-.028,.022,.865,-34.,4.32,.439,37.4,10.,-.12),(.022,-.017,.864,2.,4.162,.511,38.1,10.,-.11)),
('Florida',168,(-.590,-.047,1.449,53.,1.304,.052,59.,5.,-.053),(-.518,-.04,1.422,-10.,1.485,.107,60.,5.,-.048)),
('Georgia',240,(.519,-.052,1.548,8.,1.532,.079,60.,5.3,-.049),(.58,-.072,1.565,-49.,1.335,.036,61.5,5.3,-.053)),
('Treads',288,(-.383,-.048,.201,-73.,1.673,.464,42.,8.,.057),(-.274,-.023,.224,-45.,1.897,.364,39.,8.,.031)),
('Pair',384,(.02,-.053,1.339,21.,2.721,.238,49.,8.1,-.046),(.007,-.05,1.343,-13.,2.542,.128,48.,8.1,-.038))]
def move(f):
    start=1
    for name,last,a,b in shots:
        if f<=last:break
        start=last+1
    assert start<=f<=last
    t=(f-start)/(last-start)
    u=t+.21*(t*t*(3-2*t)-t)
    x,y,z,angle,rise,high,lens,iris,offset=[world+(end-world)*u for world,end in zip(a,b)]
    pos=Vector((x,y,z))
    cam.location=pos+Vector((rise*sin(radians(angle)),-rise*cos(radians(angle)),high))
    cam.rotation_euler=(pos-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens
    cam.data.dof.use_dof=True
    cam.data.dof.aperture_fstop=iris
    cam.data.dof.focus_distance=(pos-cam.location).length+offset
    return name
def check_framing():
    import numpy as np
    import json
    from collections import defaultdict
    # Test the actual deformed mesh at every integer pose, including the
    # closest toe and most distant hair strand. Leave room for the screen edge.
    fans=sorted([o for o in s.objects if o.get("Performance seed")],key=lambda o:o.name)
    dg=bpy.context.evaluated_depsgraph_get()
    rows=defaultdict(list)
    floor=[]
    for f in range(1,385):
        s.frame_set(f)
        name=move(f)
        bpy.context.view_layer.update()
        lens=cam.calc_matrix_camera(dg,x=s.render.resolution_x,y=s.render.resolution_y)
        view=lens@cam.matrix_world.inverted()
        for ob in fans:
            obj=ob.evaluated_get(dg)
            seed=obj['Performance seed']
            P=np.empty((len(obj.data.vertices),3),dtype='f')
            obj.data.vertices.foreach_get('co',P.ravel())
            clr=np.asarray(obj.matrix_world)[2,:]
            h=P[:,0]*clr[0]+P[:,1]*clr[1]+P[:,2]*clr[2]+clr[3]
            floor.append((float(np.min(h)),seed,f))
            if name=='Treads':
                P=P[h<.162]
            if name in ['Pair','Florida','Georgia']:
                if (name=='Florida' and seed=='7801') or (name=='Georgia' and seed=='308'):continue
                P=P[h>1.287+(seed=='7801')*.116] if name!='Pair' else P[h>.992]
            m=np.asarray(view@obj.matrix_world,dtype='f')
            p=P.reshape(-1,3)
            vec=lambda i:p[:,0]*m[i,0]+p[:,1]*m[i,1]+p[:,2]*m[i,2]+m[i,3]
            w=vec(3)
            assert np.min(w)>0.
            u=(1.+vec(0)/w)*.5;v=(1.+vec(1)/w)*.5
            rows[name].append([f,int(seed),*[round(float(vv)*100,2) for vv in (u.min(),1.-u.max(),v.min(),1.-v.max())]])
    margins={name:[min((r[j],r[0],r[1]) for r in data) for j in range(2,6)] for name,data in rows.items()}
    for name,nums in margins.items():
        print(name,'L R B T, percent at frame and seed',nums,flush=True)
    worst=[(round(max(v[0] for v in floor if v[1]==seed)*1000,3),seed) for seed in ('7801','308')]
    print('Largest clearance, millimetres',worst)
    assert min(x[0] for vals in margins.values() for x in vals)>3.
    assert all(x[0]<4.5 for x in worst)
    (folder/'framing.json').write_text(json.dumps(dict(margins=margins,worst_clearance_mm=worst,rows=rows)),encoding='utf8')
if args.mode=='coverage':
    check_framing()
    frames=[]
elif args.frames:
    frames=args.frames
elif proof:
    frames=[1,48,96,97,132,168,169,204,240,241,264,288,289,336,384]
else:
    frames=range(args.first,args.last+1)
for f in frames:
    image=folder/f'Fan_{f:04d}.png'
    if image.is_file() and image.stat().st_size>33 and not args.replace:
        with image.open('rb') as check:
            check.seek(-8,2)
            if check.read()==b'IEND\xaeB`\x82':continue
    if args.mode=='final' and (folder/'hold.txt').exists():break
    tic=time.monotonic()
    s.frame_set(f)
    name=move(f)
    s.render.motion_blur_shutter=.202 if name=='Treads' else .26
    s.render.filepath=str(image)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    print('Walk',name,f,'samples',s.cycles.samples,'time',round(time.monotonic()-tic,3),flush=True)


