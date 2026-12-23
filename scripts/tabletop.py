"""An architectural study for the desk. Run landing.py with -- tabletop.
The scene starts empty. The same building modules also serve the movie.
"""
import bmesh,numpy as np
import collections
sys.path.insert(0,str(scripts))
model_path=root/'Study'/'The Landing - Table model.blend'
if model_path.exists() and 'replace' not in arg and 'draft' not in arg:raise RuntimeError(str(model_path)+' already exists')
def unit(c,n):
    collection(c)
    loadfile(n+'.py')
    flush()
for n in ['fabric','fittings','components']:loadfile(n+'.py')
for pair in [('01   •   St Johns and docks','shoreline'),('02   •   Orange roofs and clerestories','roofs'),
             ('02b  •   Service facades and trim','upkeep'),('03   •   River pavilions','pavilions'),
             ('04   •   Courtyard and galleries','gallery'),('05   •   Independent Drive','entry2018'),
             ('06   •   Atrium and escalators','inside'),('07   •   Food hall','food')]:
    unit(*pair)
collection('08   •   Sleiman stage')
loadfile('stage.py')
stage()
flush()
performerRoot=pivot('Sleiman Riverfront Stage   |   show centre',(0,-6.26,0))
unit('10   •   Riverwalk and palms','waterfront')
loadfile('signwriter.py')
# A daytime architectural model with a separate lighting rig.
s.frame_set(68)
bpy.context.view_layer.update()

if 'inventory' in arg:
    import json
    overview=[]
    for ob in s.objects:
        if ob.type=='EMPTY':continue
        pp=np.array([ob.matrix_world@Vector(t) for t in ob.bound_box])
        overview.append([ob.users_collection[0].name.split()[0],ob.name,ob.type,ob.parent.name if ob.parent else '',np.round(pp.min(0),3).tolist(),np.round(pp.max(0),3).tolist(),len(ob.data.vertices) if ob.type=='MESH' else 0])
    print('Parts',len(overview))
    (root/'work'/'parts-table.json').write_text(json.dumps(overview,ensure_ascii=False),encoding='utf8')
    raise SystemExit(0)

# Local units are site metres. All the parts go under one scale control at the end.
def opening_set():
    # Keep the flag drape as a static instant from the same cloth solver.
    import riverwind as wind
    calico=wind.canvas(root)
    for k,o in enumerate(sorted([o for o in s.objects if o.name.startswith('River breeze | flag ')],key=lambda o:o.name),-2):
        P=wind.fabric(k,frames=[66]).reshape(-1,3)
        u,v=wind.W,wind.D
        n=u+1
        q=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(v) for i in range(u)]
        g=bpy.data.meshes.new('Model flag')
        g.from_pydata(P.tolist(),[],q)
        g.materials.append(calico)
        uv=g.uv_layers.new(name='Woven standard')
        tex=np.array([(i/u,1.-j/v) for j in range(v+1) for i in range(u+1)],'f')
        uv.data.foreach_set('uv',tex[np.array(q).ravel()].ravel())
        g.polygons.foreach_set('use_smooth',np.ones(len(q),dtype=bool))
        o.data=g
        o.location=(3.1*k-.078,-17.65,13.23)
    # The table stops just after the terraces on either side of the market.
    retired=set()
    for ob in list(s.objects):
        name=ob.name
        if ob.type=='LIGHT' or 'Haze shafts' in name or 'Northbank • historic' in name or 'St Johns • current' in name:
            retired.add(ob)
            continue
        if ob.animation_data:ob.animation_data_clear()
        if ob.type!='MESH' or not ob.users_collection[0].name.startswith('01 '):continue
        if abs(ob.matrix_world.translation.x)>110.1:retired.add(ob);continue
        if 'promenade' not in name and 'tide guide' not in name:continue
        b=bmesh.new()
        b.from_mesh(ob.data)
        bmesh.ops.delete(b,geom=[v for v in b.verts if abs(v.co.x)>111.04 or v.co.y>87. or v.co.y< -58.],context='VERTS')
        b.to_mesh(ob.data);b.free();ob.data.update()
    bpy.data.batch_remove(ids=list(retired))
    bpy.data.orphans_purge(do_recursive=True)
    s.compositing_node_group=None
    s.render.use_compositing=False
    s.render.compositor_device='CPU'
    s.render.use_motion_blur=False
    s.frame_start=1;s.frame_end=576;s.render.fps=24
    s.render.use_stamp_filename=False;s.render.use_stamp_date=False;s.render.use_stamp_hostname=False
    s.name='The Landing  /  Architectural study'
    w=s.world=bpy.data.worlds.new('Softbox   •   Cloud')
    w.use_nodes=True
    bg=w.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(*rgb('#dde9f6'),1)
    bg.inputs[1].default_value=.409
    return calico
