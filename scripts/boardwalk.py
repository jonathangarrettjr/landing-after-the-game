"""Longer glances above a quieter walk at the water's edge."""
from functools import lru_cache
from collections import Counter
from pathlib import Path
import math
import numpy as np
from mathutils import Matrix
import bpy
from drape import coordinates,smooth,unit
from joint_space import Dressing
from response import outfit,horizontal,rotation,swell,Z

# Swing fraction, arm delay in stride keys, first look, turn in radians,
# nominal sight line relative to the direction of travel.
BY_WATER={
    607:(.716,.39,709,-.369,.036),
    609:(.593,.72,720,.412,-.048),
    860:(.677,.76,895,-.343,.056),
    861:(.632,.45,911,.503,.014),
    862:(.733,.48,619,.216,-.035),
    863:(.645,.69,635,-.303,.008),
}
@lru_cache(None)
def landmarks():
    with np.load(Path(__file__).resolve().parents[1]/'assets/Heads.npz') as lib:
        ref=lib['caucasian-female-young']
        mesh=lib['faces'][lib['regions']<4]
        # The eyelash construction ribbon is absent on the finished heads.
        # Remap to the final vertex order before the added neck rings.
        keep=np.unique(lib['faces'][lib['regions']!=4])
        assert len(keep)==4524 and np.array_equal(keep[:4388],np.arange(4388))
    # Skull frame independent of the eyes and lower jaw.
    fixed=np.intersect1d(keep,np.flatnonzero((ref[:,2]>24)&(ref[:,2]<131)&(abs(ref[:,0])>32)))
    inv=np.linalg.pinv(np.c_[ref[fixed],np.ones(len(fixed))])
    edges=[(a,b) for f in mesh.tolist() for a,b in zip(f,f[1:]+[f[0]])]
    degree=Counter(tuple(sorted(pair)) for pair in edges)
    loop={a for a,b in edges if degree[tuple(sorted((a,b)))]==1}
    assert len(loop)==50
    # Reuse the six-row span that joins jaw to collar in portrait.py.
    blend=np.ones(len(ref))
    past=set()
    for j in range(6):
        blend[sorted(loop)]=j/6.
        past.update(loop)
        loop={b for a,b in edges if a in loop}-past
    return np.searchsorted(keep,fixed),inv,blend[keep]

def glance(o,data,ax,loc,forward):
    # One native transform track rides the parent over three strides.
    # All frames retain the existing eye, lip and cap animations.
    name='Glance  |  '+o.name.split()[1]
    who=int(o.name.split()[1])
    length=o['Gait period']
    count=len(loc)
    obj=bpy.data.objects.new(name,None)
    (o.users_collection[0] if o.users_collection else bpy.context.scene.collection).objects.link(obj)
    obj.parent=o
    obj.empty_display_type='PLAIN_AXES'
    obj.empty_display_size=.065
    obj.hide_render=True
    obj.rotation_mode='QUATERNION'
    fixed,inv,blend=landmarks()
    face=np.flatnonzero(data=='Face')
    w=np.zeros(len(data))
    w[np.isin(data,('Face','Hair','Accessories'))]=1.
    w[face[:len(blend)]]=blend
    w[face[len(blend):len(blend)+200]]=0.
    if who in (609,861):
        # The hair at the temples follows the face. Let the tips drape
        # over the shoulders without dragging through the sleeve.
        hair=np.flatnonzero(data=='Hair')
        dz=(coordinates(o.data.vertices)[hair,2]-loc[0][2])*(1.78/o['Height m'])
        w[hair]=np.rint(smooth((dz+.071)/.146)*255.)/255.
    g=o.vertex_groups.new(name='Eyeline and throat')
    for amount in sorted(set(w)-{0.}):g.add(np.flatnonzero(w==amount).tolist(),float(amount),'REPLACE')
    m=o.modifiers.new('Look  |  three strides','HOOK')
    m.object=obj
    m.vertex_group=g.name
    m.matrix_inverse=Matrix.Identity(4)
    m.falloff_type='NONE'
    m.strength=1.
    m.show_in_editmode=False
    sign=BY_WATER[who]
    k=sign[2]
    match=sign[3]
    for j in range(count*3+1):
        t=j%count
        f=1.+j*length/count
        phase=(f-k)/(3.*length)
        interest=swell(phase,.248,.277,.043)
        lower=swell(phase-.071,.105,.115,.0)
        look=sign[4]+match*interest
        diff=look-math.atan2(np.dot(np.cross(forward,ax[t]),Z),np.dot(ax[t],forward))
        turn=diff*(.884 if who in (860,861) else .771 if who in (607,609) else .583)
        nod=-.081*lower+.034*interest-.014
        around=rotation(Z,turn)
        side=unit(np.cross(ax[t],Z))
        Q=around@rotation(side,nod)
        c=loc[t]
        obj.location=c-Q@c
        obj.rotation_quaternion=Matrix(Q).to_quaternion().normalized()
        for attr in ('rotation_quaternion','location'):obj.keyframe_insert(data_path=attr,frame=f,group='Following the conversation')
    anim=obj.animation_data
    for fc in anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves:
        for k in fc.keyframe_points:k.interpolation='BEZIER'
        fc.modifiers.new('CYCLES')
        fc.update()
    o['Performance period']=length*3
    o['Eyeline']=obj.name
    return obj

