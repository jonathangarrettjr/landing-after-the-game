"""Optional render-time visibility filter for long sequences.
Uses the WHOLE continuous camera movement. Leave all moving extras, band and every
person within six metres of the image volume. This never gets saved in the .blend."""
import numpy as np
def loc(o):
    if o.animation_data and o.animation_data.action:
        base=o.animation_data
        curves=base.action.layers[0].strips[0].channelbag(base.action_slot).fcurves
        fcs={fc.array_index:fc for fc in curves if fc.data_path=='location'}
        if len(fcs)==3:return lambda f:np.array([fcs[k].evaluate(f) for k in range(3)])
    p=np.array(o.location)
    return lambda _:p
def mask_visitors(scene,first,last):
    saved=[]
    # Use a separate set of rays for this take if it has been measured on
    # the same file. Missing or stale studies leave the ordinary filter on.
    excluded=set()
    if 'structural' in globals().get('argv',[]):
        import json
        from pathlib import Path
        source=Path(bpy.data.filepath)
        report=source.parent/'sightlines.json'
        if report.is_file() and source.is_file():
            d=json.loads(report.read_text(encoding='utf-8'))
            st=source.stat()
            if d['master']==[st.st_size,st.st_mtime_ns]:
                for q in d['shots'].values():
                    if q['interval'][0]<=first<=last<=q['interval'][1]:
                        excluded.update(q['masked'])
                        break
    if first<=840:return saved
    if first<=1584 and last>=1081:first=min(first,1081);last=max(last,1584)
    if first<=2688 and last>=2041:first=min(first,2041);last=max(last,2688)
    rigs=sorted([o for o in scene.objects if o.get('In') and o['In']<=last and o['Out']>=first],key=lambda x:x['In'])
    if not rigs:return saved
    bodies=[]
    for o in scene.objects:
        if not o.get('Performance seed') or o.get('Rig') or o.animation_data or o.hide_render:continue
        if o.parent and o.parent.animation_data:continue
        bodies.append(o)
    where=np.array([list(o.matrix_world.translation) for o in bodies])+[0.,0.,1.01]
    keep=np.zeros(len(where),dtype=bool)
    Z=np.array([0.,0.,1.])
    for cam in rigs:
        p0=loc(cam.parent);p1=loc(cam);at=loc(cam.constraints[0].target)
        track=cam.data.animation_data
        fc=next(q for q in track.action.layers[0].strips[0].channelbag(track.action_slot).fcurves if q.data_path=='lens')
        for f in list(range(cam['In'],cam['Out']+1,8))+[cam['Out']]:
            eye=p0(f)+p1(f);look=at(f)-eye
            look/=np.linalg.norm(look)
            R=np.cross(look,Z);R/=np.linalg.norm(R)
            U=np.cross(R,look)
            tow=where-eye
            dist=tow@look
            w=18./fc.evaluate(f)
            v=.5625*w
            pad=6.34
            keep|=(dist>-pad)&(np.abs(tow@R)<w*dist+pad*math.sqrt(1+w*w))&(np.abs(tow@U)<v*dist+pad*math.sqrt(1+v*v))
            keep|=(np.einsum('ij,ij->i',tow,tow)<10.45**2)
    for ob,visible in zip(bodies,keep):
        if visible and str(ob.get('Performance seed')) not in excluded:continue
        for x in [ob]+[q for q in ob.children if q.get('Linked portrait')]:
            if not x.hide_render:
                x.hide_render=True;saved.append(x)
    print('Omitted from this render',first,last,sum(o.get('Performance seed') is not None for o in saved),'of',len(bodies),'fixed spectators',flush=True)
    return saved

def distant_deformation(scene,first,last,radius=45.):
    """Sample remote fans once *per frame* for geometry only.
    Camera blur, transforms and full animation remain. At 23mm and 45m,
    a hand moving at 1 m/s crosses 0.84 px during a 0.371 frame shutter.
    At 34m the same motion is 1.11 px. The ground-level cameras use that
    threshold to budget more rays for the nearest actors and fabric.
    Use the widest envelope for cuts joined in the edit.
    """
    if first>=553:radius=34.
    # Extend across matching cuts. The entire take gets a stable set, even
    # when shooting in short batches. For unmeasured passes keep the original
    # envelope through the full continuous move.
    short=False
    if 'structural' in globals().get('argv',[]):
        for a,b in [(1081,1248),(1249,1440),(1441,1584),(1585,1704),(1705,1896),(1897,2040),
                    (2041,2184),(2185,2544),(2545,2688)]:
            if a<=first<=last<=b:
                radius=29.5 if a<1705 else 33.
                first=a-20 if a in (1249,1441,2185,2545) else a
                last=b+20 if b in (1248,1440,2184,2544) else b
                short=True
                break
    if not short:
        if first<=1584 and last>=1081:first=min(first,1081);last=max(last,1584)
        if first<=2688 and last>=2041:first=min(first,2041);last=max(last,2688)
    rigs=[o for o in scene.objects if o.get('In') and o['In']<=last and o['Out']>=first]
    if not rigs:return []
    bodies=[o for o in scene.objects if o.get('Performance seed') and not o.get('Rig') and not o.animation_data
             and not (o.parent and o.parent.animation_data) and not o.hide_render and o.type=='MESH' and o.data.shape_keys]
    if not bodies:return []
    where=np.array([list(o.matrix_world.translation) for o in bodies])+[0.,0.,1.01]
    close=np.zeros(len(where),bool)
    for rig in rigs:
        orig=loc(rig.parent);offset=loc(rig)
        track=rig.data.animation_data
        fc=next(q for q in track.action.layers[0].strips[0].channelbag(track.action_slot).fcurves if q.data_path=='lens')
        for f in range(max(first,rig['In']) if short else rig['In'],(min(last,rig['Out']) if short else rig['Out'])+1):
            delta=where-(orig(f)+offset(f))
            close|=np.einsum('ij,ij->i',delta,delta)<(2.+radius*max(1.,fc.evaluate(f)/23.))**2
    saved=[]
    for ob,near in zip(bodies,close):
        if not near and ob.cycles.use_deform_motion:
            ob.cycles.use_deform_motion=False;saved.append(ob)
    print('Distance sampling',len(saved),'of',len(close),'fixed spectators',flush=True)
    return saved
