"""Fit a right-handed toast. Keep the cup on the same path, reorient the
palm about its centre, and solve the shoulder and elbow for the new grip.
Regenerate corrective shape keys in the edited joint frames.
"""
from pathlib import Path
import numpy as np
from mathutils import Vector
from drape import Pattern,smooth,unit
from joint_space import Dressing

def turn(a,b):
    return np.asarray(Vector(a).rotation_difference(Vector(b)).to_matrix())

def around(rotation,source,target,scale):
    m=np.eye(4)
    m[:3,:3]=rotation
    m[:3,3]=(target-rotation@source)*scale
    return m

def fit(o):
    if o.get("Cup wrist"):return
    if not o.name.startswith('Fan ') or int(o.name.split()[1])!=864:return
    cut=Pattern(o)
    assert cut.hood and cut.rig
    hand=np.flatnonzero(cut.z=="Fingers.R")
    assert len(hand)==1649
    j=hand[0]-372
    arm=j+np.arange(2021)
    glass=j+2021+np.arange(176).reshape(11,16)
    coat=cut.sleeves[0]
    cuff=np.arange(j-48,j).reshape(2,24)
    assert (cut.z[glass]=='Arm.R').all() and (cut.z[cuff]=='Arm.R').all()
    combined=np.r_[coat.ravel(),cuff.ravel(),arm,glass.ravel()]
    control=Dressing(o,combined)
    base=Path(__file__).resolve().parents[1]
    with np.load(base/'assets/portraits/knuckles.npz') as k:rest=k['frest']*1000.
    with np.load(base/'assets/portraits/grip.npz') as k:lower=k['fl'].astype(float)
    UPPER,FORE,HAND='Upper arm.R','Forearm.R','Hand.R'
    scale=cut.s*.001
    from paper_cup import shaped
    palm=shaped('f',spacing=22.67,passes=3)
    anchor=None
    def perform(points,frame,J):
        nonlocal anchor
        p=points/scale
        rim=p[glass]
        C=rim[0].mean(0)+(rim[-1].mean(0)-rim[0].mean(0))*(.38/1.018)
        x=unit(rim[0,0]-rim[0,8])
        y=unit(rim[0,4]-rim[0,12])
        z=unit(rim[-1].mean(0)-rim[0].mean(0))
        R=unit(.94*x+.126*y)
        U=unit(np.cross(z,R))
        B=np.array([R,U,z])
        S,E,W=[np.array(J[name].translation)/scale for name in (UPPER,FORE,HAND)]
        assert np.linalg.norm(W-(C+58.*R-83.*U))<1.5,(W,C,frame)
        ex,ey,ez=(E-C)@B.T
        phi=np.arctan2(ex,-ey)-np.arcsin(np.clip(58./np.hypot(ex,ey),0.,.97))
        t=np.clip(phi+.092,.0,1.408)
        co,si=np.cos(t),np.sin(t)
        A=B.T@np.array([[co,-si,0.],[si,co,0.],[0.,0.,1.]])@B
        W2=C+A@(W-C)
        l=np.linalg.norm(E-S)
        d=np.linalg.norm(W-E)
        reach=W2-S
        dist=np.linalg.norm(reach)
        assert abs(l-d)<dist<l+d
        h=(l*l+dist*dist-d*d)/(2.*dist)
        n=unit(reach)
        k=.09+.66*smooth((t-.197)/1.077)
        pole=(1-k)*unit(E-S-n*((E-S)@n))+k*unit(R-.15*U-.52*z)
        elbow=S+h*n+np.sqrt(l*l-h*h)*unit(pole-n*(pole@n))
        UA=turn(E-S,elbow-S)
        FA=turn(W-E,W2-elbow)
        def upper(q):return S+(q-S)@UA.T
        def lower_arm(q):return elbow+(q-E)@FA.T
        def move_hand(q):return C+(q-C)@A.T
        # Gather the fabric around the elbow, tapering the correction
        # before the shoulder seam, and keep the rib with the cuff.
        s=p[coat]
        linear=np.arange(len(s))[:,None,None]
        a=smooth(linear/5.7)*(1.-smooth((linear-7.)/7.1))
        b=smooth((linear-7.)/7.1)
        p[coat]=s+a*(upper(s)-s)+b*(lower_arm(s)-s)
        p[cuff]=lower_arm(p[cuff])
        # Centre the wrist section in the cuff. Its thumb side follows the
        # cup axis in the palm, and tilts into the inside of the forearm.
        q=p[arm]
        old=C+(palm@B)@A.T
        F=unit(W2-elbow)
        tangent=unit(A@U)
        X=unit(z-F*(z@F))
        Y=unit(-np.cross(F,X))
        target=np.array([X,Y,F])
        t0=rest[:,2]
        u=lower[:,2]
        v=lower[:,3]
        # The anatomical section of a slim wrist under a cotton cuff.
        inner=.74+.238*smooth((u-.675)/.29)
        g=lower[:,:2]*1000.*inner[:,None]
        fore=elbow+np.column_stack([g,u*d+v*1000.])@target
        angle=smooth((t0+40.)/72.)
        bend=fore+angle[:,None]*(old-fore)
        # At the wrist the old grip already included an extreme bend. Take
        # the dorsal surface directly from the neutral hand through the
        # turn, then blend to the old finger targets past the crease.
        horizontal=W2+(rest*[1.,1.,1.])@np.array([z,-A@R,tangent])
        surface=fore+angle[:,None]*(horizontal-fore)
        eased=smooth((t0-1.)/24.)
        bend=surface+eased[:,None]*(old-surface)
        coverage=smooth((t0+115.)/52.)
        c0=smooth((u+.31)/.63)[:,None]
        arm_swing=upper(q)+c0*(lower_arm(q)-upper(q))
        p[arm]=arm_swing+coverage[:,None]*(bend-arm_swing)
        p[glass]=move_hand(p[glass])
        points[combined]=p[combined]*scale
        if anchor is None:
            anchor=(C.copy(),B.copy())
        cupM=around(A@B.T@anchor[1],anchor[0],C,scale)
        transport=np.array(J[HAND]@control.bones[HAND][2])
        return {UPPER:around(UA,S,S,scale),FORE:around(FA,E,elbow,scale),HAND:cupM@np.linalg.inv(transport)}
    control.retarget(perform,(UPPER,FORE,HAND),(HAND,glass))
    o['Cup wrist']='Hand, cup and forearm share one turning arc'

def finish(s):
    for o in s.objects:fit(o)
    assert sum(bool(o.get("Cup wrist")) for o in s.objects)==1
