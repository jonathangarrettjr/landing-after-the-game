"""An arc for the strumming hand, in the frame of the guitar.
Change the path across the playing surface, not the tempo or the fretting
fingers. Each contact is solved back up the arm, preserving both bone lengths.
"""
import numpy as np
from pathlib import Path
from math import sin,cos,pi
from soundboard import local
from drape import coordinates,unit,smooth
from joint_space import Dressing
from sidefit import regions,section,knots
from toast import turn,around

def finish(scene):
    o=scene.objects.get('Live • Guitar')
    if not o or o.get('Picking stroke'):return
    axis=local('guitar')[1]
    me=o.data
    body=regions(o)
    _,sl=section(me,body=='Coat')
    coat=sl[0]
    hand=np.flatnonzero(body=='Fingers.R')
    a=np.flatnonzero(body=='Arm.R')
    assert len(hand)==1655 and len(a)==474 and a[0]==hand[0]-474
    buttons=a[:102].reshape(3,34)
    arm=a[102:]
    stick=hand[-6:]
    joint=np.r_[a,hand,coat.ravel()]
    ctl=Dressing(o,joint)
    U,F,W='Upper arm.R','Forearm.R','Hand.R'
    # Work in local millimetres. Y points out through the strings.
    c,b=cos(.28),sin(.28)
    board=np.array([[-c,0.,b],[b,0.,c],[0.,1.,0.]])
    neck=np.array([95.,192.,1043.])
    with np.load(Path(__file__).resolve().parents[1]/'assets/portraits/knuckles.npz') as lib:
        rest=lib['mrest'][:,2].astype(float)*1000.
    t=np.r_[knots(22,True)[:-1],1.766,1.78,1.817,1.827][:,None,None]
    old=[coordinates(p) for p in [me.vertices]+[v.data for v in me.shape_keys.key_blocks]]
    def follow(x,f,J):
        p=x@axis.T*1000.
        s,e,w=[np.array(J[k].translation)@axis.T*1000. for k in (U,F,W)]
        tip=p[stick[[2,5]]].mean(0)
        u,v,h0=(tip-neck)@board.T
        phase=pi*(f-1.)/24.
        # A shorter backswing. Let the wrist turn as speed increases.
        u2=42.+.083*(u-47.)+.202*v+1.6*sin(phase)-.92*cos(4*phase)
        v2=64.*np.tanh(v/77.)
        dh=(-4./865.)*(u2-u)
        step=np.array([u2-u,v2-v,dh])@board
        amt=-.100+.197*v/88.
        co,si=cos(amt),sin(amt)
        A=np.array([[co,0.,si],[0.,1.,0.],[-si,0.,co]])
        def palm(z):return tip+step+(z-tip)@A.T
        w2=palm(w)
        r=np.linalg.norm(e-s)
        l=np.linalg.norm(w-e)
        v0=w2-s
        d=np.linalg.norm(v0);n=unit(v0)
        assert abs(r-l)<d<r+l
        k=(d*d+r*r-l*l)/(2.*d)
        centre=s+k*n
        target=np.array([335.,284.,1184.])-centre
        elbow=centre+np.sqrt(r*r-k*k)*unit(target-n*(target@n))
        first=turn(e-s,elbow-s)
        second=turn(w-e,w2-elbow)
        def top(z):return s+(z-s)@first.T
        def low(z):return elbow+(z-e)@second.T
        q=p[coat]
        enter=smooth((t-.009)/.254)
        fore=smooth((t-.788)/.422)
        p[coat]=q+(top(q)-q)*enter+(low(q)-top(q))*fore
        p[buttons]=low(p[buttons])
        X=p[np.r_[arm,hand[:-6]]]
        # The rolled cuff and brass buttons move rigidly with the
        # forearm. Move the palm through the soft section below the cuff.
        B=smooth((rest+303.)/71.)[:,None]
        G=smooth((rest+36.)/61.)[:,None]
        Y=top(X)+B*(low(X)-top(X))
        p[np.r_[arm,hand[:-6]]]=Y+G*(palm(X)-Y)
        p[stick]=palm(p[stick])
        x[joint]=p[joint]@axis*.001
        def frame(R,a,b):
            return around(axis.T@R@axis,a@axis,b@axis,.001)
        return {U:frame(first,s,s),F:frame(second,e,elbow),W:frame(A,w,w2)}
    ctl.retarget(follow,(U,F,W))
    for src,k in zip(old,[me.vertices]+[v.data for v in me.shape_keys.key_blocks]):
        src[joint]=coordinates(k)[joint]
        k.foreach_set('co',src.ravel())
    me.update()
    o['Picking stroke']='Down and back • pivot at the pick • original beat'
    print('Adjusted picking stroke',len(old)-2,'keys',flush=True)

def frame(scene):
    cam=next((o for o in scene.objects if o.type=='CAMERA' and o.get('In')==2689),None)
    if not cam or cam.get('Playing margin'):return
    anim=cam.data.animation_data
    track=anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves
    curve=next(x for x in track if x.data_path=='lens')
    for pt,mm in zip(curve.keyframe_points,[64.83,61.78,41.638],strict=True):
        pt.co.y=mm
    curve.update()
    cam.data.update_tag()
    cam['Playing margin']='Headstock to strumming elbow'

