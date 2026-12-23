"""Typeset the film's covers in Blender from the four approved photographs.
A separate small project. Each board is a plane, a camera and live type.
Use -- proof for small drafts, -- build for the packed book and -- print
after reopening the book. The packed images are finished Blender prints.
"""
from pathlib import Path
import bpy,sys,math
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
root=Path(__file__).resolve().parents[1]
proof=root/'work'/'coverage'
out=root/'Publishing'
book=out/'Title cards.blend'
W,H=38.40,21.60
proof.mkdir(parents=True,exist_ok=True)
cards=[
 ('Balcony','03_The_Balcony'),
 ('Roof','04_The_Landing_From_Above'),
 ('River','01_Southbank'),
]
def color(code):
    def srgb(x):
        u=x/255.
        return u/12.92 if u<=.04045 else ((u+.055)/1.055)**2.4
    return tuple(srgb(t) for t in bytes.fromhex(code))+(1.,)
def paint(name,shade):
    m=bpy.data.materials.new(name);m.use_nodes=True
    m.diffuse_color=color(shade)
    data=m.node_tree;nodes=data.nodes;nodes.clear()
    o=nodes.new('ShaderNodeOutputMaterial');o.location=(340,0)
    e=nodes.new('ShaderNodeEmission');e.location=(90,0)
    e.inputs[0].default_value=m.diffuse_color
    data.links.new(e.outputs[0],o.inputs[0])
    return m,e
def item(name,d,loc):
    obj=bpy.data.objects.new(name,d)
    group.objects.link(obj);obj.location=loc
    return obj
def q(x,y,z=0):return (start+x,H-y,z)
def panel(name,x1,y1,x2,y2,z,m):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(0.,0.,0.),(0.,y1-y2,0.),(x2-x1,y1-y2,0.),(x2-x1,0.,0.)],[],[(0,1,2,3)])
    mesh.materials.append(m)
    return item(name,mesh,q(x1,y1,z))
def photograph(key,name,g):
    mat,e=paint(name+'   |   photographic paper','eeeeee')
    mat.diffuse_color=color('0b2038')
    nt=mat.node_tree
    def node(kind,x,y):
        n=nt.nodes.new('ShaderNode'+kind);n.location=(x,y)
        return n
    a=node('TexCoord',-1175,148)
    rgb=node('TexImage',-788,290)
    src=root/'renders'/'Photographs'/'Share'/(key+'.jpg')
    print(key,src.stat().st_size,flush=True)
    photo=bpy.data.images.load(str(src));photo.name='Photograph   /   '+name
    photo.filepath='//../renders/Photographs/Share/'+src.name
    try:photo.pack(data=src.read_bytes(),data_len=src.stat().st_size)
    except Exception:
        photo.filepath=str(src);photo.pack();photo.filepath='//../renders/Photographs/Share/'+src.name
    assert photo.packed_file and bytes(photo.packed_file.data)==src.read_bytes()
    rgb.image=photo;rgb.interpolation='Linear';rgb.extension='EXTEND'
    nt.links.new(a.outputs['Generated'],rgb.inputs[0])
    y=node('SeparateXYZ',-974,-135)
    nt.links.new(a.outputs['Generated'],y.inputs[0])
    grad=node('ValToRGB',-665,-114);grad.width=267
    grad.label='Falloff behind the title   /   floor to sky'
    nt.links.new(y.outputs[1],grad.inputs[0])
    ramp=grad.color_ramp;ramp.interpolation='EASE'
    ramp.elements.remove(ramp.elements[1])
    for n,(height,density) in enumerate(g):
        stop=ramp.elements.new(height) if n else ramp.elements[0]
        stop.position=height;stop.color=(density,density,density,1.)
    ink=node('MixRGB',-202,26);ink.label='Night blue'
    nt.links.new(grad.outputs[0],ink.inputs[0])
    nt.links.new(rgb.outputs[0],ink.inputs[1])
    ink.inputs[2].default_value=color('05101e')
    nt.links.new(ink.outputs[0],e.inputs[0])
    return panel(name+'  /  Background',-.08,-.045,W+.08,H+.045,0.,mat)
