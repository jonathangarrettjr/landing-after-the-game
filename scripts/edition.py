"""Publish an editable, self-contained copy of the camera master in Blender 5.3.
The rendering source is read-only. Run from the directory containing scripts and assets.
"""
import os,bpy,sys,math,json,time
from pathlib import Path
from mathutils import Vector,Quaternion
ROOT=Path(__file__).resolve().parents[1]
SCR=ROOT/'scripts'
name='The Landing After the Game.blend'
output=ROOT/name
if '--' in sys.argv:
    dest=sys.argv[sys.argv.index('--')+1]
    assert len(Path(dest).parts)==1 and dest.endswith('.blend')
    output=ROOT/dest
rel=lambda part:bpy.path.relpath(str(ROOT/part))
film=bpy.context.scene
assert '01   Film' in film.name and len(film.timeline_markers)==19 and len(bpy.data.scenes)==1
assert Path(bpy.data.filepath).resolve()!=output.resolve()
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
t0=time.monotonic()
def progress(*args):print(*args,round(time.monotonic()-t0,2),flush=True)
read=lambda f:f.read_text(encoding='utf-8-sig').strip()
def insert(title,body):
    t=bpy.data.texts.new(title)
    t.write(body+'\n');t.use_fake_user=True;t.cursor_set(0)
    return t
exec(read(SCR/'deck.py'))
finish_stage(film)
plans=json.loads(read(SCR/'shots.json'))
exec(read(SCR/'folio.py'))
album(film)
# Copy the scene, share the sets and actors, give each scene an independent compositor.
film.render.fps=24;film.render.fps_base=1
film.render.use_sequencer=False
film.render.use_compositing=True
film.render.use_overwrite=False
film.render.use_stamp_filename=False
film.render.use_stamp_date=False
film.render.use_stamp_hostname=False
film.render.use_file_extension=True
film.render.filepath='//renders/Film frames/JAX_####'
film.cycles.denoising_quality='HIGH'
film.cycles.denoising_prefilter='ACCURATE'
film.cycles.samples=28
film.cycles.adaptive_threshold=.041
film.render.motion_blur_shutter=.371
film.unit_settings.system='METRIC'
film.unit_settings.scale_length=1
film.unit_settings.length_unit='METERS'
film.render.use_motion_blur=True
film.render.resolution_percentage=100
film.render.resolution_x=3840;film.render.resolution_y=2160
film.render.image_settings.color_mode='RGB'
film.render.image_settings.color_depth='8'
film.render.image_settings.compression=12
film.frame_start=1;film.frame_end=3072
film.frame_set(1804)
film.sync_mode='AUDIO_SYNC'
film['Edition']='Studio    /    Shared geometry and articulated principal cast'
film['See also']='Choose scene 02 for tripod views. The Proofs workspace holds four packed renders.'
film['Edit the tour']='Use Aim, Dolly and Lens under 00a. Markers switch the active camera.'
film['Delivery']='Clean 4K plates. Final color, title, temporal cleanup and fades are separate in scripts/conform.py.'
film['Sound']='Northbank, After Dark   /   original composition, 120 bpm   /   48 kHz stereo'
film['Scope']='Architectural interpretation. The concert, crowd and staging are imagined. Read 02 • Sources.'
stills=film.copy()
stills.name='The Landing  |  02   Photographs'
stills.sync_mode='FRAME_DROP'
stills.compositing_node_group=film.compositing_node_group.copy()
film.compositing_node_group.name='Halation | film'
stills.compositing_node_group.name='Halation | photographs'
for scene in [film,stills]:
    for nd in scene.compositing_node_group.nodes:
        if nd.type=='R_LAYERS':nd.scene=scene
for item in ('Sound','Edit the tour','Negative','See also','Delivery'):
    if item in stills:del stills[item]
