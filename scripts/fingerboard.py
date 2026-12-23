"""Near-camera hand corrections. Distances in the instrument frame in mm.
U points toward the nut, V to the bass strings and T away from the board.
These are animated grips, not a transcription of music at the actual event.
"""
import numpy as np
from pathlib import Path

def instrument(role,delta=True):
    guitar=role=='guitar'
    a,c=(-.19,.28) if guitar else (.21,.39)
    X=np.array([np.cos(a),np.sin(a),0.])
    Y=np.array([-np.sin(a),np.cos(a),0.])
    Z=np.array([0.,0.,1.])
    origin=.095*X+.192*Y+(1.043 if guitar else .983)*Z
    if delta:origin+=np.array([-2.66,-18.82,1.15] if guitar else [2.53,-18.94,1.15])
    axes=np.stack([-np.cos(c)*X+np.sin(c)*Z,np.sin(c)*X+np.cos(c)*Z,Y],axis=0)
    return origin,axes,(.754 if guitar else .897)

def ease(x):
    t=np.minimum(1.,np.maximum(0.,x))
    return t*t*(3.-2.*t)

def palmrest(left,right,role,L,f,W):
    guitar=role=='guitar'
    string_v=np.linspace(-16.5,16.5,6 if guitar else 4)
    def height(u):return 34.-4.*(u+91.)/(L*1000.+111.)
    # Lower edge of the neck. Preserve the arch from the base of the thumb
    # to the knuckles instead of flattening the bottom surface of the palm.
    u,v,t=left.T
    w=28.-7.*(u-135.)/(L*1000.-135.)
    boundary=ease((t+13.)/13.)*ease((38.-t)/10.)*ease((v+65.)/32.)
    left[:,1]-=5.2*boundary
    # Oppose the tips with the thumb pad on the back.
    thumb=W[:,0,:]@np.array([.09,.61,1.])
    close=thumb>.63
    left[:,2]+=(-9.48-t[close].max())*thumb
    # The left fingers alternate pressure. Over each chord change let
    # the pads unweight as the wrist starts the slide.
    beat=(f%12)/12.
    lift=ease((beat-.54)/.29)*(1.-ease((beat-.83)/.17))
    T=f*np.pi/24
    for j in range(1,5):
        press=W[:,j,:]@np.array([.029,.309,1.])
        distal=W[:,j,2]>.65
        # Keep the tip within reach of an outer string.
        vv=v[distal].mean()
        left[:,1]+=press*(np.clip(vv,-14.,14.)-vv)*.93
        dv=np.min(abs(v[:,None]-string_v),axis=1)
        floor=height(u)+.86-.025*np.minimum(7.,dv)**2
        release=(.5+.5*np.sin(2*T+.5+j*1.37))**4
        target=.19+4.13*release+(3.6+1.17*release)*lift
        move=np.max((floor[distal]+target-t[distal])/np.maximum(.3,press[distal]))
        left[:,2]+=press*move
    # The index of a picking hand is further from the body than the point
    # of the plectrum. Arc away from the pickguard on the return stroke.
    n=len(W)
    u,v,t=right[:n].T
    stroke=ease((np.abs(v)-10.)/57.)
    digits=np.clip(W.sum((1,2)),0.,1.)
    if guitar:
        bend=6.8*ease((.042-np.abs(.001*v))/.03)*ease((.041-np.abs(.001*u+.015))/.022)
        right[:n,2]+=(bend+stroke*3.4)*digits
        tip=right[[n+2,n+5]]
        pos=tip.mean(0)
        h0=height(pos[0])+1.331-1.032*np.cos(8*T)+1.32*ease((abs(pos[1])-23.)/44.)
        slide=min(0.,65.-pos[0])
        right[[n+2,n+5],0]+=slide*.84
        right[[n+2,n+5],2]+=h0-pos[2]
    # Keep the picking fingers above the two pickup covers and their
    # pole pieces. Smooth falloff across the neighbouring knuckles.
    for x in [-99.,-15.,84.]:
        dx=np.maximum(0.,abs(u-x)-10.95)
        dy=np.maximum(0.,abs(v)-35.)
        factor=ease(1.-(dx*dx+dy*dy)**.5/19.)*digits
        lift=42.46 if x>-90 else 39.
        right[:n,2]+=factor*np.maximum(0.,lift-t)
    right[:n,2]+=digits*np.maximum(0.,27.83-t)

def perform(o):
    from mathutils import Matrix,Quaternion,Vector
    path=Path(__file__).resolve().parents[1]/'assets'/'portraits'/'knuckles.npz'
    role=o['Role']
    with np.load(path) as h:
        W=h['mbind' if role=='guitar' else 'fbind'][:,:60].reshape(-1,5,3,4)[:,:,:,2:].sum(3)
    origin,axes,L=instrument(role,False)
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
    ids=[]
    for lab in ['L','R']:
        idx=o.vertex_groups['Select | Fingers.'+lab].index
        ids.append(np.asarray([w.index for w in me.vertices if any(g.group==idx for g in w.groups)]))
    keep=np.concatenate(ids)
    grp={g.index:names.index(g.name) for g in o.vertex_groups if g.name in names}
    weights=np.zeros((len(keep),len(names)))
    for j,k in enumerate(keep):
        for vg in me.vertices[int(k)].groups:
            if vg.group in grp:weights[j,grp[vg.group]]=vg.weight
    weights/=weights.sum(axis=1)[:,None]
    simple,where=np.unique(weights.round(7),axis=0,return_inverse=True)
    where=where.ravel()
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
        mats,_=mat_pose(k)
        p=(tr(mats[where],coords[keep])-origin)@axes.T*1000.
        left,right=p[:len(ids[0])],p[len(ids[0]):]
        assert 380.<left[:,0].mean()<710. and 17.<right[:,2].mean()<120.
        palmrest(left,right,role,L,k,W)
        coords[keep]=tr(np.linalg.inv(mats)[where],.001*p@axes+origin)
        loops[k].data.foreach_set('co',coords.ravel())
        if k==len(loops)-1:
            loops[0].data.foreach_set('co',coords.ravel())
            me.vertices.foreach_set('co',coords.ravel())
    o['Strings']='Fit in instrument space • grip, fretboard, thumb and pickups'
    me.update()
