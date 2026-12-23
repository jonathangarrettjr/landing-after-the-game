"""Build the film negative from the unbound workshop file. All controls are native."""
from pathlib import Path
import bpy,json,sys,math
base=Path(__file__).resolve().parents[1]
scripts=base/'scripts'
read=lambda p:(scripts/p).read_text(encoding='utf-8-sig')
s=bpy.context.scene
assert not any(m.camera for m in s.timeline_markers),'Use the workshop file'
destination=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'Performance Master.blend'
assert len(Path(destination).parts)==1 and destination.endswith('.blend')
if '--' not in sys.argv:sys.argv.append('--')
exec(read('signwriter.py'))
exec(read('hemline.py'))
exec(read('bootmaker.py'))
exec(read('ascent.py'))
sys.path.insert(0,str(scripts))
from footing import set_supports
from hatpin import fit_caps_to_heads
set_supports(s)
fit_caps_to_heads(s)
from riverwind import dress as wind_on_the_st_johns
from clearance import tune as tailor_arm_motion
wind_on_the_st_johns(s,base)
tailor_arm_motion(s)
from sidefit import run as ease_at_the_elbow
ease_at_the_elbow(s)
from footlights import settle,focus
settle(s)
from berths import berth
berth(s)
exec(read('tour.py'))
rigs=bind_tour()
focus(s)
from luthier import fit as intonation
from suede import cut as jacket_finish
bpy.context.view_layer.update()
intonation(s)
jacket_finish(s)
from buttons import sew as fasten
fasten(s)
from stagecloth import finish as topstitch
topstitch(s)
from plant import settle as plant_shoes
from facefilm import dress as stage_faces
plant_shoes(s)
stage_faces(s)
from social import arrange as place_friends
place_friends(s)
from inlay import bed as level_paving, bases as cafe_pedestals
level_paving(s)
cafe_pedestals(s)
from inlay import linen, supper
linen(s)
supper(s)
from typeset import space as loose_lettering
loose_lettering(s)
from soundcheck import rehearse
rehearse(s)
from encore import finish as concert_overrides
concert_overrides(s)
from matchday import fit as spectator_fitting
audience_counts=spectator_fitting(s)
import railspace,water_street
railspace.position(s)
from inlay import dining
dining(s)
water_street.install(s)
import headroom, crown_grain, rolled_hood
headroom.fit(s)
crown_grain.finish(s)
rolled_hood.finish(s)
import carpal,forelocks
carpal.fit(s)
forelocks.finish(s)
import toast, supporting_grips, fleece, deltoid
toast.finish(s)
supporting_grips.finish(s)
fleece.finish(s)
deltoid.finish(s)
railspace.final_fit(s)
import concourse, fall
concourse.arrange(s)
planting=concourse.plant_gallery(s)
assert len(planting)==2 and sum(record[4]['troughs'] for record in planting.values())==8
bpy.context.view_layer.update()
fall.finish(s)
import tableside,costume
tableside.finish(s)
costume.dress(s)
import placket
placket.finish(s)
from inlay import cables
cables(s)
import armhole
armhole.finish(s)
import ensemble
ensemble.finish(s)
import fretwork
fretwork.play(s)
fretwork.solo_angles(s)
assert {"Spectators":1116,"Lower panels":1116,"Hip pocket":1026,"Warm skin":186,"Rib band":98,"Cornea":21,"Smile":2,"Tied section":1,"Cut":1,"Denim bias":17,"Dye":643,"Timepiece":92,"Centre seam":20,"Panel tension":392,"Wrist fitting":651,"Needlework":210}==audience_counts
exec(read('folio.py'))
album_cams=album(s)
# Apply the same light cut-offs and camera settings as used for the film.
exec(read('negative.py').split('def before(')[0])
for cut,rig in zip(json.loads(read('shots.json')),rigs,strict=True):
    assert rig['In']==cut['start'] and rig['Out']==cut['end']
    s.frame_set(rig['In'])
    assert s.camera==rig,(s.camera,rig)
    print(rig.name,rig['In'],rig['Out'],round(rig.data.lens,2),flush=True)
s.name='The Landing  |  01   Film'
s.frame_set(1804)
s.sync_mode='FRAME_DROP'
s.render.fps=24;s.render.fps_base=1.
s.render.filepath='//renders/JAX_####'
s['Date portrayed']='Georgia • Florida weekend   /   October 27, 2018'
s['Place']='Jacksonville Landing   /   Northbank of the St. Johns'
s['Production']='Grand Tour   /   The Landing After the Game'
s['Axis']='Metres. X follows the quay. Local +Y points along Laura Street, roughly 12° east of north.'
s['Negative']='3840 × 2160 RGB   /   24p   /   19 camera rigs'
for scr in bpy.data.screens:
    for window in scr.areas:
        if window.type=='VIEW_3D':
            space=window.spaces.active
            space.overlay.show_overlays=False
            space.shading.type='SOLID';space.shading.color_type='MATERIAL'
            space.shading.light='STUDIO'
            space.shading.show_cavity=False
            space.clip_start=.079;space.clip_end=3000
            space.camera=s.camera
            if space.region_3d:
                space.region_3d.view_distance=33.6
                space.region_3d.view_location=(0,-4.67,2.53)
                space.region_3d.view_perspective='CAMERA'
                space.region_3d.view_camera_zoom=12
bpy.context.preferences.filepaths.save_version=0
try:bpy.context.preferences.filepaths.file_preview_type='NONE'
except (TypeError,AttributeError):pass
bpy.ops.file.pack_all()
assert all(im.packed_file for im in bpy.data.images if im.source=='FILE')
bpy.ops.wm.save_as_mainfile(filepath=str(base/'work'/destination),compress=False)
print('Bound',len(rigs),'shots',len(album_cams),'prints',len(s.objects),'objects',flush=True)