stills['Choose a view']='Enter 125 for the river, 1176 for Independent, 1804 for the balcony, 428 for the full aerial.'
stills['Prints']='18 tripod cameras in 00   Photography. Camera marker frames are listed in 01 • Shooting guide.'
stills['Delivery']='3840 × 2160 at 16 bits per channel. Final grading is separate in scripts/grade.py.'
stills.render.use_motion_blur=False
stills.render.filepath='//renders/Print frames/Photo_####'
stills.render.image_settings.color_depth='16'
stills.render.image_settings.compression=30
c=stills.cycles
c.samples=224;c.adaptive_min_samples=12;c.adaptive_threshold=.013
c.max_bounces=5;c.diffuse_bounces=2;c.glossy_bounces=3;c.transparent_max_bounces=8
stills.timeline_markers.clear()
cameras=sorted([ob for ob in stills.objects if ob.get('Photograph')],key=lambda ob:ob['Photograph'])
assert len(cameras)==18
for ob in cameras:
    mk=stills.timeline_markers.new(ob['Photograph'].replace('_',' '),frame=ob['Frame'])
    mk.camera=ob
stills.frame_set(1804);stills.camera=cameras[2]
assert len(film.timeline_markers)==19
# Render-only entrances and exits are reflected in the interactive edit, too.
def mirror(o):
    if not o.animation_data or not o.animation_data.action:return
    anim=o.animation_data
    curves=anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves
    hide=next((q for q in curves if q.data_path=='hide_render'),None)
    vis=next((q for q in curves if q.data_path=='hide_viewport'),None)
    if hide and not vis:
        for key in list(hide.keyframe_points):
            o.hide_viewport=key.co.y>.5
            o.keyframe_insert('hide_viewport',frame=key.co.x)
        o.hide_viewport=hide.evaluate(1804)>.5
        return True
    return False
progress('Animated visibility',sum(bool(mirror(o)) for o in film.objects if o.get('Role') or o.get('Linked portrait')))
# Clean image output remains enabled on F12. The edit includes the final score and ambience.
ed=film.sequence_editor_create()
sound=ROOT/'renders'/'Northbank, After Dark.wav'
strip=ed.strips.new_sound('Northbank, After Dark  •  120 BPM',rel(sound),1,1)
strip.sound.name='Northbank, After Dark'
strip.sound.pack()
strip.sound.filepath=rel(sound)
strip.show_waveform=True
film.audio_volume=1.
if hasattr(film.render,'ffmpeg'):
    film.render.ffmpeg.audio_mixrate=48000
    film.render.ffmpeg.audio_channels='STEREO'
    film.render.ffmpeg.audio_codec='AAC'
    film.render.ffmpeg.audio_bitrate=320
progress('Score',strip.left_handle,strip.right_handle,strip.sound.packed_file.size)
assert strip.left_handle==1 and strip.right_handle==3073
proofs=[]
for i,ob in enumerate(cameras[:4]):
    file=ROOT/'renders'/'Photographs'/'Share'/(ob['Photograph']+'.jpg')
    image=bpy.data.images.load(str(file),check_existing=True)
    image.name='Print  |  '+ob['Photograph'].replace('_',' ')
    image.filepath=rel(file)
    image.pack()
    image.use_fake_user=True
    proofs.append(image)
progress('Proofs',len(proofs))
notes=read(SCR/'guide.txt')
notes+='\n\nIn the Film scene go to frame 2929 to see the whole band. In the Outliner search for controls and patch bay to find the two pedalboards. They share the same fittings. In Edit mode use the vertex groups to select a unit, the leads or the side rails. Use Object > Relations > Make Single User > Object & Data to change just one. The controls, signal paths, stage hardware and the playing are interpretations. The closing wide shot includes the fitted boards and lamp bases. Some earlier shots use the original hardware.'
notes+='\n\n01   FILM     /    24 frames per second\n\n'
for p in plans:
    t=(p['start']-1)//24
    notes+=f"  {t//60}:{t%60:02}    {p['start']:4} – {p['end']:4}    {p['name']}\n"
notes+='\n02   PHOTOGRAPHS    /    Set the exact frame, then press F12.\n\n'
for ob in cameras:
    notes+=f"  {ob['Frame']:4}     {ob['Photograph'].replace('_',' ')}\n"
guide=insert('01 • Shooting guide',notes)
insert('02 • Sources',read(ROOT/'Sources.md'))
for j,face in enumerate(('anton','lato','crimsontext')):
    insert('%02d • '%(j+3)+face.title()+' • OFL',read(ROOT/'assets'/'fonts'/(face+'_OFL.txt')))
