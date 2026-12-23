"""Inspect the saved Studio edition without modifying the project. Optional -- render, -- render cpu or -- render cpu draft.
For -- isolated use a relocated COPY with no renders directory next to it."""
import bpy,sys,json,hashlib,math,os
from pathlib import Path
from collections import Counter
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
source=Path(bpy.data.filepath)
if "portable" in sys.argv:
    assert all(not any([s.render.use_stamp_filename, s.render.use_stamp_date, s.render.use_stamp_hostname]) for s in bpy.data.scenes)
    print("Render path and machine stamps switched off",flush=True)
print('File size',source.stat().st_size)
out=root/'work'/'release'
out.mkdir(exist_ok=True)
isolated='isolated' in arg
film,prints=sorted(bpy.data.scenes,key=lambda s:s.name)
assert len(bpy.data.scenes)==2 and bpy.context.scene==film
assert film.frame_current==1804 and prints.frame_current==1804
assert film.camera['In']==1705 and prints.camera['Photograph']=='03_The_Balcony'
print('Open',bpy.context.workspace.name,film.camera.name,prints.camera.name)
assert len(film.objects)==len(prints.objects) and film.objects[0]==prints.objects[0]
assert not bpy.data.libraries and len(bpy.data.texts)==5
assert {s.name for s in bpy.data.workspaces}>={'Grand Tour','Site','Proofs','Notes'}
assert len(bpy.data.images)>28 and len(bpy.data.sounds)==1
m=film.sequence_editor.strips[0]
wav=root/'renders'/'Northbank, After Dark.wav'
h=lambda buf:hashlib.sha256(buf).hexdigest()
assert m.type=='SOUND' and m.left_handle==1 and m.right_handle==3073 and m.volume==1
assert m.sound.packed_file and h(m.sound.packed_file.data)==h(wav.read_bytes())
print('Audio verified',h(m.sound.packed_file.data),m.sound.filepath,flush=True)
proofs=[];tex=[]
for image in bpy.data.images:
    assert image.packed_file and min(image.size)>0,image.name
    assert image.filepath.startswith('//') and all(d.filepath.startswith('//') for d in image.packed_files)
    path=(root/image.filepath[2:]).resolve()
    assert path.is_relative_to(root) and path.is_file(),(image.name,image.filepath,path)
    if path.is_relative_to(root/'renders'/'Photographs'/'Share'):
        assert tuple(image.size)==(3840,2160)
        proofs.append(path.name)
    else:
        assert path.is_relative_to(root/'assets'/'portraits') or path.is_relative_to(root/'assets'/'cloth')
        tex.append(path.name)
    assert h(image.packed_file.data)==h(path.read_bytes()),image.name
assert len(set(proofs))==4
assert all('Northbank_'+t+'.png' in tex for t in 'ABCDEFG')
print('Packed proofs',len(proofs),'textures',len(tex),'checked against their source files')
for font in bpy.data.fonts:assert font.packed_file or font.filepath=='<builtin>',font.filepath
assert sum(bool(f.packed_file) for f in bpy.data.fonts)==4
assert all(p.startswith(('//','\\\\')) for p in bpy.utils.blend_paths(absolute=False,packed=True)),bpy.utils.blend_paths(absolute=False,packed=True)
assert all('OPEN FONT LICENSE' in q.as_string().upper() for q in bpy.data.texts if 'OFL' in q.name)
ext=bpy.utils.blend_paths(packed=False,absolute=True)
print('VSE source path metadata',ext)
assert all(Path(p).name==wav.name for p in ext),ext
if not isolated:
    bpy.ops.file.report_missing_files()
    assert all(Path(p).exists() for p in ext)
else:
    assert not Path(bpy.path.abspath(m.sound.filepath)).exists()
    print('Checking independent playback from packed data')