fabric_flag=opening_set()

# Replace nighttime shaders with a small stock of colored model materials.
def swatch(tag,hexcode,g=.55,m=0.):
    return mat('Paper model   /   '+tag,hexcode,g,m)
vellum=swatch('limestone paper','#f1dfbc')
sand=swatch('beech veneer','#c19065')
soot=swatch('graphite','#293a45',.47)
clay=swatch('baked clay','#983329',.48)
russet=swatch('folded tangerine','#ee5816',.43,.075)
milk=swatch('ivory','#ffeecf',.52)
blued=swatch('blue window','#315b6c',.28,.14)
oxide=swatch('dark teal lacquer','#226365',.38,.09)
cedar=swatch('frosted sage','#708967')
fern=swatch('woodland','#346453')
chrome=swatch('brushed nickel','#b4bdbe',.31,.47)
marigold=swatch('warm brass','#ebba6d',.33,.56)
scarlet=swatch('red canvas','#c73531',.62)
lapis=swatch('night blue','#1b5074')
plaza=swatch('paving block','#e3bf94',.66)
def choose(old):
    if not old:return milk
    if old==fabric_flag:return old
    if old==roof:return russet
    if old==rim:return clay
    if old==tile:return plaza
    title=old.name.lower()
    r,g,b,_=old.diffuse_color
    if any(w in title for w in ('hedge','frond','palm ','leaf ','bark','moss','planter')):
        if 'trunk' in title or 'scar' in title:return sand
        return cedar if g>.16 else fern
    if old.name.startswith('Pylon lettering'):return milk
    if 'brass' in title or 'gold' in title:return marigold
    if 'stucco' in title or 'concrete' in title or 'precast' in title or 'column' in title:return vellum
    if any(w in title for w in ('lamp','bulb','ceramic','enamel','opal','painted','ceiling','handrail','white')):return milk
    if old==sign or old==painted or old==cream:return milk
    if any(w in title for w in ('glass','window','glazing','clubs |','mirror','pane','glisten')):return blued
    if old in (teal,green):return oxide
    if any(w in title for w in ('metal','steel','aluminium','stainless','nickel','rail cap','zinc')):return chrome
    if max(r,g,b)<.038:return soot
    if g>r*1.08 and g>b*.87:return oxide
    if b>r*1.3:return lapis if b>g*1.55 else blued
    if g<.31*r and r>.28:return scarlet if g<r*.101 else clay
    if r>2*b and r>g:return sand if g>.13 else clay
    if r>.7:return milk
    return vellum if r>.29 else sand if r>g*1.45 else chrome if r>.12 else soot
for me in [*bpy.data.meshes,*bpy.data.curves]:
    for j in range(len(me.materials)):me.materials[j]=choose(me.materials[j])
bpy.data.orphans_purge(do_recursive=True)

# Back-painted glass river, scribed contours and an inset brass scale.
collection('12   •   Plinth and engraved details')
latte=swatch('map board','#f3dbaf',.66)
ebony=swatch('midnight case','#132c39',.34,.12)
stain=swatch('walnut strip','#874931',.39)
resin=swatch('deep water','#0a3c55',.56,.2)
engraved=swatch('inlet contours','#5299ab',.31,.23)
foilstamp=swatch('raised brass','#efc679',.31,.32)
paleink=swatch('bone inlay','#ffe7a8',.4,.21)
def plate(name,w,h,zc,height,col,edge):
    group(name)
    box((0,16.,zc),(w,h,height),col)
    o=flush()
    if edge:eased(o,edge,4)
    return o
