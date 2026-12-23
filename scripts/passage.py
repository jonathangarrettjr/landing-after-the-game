"""Body clearance and appearance diagnostics for the full trip, in world metres."""
from pathlib import Path
from collections import Counter
from mathutils.bvhtree import BVHTree
import bpy,sys,json,math
root=Path(__file__).resolve().parents[1]
exec((root/'scripts'/'flightcheck.py').read_text(encoding='utf-8-sig').split('meshes=[]')[0])
label=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'space'
def store(n,ob):
    (root/'work'/(label+'-'+n+'.json')).write_text(json.dumps(ob,ensure_ascii=False),encoding='utf8')
def polyset():
    # Restrict the query to human height above accessible areas of the Landing.
    dg=bpy.context.evaluated_depsgraph_get()
    pieces=[];f=[];source=[];n=0
    for ob in sc.objects:
        if ob.type!='MESH' or ob.get('Role') or ob.get('Linked portrait') or ob.hide_render:continue
        if ob.users_collection[0].name[:2] not in ['01','03','04','05','06','07','08','10','18','02']:continue
        if ob.name.startswith(('Sleiman  /  05','Palm • fronds','Wavering in','Rain ')):continue
        o=ob.evaluated_get(dg)
        m=o.data;mat=np.array(o.matrix_world)
        box=np.asarray(o.bound_box)@mat[:3,:3].T+mat[:3,3]
        lo,hi=box.min(0),box.max(0)
        if hi[0]<-110 or lo[0]>111 or hi[1]<-47 or lo[1]>109 or hi[2]<-.16 or lo[2]>7.27:continue
        v=np.empty((len(m.vertices),3),np.float32);m.vertices.foreach_get('co',v.ravel())
        v=v@mat[:3,:3].T+mat[:3,3]
        ix=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',ix.ravel())
        q=np.all((v[:,0,None]>[-111])&(v[:,0,None]<[113]),axis=1)&(v[:,1]>-41)&(v[:,1]<107)&(v[:,2]>-.16)&(v[:,2]<7.344)
        use=q[ix].any(1)
        hit=ix[use]
        if not len(hit):continue
        ids,back=np.unique(hit.ravel(),return_inverse=True)
        pieces.append(v[ids]);f.append(back.reshape(-1,3)+n);source.extend([o.name]*len(hit));n+=len(ids)
    print('Obstacle triangles',len(source),n,flush=True)
    return BVHTree.FromPolygons(np.vstack(pieces).tolist(),np.vstack(f).tolist(),all_triangles=True),source
tree,parts=polyset()
def point(p):return [round(a,3) for a in p]
case=[]
def capsule(p,e,foot=True):
    nearest={}
    for h,w in [(1.61,.15),(1.41,.204),(1.24,.217),(1.03,.191),(.871,.193),(.62,.148),(.34,.14)]:
        q=p+Vector((0,0,h))
        pt,n,i,d=tree.find_nearest(q,w+e)
        if pt is None:continue
        name=parts[i]
        if name not in nearest or nearest[name][0]>d-w:nearest[name]=[round(d-w,3),h,point(pt)]
    return nearest
transitions=[];movement=[];fixed=[]
proof=sorted([o for o in sc.objects if o.get('In')],key=lambda x:x['In'])
view=json.loads((root/'work'/'camera-path.json').read_text(encoding='utf8'))
def screen(p,f):
    step=view[f-1]
    cam=Vector(step[2:5]);front=(Vector(step[5:8])-cam).normalized()
    side=front.cross(Vector((0,0,1))).normalized();up=side.cross(front)
    v=p+Vector((0,0,1.081))-cam;z=v.dot(front)
    if z<.19:return None
    x=v.dot(side)/z*step[-1]/18;y=v.dot(up)/z*step[-1]/10.125
    if abs(x)>1+.36*step[-1]/z/18 or abs(y)>1+step[-1]/z/10.125:return None
    occlusion=[]
    for h in [.44,.91,1.381,1.61]:
        pt=p+Vector((0,0,h))-cam
        hit,n,j,d=tree.ray_cast(cam,pt.normalized(),(pt.length-.316))
        occlusion.append(parts[j] if hit else '')
    return [round(x,3),round(y,3),round(z,3),occlusion]
edges=set([1,3073]+[q['In'] for q in proof if q['In'] not in (1249,1441,2185,2545)])
for o,p,moving in people:
    timed={}
    ident=[o.name,o['Performance seed'],o['Role']]
    if not moving:
        x=p(1)
        if x is None:continue
        fixed.append([ident,point(x)])
        if o['Role'] in ('sit','keys','drums','bass','vocal','guitar'):continue
        for name,(score,h,pt) in capsule(x,.005).items():
            case.append([score,1,1,ident,name,h,point(x),pt])
    else:
        visiting=False
        moves=[]
        recent=None
        for f in range(1,3074):
            x=p(f) if f<3073 else None
            if visiting!=(x is not None):
                visiting=x is not None
                if f not in edges:
                    t=f if visiting else f-1
                    obs=screen(p(t),t)
                    if obs:transitions.append([t,visiting,ident,obs,point(p(t))])
            if x is None:continue
            if not f%3==1:continue
            moves.append([f]+point(x))
            for name,(score,h,pt) in capsule(x,.043).items():
                if name not in timed:
                    timed[name]=[score,f,f,ident,name,h,point(x),pt]
                r=timed[name];r[2]=f
                if r[0]>score:r[0]=score;r[5:]=[h,point(x),pt]
        case.extend(timed.values());movement.append([ident,moves])
store('fixed',fixed);store('paths',movement);store('clearance',sorted(case));store('entrances',transitions)
print('Moving',len(movement),'standing',len(fixed),'review',len(case),flush=True)
print('Collisions',Counter(item[4] for item in case if item[0]<-.079).most_common(12),flush=True)
print('Potential pops',len(transitions),'sightlines',sum('' in t[3][3] for t in transitions))