actors=[o for o in film.objects if o.get('Performance seed') is not None]
roles=Counter(o['Role'] for o in actors)
assert len(actors)==1121
digits=[m for o in actors for m in o.modifiers if m.name.startswith('Finish / fingers.')]
frames=[m for o in actors for m in o.modifiers if m.name=='Finish / case radius']
assert len(digits)==1452 and len(frames)==127
assert sum(bool(o.get('Thigh fit')) for o in actors)==1031
assert sum(bool(o.get('Arm fit')) for o in actors)==802
assert all(m.show_render and m.show_viewport for m in digits+frames)
verified_palms=set()
for m in digits:
    slot=next(i.identifier for i in m.node_group.interface.items_tree if i.name=='Gesture')
    template=m.properties.inputs[slot]['value']
    assert template and template.get('Gesture') and template.type=='MESH'
    if template in verified_palms:continue
    # The finishing loft in fan_hands.forearm adds two rings. The last
    # ring alone carries the numbered dock values for the sleeve join.
    mesh=template.data
    mode=int(template.name.rsplit(' ',1)[-1])
    count={140:12,316:16}[mode]
    size=1649+2*count
    assert len(mesh.vertices)==size,(template.name,len(mesh.vertices),size)
    references=[v.value for v in mesh.attributes['Palm reference'].data]
    dock=[v.value for v in mesh.attributes['Dock'].data]
    assert references==list(range(1,size+1)),template.name
    assert dock==[0]*(size-count)+list(range(1,count+1)),template.name
    assert len(mesh.attributes['Flex'].data)==size
    assert any(f.value for f in mesh.attributes['Nail'].data)
    verified_palms.add(template)
print('Verified palm templates',len(verified_palms),Counter(len(o.data.vertices) for o in verified_palms),flush=True)
print('Reopened all finger libraries and phone cases',len(digits),len(frames),flush=True)
assert sum('Side seams' in a for a in actors)==1076
assert sum(a.get('Fastenings',0) for a in actors)==76
assert sum(bool(a.get('Portrait finish')) for a in actors)==5
assert sum(bool(a.get('Groom finish')) for a in actors if a.get('Detail')=='Concert')==2
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import matchday
audience_counts=matchday.report(film)
assert {"Spectators":1116,"Lower panels":1116,"Hip pocket":1026,"Warm skin":186,"Rib band":98,"Cornea":21,"Smile":2,"Tied section":1,"Cut":1,"Denim bias":17,"Dye":643,"Timepiece":92,"Centre seam":20,"Panel tension":392,"Wrist fitting":651,"Needlework":210}==audience_counts
import railspace,water_street
railspace.check(film)
water_street.check(film)
from social import MARKS
moved={int(a.name.split()[1]):tuple(a['Placement finish']) for a in actors if 'Placement finish' in a}
assert set(moved)==set(MARKS) and all(abs(x-y)<.00001 for i in moved for x,y in zip(moved[i],MARKS[i],strict=True))
assert sum(o.type=='LIGHT' and 'apron bounce' in o.name for o in film.objects)==1
assert sum(bool(o.get('Quay finish')) for o in film.objects)==1
assert sum(bool(o.get('Letter spacing')) for o in film.objects)==17
def inspect_keyboard(scene):
    controls=[o for o in scene.objects if o.get('Key action')]
    assert len(controls)==24
    total=0
    for o in controls:
        action=o.animation_data
        channel=action.action.layers[0].strips[0].channelbag(action.action_slot).fcurves[0]
        assert channel.data_path=='rotation_euler' and channel.array_index==0
        assert channel.range()[:]==(1.,49.) and channel.modifiers[0].type=='CYCLES'
        assert abs(channel.evaluate(1)-channel.evaluate(49))<.000001
        total+=int(any(pt.co[1]>.005 for pt in channel.keyframe_points))
    assert total==12
    pianist=scene.objects['Live • Keys']
    assert sum(m.name.startswith('Play / traverse ') for m in pianist.modifiers)==4
    assert pianist.animation_data and pianist.animation_data.action
    action=pianist.animation_data
    active=action.action.layers[0].strips[0].channelbag(action.action_slot).fcurves
    assert sum('.strength' in m.data_path and 'traverse' in m.data_path for m in active)==4
    assert sum(bool(o.get('Fitted prop')) for o in scene.objects)==4
    tested=[]
    for name in ('Live • Vocal','Live • Drums'):
        for mod in scene.objects[name].modifiers:
            if not mod.name.startswith('Finish / grip'):continue
            assert mod.show_render and mod.show_viewport and mod.type=='NODES'
            info=next(n for n in mod.node_group.nodes if n.bl_idname=='GeometryNodeObjectInfo')
            prop=info.inputs['Object'].default_value
            assert prop.get('Fitted prop') and prop.name in scene.objects and prop.animation_data.action
            tested.append(prop.name)
    assert len(set(tested))==3
    print('Responsive hand grips',tested,'piano hinges',len(controls),'playing keys',total,flush=True)
