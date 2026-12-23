"""Small offline fitting room to inspect geometry and rigs independently of the city."""
loadfile('fabric.py')
loadfile('fittings.py')
collection('Test floor')
loadfile('stage.py')
if 'ensemble' in arg:
    stage()
else:
    for j,(seed,sex,look) in enumerate([(1705,'f','chat'),(7157,'m','transit'),(3185,'m','drink'),(176,'f','cheer'),(7801,'m','transit'),(308,'f','transit')]):
        oo=person(-2.30+j*.92,0,.0,pi/2,look,'GA' if j%2 else 'FL',True,1.78,sex,seed)
        if oo.animation_data:oo.animation_data_clear();oo.location=(-2.3+j*.92,0,0)
    for j in range(12):
        n=j%6
        oo=person(-2.3+n*.92,2.65+2*(j//6),0,pi/2,['chat','drink','dance','watch','cheer','phone'][n],'FL' if j%2 else 'GA',False,1.78,'f' if j%2 else 'm',477+j*3)
    box((0,0,-.06),(11,12,.12),tile)
    area('Key',(-2,8,4),(.12,.2,1.16),'#ffdfc1',378,1.57,1.83)
    area('Fill',(4,4,2),(0,0,1.11),'#badbff',139,2.466,1.41)
    area('Rim',(2,-4,3),(0,1,1),'#ffaf67',388,1.509,1.265)
flush()
rig_all()
s.frame_start=1;s.frame_end=192
s.camera=camera('Fitting room',(0,10.,1.49),(0,3,1.48),44)
s.frame_set(1)
for ob in s.objects:
    if ob.get('Role'):print('Actor',ob.name,len(ob.data.vertices),ob['Detail'],ob['Hair'],ob.get('Portrait'),ob.get('Rig'))
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'work'/('Ensemble.blend' if 'ensemble' in arg else 'Model.blend')),compress=True)
