"""Dedicated photographs. Frame, tripod position, aim mark, focal length and f-stop.
Names also become filenames. The three requested photographs come first."""
import bpy,math
from mathutils import Vector
def entrance_point(x,y,z):
    a=-math.pi/8
    return (x*math.cos(a)+y*math.sin(a),-x*math.sin(a)+y*math.cos(a),z)
def court_point(a,r,z):return (r*math.sin(a),r*math.cos(a),z)
P=entrance_point
R=court_point
PHOTOGRAPHS=[
 ('01_Southbank',125,(33,-388,15.143),(24.,3.67,44.523),33.79,0),
 ('02_Independent_Drive',1176,P(-4.52,101.376,1.68),P(-6.94,79.9,3.347),21.97,8),
 ('03_The_Balcony',1804,R(-.661,23.932,7.18),(1.496,-13.787,.946),18.94,8.5),
 ('04_The_Landing_From_Above',428,(-42.21,-216.2,143.8),(-.8,7.126,13.48),35.5,0),
 ('05_The_Blue_Bridge',261,(284,-301,65),(70,-57,38.4),29.21,0),
 ('06_From_The_River',665,(55.23,-62.91,5.186),(1.127,-16.13,6.525),25.473,0),
 ('07_The_West_Promenade',872,(-49.68,-30.487,1.693),(-24.311,-25.787,3.314),22.74,8.1),
 ('08_Above_Independent',965,(-99.611,116.375,54.851),(-3.882,28.372,17.265),23.061,0),
 ('09_The_Marquee',1206,P(-1.25,84.562,1.729),P(.01,73.038,3.665),22.154,8.1),
 ('10_Inside_The_Landing',1428,P(-.59,48.665,1.813),P(.066,30.38,3.288),18.398,9.16),
 ('11_Upper_Gallery',1671,R(-.849,42.356,6.87),R(-.522,29.688,6.947),21.67,6.891),
 ('12_Fountain_Court',1975,(-2.174,-14.166,2.814),(-1.22,19.83,9.13),20.728,8.2),
 ('13_After_The_Game',2452,(-5.563,-7.781,1.846),(-.12,-18.361,3.073),21.,6.67),
 ('14_Sleiman_Stage',2983,(-1.383,-11.81,2.377),(-.122,-19.259,2.821),21.52,5.7),
 ('15_Saturday_Night',2868,(1.48,-15.303,2.561),(.197,-18.41,2.524),67.039,3.91),
 ('16_Over_The_Roof',1796,(-21.16,57.431,49.013),(.47,-13.366,1.643),23.498,0),
 ('17_Water_Taxi',98,(71.61,-164.66,1.758),(63.296,-131.237,.951),45.76,8.6),
 ('18_West_Landing',183,(-32.8,-60.5,4.65),(-49.77,-32.07,6.41),22.794,8.7)]
def album(scene):
    lib=next(c for c in scene.collection.children if c.name.startswith('00 ') and 'Photography' in c.name)
    old=sorted([o for o in lib.objects if o.type=='CAMERA'],key=lambda o:o.name)
    cams=[]
    for i,(name,f,pos,at,lens,iris) in enumerate(PHOTOGRAPHS):
        title='Print  |  '+name.replace('_',' ')
        if i<len(old):cam=old[i]
        else:
            cam=bpy.data.objects.new(title,bpy.data.cameras.new(title));lib.objects.link(cam)
        cam.name=cam.data.name=title
        cam.location=pos
        cam.rotation_euler=(Vector(at)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=lens
        cam.data.clip_start=.04;cam.data.clip_end=2700
        cam.data.display_size=.473
        cam.data.passepartout_alpha=1.
        cam.data.dof.use_dof=bool(iris)
        if iris:
            cam.data.dof.aperture_blades=9
            cam.data.dof.aperture_fstop=iris
            cam.data.dof.focus_distance=(Vector(at)-Vector(pos)).length
        cam['Photograph']=name;cam['Frame']=f;cam['Aim']=list(at)
        cams.append(cam)
    return cams
def plates(scene,folder,argv):
    for mark in list(scene.timeline_markers):
        if mark.camera:scene.timeline_markers.remove(mark)
    cams=album(scene)
    select=[int(i) for i in argv if i.isdigit()]
    scene.render.use_motion_blur=False
    scene.frame_start=1;scene.frame_end=3072
    if 'study' in argv:
        scene.render.resolution_percentage=30
        scene.cycles.samples=7
        scene.cycles.adaptive_threshold=.07
    for i,cam in enumerate(cams):
        if select and i+1 not in select:continue
        image=folder/(cam['Photograph']+'.png')
        if image.is_file() and 'overwrite' not in argv:continue
        scene.frame_set(cam['Frame'])
        scene.camera=cam
        scene.render.filepath=str(image)
        print('Exposing',i+1,cam.name,'at',scene.frame_current,flush=True)
        bpy.ops.render.render(write_still=True)