def inspect_concert(stage):
    named=stage.objects
    team=[o for o in named if o.get('Concert detail')]
    assert len(team)==5 and all(o.get('Boot tops') for o in team)
    assert sorted(o.get('Trim rows',0) for o in team)==[0,0,24,28,56]
    for o in team:
        assert o.data.attributes.get('Portrait / landmarks') and o.data.attributes.get('Portrait / response')
    from string_links import binding
    for role in ('guitar','bass'):
        pts=binding(stage,role)
        print(role,'indexed articulation',len(pts),'points, 14 bars',flush=True)
    assert named['Live • Guitar'].get('Elbow room mm')==28
    assert sum(bool(q.get('Effects wiring')) for q in named)==1
    mics={o.name:list(o['Boom adjustment mm']) for o in named if o.get('Boom adjustment mm')}
    assert len(mics)==2 and sorted(mics.values())==[[10.,-4.],[58.,-14.]]
    drummer=named['Live • Drums']
    assert drummer.get('Rebound')
    for side in 'LR':
        mod=drummer.modifiers['Finish / grip • '+side]
        n=next(k for k in mod.node_group.nodes if k.label=='Contact depth')
        assert abs(n.inputs[0].default_value-.008109)<1.e-7
    drive={o['Drive']:o for o in named if o.get('Drive') in ['kick','hat','beater']}
    assert set(drive)=={'kick','hat','beater'}
    assert drive['beater']['Attacks']==207
    assert named['Band | drum shells, cymbals and stands'].get('Riser service')
    for obj in drive.values():
        assert obj.parent==drummer.parent.parent
        a=obj.animation_data
        fc=a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves[0]
        assert fc.data_path=='rotation_euler' and fc.array_index==0 and fc.modifiers[0].type=='CYCLES'
        assert tuple(fc.range())==(1.,7. if obj==drive['hat'] else 3073.)
        if obj!=drive['hat']:
            assert sum(abs(pt.co.y)<1.e-7 for pt in fc.keyframe_points)==207
        assert abs(fc.evaluate(1.)-fc.evaluate(3073.))<.000001
    for k,suffix in [('kick','.R'),('hat','.L')]:
        hook=drummer.modifiers['Play / '+k+' pedal']
        assert hook.object==drive[k] and hook.type=='HOOK' and hook.show_viewport and hook.show_render
        bone=drummer.parent.pose.bones['Foot'+suffix]
        assert len([q for q in bone.constraints if q.name.startswith('Hold on the board')])==3
    print('Concert finishes',len(team),'performers,',drive['beater']['Attacks'],'scored kick strokes',flush=True)
    singer=named['Live • Vocal'];jaw=named['Band | vocal articulation']
    assert singer.parent==jaw.parent
    assert jaw.get('Lower arch') and jaw.vertex_groups.get('Head')
    assert jaw.modifiers[0].object==singer.parent and jaw.modifiers[0].type=='ARMATURE'
    assert len(jaw.data.shape_keys.key_blocks)==len(singer.data.shape_keys.key_blocks)
    assert abs(jaw.data.shape_keys.eval_time-singer.data.shape_keys.eval_time)<.1

inspect_keyboard(film)
inspect_concert(film)
directions=[o for o in actors if o.get('Quay pace')]
assert len(directions)==6
for visitor in directions:
    turn=film.objects[visitor['Eyeline']]
    hook=visitor.modifiers['Look  |  three strides']
    assert turn.type=='EMPTY' and turn.parent==visitor and turn.name in prints.objects
    assert hook.type=='HOOK' and hook.object==turn and hook.show_viewport and hook.show_render
    assert hook.vertex_group=='Eyeline and throat' and visitor.vertex_groups.get(hook.vertex_group)
    assert visitor['Performance period']==3*visitor['Gait period']
    a=turn.animation_data
    curves=a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves
    assert len(curves)==7 and all(fc.modifiers[0].type=='CYCLES' for fc in curves)