plate('Case   /   foot',226,155,-9.85,2.4,ebony,.44)
plate('Case   /   lower back',232.5,160.5,-8.25,1.2,stain,.39)
plate('Case   /   bright line',232.7,160.7,-7.5,.34,foilstamp,.1)
plate('Case   /   bevel',232.52,160.52,-4.708,5.255,ebony,.41)
plate('Case   /   binding',231.37,159.38,-1.96,.253,foilstamp,.07)
plate('Elevation   /   river',229.5,157.5,-1.709,.267,resin,.067)
group('Site   /   shore')
bank=[(-114.695,margin(-114.695))]+[p for p in northpoints if abs(p[0])<114.695]+[(114.695,margin(114.695))]
for (x0,y0),(x1,y1) in zip(bank[:-1],bank[1:]):
    solidpoly([(x0,y0),(x1,y1),(x1,94.7),(x0,94.7)],-1.585,1.566,plaza)
    curved((x0,y0),(x1,y1),.27,-1.59,1.648,vellum)
group('Insets   /   river contours')
for k in range(4):
    for a,b in zip(bank[:-1],bank[1:]):
        yoffset=5.8+.914*k
        curved((a[0],a[1]-yoffset),(b[0],b[1]-yoffset),.05,-1.58,.026,engraved)
for d in (-1,1):
    for k in range(3):
        box((d*73,-53.62+k*.79,-1.571),(48.-k*3,.081,.022),engraved if k!=1 else foilstamp)
    for k in range(4):
        box((d*(100.09+k*1.506),-52.831,-1.56),(.68,.68,.016),foilstamp if not k%2 else engraved,pi/4.)
flush()
def lettering(body,at,size,alloy,width=1.1,face='Lato-Bold',turn=0.,vertical=False):
    data=bpy.data.curves.new(body,'FONT')
    folder=root/'assets'/'fonts'
    data.font=bpy.data.fonts.load(str(folder/(face+'.ttf')),check_existing=True)
    data.body=body;data.size=size
    data.align_x='CENTER';data.align_y='CENTER'
    data.space_character=width
    data.resolution_u=8
    data.extrude=.018;data.bevel_depth=.009
    data.materials.append(alloy)
    piece=obj('Engraving   /   '+body,data,at)
    piece.rotation_euler=(pi/2 if vertical else 0.,0.,turn)
    return piece
lettering('THE  JACKSONVILLE  LANDING',(0,-52.44,-1.525),5.98,paleink,1.138,'CrimsonText-Bold')
lettering('NORTHBANK     /     ST. JOHNS RIVER     /     2018',(0,-57.75,-1.532),2.056,foilstamp,1.489)
lettering('DOWNTOWN    •    JACKSONVILLE, FLORIDA',(0,-64.288,-4.719),2.568,foilstamp,1.41,vertical=True)
lettering('27   OCT   2018',(97.89,-64.288,-4.719),2.313,foilstamp,1.3,vertical=True)
lettering('1   :   250',(-105,-64.288,-4.719),2.713,foilstamp,1.215,vertical=True)
# A compass relative to the +Y axis. +Y is about twelve degrees east of north.
def compass(x,y):
    group('Map   /   north point')
    alpha=math.radians(-12.)
    def rotate(u,v):
        return x+u*cos(alpha)+v*sin(alpha),y-u*sin(alpha)+v*cos(alpha)
    for i in range(48):
        a=i*tau/48;b=(i+1)*tau/48
        for r in (6.4,6.79):
            beam((*rotate(r*cos(a),r*sin(a)),.054),(*rotate(r*cos(b),r*sin(b)),.054),.113,.074,oxide)
        if i%2==0:
            r=5.14 if i%6==0 else 5.877
            rod((*rotate(r*cos(a),r*sin(a)),.059),(*rotate(6.398*cos(a),6.398*sin(a)),.059),.067,oxide,6)
    solidpoly([rotate(0.,-.34),rotate(2.58,-4.04),rotate(0.,7.537)],.037,.107,oxide)
    solidpoly([rotate(0.,-.34),rotate(0.,7.537),rotate(-2.58,-4.04)],.037,.107,milk)
    flush()
    lettering('N',(*rotate(0.,9.741),.063),3.87,oxide,1.,turn=-alpha)
