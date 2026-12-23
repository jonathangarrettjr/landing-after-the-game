"""The Landing After the Game • camera negative
All cuts use marker-bound cameras. Edit the position rig, aim point or lens keys.
Frame 1 is 00:00. Durations are in seconds unless noted.
"""
import bpy,math
from math import pi,tau,cos,sin
from mathutils import Vector
from pathlib import Path
sc=bpy.context.scene
TICK=sc.render.fps=24
def shotclock(sec):return int(round(sec*TICK))+1
def entry(x,y,z):return (x*cos(-pi/8)+y*sin(-pi/8),-x*sin(-pi/8)+y*cos(-pi/8),z)
def radius(a,r,z):return (sin(a)*r,cos(a)*r,z)
TOUR=[]
def plan(name,start,end,coords,fstop=0,walk=0,rate=1.81):
    TOUR.append((name,start,end,coords,fstop,walk,rate))
# A south-to-north journey. The wide and river passes hold the principal sightlines.
plan('01  •  St. Johns River',0,8,[
(0,(-6,-433,4.73),(11.88,-8,35.3),34.31),
(3.8,(19,-401,10.687),(20,3,43.52),34.46),
(8,(58,-349,25.62),(34.29,7,45.87),32.13)])
plan('02  •  Blue bridge',8,14,[
(8,(233.3,-264.6,51.9),(72,-49,30.9),27.81),
(10,(203.4,-223.1,65.4),(54,-30,26.9),28.26),
(12,(166.7,-181.3,72.67),(23,-3,18.57),29.21),
(14,(123.08,-162.4,87.5),(7.6,7,14.783),30)])
plan('03  •  The whole Landing',14,23,[
(14,(106,-187,112),(.06,7,14.1),30.9),
(17.5,(33,-199.71,131.7),(0,5,13.75),31.03),
(19.2,(-6.51,-201.6,135.8),(0,6,13.84),31.1),
(23,(-91.9,-185.47,114.83),(1.05,4.51,11.21),30.116)])
plan('04  •  Along the docks and above the flags',23,35,[
(23,(103.4,-62.21,3.421),(20.647,-20.61,5.01),26.3),
(26,(70.7,-59.704,4.657),(6.58,-17.03,6.44),26.37),
(29,(36.51,-58.03,6.82),(-5.197,-8.847,8.943),24.65),
(31.804,(9.691,-51.711,10.04),(-1.168,-6.738,9.818),21.966),
(33.36,(1.236,-41.187,14.184),(1.786,-2.446,9.284),19.67),
(35,(-3.216,-26.267,18.351),(3.39,4.106,4.722),19.76)])
plan('05  •  West promenade',35,39,[
(35,(-52.611,-30.829,1.672),(-32.291,-25.794,3.393),23.76),
(36.978,(-48.083,-30.276,1.703),(-27.161,-26.187,3.562),22.213),
(39,(-43.837,-29.78,1.79),(-20.997,-26.896,3.885),21.412)],6.8,.011)
plan('06  •  The roof from Laura Street',39,45,[
(39,(-93.63,113.86,50.28),(-9.13,26.891,10.67),25.83),
(41.665,(-77.441,101.36,34.46),(-18.48,44.697,10.509),25.9),
(43.836,(-61.69,95.783,19.632),(-28.369,58.86,6.32),24.821),
(45,(-53.42,94.15,11.961),(-31.726,68.215,4.904),24.652)])
plan('07  •  Independent Drive',45,52,[
(45,entry(-11.243,102.56,1.692),entry(-9.165,81.907,2.83),23.8),
(46.472,entry(-7.31,98.49,1.689),entry(-4.155,76.352,4.333),22.6),
(48.32,entry(-2.461,92.375,1.722),entry(-.381,74.165,4.291),21.979),
(50.098,entry(-.498,86.276,1.778),entry(.126,71.485,3.472),21.254),
(51.11,entry(-.218,82.323,1.8),entry(.118,70.044,2.984),20.78),
(51.72,entry(-.13,79.823,2.039),entry(.07,65.326,3.013),20.779),
(52,entry(-.094,78.844,2.172),entry(.073,62.7,3.022),21)],5.6,.011)
plan('08  •  Under the marquee',52,60,[
(52,entry(-.094,78.844,2.172),entry(.073,62.7,3.022),21),
(53.9,entry(.125,72.791,2.178),entry(.028,54,3.872),21.072),
(56.6,entry(.181,63.591,2.127),entry(-.455,43.78,3.067),20.31),
(58.23,entry(.017,57.74,2.082),entry(-.585,38.688,2.812),20.06),
(60,entry(-.135,51.863,1.84),entry(-.419,35.74,2.701),19.85)],5.2,.012)
plan('09  •  Paired escalators',60,66,[
(60,entry(-.135,51.863,1.84),entry(-.419,35.74,2.701),19.85),
(61.83,entry(-.359,45.716,2.047),entry(-1.1,33.3,3.765),19.67),
(62.69,entry(-.53,43.298,2.811),entry(-2.11,34.19,4.69),19.5),
(64.21,entry(-.61,39.053,5.623),entry(-2.102,29.71,6.151),19.33),
(66,entry(-.727,34.896,7.487),entry(-1.48,22.31,6.129),19.72)])
plan('10  •  Upper gallery',66,71,[
(66,radius(-1.101,42.13,6.872),radius(-.631,45.619,7.54),22.78),
(68.4,radius(-.934,42.32,6.89),radius(-.54,39.822,7.386),21.684),
(71,radius(-.769,42.317,6.868),radius(-.553,27.938,6.629),20.127)],6.5,.009)
plan('11  •  The balcony',71,79,[
(71,radius(-.83,25.312,6.965),(2.76,-8.531,.632),18.54),
(73.803,radius(-.724,24.257,7.111),(2.11,-11.53,1.031),18.345),
(76.5,radius(-.595,23.856,7.35),(1.11,-15.974,1.341),19.314),
(79,radius(-.469,23.64,7.65),(.061,-18.857,2.225),20.28)],6.3)
plan('12  •  After the game',79,85,[
(79,(-6.262,-14.28,2.121),(-2.046,1.111,3.309),23.871),
(81.61,(-3.647,-14.29,2.471),(-.974,18.576,8.786),21.411),
(83.651,(-1.674,-14.445,2.868),(-.606,20.611,9.472),20.762),
(85,(-.153,-14.409,3.586),(-.244,20.341,7.658),21.685)],5.3)
plan('13  •  Out to the river',85,91,[
(85,entry(-.377,36.66,1.75),entry(.05,20.13,2.448),20.94),
(87,entry(-.271,31.235,1.762),(-2.54,-1.869,3.386),20.64),
(89,entry(1.630,25.943,1.766),(-1.471,-11.16,3.788),20.173),
(90.25,(-6.232,20.193,1.779),(-.51,-15.72,3.611),20.02),
(91,(-5.68,17.772,1.794),(-.373,-17.631,3.665),19.951)],5.573,.014)
plan('14  •  Follow the music',91,106,[
(91,(-5.68,17.772,1.794),(-.373,-17.631,3.665),19.951),
(93.76,(-5.704,10.576,1.739),(-1.174,-16.86,3.092),20.651),
(96.27,(-5.623,5.138,1.704),(-.796,-17.141,3.611),21.72),
(99.483,(-5.65,-1.667,1.752),(-.342,-18.44,3.563),21.938),
(102.815,(-5.662,-8.918,1.866),(-.11,-18.375,3.287),21.258),
(105,(-5.506,-13.368,1.987),(-.416,-18.941,2.883),20.944),
(106,(-4.716,-14.28,2.033),(-.19,-19.429,2.685),20.8)],4.9,.012)
plan('15  •  Sleiman stage',106,112,[
(106,(-4.716,-14.28,2.033),(-.19,-19.429,2.685),20.8),
(108.69,(-2.479,-14.6,2.093),(-.171,-19.501,2.687),19.352),
(110.9,(-.689,-14.493,2.204),(0,-19.699,2.664),18.529),
(112,(.182,-14.292,2.246),(.126,-19.79,2.636),18.38)],5.2)
plan('16  •  Six strings',112,115,[
(112,(-2.384,-16.24,2.188),(-2.836,-18.813,2.164),71.61),
(112.958,(-2.163,-16.011,2.338),(-2.836,-18.813,2.217),64.68),
(115,(-1.591,-15.82,2.618),(-2.763,-18.853,2.45),41.638)],3.7)
plan('17  •  The rhythm section',115,118,[
(115,(.596,-19.286,3.783),(-.678,-21.767,2.247),38.8),
(118,(-1.11,-19.611,3.181),(-.641,-21.847,2.276),39.115)],4.1)
plan('18  •  At the microphone',118,122,[
(118,(1.869,-15.372,2.713),(.091,-18.13,2.433),46.291),
(122,(-.447,-15.81,2.639),(-.046,-18.12,2.491),40.93)],4.06)
plan('19  •  One more chorus',122,128,[
(122,(1.859,-14.673,2.506),(-.016,-18.917,2.524),22.386),
(124.401,(.914,-12.463,2.783),(.082,-18.901,2.723),21.52),
(126.515,(.059,-8.162,3.036),(.048,-18.964,3.143),24.84),
(127.771,(-.122,-6.303,3.493),(.05,-18.993,3.461),24.847),
(128,(-.134,-6.194,3.542),(.05,-18.993,3.487),24.836)],6.)


