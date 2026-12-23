# Compile the figure generator from local design modules. All output baked into .blend.
import numpy as np
loadfile('portrait.py')
loadfile('workshop.py')
loadfile('actor.py')
def linear(track,path):
    action=track.animation_data.action
    slot=track.animation_data.action_slot
    curve=action.fcurve_ensure_for_datablock(track,path)
    for k in curve.keyframe_points:k.interpolation='LINEAR'
    return curve
def loop_shapes(ob,sets,period):
    basis=ob.shape_key_add(name='Rest',from_mix=False)
    keys=ob.data.shape_keys;keys.use_relative=False
    basis.interpolation='KEY_CATMULL_ROM'
    for i,coords in enumerate(sets):
        k=ob.shape_key_add(name='Motion %02d'%(i+1),from_mix=False)
        k.interpolation='KEY_CATMULL_ROM'
        assert len(k.data)*3==coords.size,(ob.name,len(k.data),coords.size//3)
        k.data.foreach_set('co',coords)
    keys.eval_time=0;keys.keyframe_insert('eval_time',frame=1)
    keys.eval_time=k.frame;keys.keyframe_insert('eval_time',frame=period+1)
    linear(keys,'eval_time').modifiers.new('CYCLES')
    keys.eval_time=0
def points_only(v,f,m,smooth=False):vs.extend(v)
n_cast=0
def person(x,y,z,a,pose='watch',team=None,close=False,h=None,sex=None,seed=None,hands=None):
    global mesh,n_cast,vs
    band=team and team.lower()=='band'
    if seed is None:seed=int(1000*x)*73856093 ^ int(1000*y)*19349663 ^ int(1000*z)*83492791
    rng=random.Random(seed+473)
    transit=pose=='transit'
    if pose=='walk':pose=rng.choice(['watch','chat','drink','watch','phone'])
    if not band:
        close=close or transit or (z<.1 and -15<y<22 and (abs(x+5.65)<4.33 or (y<-9.6 and -7.8<x<3)))
        if 'quick' in arg and not transit and team not in ('STAND','GATE','HELP') and rng.random()<(.5 if close else .839):return
        if 'empty' in arg or 'shell' in arg:return
        if 'cast' in arg and (not close or n_cast>17):return
    if transit:
        period=rng.choice([24,25,26]);n=16
    elif band:
        period=192 if pose=='vocal' else 96 if pose in ('drums','guitar') else 48
        n=period if pose!='vocal' else 96
    elif pose=='clap':period=48;n=24
    elif pose=='drink':period=rng.randint(72,134);n=16 if close else 12
    elif pose in ['dance','cheer']:
        period=rng.choice([47,48,48,48,49,50]);n=16 if close else 12
    elif pose=='chat':period=rng.randint(66,108);n=14 if close else 8
    else:period=rng.randint(72,134);n=12 if close else 7
    if 'cast' in arg:n=6
    if 'still' in arg and not band:n=1
    if 'quick' in arg:n=24 if band else 5
    if transit:h=h or rng.uniform(1.67,1.82)
    n_cast+=1
    saved=gname
    group(('Live • ' if band else 'Fan  %03d • '%n_cast)+pose.title())
    phase_shift=(seed*7)%period if transit else 0
    # Several strides share one longer acting beat. The travelled distance
    # stays calibrated to the feet, irrespective of the performance length.
    acts=3 if transit and seed in {7801,308,1462,6817,9961,2335} else 1
    if n>1:n*=acts
    cycle=period*acts
    start_record((x,y,z),a,seed,cycle,pose,close or band,band)
    def bake(frame):
        start_position()
        frame=(frame+phase_shift)%cycle
        pose_mesh(0,0,0,a,pose,team,close,h,sex,seed,hands,frame,period)
    bake(0.)
    clean_subject()
    ob=flush()
    paint_portrait(ob)
    dress_uv(ob)
    ob.location=(x,y,z)
    ob['Gait period']=period
    ob['Performance period']=cycle
    ob['Role']=pose
    ob['Performance seed']=str(seed)
    if transit:
        ob.keyframe_insert('location',frame=1)
        ob['Meter per frame']=1.072*h/1.78/period
        dist=ob['Meter per frame']*479
        ob.location=(x+dist*cos(a),y+dist*sin(a),z)
        ob.keyframe_insert('location',frame=480)
        for curve in ob.animation_data.action.layers[0].strips[0].channelbag(ob.animation_data.action_slot).fcurves:
            for pt in curve.keyframe_points:pt.interpolation='LINEAR'
    old=mesh
    def sample():
        global mesh
        mesh=points_only
        try:
            for i in range(1,n+1):
                bake(i*cycle/n)
                pts=np.asarray(vs,dtype='f')
                if record['keep'] is not None:pts=pts[record['keep']]
                yield pts.ravel()
                vs.clear()
        finally:mesh=old
    loop_shapes(ob,sample(),cycle)
    save_subject(ob)
    group(saved)
    if n_cast%50==0 or band:print('POSED',n_cast,ob.name,len(ob.data.vertices),'vertices',round(time.perf_counter(),1),flush=True)
    return ob