compass(95.,73.35)
group('Distance   /   50 metre scale')
for k in range(10):
    box((52.5+5.*k,54.13,.037),(5.,.84,.103),oxide if k%2==0 else vellum)
for x in [50,60,70,80,90,100]:
    box((x,53.3,.037),(.096,1.1,.104),oxide)
    lettering(str(x-50),(x,51.057,.061),2.672,oxide)
lettering('METRES',(75,56.55,.054),2.283,oxide,1.28)
flush()

# The line on the back identifies the street side even in the reverse view.
lettering('INDEPENDENT DRIVE',(0,96.282,-4.723),3.01,foilstamp,1.46,turn=pi,vertical=True)
lettering('MODEL     /     2018',(-91,96.282,-4.723),2.107,foilstamp,1.12,turn=pi,vertical=True)
lettering('NORTHBANK',(91,96.282,-4.723),2.107,foilstamp,1.12,turn=pi,vertical=True)
lettering('RIVERFRONT  MARKETPLACE',(116.286,16.,-4.684),2.117,foilstamp,1.42,turn=pi/2,vertical=True)
lettering('JACKSONVILLE   /   FL',(-116.286,16.,-4.684),2.117,foilstamp,1.45,turn=-pi/2,vertical=True)
group('Orientation   /   measured edge')
for x in list(range(-110,-57,2))+list(range(-6,111,2)):
    ylen=1.35 if x%10==0 else .71
    box((x,92.99-ylen*.5,.002),(.083,ylen,.057),clay)
for x,y in [(-109.,-22.),(-109.,51.),(109.,-22.),(109.,51.)]:
    for k in range(2):
        box((x,y,.024),(.08,3.224,.031),oxide,k*pi/2.)
flush()

collection('00   •   Turntable and canopy lift')
# The array axes travel with their roof sections.
canopy_carry=obj('01    Lift the concentric roofs',None,(0.,0.,0.))
canopy_carry.empty_display_type='SINGLE_ARROW';canopy_carry.empty_display_size=25.
lifted=[]
for o in list(s.objects):
    if o==canopy_carry:continue
    which=o.users_collection[0].name.split()[0]
    carry=False
    if which=='02':
        if o.type=='FONT' or o.name.startswith(('Skyline letters','Concentric roof')):carry=True
        if 'Roof sheet' in o.name or 'Standing seams' in o.name:
            if any(v.count==48 for v in o.modifiers if v.type=='ARRAY'):carry=True
    if which=='07' and o.name.startswith('Roof • acoustic'):carry=True
    if not carry:continue
    if o.parent:continue
    lifted.append(o)
    for m in o.modifiers:
        if m.type=='ARRAY' and m.offset_object:lifted.append(m.offset_object)
for q in lifted:q.parent=canopy_carry
print('Lift',len(lifted),list(set(oo.name[:18] for oo in lifted if oo.type=='MESH'))[:16],flush=True)
assert sum(o.type=='FONT' for o in lifted)>=22
assert sum(m.count==48 for o in lifted for m in o.modifiers if m.type=='ARRAY')>=6
# Four telescoping brass guides belong to the display model only.
guides=[]
for j in (-11,-4,4,11):
    th=j*pi/24
    bx,by,bz=ar(th,42.61,5.16)
    group('Sleeve  /  '+str(j))
    rod((bx,by,5.15),(bx,by,9.57),.291,marigold,20)
    for z in [5.16,9.33]:
        rod((bx,by,z),(bx,by,z+.21),.417,marigold,20)
    group('Extend  /  '+str(j))
    rod((0.,0.,0.),(0.,0.,1.),.165,marigold,20)
    guide=flush();guide.location=(bx,by,9.49);guides.append(guide)
for f,dz in ((1,0.),(379,0.),(440,36.),(496,36.),(554,0.),(577,0.)):
    for g in guides:
        g.scale.z=.89+dz;g.keyframe_insert('scale',index=2,frame=f)
    canopy_carry.location.z=dz;canopy_carry.keyframe_insert('location',index=2,frame=f)
