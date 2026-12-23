"""Outward elbow room for visitors, managed on the actual rig channels."""
from mathutils import Vector,Quaternion,Matrix
import math,numpy as np
def spread(o,angle=.135,bend=-.030):
    phone=o.get('Performance seed')=='13374'
    if not o.get('Rig') or (not phone and o.get('Role')!='transit') or o.get('Arm clearance'):return
    rig=o.parent
    act=rig.animation_data
    curves=act.action.layers[0].strips[0].channelbag(act.action_slot).fcurves
    fc={(f.data_path.split('"')[1],f.data_path.split('.')[-1],f.array_index):f for f in curves if '"' in f.data_path}
    rest={b.name:b.matrix_local.copy() for b in rig.data.bones}
    parent={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
    local={n:(rest[parent[n]].inverted()@b if parent[n] else b) for n,b in rest.items()}
    def vals(name,path,i,n):
        return [fc[name,path,j].keyframe_points[i].co.y for j in range(n)]
    joint='rotation_quaternion'
    count=len(fc['Spine',joint,0].keyframe_points)
    curves_new={}
    for i in range(count):
        cache={}
        def pose(n):
            if n not in cache:
                start=pose(parent[n])@local[n] if parent[n] else local[n]
                cache[n]=start@Matrix.LocRotScale(Vector(vals(n,'location',i,3)),Quaternion(vals(n,joint,i,4)),None)
            return cache[n]
        outward=(pose('Upper arm.R').translation-pose('Upper arm.L').translation).normalized()
        side=Vector((0,0,-1)).cross(outward).normalized()
        for suffix,sign in [('.L',-1),('.R',1)]:
            if phone and suffix=='.L':continue
            u='Upper arm'+suffix;f='Forearm'+suffix
            Q0=pose('Spine').to_quaternion()
            Q1=Quaternion(side,angle*sign)@pose(u).to_quaternion()
            Q2=Quaternion(side,bend*sign)@pose(f).to_quaternion()
            for name,top,end in [(u,Q0,Q1),(f,Q1,Q2)]:
                r=((top@local[name].to_quaternion()).inverted()@end).normalized()
                r.make_compatible(Quaternion(vals(name,joint,i,4)))
                curves_new.setdefault(name,[]).append(r)
    for name,q in curves_new.items():
        for j in range(4):
            f=fc[name,joint,j]
            for i,pt in enumerate(f.keyframe_points):
                pt.co.y=q[i][j]
            f.update()
    o['Arm clearance']=[round(math.degrees(angle),4),round(math.degrees(bend),4)]

def sew_turn(o,parts,looms,rows,ring):
    """Pose the concealed elbow into the bend of the actual sleeve.
    The wrist control and all digits keep their original instrument targets.
    """
    rig=o.parent;me=o.data
    action=rig.animation_data
    curves=action.action.layers[0].strips[0].channelbag(action.action_slot).fcurves
    fc={(f.data_path.split('"')[1],f.data_path.split('.')[-1],f.array_index):f for f in curves if '"' in f.data_path}
    bones=rig.data.bones
    names=[b.name for b in bones]
    rest={b.name:b.matrix_local.copy() for b in bones}
    inv={n:t.inverted() for n,t in rest.items()}
    parents={b.name:b.parent.name if b.parent else None for b in bones}
    local={n:((inv[parents[n]]@b) if parents[n] else b) for n,b in rest.items()}
    # Sample each group of equal weights once.
    keep=np.concatenate([i for i,*_ in parts]+looms)
    grp={g.index:names.index(g.name) for g in o.vertex_groups if g.name in names}
    weights=np.zeros((len(keep),len(names)))
    for j,k in enumerate(keep):
        for vg in me.vertices[int(k)].groups:
            if vg.group in grp:weights[j,grp[vg.group]]=vg.weight
    weights/=weights.sum(axis=1)[:,None]
    simple,where=np.unique(weights.round(7),axis=0,return_inverse=True)
    where=where.ravel()
    pos=np.full(len(me.vertices),-1,dtype='i')
    pos[keep]=np.arange(len(keep))
    # Both sides have matching flared caps, a crease at the crook and a
    # knitted wrist. The inner index is measured along the forearm bone.
    times=[.012,.056,.114,.191,.257,.41,.548,.738,.801,.845,.91,1.003,1.11,1.176,1.236,1.388,1.54,1.662,1.713,1.728,1.759]
    times=np.array(times+([1.766,1.78,1.817,1.827] if rows==25 else [1.827]))
    assert len(times)==rows
    coords=np.empty((len(me.vertices),3),'f')
    loops=me.shape_keys.key_blocks
    assert len(loops)==len(fc['Spine','location',0].keyframe_points)
    def mat_pose(k):
        pose={}
        def get(n):
            if n in pose:return pose[n]
            def values(path,count):return [fc[n,path,j].keyframe_points[k].co.y for j in range(count)]
            t=Matrix.LocRotScale(Vector(values('location',3)),Quaternion(values('rotation_quaternion',4)),None)
            pose[n]=(get(parents[n])@local[n] if parents[n] else local[n])@t
            return pose[n]
        maps=np.array([np.asarray(get(name)@inv[name]) for name in names])
        return (simple@maps.reshape(len(names),16)).reshape(-1,4,4),pose
    def tr(matrix,v):return np.einsum('ijk,ik->ij',matrix[:,:3,:3],v)+matrix[:,:3,3]
    for k in range(1,len(loops)):
        loops[k].data.foreach_get('co',coords.ravel())
        mats,pose=mat_pose(k)
        p=tr(mats[where],coords[keep])
        for z,end in enumerate(['.R','.L']):
            ids,strength,raw,amount,upper,lower,edge=parts[z]
            v=pos[ids];sl=pos[looms[z]]
            rows0=p[sl].reshape(rows,ring,3)
            S=pose['Upper arm'+end].translation
            E=pose['Forearm'+end].translation
            H=pose['Hand'+end].translation
            U=(E-S).normalized();F=(H-E).normalized()
            direction=U.rotation_difference(F)
            centers=rows0.mean(1)
            # Soft arc through the inside elbow instead of a miter.
            for j,t in enumerate(times):
                if .652<t<1.344:
                    a=(t-.652)/.692
                    p1=S.lerp(E,.652)
                    p2=E.lerp(H,.344/.829)
                    c=p1*(1-a)**2+E*(2*a*(1-a))+p2*a*a
                    c+=(E-c)*(.17*4*a*(1-a))
                    old=U.lerp(F,min(1,max(0,(t-.789)/.422))).normalized()
                    axis=Quaternion().slerp(direction,a)@U
                    rot=np.asarray(old.rotation_difference(axis).to_matrix())
                    radial=(rows0[j]-centers[j])@rot.T
                    rows0[j]=np.array(c)+radial*(1.-.095*(4*a*(1-a)))
                if t>=1.662:
                    # Give a turning wrist clearance inside the band.
                    extra=.136 if (o['Role'] in ('guitar','vocal','drink')) else .059
                    rows0[j]=centers[j]+(rows0[j]-centers[j])*(1.+extra*min(1.,(t-1.662)/.106))
                    if (o['Role'],end) in [('guitar','.L'),('vocal','.R')]:
                        rows0[j]-=np.array(F)*max(0.,(t-1.685)*.162)
                if o['Role']=='drink' and end=='.R' and t>1.485:
                    rows0[j]-=np.array(F)*((t-1.485)*.151)
            centers=rows0.mean(1)
            if o['Role']=='drink' and end=='.R':
                # Keep the separate trim line on the shortened sleeve.
                g0=ids.min()
                q1,q2=np.arange(g0-2*ring,g0).reshape(2,ring)
                cuff0=rows0[19]*.74+rows0[20]*.26
                cuff1=rows0[20]*.16+rows0[21]*.84
                # The trim is weighted to the same forearm in the rest mesh.
                coords[q1]=tr(np.linalg.inv(mats)[where[sl[19*ring:20*ring]]],cuff0+.066*(cuff0-cuff0.mean(0)))
                coords[q2]=tr(np.linalg.inv(mats)[where[sl[21*ring:22*ring]]],cuff1+.066*(cuff1-cuff1.mean(0)))
            p[sl]=rows0.reshape(-1,3)
            q=(1.+upper)*(1.-edge)+(1.+.829*lower)*edge
            target=np.stack([np.interp(q,times,b) for b in centers.T],axis=1)
            center=np.array(E)+(np.array(E-S)*upper[:,None])*(1.-edge[:,None])+(np.array(H-E)*lower[:,None])*edge[:,None]
            aa=np.clip((.813-lower)/.183,0.,1.)
            aa=(aa*aa*(3.-2*aa))[:,None]
            # Retain a narrow anatomical volume through the centre of the elbow.
            p[v]+=aa*((target+.26*(p[v]-center))-p[v])
        coords[keep]=tr(np.linalg.inv(mats)[where],p)
        loops[k].data.foreach_set('co',coords.ravel())
        if k==len(loops)-1:
            loops[0].data.foreach_set('co',coords.ravel())
            me.vertices.foreach_set('co',coords.ravel())
    me.update()

def tuck(o,data):
    """Fit concealed skin toward the inside of each sewn sleeve.
    Keep the full hand, the wrist turnover and the visible forearm.
    All samples get the same rest-space taper. The live joints remain editable.
    """
    if not o.get('Rig') or o.get('Cuff fit'):return
    me=o.data
    names=[m.name for m in me.materials]
    use=[i for i,n in enumerate(names) if n.startswith('Arm ')]
    if not use:return
    who='m' if ' m' in names[use[0]] else 'f'
    face=np.empty((len(me.loop_triangles),3),'i')
    idx=np.empty(len(face),'i')
    me.loop_triangles.foreach_get('material_index',idx)
    me.loop_triangles.foreach_get('vertices',face.ravel())
    skin=np.unique(face[np.isin(idx,use)])
    bone=o.parent.data.bones
    g={v.index:v.name[9:] for v in o.vertex_groups if v.name.startswith('Select | ')}
    region=np.array([next((g[j.group] for j in v.groups if j.group in g),'') for v in me.vertices])
    coat=(region=='Coat')
    loop=np.empty(len(me.polygons),'i');me.polygons.foreach_get('loop_total',loop)
    ends=[me.polygons[i] for i in np.nonzero(loop>9)[0].tolist() if coat[me.polygons[i].vertices[0]]]
    assert len(ends)==3,(o.name,[(j.index,len(j.vertices)) for j in ends])
    last=max(ends[2].vertices)
    num=last-max(ends[1].vertices)
    rings=num//len(ends[2].vertices)
    torso=np.where(coat&(np.arange(len(coat))<=last-2*num))[0]

    cuff=1.827 if rings>=21 else .635 if rings==15 else .604 if rings==8 else .428 if rings==2 else .513
    parts=[]
    key_end=int(data['cut'])
    # Coordinates use elbow as origin, shoulder at -1, wrist at +1.
    t=data[who+'u'][:key_end,2]
    v=data[who+'l'][:key_end,2]
    def smooth(u):
        z=np.clip(u,0.,1.)
        return z*z*(3.-2*z)
    for end in ['.R','.L']:
        ids=skin[region[skin]=='Arm'+end]
        assert len(ids)==key_end,(o.name,end,len(ids),key_end)
        S=np.array(bone['Upper arm'+end].head_local)
        E=np.array(bone['Forearm'+end].head_local)
        H=np.array(bone['Hand'+end].head_local)
        if cuff>1.:
            r=smooth((.775-v)/.216)*.79
        else:
            r=.715*smooth((cuff+.025-(t+1))/.161)
        w=data[who+'weights'][:key_end,0][:,None]
        axis=E+((E-S)*t[:,None])*(1.-w)+((H-E)*v[:,None])*w
        q=(r>.00001)
        if cuff>1.:
            parts.append((ids,r[:,None],axis,cuff,t,v,w[:,0]))
        else:
            parts.append((ids[q],r[q,None],axis[q]))
    if cuff>1.:
        looms=[np.arange(last-2*num+1,last-num+1),np.arange(last-num+1,last+1)]
        sew_turn(o,parts,looms,rings,len(ends[2].vertices))
        o['Cuff fit']='Elbow arc • fitted jacket'
        return
    # Underarm ease falls away toward the hem and collar.
    C=np.array(bone['Spine'].head_local)
    S1=np.array(bone['Upper arm.R'].head_local)
    S2=np.array(bone['Upper arm.L'].head_local)
    S=(S1+S2)*.5
    side=(S1-S2);side[2]=0.
    side/=np.linalg.norm(side)
    shift=.064 if o.get('Role')=='transit' or o.get('Performance seed')=='13374' else 0.
    def fit(block):
        p=np.empty((len(block),3),'f');block.foreach_get('co',p.ravel())
        for ids,r,target in parts:p[ids]+=(target-p[ids])*r
        if rings==8 and o['Role']=='drums':
            # The snare arm folds back on itself. Turn the short hem up.
            ids=np.arange(last-2*num+1,last-num+1).reshape(rings,-1)
            p[ids[5:]]=p[ids[5:]]*.50+p[ids[4]][None]*.50
        if shift:
            v=p[torso]
            h=(v[:,2]-C[2])/(S[2]-C[2])
            d=v-(C+(S-C)*h[:,None])
            across=d@side
            r=shift*smooth((h+.07)/.46)*smooth((.816-h)/.31)*smooth((np.abs(across)/np.linalg.norm(S1-S2)-.22)/.19)
            p[torso]-=(r*across)[:,None]*side
        block.foreach_set('co',p.ravel())
    fit(me.vertices)
    for key in me.shape_keys.key_blocks:fit(key.data)
    me.update()
    o['Cuff fit']='Upper sleeve • softened armhole' if cuff<1. else 'Elbow • lined long sleeve'
def follow(o,data):
    """The other walking figures carry absolute pose keys instead of bones.
    Give the upper arm a little room to clear the shirt on the inward swing.
    Sleeve, wristwatch, prop and hand share the offset at their attachment.
    """
    if o.get('Rig') or o.get('Arm clearance') or o.get('Role')!='transit':return
    me=o.data
    names=[m.name for m in me.materials]
    use=[i for i,n in enumerate(names) if n.startswith('Arm ')]
    if not use:return
    who='m' if ' m' in names[use[0]] else 'f'
    face=np.empty((len(me.loop_triangles),3),'i')
    idx=np.empty(len(face),'i')
    me.loop_triangles.foreach_get('material_index',idx)
    me.loop_triangles.foreach_get('vertices',face.ravel())
    skin=np.unique(face[np.isin(idx,use)])
    g={v.index:v.name[9:] for v in o.vertex_groups if v.name.startswith('Select | ')}
    region=np.array([next((g[j.group] for j in v.groups if j.group in g),'') for v in me.vertices])
    coat=(region=='Coat')
    loop=np.empty(len(me.polygons),'i')
    me.polygons.foreach_get('loop_total',loop)
    ends=[me.polygons[i] for i in np.nonzero(loop>9)[0].tolist() if coat[me.polygons[i].vertices[0]]]
    assert len(ends)==3,(o.name,[(j.index,len(j.vertices)) for j in ends])
    last=max(ends[2].vertices)
    num=last-max(ends[1].vertices)
    n=len(ends[2].vertices)
    rings=num//n
    torso=np.where(coat&(np.arange(len(coat))<=last-2*num))[0]
    c=1.827 if rings>=21 else .635 if rings==15 else .41 if rings==2 else .50
    def ease(v):
        x=np.clip(v,0.,1.)
        return x*x*(3.-2*x)
    looms=[np.arange(last-2*num+1,last-num+1).reshape(rings,n),np.arange(last-num+1,last+1).reshape(rings,n)]
    pieces=[]
    u=data[who+'u'][:372,2]
    v=data[who+'l'][:372,2]
    j=data[who+'weights'][:372,0]
    fraction=1.+u*(1.-j)+v*.829*j
    for end in ('.R','.L'):
        short=skin[region[skin]=='Arm'+end]
        if len(short)!=372:return
        ids=np.where(np.isin(region,['Arm'+end,'Fingers'+end]))[0]
        pieces.append((short,ids))
    if rings==22:
        t=np.array([.012,.056,.114,.191,.257,.41,.548,.738,.801,.845,.91,1.003,1.11,1.176,1.236,1.388,1.54,1.662,1.713,1.728,1.759,1.827])
    elif rings==15:t=np.array([.012,.056,.114,.191,.257,.342,.395,.467,.514,.544,.592,.618,.635,.632,.557])
    elif rings==10:t=np.array([.012,.056,.114,.191,.257,c-.066,c-.033,c,c-.003,c-.078])
    elif rings==2:t=np.array([-.037,.043])
    else:raise ValueError((o.name,rings))
    drop=np.clip(fraction,0.,c)
    if rings<22:drop=np.minimum(drop,t[-3] if rings>2 else t[-1])
    def fit(block):
        p=np.empty((len(block),3),'f')
        block.foreach_get('co',p.ravel())
        shoulders=[p[item[0]].mean(0) for item in looms]
        across=shoulders[0]-shoulders[1];across[2]=0.
        across/=np.linalg.norm(across)
        bottom=(p[torso[:28]]).mean(0)
        mid=(shoulders[0]+shoulders[1])*.5
        h=(p[torso,2]-bottom[2])/(mid[2]-bottom[2])
        span=(p[torso]-bottom-h[:,None]*(mid-bottom))@across
        squeeze=.055*ease((h-.08)/.45)*ease((.87-h)/.242)*ease((abs(span)-.088)/.063)
        p[torso]-=(span*squeeze)[:,None]*across
        for i,(ids,body) in enumerate(pieces):
            d=1. if i==0 else -1.
            sleeve=looms[i]
            centers=p[sleeve].mean(1)
            reach=.064 if who=='m' else .049
            anchor=shoulders[i]
            factor=np.clip((anchor[2]-p[body,2])/.3,0.,1.6)
            lean=np.minimum(1.,factor)*(.98-.24*ease((factor-1.)/.6))
            swing={'1735':.024, '36457':.025, '416911':.011, '132626':.013}.get(o.get('Performance seed'),0.) if i==0 else 0.
            lean=reach*lean+swing*ease((factor-.37)/1.05)
            p[body]+=(d*lean[:,None])*across
            L=np.minimum(1.,t)*(.98-.24*ease((t-1.)/.6))
            p[sleeve]+=d*(reach*L+swing*ease((t-.37)/1.05))[:,None,None]*across
            if rings>2:
                end=rings-2 if rings<22 else rings
                ct=p[sleeve].mean(1)
                target=np.stack([np.interp(drop,t[:end],ax) for ax in ct[:end].T],axis=1)
                a=((.73 if c<1. else .69)*ease((c+.023-fraction)/(.164 if c<1. else .182)))
                p[ids]+=(target-p[ids])*a[:,None]
        block.foreach_set('co',p.ravel())
    fit(me.vertices)
    for key in me.shape_keys.key_blocks:fit(key.data)
    me.update()
    o['Arm clearance']='Sleeve fit on absolute poses'

def yoke(o):
    """Give the numbered shirts a natural shoulder line over the deltoids.
    Use the shoulder joint span as the size, and taper to zero before the neck,
    the armpit or the cuff. The cross-body strap follows the same surface."""
    if o.get('Role')!='transit' or not o.get('Rig') or o.get('Yoke'):return
    me=o.data
    sleeves={g.index for g in o.vertex_groups if g.name in ('Select | Coat','Select | Layers','Select | Satchel')}
    V=np.array([v.index for v in me.vertices if any(j.group in sleeves for j in v.groups)])
    b=o.parent.data.bones
    A=np.array(b['Upper arm.R'].head_local);B=np.array(b['Upper arm.L'].head_local)
    mid=(A+B)*.5
    axis=A-B;axis[2]=0.
    span=np.linalg.norm(axis)*.5
    axis*=.5/span
    def ease(q):
        t=np.clip(q,0.,1.)
        return t*t*(3.-2.*t)
    def fit(d):
        p=np.empty((len(d),3),'f')
        d.foreach_get('co',p.ravel())
        off=p[V]-mid
        s=(off@axis)/span
        edge=ease((abs(s)-.415)/.764)
        w=ease((off[:,2]+.124)/.159)
        y=edge*w
        p[V,2]+=(.029+.084*(span-.14))*y
        p[V]+=(np.sign(s)*y*.0068)[:,None]*axis
        # Diagonal tension lines run in from the underarm and continue over
        # the sleeve. Attenuate them over printed numbers and collar ribbing.
        z=off[:,2]
        face=np.array([-axis[1],axis[0],0.])
        depth=off@face
        scale=ease((abs(s)-.21)/.613)*ease((1.79-abs(s))/.415)
        height=ease((z+.229)/.124)*ease((.075-z)/.085)
        ripple=(np.cos(68.*z+4.9*abs(s)+.52*s)+.52*np.sin(91.*z+5.6*abs(s)-.41*s))
        p[V]+=(.00295*scale*height*ripple*np.tanh(27.*depth))[:,None]*face
        d.foreach_set('co',p.ravel())
    fit(me.vertices)
    for block in me.shape_keys.key_blocks:fit(block.data)
    me.update()
    o['Yoke']='Deltoid arc and bag strap'

def tune(scene):
    from pathlib import Path
    path=Path(__file__).resolve().parents[1]/'assets'/'portraits'/'grip.npz'
    with np.load(path) as src:lib={name:src[name] for name in src.files}
    for o in scene.objects:
        k=o.get('Performance seed')
        if not k:continue
        if not o.get('Rig'):
            follow(o,lib)
            continue
        spread(o,.214 if k=='5233' else .188 if k in ('7801','9961','7157','13374','3915','1243','5233','83168','3423','87366','1462') else .152,-.018)
        tuck(o,lib)
        yoke(o)