def title(word,f,span,x,y,m,space=1.,anchor='left'):
    # Optical bounds in the image plane. y is the top of the visible capitals.
    shape=bpy.data.curves.new(word,'FONT')
    shape.body=word;shape.font=fonts[f];shape.fill_mode='BOTH'
    shape.size=1.;shape.space_character=space;shape.resolution_u=28
    shape.materials.append(m)
    ob=item(word,shape,q(x,y,.022))
    bpy.context.view_layer.update()
    v=[p[:] for p in ob.bound_box]
    dx=min(p[0] for p in v);dy=max(p[1] for p in v)
    size=span/(max(p[0] for p in v)-dx);shape.size=size
    if anchor=='mid':x-=span*.5
    ob.location=q(x-size*dx,y+size*dy,.022)
    ob['Set width in pixels']=round(100*span)
    print(word,round((dy-min(p[1] for p in v))*size,3),flush=True)
    return ob
def rule(x,y,length,m,size=.043):
    return panel('Rule',x,y-size/2,x+length,y+size/2,.011,m)
def design(i,name,img):
    global group,start
    start=44.*(i-1)
    group=bpy.data.collections.new('%02d   |   '%i+name)
    group.color_tag=['COLOR_02','COLOR_04','COLOR_05'][i-1]
    scene.collection.children.link(group)
    lens=bpy.data.cameras.new(name)
    lens.type='ORTHO';lens.ortho_scale=W;lens.passepartout_alpha=1.;lens.clip_end=50.
    cam=item('Cover   |   '+name,lens,q(W*.5,H*.5,30))
    marker=scene.timeline_markers.new(name,frame=i);marker.camera=cam
    if i==1:
        scene.camera=cam
        photograph(img,name,[(0,.998),(.235,.987),(.365,.952),(.428,.832),(.554,0)])
        title("JACKSONVILLE    •    2018",'sans',12.6,1.86,13.07,copper,1.22)
        title("The Landing",'serif',23.14,1.68,14.45,cream,.96)
        title("AFTER THE GAME",'sans',14.09,1.87,19.22,cream,1.34)
    elif i==2:
        photograph(img,name,[(0,0),(.615,0),(.668,.244),(.72,.965),(.853,.986),(1,.996)])
        title("THE LANDING",'block',19.1,W*.5,1.36,cream,1.04,'mid')
        title("AFTER THE GAME",'sans',14.64,W*.5,5.44,copper,1.41,'mid')
        rule(9.58,5.87,1.63,copper);rule(W-9.58-1.63,5.87,1.63,copper)
    else:
        photograph(img,name,[(0,.992),(.14,.974),(.233,.943),(.252,.902),(.301,.0)])
        title("JACKSONVILLE LANDING",'block',24.73,W*.5,16.3,cream,1.024,'mid')
        title("OCTOBER 27, 2018",'sans',11.92,W*.5,19.42,copper,1.41,'mid')
        rule(6.79,19.82,5.39,copper);rule(W-6.79-5.39,19.82,5.39,copper)