canopy_carry['View']='Frame 1 for the assembled building. At frame 468 the lift reveals the upper concourse.'
support=obj('02    Model scale   /   1 to 250',None,(0.,0.,0.))
support.empty_display_type='PLAIN_AXES';support.empty_display_size=2.
scale=1./250.
for k in list(s.objects):
    if k!=support and k.parent is None:k.parent=support
support.scale=(scale,)*3
support['Unit']='Source dimensions are metres. Scale the model here.'
for co in bpy.data.collections:
    n=co.name.split()[0]
    co.color_tag='COLOR_01' if n=='02' else ('COLOR_05' if n=='00' else ('COLOR_04' if n in ('08','10') else 'COLOR_03' if n in ('01','12') else 'COLOR_07'))
s.unit_settings.system='METRIC';s.unit_settings.length_unit='MILLIMETERS'
s.unit_settings.scale_length=1.
collection('13   •   Photo table')
fabric_blue=swatch('sueded backdrop','#102530',.84)
group('Light table   •   surface')
box((0.,0.,-11.126*scale),(32.,32.,.0006),fabric_blue);flush()
area('Diffusion   •   broad key',(-.56,-.72,1.13),(0.,0.,.03),'#fff0dd',48.,.47,.49)
area('Diffusion   •   rim',(.41,.61,.98),(0.,0.,.03),'#d9edff',22.,.72,.49)
area('Bounce card',(.85,-.42,.49),(0.,0.,.08),'#b9e0ff',7.2,.67,.41)
s.render.resolution_x=1920;s.render.resolution_y=1280
s.render.resolution_percentage=100;s.render.image_settings.color_depth='8'
s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2
s.cycles.samples=80;s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.021;s.cycles.adaptive_min_samples=5
s.cycles.device='CPU';s.cycles.use_denoising=True
s.cycles.denoising_use_gpu=False
s.render.use_persistent_data=True
s.view_settings.exposure=-1.332
s.view_settings.look='AgX - Medium High Contrast'
s.render.filepath='//Turntable/Overview_####'
s.render.use_overwrite=False
s.render.use_simplify=False
s.sync_mode='FRAME_DROP'
turn=camera('Table model   •   orbit',(0.,-2.,1.4),(0,0,0),66);s.camera=turn
turn.data.type='ORTHO';turn.data.clip_start=.015;turn.data.clip_end=12.
turn.rotation_mode='XYZ';turn.data.passepartout_alpha=1.
def window(f,a,b):
    u=max(0.,min(1.,(f-a)/(b-a)))
    return u*u*(3.-2.*u)
def span(a,b):
    return .5*(a+b+math.sqrt((a-b)**2+.0056))
def width(v):return math.sqrt(v*v+.00128)
for f in range(1,578,2):
    phase=(f-1)/576.
    ang=radians(-15+360*phase)
    lift=window(f,363,445)-window(f,503,575)
    alt=radians(37.+5.24*sin(ang*2.+.37)-lift*7.45)
    look=Vector((0.,16.,1.8+lift*7.65))*scale
    turn.location=look+Vector((sin(ang)*cos(alt),-cos(ang)*cos(alt),sin(alt)))*1.75
    turn.rotation_euler=(pi/2-alt,0.,ang)
    # Fit all eight corners of the low base, keeping a little room for the roof.
    wide=(232.7*width(cos(ang))+160.7*width(sin(ang)))*scale
    tall=1.5*((232.7*width(sin(ang))+160.7*width(cos(ang)))*sin(alt)+2.*(13.+lift*7.65)*cos(alt))*scale
    turn.data.ortho_scale=1.089*span(span(wide,tall),1.049)
    turn.keyframe_insert('location',frame=f)
    turn.keyframe_insert('rotation_euler',frame=f)
    turn.data.keyframe_insert('ortho_scale',frame=f)
for f,n in [(1,'Riverfront'),(169,'East wing'),(349,'Independent Drive'),(411,'Lift'),(468,'Upper galleries'),(554,'Closed')]:
    s.timeline_markers.new(n,frame=f)
s.frame_set(1)
bpy.context.view_layer.update()

