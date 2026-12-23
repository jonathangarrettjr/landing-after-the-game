"""Response to the stage.

A cheer trails off one hand at a time. The dancer dips through the
waist and takes a lighter second step.
The contact points and the length of each limb stay independent
of the timing. All changes are made on editable Blender keys.
"""
import math
from random import Random
from types import SimpleNamespace
import numpy as np
from sidefit import regions,section,knots
from drape import coordinates,smooth,unit
from hinge_test import trace
from hinge import get_seams
Z=np.array([0.,0.,1.])

def rotation(axis,t):
    u=unit(axis)
    C=math.cos(t)
    x,y,z=u
    return C*np.eye(3)+(1.-C)*np.outer(u,u)+math.sin(t)*np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])

def horizontal(axis):
    return unit(axis-axis[2]*Z)

def swell(dt,before,after,top=.022):
    t=(dt+.5)%1.-.5
    length=before if t<0 else after
    return float(smooth(1.-(abs(t)-top)/(length-top)))

class Arc:
    def __init__(self,o,z,shirt,co,side,key):
        self.tag=side
        self.sign=1 if side=='R' else -1
        j='RL'.index(side)
        self.cap=cap=shirt[j]
        self.cut,self.kind,self.idx,self.mat=trace(o,z,shirt,co,side,key)
        self.arm=arm=np.flatnonzero(z=='Arm.'+side)
        self.fingers=hand=np.flatnonzero(z=='Fingers.'+side)
        self.all=np.r_[cap.ravel(),arm,hand]
        self.s=o['Height m']/1.78
        self.vest=self.cut=='vest'
        self.mobile=np.r_[arm,hand]
        if self.vest:
            self.root=arm[:3*cap.shape[-1]].reshape(3,-1)
        else:
            self.t=np.r_[knots(22,True)[:-1],1.766,1.78,1.817,1.827] if len(cap)==25 else np.r_[knots(10,False)[:5],.474,.507,.54] if len(cap)==8 else knots(len(cap), self.cut=='long')
    def points(self,p):
        return self.mat@p[self.idx]
    def move(self,p,Q,center):
        # Arm, watch, bracelets and hands move as one unit. Keep the
        # binding of a sleeveless shirt at the top of the deltoid.
        M=self.mobile
        if self.vest:origin=p[self.root].copy()
        p[M]=center+(p[M]-center)@Q.T
        if self.vest:
            p[self.root]=origin+np.array([.125,.57,.923])[:,None,None]*(p[self.root]-origin)
            return
        old=p[self.cap]
        new=center+(old-center)@Q.T
        offset=new-old
        influence=smooth((self.t+.032)/.31)
        new=old+influence[:,None,None]*offset
        # Round the cap off from the armhole, keeping each supported
        # end of the upper arm on the joint axis.
        k=5
        ease=np.array([.0,.28,.50,.62,.36])
        w=1.-np.trace(Q)/3.
        for j in range(2):
            a=np.concatenate([p[self.seam][None],new])
            m=.49*(a[:k]+new[1:k+1])+.01*(np.roll(new[:k],1,axis=1)+np.roll(new[:k],-1,axis=1))
            new[:k]+=min(1.,w*23.)*ease[:,None,None]*(m-new[:k])
        new[0]+=center-new[0].mean(0)
        p[self.cap]=new

def outfit(o):
    z=regions(o)
    tb,sl=section(o.data,z=='Coat')
    co=coordinates(o.data.vertices)
    key='m' if any(m.name.startswith('Arm ') and ' m' in m.name for m in o.data.materials) else 'f'
    arms=[Arc(o,z,sl,co,side,key) for side in 'RL']
    seam=get_seams(o,SimpleNamespace(sleeves=sl,torso=tb))
    for j,a in enumerate(arms):a.seam=seam[j]
    return z,arms

def settle(a,p,h,right,front,angle,draw):
    # Turn the whole limb toward the audience member's front on
    # the release. The elbow does not fold a second time.
    if abs(angle)+abs(draw)<.0001:return
    ray=horizontal(h[4]-h[0])
    hinge=unit(np.cross(Z,ray))
    Q=rotation(Z,draw*a.sign)@rotation(hinge,angle)
    a.move(p,Q,h[0])

def zone(h):
    d=h[4]-h[0]
    return np.arccos(np.clip(-unit(d)[2],-1.,1.))

# Lead hand response for audience members close to the moving camera.
# Angle in radians, centre of the release in the animation loop.
LEADS={35:(1.07,.761),218:(.83,.147),568:(.962,.75),131:(.49,.014),
    535:(.533,.121),558:(.368,.55),142:(.943,.941),144:(.814,.76)}

LEVELS={623:.754,624:.646}
# Keep the near hand close to the body where a neighbour leans in.
ROOM={(98,1):.81,(369,0):0.,(104,1):.235,(434,1):.407,(623,1):.174,(624,0):.228}