for font in bpy.data.fonts:
    if font.filepath=='<builtin>':continue
    file=ROOT/'assets'/'fonts'/Path(font.filepath).name
    assert file.exists() and font.packed_file
    assert bytes(font.packed_file.data)==file.read_bytes()
    font.filepath=rel(file)
for co in bpy.data.collections:
    if not co.name[:2].isdigit():continue
    n=int(co.name[:2])
    co.color_tag=('COLOR_05' if n==0 else 'COLOR_04' if n in [1,11] else 'COLOR_02' if n<8 else
                  'COLOR_01' if n==8 else 'COLOR_07' if n in [9,10] else 'COLOR_06')
# The working master deliberately exposes the control geometry for
# measurement. Display the detailed fingers and cases in the release.
for actor in film.objects:
    for mod in actor.modifiers:
        if mod.name.startswith(('Finish / fingers.','Finish / case radius')):
            assert mod.show_render
            mod.show_viewport=True
    if actor.get('Rig'):
        actor['Edit performance']='Select the Rig parent and enable overlays. Pose Mode adjusts the joints.'
    if actor.get('Linked portrait'):
        actor['Edit face']='Use single-user mesh data for a change to this face alone.'
for ws in bpy.data.workspaces:
    title=ws.name
    for scr in ws.screens:
        for area in scr.areas:
            space=area.spaces.active
            if area.type=='VIEW_3D':
                space.use_local_camera=False
                space.camera=film.camera
                space.clip_end=3700;space.clip_start=.079
                space.shading.type='SOLID'
                space.shading.color_type='MATERIAL';space.shading.light='STUDIO'
                space.overlay.show_overlays=False
                space.shading.show_object_outline=False
                if hasattr(space,'show_gizmo'):space.show_gizmo=False
                if not space.region_3d:continue
                view=space.region_3d
                if title=='Modeling':
                    view.view_rotation=Quaternion((1,0,0,0))
                    view.view_perspective='ORTHO'
                    view.view_location=(0.,25.,5.)
                    view.view_distance=167.
                    space.shading.show_cavity=True;space.shading.cavity_type='WORLD'
                    space.shading.curvature_ridge_factor=1.1
                else:
                    view.view_perspective='CAMERA'
                    view.view_camera_zoom=16
                    view.view_camera_offset=(0.,0.)
            elif area.type=='TEXT_EDITOR':
                space.text=guide;space.show_word_wrap=True;space.font_size=13;space.show_line_numbers=False
            elif area.type=='IMAGE_EDITOR' and title=='Rendering':
                space.image=proofs[2]
            elif area.type=='DOPESHEET_EDITOR' and title=='Layout':
                if hasattr(space,'show_markers'):space.show_markers=True
                if hasattr(space,'show_seconds'):space.show_seconds=True
                region=next((q for q in area.regions if q.type=='WINDOW'),None)
                if region:
                    try:
                        with bpy.context.temp_override(area=area,region=region):
                            if bpy.ops.action.view_all.poll():print('Timeline',bpy.ops.action.view_all())
                    except Exception as e:print('Timeline left at default',e)
    if title in ('Layout','Modeling','Rendering','Scripting'):
        ws.name={'Layout':'Grand Tour','Modeling':'Site','Rendering':'Proofs','Scripting':'Notes'}[title]
for ob in bpy.context.selected_objects:ob.select_set(False)
film.frame_set(1804)
bpy.context.view_layer.update()
progress('Ready',film.camera.name,stills.camera.name)
assert bpy.context.scene==film
assert film.camera.get('In')==1705 and stills.camera==cameras[2]
bpy.ops.file.pack_all()
exec(read(SCR/'portability.py'))
missing=bpy.utils.blend_paths(absolute=True,packed=False)
assert all(Path(p).resolve()==sound.resolve() and Path(p).is_file() for p in missing),missing
assert strip.sound.packed_file.size==sound.stat().st_size
bpy.ops.file.report_missing_files()
progress('Packing',output)
bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True,relative_remap=True)
progress('Saved bytes',output.stat().st_size)