if 'print' not in argv and 'validate' not in argv:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    scene=bpy.context.scene
    scene.name='Title cards   /   The Landing After the Game'
    scene.world=bpy.data.worlds.new('Paper');scene.world.color=(0.,0.,0.)
    scene.render.engine='CYCLES'
    scene.render.resolution_percentage=100
    scene.render.resolution_x=3840;scene.render.resolution_y=2160
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.color_depth='8'
    scene.render.filepath='//Cards/Print_####'
    scene.render.use_stamp_filename=False
    scene.render.use_stamp_date=False
    scene.render.use_stamp_hostname=False
    scene.cycles.device='CPU';scene.cycles.samples=64;scene.cycles.use_adaptive_sampling=False
    scene.cycles.max_bounces=0;scene.cycles.use_denoising=False
    scene.cycles.pixel_filter_type='BLACKMAN_HARRIS'
    scene.render.filter_size=1.35
    scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
    scene.frame_start=1;scene.frame_end=len(cards)
    cream,_=paint('Porcelain','fff3dc')
    copper,_=paint('Orange lights','ffa260')
    fonts={}
    for f,file in [('serif','CrimsonText-Bold.ttf'),('sans','Lato-Bold.ttf'),('block','Anton-Regular.ttf')]:
        ref=bpy.data.fonts.load(str(root/'assets'/'fonts'/file))
        ref.pack()
        ref.filepath='//'+'./'*166+file
        ref.filepath='//../Source/assets/fonts/'+file
        fonts[f]=ref
    for i,(name,key) in enumerate(cards,1):design(i,name,key)
    scene.frame_set(1)
    for scr in bpy.data.screens:
        for area in scr.areas:
            space=area.spaces.active
            if area.type=='VIEW_3D':
                space.overlay.show_overlays=False;space.shading.color_type='MATERIAL';space.shading.light='FLAT'
                space.use_local_camera=False;space.show_gizmo=False
                space.region_3d.view_rotation=(1.,0.,0.,0.)
                space.camera=scene.camera;space.region_3d.view_perspective='CAMERA'
                space.region_3d.view_camera_zoom=14.
                space.region_3d.view_location=(44.+W/2,H/2,.01);space.region_3d.view_distance=73.
            if area.type=='FILE_BROWSER' and space.browse_mode=='FILES' and space.params:
                space.params.directory=b'//'+b'./'*166
                space.params.directory=b'//'
    notes=bpy.data.texts.new('01   •   Editing the cards')
    notes.write("""THE LANDING AFTER THE GAME

Frames 1 to 3 switch among the balcony, roof and river.
Press F12 to see the finished artwork. The photographs are visible
in rendered view. Camera markers and the live text are editable.
The background shader has a color ramp to control the shade behind
the lettering. Move a stop to change how much of the frame it covers.
Press Numpad 0 to see the three boards side by side. Enable overlays
for selections. The dark blue panels in solid shading stand for the prints.
Letterforms use Crimson Text, Lato and Anton. See the included licenses.
""")
    notes.use_fake_user=True;notes.cursor_set(0)
    for i,tag in enumerate(('crimsontext','lato','anton'),2):
        t=bpy.data.texts.new(f'{i:02d}   •   {tag}   •   OFL')
        t.write((root/'assets/fonts'/(tag+'_OFL.txt')).read_text(encoding='utf-8-sig'))
        t.use_fake_user=True;t.cursor_set(0)
    for pic in bpy.data.images:
        if pic.source!='FILE':continue
        s=pic.filepath
        for d in pic.packed_files:d.filepath=s
    if 'build' in argv:
        out.mkdir(parents=True,exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(book),relative_remap=False,compress=True)
else:scene=bpy.context.scene
if "portable" in sys.argv:
    assert all(not any([s.render.use_stamp_filename, s.render.use_stamp_date, s.render.use_stamp_hostname]) for s in bpy.data.scenes)
    print("Render path and machine stamps switched off",flush=True)
assert len(scene.timeline_markers)==3 and sum(bool(f.packed_file) for f in bpy.data.fonts)==3
assert sum(bool(i.packed_file) for i in bpy.data.images if i.source=='FILE')==3
assert not bpy.utils.blend_paths(absolute=True,packed=False)
if 'proof' in argv or 'print' in argv:
    r=scene.render
    if 'print' in argv:
        assert all(ob.data.font.packed_file for ob in scene.objects if ob.type=='FONT')
        dest=out/'Covers'
        dest.mkdir(parents=True,exist_ok=True)
    else:
        dest=proof;r.resolution_percentage=25;scene.cycles.samples=24
    for i,(name,key) in enumerate(cards,1):
        scene.frame_set(i)
        assert name in scene.camera.name
        print(i,scene.camera.name,flush=True)
        path=dest/f'{i:02d}_{name}.png'
        r.filepath=str(path)
        bpy.ops.render.render(write_still=True)
        if 'print' in argv:
            r.image_settings.file_format='JPEG';r.image_settings.quality=95
            p=path.with_suffix('.jpg')
            bpy.data.images['Render Result'].save_render(filepath=str(p),scene=scene)
            if p.stat().st_size>=1_980_000:
                for n in (93,91,89,87,84):
                    r.image_settings.quality=n
                    bpy.data.images['Render Result'].save_render(filepath=str(p),scene=scene)
                    if p.stat().st_size<1_980_000:break
            print('JPEG',p.name,r.image_settings.quality,p.stat().st_size,flush=True)
            r.image_settings.file_format='PNG'
print('Checked cards',len(scene.objects),'objects',flush=True)