def refine(o):
    if o.get("Role")!='transit' or not o.name.startswith('Fan ') or o.get("Quay pace"):return 0
    n=int(o.name.split()[1])
    if n not in BY_WATER:return 0
    ratio,drag,_,_,_=BY_WATER[n]
    data,arms=outfit(o)
    me=o.data
    count=len(me.shape_keys.key_blocks)-1
    assert count==16 and o['Gait period']==o['Performance period']
    fixed,inv,blend=landmarks()
    land=np.flatnonzero(data=='Face')[fixed]
    torso=np.flatnonzero(data=='Waist')[:16]
    ids=np.unique(np.r_[land,torso,*[np.r_[a.all,a.idx,a.seam] for a in arms]])
    body=Dressing(o,ids)
    samples=[]
    for i,k in enumerate(me.shape_keys.key_blocks[:-1]):
        p=coordinates(k.data).astype(float)
        if body.posed:
            mats=body.skin(1.+o['Gait period']*i/count)
            x=body.blend(mats)[body.map]
            p[ids]=np.einsum('nij,nj->ni',x[:,:3,:3],p[ids])+x[:,:3,3]
        samples.append(p)
    samples=np.stack(samples)
    h=np.stack([[a.points(p) for a in arms] for p in samples])
    right=horizontal((h[:,0,0]-h[:,1,0]).mean(0))
    forward=np.cross(Z,right)
    tips=np.stack([samples[:,a.fingers].mean(1) for a in arms],axis=1)
    x=(tips-samples[:,torso].mean(1)[:,None,:])@forward
    mid=(x.max(0)+x.min(0))*.5
    # Move late by a fraction of a frame. The two arms carry a different
    # amount of momentum on the handbag side and the open side.
    delay=(1.-drag)*x+drag*np.roll(x,1,axis=0)
    carry=ratio+np.array([-.032,.027])
    delta=carry*(delay-mid)+mid-x
    def pose(p,f,joints):
        i=int(np.rint((f-1.)/o['Gait period']*count))
        for j,a in enumerate(arms):
            ctr=h[i,j,0]
            reach=tips[i,j]-ctr
            # Analytic rotation preserves both segments and the hand.
            v=max(.421,-reach[2])
            r=reach@forward
            angle=math.asin(np.clip((r+delta[i,j])/math.hypot(v,r),-1.,1.))-math.atan2(r,v)
            a.move(p,rotation(right,angle),ctr)
        return {}
    body.retarget(pose,())
    orientation=inv@samples[:,land]
    centers=np.array([0.,-17.,-22.,1.])@orientation
    axes=unit(np.cross(Z,orientation[:,0]))
    glance(o,data,axes,centers,forward)
    o['Quay pace']='Unchanged path and foot contacts. Damped arm swing, late hands, independent beats for the head.'
    return 1

def apply(s):
    result=[o.name for o in list(s.objects) if refine(o)]
    print('Walking close to the water',len(result),flush=True)
    return result