if 'draft' in arg:
    dest=root/'work'/'table-study'
    dest.mkdir(exist_ok=True)
    s.render.use_overwrite=True
    s.cycles.samples=6;s.cycles.adaptive_min_samples=3
    s.render.resolution_percentage=42
    for fsamp in [int(n) for n in arg if n.isdigit()] or [1,468]:
        s.frame_set(fsamp)
        s.render.filepath=str(dest/('Table_%04d.png'%fsamp))
        bpy.ops.render.render(write_still=True)

if 'draft' not in arg:
    # Start the file in the table camera. The empty and array controls are
    # in normal Blender collections and need no trusted scripts on opening.
    notes=bpy.data.texts.new('01   •   Model guide')
    notes.write("""THE JACKSONVILLE LANDING
Architectural model    /    Northbank of the St. Johns    /    1 to 250

This separate model uses the building parts from The Landing After the Game.
It leaves out the crowd, city, full river, road system, boats and film lighting.
The colors evoke a handmade model in wood, metal, paper and resin.

Press Space to orbit the site in 24 seconds. Scrub to frame 349 to see
the Independent Drive entrance and 506 to look into the upper galleries.
The brass lifting pins are part of the display, a way to open up the
roof and inspect the layout. They are an invention for this table.

Press F12 for a still. Scrub in Solid shading for the lightest preview.
Press Numpad 0 to explore. Turn on viewport overlays to see
the editable objects. The main rings use six Array modifiers
and their matching axes. The root scale is 0.004 on all three axes.
To move the roof as one, select 01 Lift in collection 00. Adjust the
Z animation keys together with the four Extend poles for a different lift.

This is an approximate reconstruction. For documentation on the aerial,
dates and inferred details, see Sources.md in the source package.
Typeface notices are included in the following text blocks.
""")
    notes.use_fake_user=True;notes.cursor_set(0)
    for j,face in enumerate(('anton','lato','crimsontext'),2):
        t=bpy.data.texts.new(f'{j:02d}   •   {face}   •   OFL')
        t.write((root/'assets/fonts'/(face+'_OFL.txt')).read_text(encoding='utf-8-sig'))
        t.use_fake_user=True;t.cursor_set(0)
    for board in bpy.data.screens:
        for pane_ in board.areas:
            for space in pane_.spaces:
                if space.type=='FILE_BROWSER' and space.browse_mode=='FILES' and space.params:
                    space.params.directory=b'//'+b'./'*166;space.params.directory=b'//'
            space=pane_.spaces.active
            if space.type=='VIEW_3D' and space.region_3d:
                space.use_local_camera=False
                space.camera=turn
                space.overlay.show_overlays=False
                space.shading.type='SOLID';space.shading.color_type='MATERIAL'
                space.shading.show_cavity=True;space.shading.cavity_type='WORLD'
                space.shading.show_object_outline=False
                space.show_gizmo=False
                space.clip_start=.001;space.clip_end=31.
                view=space.region_3d
                view.view_perspective='CAMERA'
                view.view_distance=1.63
                view.view_location=(0.,.057,.032)
                view.view_camera_zoom=13.
                view.view_camera_offset=(0.,0.)
            if space.type=='TEXT_EDITOR':
                space.text=notes;space.show_word_wrap=True;space.show_line_numbers=False
    for ws in bpy.data.workspaces:
        if ws.name=='Layout':ws.name='Table model'
        if ws.name=='Scripting':ws.name='Guide'
    bpy.ops.file.pack_all()
    for font in bpy.data.fonts:
        if font.filepath=='<builtin>':continue
        tail=Path(font.filepath).name
        assert font.packed_file
        font.filepath='//'+'./'*168+tail
        font.filepath='//../assets/fonts/'+tail
    for im in bpy.data.images:
        if im.source!='FILE':continue
        tail=Path(im.filepath).name
        assert tail=='River Standard.png' and im.packed_file
        im.filepath_raw='//'+'./'*168+tail
        im.filepath_raw='//../assets/cloth/'+tail
        for desc in im.packed_files:
            desc.filepath='//'+'./'*168+tail
            desc.filepath=im.filepath_raw
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    assert not bpy.utils.blend_paths(absolute=True,packed=False)
    bpy.ops.object.select_all(action='DESELECT')
    model_path.parent.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(model_path),compress=True,relative_remap=False)
    print('Saved',model_path.name,model_path.stat().st_size,'bytes',len(s.objects),'objects',flush=True)