assert sum(bool(o.get('Moved to the beat')) for o in actors)==223
assert sum(bool(o.get('Heel rise')) for o in actors)==52
assert sum(bool(o.get('Side shaping')) for o in actors)==4
assert sum(bool(o.get('Shirt facings')) for o in actors)==2
assert film.objects['Live • Vocal'].get('Open notes')
print('Six eyelines, 223 responses, 52 heel lifts, four fitted sides, two inserts')
planted=[o for o in actors if o.get('Shoe planting')]
assert len(planted)==18 and all(24<=o.get('Gait period')<=26 for o in planted)
assert all(sum(k.name.startswith('Footing  |') for k in o.modifiers)>=4 for o in planted)
assert all(o.animation_data and o.animation_data.action and o.vertex_groups.get('Plant.L') for o in planted)
assert sum('Seam in millimetres' in a.data.attributes for a in actors)==5
assert sum('Finish / ease the elbow' in o.modifiers for o in actors)==3
print('Fittings verified for 1076 supporting spectators and five musicians')
assert all(roles[x]==1 for x in ['bass','guitar','drums','keys','vocal'])
assert all(o.data.shape_keys.animation_data for o in actors)
rigged=[x for x in actors if x.get('Rig')]
assert len(rigged)==26
for ob in rigged:
    assert ob.parent.type=='ARMATURE' and len(ob.parent.pose.bones)==15
    assert any(q.type=='ARMATURE' and q.object==ob.parent for q in ob.modifiers)
    assert ob.parent.animation_data.action
    a=ob.animation_data
    if a and a.action:assert not any(q.data_path=='location' for q in a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves)
print('Rigged',len(rigged),'animated joints',sum(len(ob.parent.pose.bones) for ob in rigged))
print('Roles',dict(roles))
linked=[o for o in actors if o['Detail']=='Gallery']
assert all(o.modifiers.get('Fitted to head') for o in linked)
for o in linked:
    hook=o.modifiers['Fitted to head']
    assert hook.type=='HOOK' and hook.object.parent==o
    assert hook.object['Linked portrait'] and len(hook.object.data['Neck join'])>30
    assert len(hook.vertex_indices)>=len(hook.object.data['Neck join'])
    assert hook.show_render and hook.show_viewport
print('Gallery actors with matched head controls',len(linked))
for o in actors:
    assert bool(o.get('Lobe L'))==bool(o.get('Lobe R'))
    assert bool(o.get('Ball cap'))==bool(o.get('Cap F'))
