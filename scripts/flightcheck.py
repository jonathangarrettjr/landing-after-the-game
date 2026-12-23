"""Static scenery clearance and animated actor proximity against lens position."""
import bpy,os,sys,math
from collections import defaultdict
from mathutils import Vector,Matrix
from math import *
from pathlib import Path
root=Path(__file__).resolve().parents[1]
exec((root/'scripts'/'tour.py').read_text(encoding='utf-8-sig'))
import numpy as np,json
cameras=sorted([x for x in sc.objects if x.type=='CAMERA' and x.get('In')],key=lambda x:x['In'])
if not cameras:cameras=bind_tour()
film_path=[]
bpy.context.view_layer.update()
def channels(block):
    if not block.animation_data or not block.animation_data.action:return {}
    section=block.animation_data.action.layers[0].strips[0]
    return {(curve.data_path,curve.array_index):curve for curve in section.channelbag(block.animation_data.action_slot).fcurves}
def location(block):
    c=channels(block)
    if ('location',0) in c:
        xs,ys,zs=[c[('location',i)].evaluate for i in range(3)]
        return lambda f:Vector((xs(f),ys(f),zs(f)))
    loc=block.location.copy()
    return lambda f:loc
def visitor(ob):
    hide=channels(ob).get(('hide_render',0))
    q=ob
    while q and not ('location',0) in channels(q):q=q.parent
    if q is None:
        p0=ob.matrix_world.translation.copy()
        return (lambda f:p0 if not hide or hide.evaluate(f)<.5 else None),False
    parent=q.parent.matrix_world.copy() if q.parent else Matrix.Identity(4)
    correction=ob.matrix_world.translation-q.matrix_world.translation
    move=location(q)
    def calc(f):
        if hide and hide.evaluate(f)>.5:return
        return parent@move(f)+correction
    return calc,True
people=[(o,*visitor(o)) for o in sc.objects if o.get('Role')]
meshes=[]
for ob in sc.objects:
    if ob.type!='MESH' or ob.get('Performance seed') is not None or ob.get('Linked portrait') or ob.hide_render:continue
    if ob.users_collection[0].name.startswith(('11 ','20 ','16 ','17 ','18 ','19 ')):continue
    m=ob.matrix_world.copy()
    coords=[m@Vector(c) for c in ob.bound_box]
    lo=Vector(tuple(min(v[i] for v in coords) for i in range(3)))
    hi=Vector(tuple(max(v[i] for v in coords) for i in range(3)))
    if hi.z<.29 or lo.z>71 or hi.y<-256 or lo.y>108 or hi.x<-150 or lo.x>222:continue
    meshes.append((ob,m.inverted_safe(),lo,hi))
print('TEST',len(people),len(meshes),flush=True)
Z=Vector((0,0,1))
def number(x):return x['Performance seed']
def contacts():
    # Capsules at torso height. Keep spectators on other floors out of the test.
    prob=[]
    fixed=[(o,p(1)) for o,p,k in people if not k and p(1) is not None]
    paths=[(o,p) for o,p,k in people if k]
    coords=np.asarray([list(v) for o,v in fixed])
    distance={}
    def test(o,x,v,w,f):
        if abs(x.z-w.z)>.91:return
        d0=hypot(x.x-w.x,x.y-w.y)
        if d0>.56:return
        key=' '.join(sorted((number(o),number(v))))
        prev=distance.get(key)
        if prev and prev[0]<d0:return
        distance[key]=(round(d0,4),f,number(o),number(v),list(x),list(w),o.name,v.name)
    for j,(o,x) in enumerate(fixed):
        for v,w in fixed[j+1:]:
            if abs(x.x-w.x)<.57:test(o,x,v,w,1)
    for f in range(1,3073,3):
        active=[]
        for o,fn in paths:
            x=fn(f)
            if x is None:continue
            for v,w in active:test(o,x,v,w,f)
            active.append((o,x))
            for j in np.flatnonzero(np.max(abs(coords[:,:2]-np.array(x[:2])),axis=1)<.564):
                test(o,x,*fixed[j],f)
    rows=sorted(distance.values())
    print('Near neighbours',[(d,sum(r[0]<d for r in rows)) for d in [.25,.32,.37,.4,.5,.56]],flush=True)
    (root/'work'/'spacing.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
contacts()
for cam in cameras:
    bad=defaultdict(list)
    pos0=location(cam.parent);extra=location(cam);focal=location(cam.constraints[0].target)
    mm=channels(cam.data)[('lens',0)].evaluate
    for f in range(cam['In'],cam['Out']+1):
        p=pos0(f)+extra(f)
        forward=(focal(f)-p).normalized()
        right=forward.cross(Z).normalized();up=right.cross(forward)
        cone=18/mm(f)
        film_path.append([f,int(cam.name.split('|')[1].split()[0]),*[round(float(t),5) for t in [*p,*focal(f),mm(f)]]])
        def report(key,dist):
            bad[key].append((f,round(dist,2)))
        if p.z<10:
            for actor,pf,_ in people:
                c=pf(f)
                if c is None:continue
                v=p-c
                if abs(v.x)>2.15 or abs(v.y)>2.15 or v.z<-.5 or v.z>2.38:continue
                d=hypot(v.x,v.y)
                delta=max(0.,v.z-1.89)
                if d<.581 and v.z<2.1:report('HIT '+actor.name+' '+actor['Performance seed'],d)
                elif d<1.72 and (p-c).dot(forward)<-.26 and abs(v.dot(right))<d*cone*.594+.21:
                    report('NEAR '+actor.name+' '+actor['Performance seed'],d)
        for ob,mat,lo,hi in meshes:
            if p.x<lo.x-2.4 or p.x>hi.x+2.4 or p.y<lo.y-2.4 or p.y>hi.y+2.4 or p.z<lo.z-2.4 or p.z>hi.z+2.4:continue
            for side,up0 in ((0,0),(-.49,0),(.49,0),(-.84,-.39),(.84,-.39),(-.85,.39),(.85,.39)):
                v=(forward+(right*side+up*up0)*cone).normalized()
                hit,point,n,idx=ob.ray_cast(mat@p,mat.to_3x3()@v,distance=4.863)
                if hit:
                    t=(ob.matrix_world@point-p).length
                    if t<(.59 if abs(side)>.61 else 1.42 if side else 2.28):
                        report(('BLOCK ' if not side else 'EDGE  ')+ob.name,t);break
    print(cam.name,flush=True)
    for n,hits in bad.items():
        print('   %.2f–%.2f  %.2f m   %s'%((hits[0][0]-1)/24,(hits[-1][0]-1)/24,min(hit[1] for hit in hits),n),flush=True)



assert len(film_path)==3072
(root/'work'/'camera-path.json').write_text(json.dumps(film_path),encoding='utf8')
tripods=[]
for ob in sorted((c for c in sc.objects if c.get('Photograph')),key=lambda c:c.name):
    tripods.append([ob['Photograph'],ob['Frame'],[*ob.location],[*ob['Aim']],ob.data.lens])
(root/'work'/'tripods.json').write_text(json.dumps(tripods),encoding='utf8')
