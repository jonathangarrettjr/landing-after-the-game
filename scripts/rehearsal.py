"""Character look development. Run landing.py -- rehearse cpu still front <version>."""
loadfile('fabric.py')
loadfile('fittings.py')
collection('Cast studies')
loadfile('stage.py')
crowd=[(7801,'m','transit','GA',1.796),(308,'f','transit','FL',1.68),(7157,'m','transit','FL',1.83),(1705,'f','chat','GA',1.73),
       (3185,'m','drink','FL',1.82),(176,'f','cheer','GA',1.77),(496,'m','chat','GA',1.784),(849,'f','watch','FL',1.677)]
field=arg[-2]
keys=arg[1].split(',') if ',' in arg[1] else []
if keys:
    crowd=[next((c for c in crowd if str(c[0])==k),(int(k),'mf'[i%2],'chat' if i%3 else 'watch','FL' if i<3 else 'GA',1.77)) for i,k in enumerate(keys)]
stagefigs=field.startswith('live')
ishead=field.startswith('head')
wide=field.startswith('wide')
if stagefigs:
    crowd=[(1024356,'f','vocal','BAND',1.78),(912314,'m','guitar','BAND',1.78)]
elif not wide and not keys:crowd=crowd[:2]
if not stagefigs and 'line' in arg:
    A=__import__('json').loads((root/'work'/'line.json').read_text())
    crowd=[tuple(a) for a in A]
if len(crowd)==1:crowd=crowd*2
d=.632 if ishead else .86 if not wide else .87
angle=pi/2
if field.endswith('back'):angle+=pi
if 'side' in field:angle+=1.1
if 'profile' in field:angle+=pi/2
for j,(seed,sex,look,side,Ht) in enumerate(crowd):
    px=d*(j-(len(crowd)-1)*.5)
    angle0=angle+.22*(1-2*(j%2)) if not 'side' in field and not 'profile' in field else angle
    if 'flat' in arg:angle0=angle
    ob=person(px,0,0,angle0,look,side,'far' not in arg,Ht,sex,seed)
    if ob.animation_data:ob.animation_data_clear();ob.location=(px,0,0)
    print('Role',ob.name,seed,ob.get('Hair'),ob.get('Ball cap'),ob.get('Top'),len(ob.data.vertices),flush=True)
flush()
if 'rigs' in arg:rig_all()
box((0,0,-.05),(22,19,.1),mat('Ash • stage','#595455',.64))
box((0,-3,3.21),(21,.2,6.43),mat('Ash • back','#34353a',.74))
if 'night' in arg:
    area('Lantern',(-1,3,3.3),(.27,.2,1.16),'#ffba83',238,1.33,1.01)
    area('Blue hour',(2,1.5,3.),(0,0,1.1),'#598bff',148,2.1,2.66)
    area('Apron',(-2,-1.28,2.5),(.0,0,1.43),'#fe4b2f',161,1.1,.36)
    area('Beam',(1.36,-2.91,2.61),(.0,0,1.4),'#609fff',231,.49,.89)
else:
    area('Key',(-1.86,3.21,3.04),(.12,.2,1.16),'#ffe2c9',261,1.76,1.97)
    area('Fill',(2.41,1.91,1.77),(0,0,1.11),'#b3ccff',62,2.21,2.31)
    area('Rim',(1.21,-2.03,2.96),(0,1,1),'#ffc796',176,1.49,.92)
flush()
s.frame_set(1)
s.render.compositor_device='CPU'
s.cycles.device='CPU'
s.cycles.denoising_use_gpu=False
s.cycles.samples=16 if 'test' not in arg else 6
if 'large' in arg:s.cycles.samples=25
s.render.image_settings.color_depth='8'
s.view_settings.exposure=.24
def study(mode):
    fr=next((int(k.split('=')[-1]) for k in arg if k.startswith('f=')),1)
    s.frame_set(fr)
    width=1.203 if ishead else 1.71 if mode.startswith('live') else 2.08 if not wide else len(crowd)*d+.165
    height=.741 if ishead else 1.14 if mode.startswith('live') else 2.155
    alt=1.509 if ishead else 1.337 if mode.startswith('live') else .886
    if 'leg' in mode:height=1.22;alt=.584;width=1.791
    if 'top' in mode:height=.984;alt=1.286;width=1.77
    lens=69 if ishead else 52
    loc=(.0,width*lens/36.,alt+(.091 if ishead else .241))
    s.camera=camera('Study • '+mode,loc,(0,0,alt),lens)
    if 'micro' in arg:s.camera.data.lens*=1.273
    if 'tight' in arg:
        eye=next((int(k.split('=')[-1]) for k in arg if k.startswith('eye=')),1)
        focus=(eye-(len(crowd)-1)*.5)*d
        sex=crowd[eye][1]
        talk=crowd[eye][4]/1.78*1.578
        ww=.354
        if 'portrait' in arg:ww=.474
        s.camera.location=(focus,ww*2.41,talk+.014)
        s.camera.data.lens=36.*2.41
        aim(s.camera,(focus,0,talk))
        width=1; height=1
    s.camera.data.sensor_fit='HORIZONTAL'
    w=(1890 if wide else 1056) if 'large' not in arg else 2160
    if 'test' in arg:w=1540 if wide else 771
    if 'tight' in arg:w=744 if 'test' not in arg else 512
    s.render.resolution_x=w
    s.render.resolution_y=int(w*height/width)
    s.render.filepath=str(root/'studies'/(arg[-1]+'-'+mode+'.png'))
    print('Proof',s.render.filepath,flush=True)
    if 'save' in arg:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(root/'work'/'Dressing.blend'))
    bpy.ops.render.render(write_still=True)
study(field)