print('Earring pairs',sum('Lobe R' in o for o in actors),'caps',sum('Cap F' in o for o in actors))
fitted=[a for a in actors if a.get("Ankle knit")]
assert len(fitted)>100 and all(a.get("Bottom cut")=="jeans" for a in fitted)
assert all(a.get("Ankle knit") for a in actors if a["Performance seed"] in {"308","7801"})
print('Knitted socks',len(fitted),'pairs')
print('Negative',len(film.objects),'objects,',sum(len(m.polygons) for m in bpy.data.meshes),'polygons,',len(bpy.data.lights),'lamps,',len(bpy.data.materials),'materials')
for s,count in [(film,19),(prints,18)]:
    bpy.context.window.scene=s
    assert len(s.timeline_markers)==count
    assert all(nd.scene==s for nd in s.compositing_node_group.nodes if nd.type=='R_LAYERS')
    assert s.render.engine=='CYCLES' and s.render.resolution_x==3840 and s.render.resolution_y==2160 and s.render.resolution_percentage==100
    assert s.render.fps==24 and s.render.fps_base==1 and s.frame_start==1 and s.frame_end==3072
    assert s.render.filepath.replace(chr(92),'/').startswith('//renders/'),s.render.filepath
    assert Path(bpy.path.abspath(s.render.filepath)).resolve().is_relative_to(source.parent)
    print('Scene',s.name,s.render.filepath,'spp',s.cycles.samples,'bits',s.render.image_settings.color_depth,'active',s.camera.name,flush=True)
    assert s.render.image_settings.color_depth==('8' if s==film else '16')
    assert s.render.use_motion_blur==(s==film)
    cams=[]
    for mark in sorted(s.timeline_markers,key=lambda x:x.frame):
        s.frame_set(mark.frame)
        assert s.camera==mark.camera,(mark.name,s.camera.name)
        assert s.camera.get('Frame',s.camera.get('In'))==mark.frame
        cams.append(s.camera.name)
        if s==film:
            cam=s.camera
            s.frame_set(cam['Out'])
            assert s.camera==cam
            if cam['In'] in (2689,2761):
                checks=[(2689,0.,83.95906,(-3.098438,-17.663334,2.185749))] if cam['In']==2689 else [
                    (2796,.21,78.,(1.80599,-18.27793,2.0176)),
                    (2796,.79,38.9575,(-.257,-19.4485,3.482))]
                for fr,sub,lens,eye in checks:
                    s.frame_set(fr,subframe=sub)
                    assert s.camera==cam and abs(cam.data.lens-lens)<.015
                    assert (cam.matrix_world.translation-Vector(eye)).length<.008
                    aim=cam.constraints[0].target
                    focus=cam.data.dof.focus_object
                    assert cam.data.dof.use_dof and focus.parent==aim
                    assert (focus.matrix_world.translation-aim.matrix_world.translation).length<.0001
                    print('Verified performance focus',fr+sub,cam.data.lens,flush=True)
    assert len(set(cams))==count
    print('Verified camera markers',len(cams))
    s.frame_set(1804)
bpy.context.window.scene=film
s=film
def samples(f):
    s.frame_set(f)
    return [o.data.shape_keys.eval_time for o in actors]
a,b=samples(2761),samples(2768)
assert all(abs(x-y)>1e-6 for x,y in zip(a,b))
print('Cast motion changed for',len(a),'actors including all musicians',flush=True)
film.frame_set(1804)
outwav=out/('isolated.wav' if isolated else 'edition.wav')
# There are no spatial speakers or effects tied to 3D animation. Drop the
# visual collections for this in-memory sound test to skip evaluating
# the entire scene 3072 times when checking a packed file away from home.
if 'render' not in arg and 'slow' not in arg:
    for child in list(film.collection.children):film.collection.children.unlink(child)
    for mk in list(film.timeline_markers):film.timeline_markers.remove(mk)
    film.camera=None
    bpy.context.view_layer.update()
if 'render' not in arg:
    print('Testing the embedded soundtrack',flush=True)
    result=bpy.ops.sound.mixdown(filepath=str(outwav),check_existing=False,container='WAV',codec='PCM',channels='STEREO',mixrate=48000,format='S24',accuracy=1024)
    print('Audio mixdown',result,outwav.stat().st_size,flush=True)
    assert outwav.stat().st_size>36_000_000
if 'render' in arg:
    pref=bpy.context.preferences.addons['cycles'].preferences
    chosen='CPU'
    for backend in (() if 'cpu' in arg else ('OPTIX','METAL','HIP','CUDA','ONEAPI')):
        try:pref.compute_device_type=backend;pref.refresh_devices()
        except (TypeError,RuntimeError,AttributeError):continue
        for d in pref.devices:d.use=d.type==backend
        if any(d.use for d in pref.devices):chosen='GPU';break
    for s,frame,file in [(film,1804,'Film'),(prints,1176,'Print')]:
        bpy.context.window.scene=s
        s.frame_set(frame)
        s.cycles.device=chosen
        s.render.compositor_device=chosen
        s.cycles.denoising_use_gpu=chosen=='GPU'
        s.render.resolution_percentage=25
        if 'draft' in arg:
            s.cycles.samples=8;s.cycles.adaptive_min_samples=3
            s.cycles.max_bounces=2;s.cycles.diffuse_bounces=1
            s.render.use_persistent_data=False
        s.render.filepath=str(out/(file+'.png'))
        s.render.use_overwrite=True
        print('EXPOSURE',s.camera.name,flush=True)
        bpy.ops.render.render(write_still=True,scene=s.name)
        assert Path(s.render.filepath).stat().st_size>200000
print('VERIFIED',source.name,flush=True)