def bind_tour():
    # Independent empty rigs give editable position and tilt without path constraints
    # on an external file. Two view controls per setup remain available in the outliner.
    lib=bpy.data.collections.new('00a  •  Picture cameras | edit the Aim and Dolly')
    sc.collection.children.link(lib)
    def rig(title,data=None):
        ob=bpy.data.objects.new(title,data)
        lib.objects.link(ob)
        if not data:
            ob.empty_display_type='SPHERE';ob.empty_display_size=.246
        return ob
    def prepare(act):
        if not act.animation_data:return
        for fcurve in act.animation_data.action.layers[0].strips[0].channelbag(act.animation_data.action_slot).fcurves:
            keys=fcurve.keyframe_points
            if len(keys)<2:continue
            for key in keys:key.interpolation='BEZIER';key.handle_left_type='AUTO_CLAMPED';key.handle_right_type='AUTO_CLAMPED'
            keys[0].handle_left_type=keys[0].handle_right_type='VECTOR'
            keys[-1].handle_left_type=keys[-1].handle_right_type='VECTOR'
            fcurve.update()
    sc.frame_start=1
    sc.frame_end=shotclock(TOUR[-1][2])-1
    sc.frame_preview_start=1;sc.frame_preview_end=sc.frame_end
    sc.timeline_markers.clear()
    shots=[]
    # Carry the same keyframes and tangents through the two long continuous
    # moves. Each section can still be detached and edited as its own shot.
    runs={}
    for span in [(7,8,9),(13,14,15)]:
        combined={}
        for j in span:
            for t in TOUR[j-1][3]:combined[t[0]]=t
        for j in span:runs[j]=[combined[t] for t in sorted(combined)]
    for idx,(name,a,b,track,iris,shake,rate) in enumerate(TOUR,1):
        if idx in runs:
            track=runs[idx]
            shake=.0115 if idx<=9 else .0131
            iris=5.47 if idx<=9 else 5.251
        look=rig('Aim  |  '+name)
        dolly=rig('Dolly  |  '+name)
        lens=bpy.data.cameras.new('Lens  |  '+name)
        lens.clip_start=.039;lens.clip_end=2700
        lens.sensor_width=36.;lens.display_size=.395
        lens.passepartout_alpha=1.
        ob=rig('Film  |  '+name,lens)
        ob.parent=dolly
        trackto=ob.constraints.new('TRACK_TO')
        trackto.target=look;trackto.track_axis='TRACK_NEGATIVE_Z';trackto.up_axis='UP_Y'
        if iris:
            lens.dof.use_dof=True;lens.dof.aperture_fstop=iris;lens.dof.aperture_blades=8
            lens.dof.focus_object=look
        for when,xyz,aim,mm in track:
            f=shotclock(when)
            for o,p in [(dolly,xyz),(look,aim)]:
                o.location=p;o.keyframe_insert('location',frame=f)
            lens.lens=mm;lens.keyframe_insert('lens',frame=f)
        prepare(dolly);prepare(look);prepare(lens)
        if shake:
            # Low-amplitude stabilised operator, feet at a natural cadence.
            for f in range(shotclock(track[0][0])-6,shotclock(track[-1][0])+7,3):
                p0=(f-1)*tau*rate/TICK
                scale=shake*(.856+.124*sin(p0*.33))
                if idx in runs:
                    u=(f-1)/24.
                    u=max(0,min(1.,((62.1-u)/2.2 if idx<10 else (106.948-u)/2.54)))
                    scale*=u*u*(3-2*u)
                ob.location=(.51*scale*sin(p0*.5),.25*scale*cos(p0*.5),scale*(cos(p0)+.1*sin(p0*2)))
                ob.keyframe_insert('location',frame=f)
        m=sc.timeline_markers.new(name,frame=shotclock(a))
        m.camera=ob
        ob['In']=shotclock(a)
        ob['Out']=shotclock(b)-1
        shots.append(ob)
    sc.camera=shots[0]
    sc.frame_set(1)
    return shots