def refine(o):
    if not o.name.startswith('Fan ') or o.get('Role') not in ('cheer','dance','clap') or o.get('Moved to the beat'):return 0
    n=int(o.name.split()[1])
    assert not o.get('Rig')
    z,arms=outfit(o)
    close=(z=='Face').sum()>4300
    role=o['Role'];cheer=role=='cheer';clap=role=='clap'
    if clap and not close:return 0
    r=Random(int(o['Performance seed'])^9346531).uniform
    keys=o.data.shape_keys.key_blocks
    total=len(keys)-1
    base=np.array([coordinates(k.data) for k in keys[:-1]],dtype=float)
    belt=np.flatnonzero(z=='Waist')[:16]
    # The first loop on a skirt is down at the hem. Start the bend
    # from the fitted waistband on its fourth loop.
    if close and len(np.flatnonzero(z=='Waist'))==7*16:
        belt=np.flatnonzero(z=='Waist').reshape(7,16)[3]
    waist=base[:,belt].mean(1)
    mids=np.stack([base[:,a.fingers].mean(1) for a in arms])
    path=np.stack([[a.points(frame) for frame in base] for a in arms])
    neck=path[:,:,0].mean(0)
    lift=(mids[:,:,2]-neck[None,:,2])/arms[0].s
    high=lift.max(1)
    ups=np.array([[zone(h) for h in side] for side in path])
    lead=int(np.argmax(high))
    deep=int(np.argmin(.67*lift[lead]+.096*ups[lead]))/total
    centre=(deep+r(-.049,.049))%1.
    # Some supporters wave the flag high the whole time, others lower
    # their hands for a beat before the reply from the crowd.
    volume=r(.53,1.08) if cheer else r(.285,.692)
    if not close and r(0.,1.)<.18:volume*=.29
    if n in LEADS:volume,centre=LEADS[n]
    scale=LEVELS.get(n,1.)
    if not scale:return 0
    peak=centre
    lag=r(.079,.167)*(1 if r(0.,1.)<.71 else -1)
    depth=r(.203,.285)
    reach=r(.212,.294)
    offset=r(.16,.41)
    pitch=r(.034,.073) if cheer else r(.103,.185) if not clap else r(.058,.105)
    turn=r(-.049,.049)
    down=(np.argmin(waist[:,2])+r(-.9,.6))/total
    if not clap:
        # Settle toward a nearby low point on the fourth pulse.
        ux=np.arange(total)/total
        d=((ux-peak+.5)%1.-.5)**2
        down=np.argmin(waist[:,2]+.51*d)/total+r(-.032,.018)
    else:
        down=r(0.,1.)
    import shoulder_bag
    gear=shoulder_bag.mounting(o,z) if close else None
    face=np.flatnonzero(np.isin(z,['Face','Hair','Accessories']))
    inside=np.flatnonzero(np.isin(z,['Coat','Layers']))
    upper=np.unique(np.r_[face,inside,*[a.all for a in arms]])
    loom=np.isin(upper,inside)&~np.isin(upper,np.concatenate([a.cap.ravel() for a in arms]))
    support=0
    armswing=np.zeros((total,2,2))
    for i in range(total):
        t=i/total
        if not clap:
            for j,a in enumerate(arms):
                u=t-peak-(lag if j!=lead else 0.)
                beat=swell(u,depth,reach,.028)
                level=smooth((high[j]-.159)/.346)
                if not j==lead:level*=.85
                amp=volume*level
                q=ups[j,i]
                # Avoid moving the whole forearm through the chest
                # when an elbow is already close to the ribs.
                limit=max(.0,(q-.51)*.745)
                swing=min(amp*beat,limit,4.*max(0.,lift[j,i]+.008))
                # Small answering lift when the lead has come to rest.
                answer=swell(u+.12 if j!=lead else u+.382,.154,.186,.011)
                counter=(.081+.032*(j!=lead))*answer*smooth((2.72-q)/.387)*smooth((q-.32)/.587)
                if high[j]<.099:counter*=.48
                if a.vest:
                    swing*=.678;counter*=.72
                shift=offset*swing
                gain=ROOM.get((n,j),1.)*scale
                armswing[i,j]=[(swing-counter)*gain,shift*gain]
                if abs(swing-counter)>.003:support+=1
    # Filter the joint angles over a short moving window. Averaging
    # vertex positions here would cut across the arc and shorten the arm.
    width=.081 if n in LEADS else .179 if total==12 else .208
    if n in (414,81,302,31,35):width=.217
    armswing+=width*(np.roll(armswing,-1,axis=0)+np.roll(armswing,1,axis=0)-2.*armswing)
    for i,p in enumerate(base):
        t=i/total
        P=path[:,i]
        right=horizontal(P[0,0]-P[1,0])
        forward=np.cross(Z,right)
        for j,a in enumerate(arms):
            settle(a,p,P[j],right,forward,*armswing[i,j])
        if close:
            # Dip through the breastbone, with the shoulders arriving
            # before the head settles. Never move the planted shoes.
            ease=swell(t-down,.199,.274,.009)
            echo=swell(t-down-.468,.162,.211,.014)
            bend=scale*pitch*(ease+.38*echo-.131)
            roll=scale*turn*(swell(t-down-.043,.221,.25,.011)-.583*echo)
            pivot=waist[i]+.071*Z*arms[0].s
            Q=rotation(forward,roll)@rotation(right,-bend)
            x=p[upper]-pivot
            w=np.ones(len(x))
            w[loom]=smooth((x[loom,2]/arms[0].s-.012)/.238)
            p[upper]+=w[:,None]*(x@Q.T-x)
            shoulder_bag.carry(p,gear,Q,pivot)
    if not close and not support:return 0
    assert np.isfinite(base).all()
    for pos,k in enumerate(keys):
        k.data.foreach_set('co',base[pos%total].astype('f').ravel())
    o.data.vertices.foreach_set('co',base[0].astype('f').ravel())
    o.data.update()
    o['Moved to the beat']='Lean and recover' if clap else ('Response with right lead' if lead==0 else 'Response with left lead')
    return 1

def apply(s):
    result=[o.name for o in s.objects if refine(o)]
    print('Stage response',len(result),flush=True)
    return result
