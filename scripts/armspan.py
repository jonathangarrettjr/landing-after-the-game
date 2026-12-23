"""Refine the free arm in a conversation or at rest.

The carried drinks and their fingers have their own fitted grips. Leave them
alone. On the other side, follow each sleeve, the bend through the elbow
and the crease at the base of the hand. Move the wristband with the hand.
"""
import numpy as np
import sidefit
from drape import unit, smooth, coordinates

def rolled(X):
    # The short cap at a sleeveless armhole has four closely spaced loops.
    # Let the biceps approach the elbow without the abrupt change in axis
    # where it meets the shoulder. Keep the inserted end under the binding.
    compact=len(X)<12
    i=6 if compact else 8
    center=X.mean(1)
    start=center[1]
    elbow=center[i]
    upper=elbow-start
    away=unit(center[1]-center[0])
    target=unit(upper)
    align=unit(away+target)
    u=np.array([.084,.219,.422,.745]) if compact else np.array([.084,.211,.394,.548,.752,.89])
    assert len(u)==i-2
    arc=(1.-u)[:,None]*start+u[:,None]*elbow
    k=away-(away@target)*target
    arc+=((1.-u)**2*np.sin(u*2.65)*.067)[:,None]*k
    center0=center[2:i]
    mid=center0*.114+.886*arc
    r=X[2:i]-center0[:,None]
    from mathutils import Vector
    for j,g in enumerate(u):
        normal=unit(np.cross(r[j,0],r[j,len(r[j])//4]))
        t=unit(align*max(0.,1.-g*2.5)+target*min(1.,g*2.5))
        if normal@t<0:normal*=-1
        R=np.array(Vector(normal).rotation_difference(Vector(t)).to_matrix())
        r[j]=r[j]@R.T
    # Fit a rounded shoulder, a convex muscle belly and a narrower elbow.
    w=np.linalg.norm(r,axis=2)
    radius=np.interp(u,[0.,.08,.222,.46,.73,.97],[.96,1.05,1.062,1.01,.915,.791])
    anchor=np.mean(np.linalg.norm(X[1]-start,axis=1))
    avg=np.mean(w,axis=1)
    weight=.82*smooth((.89-u)/.55)
    gain=(anchor*radius/avg-1.).clip(-.24,.24)
    r*=1.+(weight*gain)[:,None,None]
    X[2:i]=mid[:,None]+r
    return X

def shorten(direction,limit):
    # Smoothly ease into the outer 15 mm, so a limb passing the threshold
    # does not change speed in a single frame.
    length=np.linalg.norm(direction)
    extra=length-limit
    ease=.5*(extra+np.sqrt(extra*extra+.0075**2))
    return -ease*direction/max(length,.01)

class FreeArm:
    def __init__(self,k,b,j,skip=()):
        self.live=False
        self.b=b
        o=b.object
        if b.rig:return
        self.limit=b.role in ('watch','drink','chat','sit')
        if not self.limit and b.sleeves.shape[1]!=2:return
        if (k,j) in skip:return
        self.hem=sl=b.sleeves[j]
        tag='.RL'[j+1]
        f=np.flatnonzero(b.z=='Fingers.'+tag)
        group=np.flatnonzero(b.z=='Arm.'+tag)
        # Trained grips, watches and animated rigs have their own envelope.
        if len(f)>=1649:return
        self.wrist=f[8:16] if len(f)==140 else f[:9]
        n=sl.shape[1]
        self.tank=len(sl)==2
        self.n=n
        base=coordinates(o.data.vertices)
        span=np.linalg.norm(np.diff(base[sl].mean(1),axis=0),axis=1).sum()
        self.long=len(sl)>16 or (len(sl)==12 and span>.36)
        t=self.t=sidefit.knots(len(sl),self.long)
        if self.long:
            self.indices=np.empty((0,n),int)
            self.e=sl[np.argmin(abs(t-1.))]
            self.other=np.r_[group,f]
        else:
            rings=np.array([.431,.558,.785,.91,.956,1.,1.128,1.254,1.453,1.642,1.791,1.88])
            if n==12:rings=rings[[0,2,5,7,9,11]]
            if self.tank:rings=np.r_[-.028,.018,.114,.249,rings]
            else:rings=np.r_[t[-3]-.131,rings[rings>t[-3]-.087]]
            self.times=rings
            self.indices=group[:n*len(rings)].reshape(-1,n)
            self.e=self.indices[np.argmin(abs(rings-1.))]
            self.other=np.r_[group[n*len(rings):],f]
        self.live=True
    def apply(self,p):
        if not self.live:return
        b=self.b
        s=b.s
        a=p[self.hem[0]].mean(0)
        e=p[self.e].mean(0)
        c=p[self.wrist].mean(0)
        # Use the limb's own local axes and preserve the direction of the
        # forearm. Keep clear of the inside of the elbow on tight bends.
        shift1=s*shorten((e-a)/s,.319)
        shift2=s*shorten((c-e)/s,.263)
        if b.seat:shift1*=.41;shift2*=.47
        if not self.limit:shift1*=0.;shift2*=0.
        def offset(t):
            u=np.clip(t,.0,1.)
            v=smooth((t-.974)/.712)
            return u[:,None,None]*shift1+v[:,None,None]*shift2
        p[self.other]+=shift1+shift2
        if not self.tank:p[self.hem]+=offset(self.t)
        if self.long:return
        joint=p[self.indices].astype(float)
        disp=offset(self.times)
        if self.tank:
            disp[:3]*=np.array([0.,0.,.6])[:,None,None]
        joint+=disp
        if self.tank:joint=rolled(joint)
        # Distribute the bend over the three neighbouring rings. The elbow
        # outer point still projects a little beyond the inside of the crook.
        k=np.argmin(abs(self.times-1.))
        r=joint[k-1:k+2]
        q=r.mean(1,keepdims=True)
        incoming=unit((q[1]-q[0])[0])
        outgoing=unit((q[2]-q[1])[0])
        inside=unit(outgoing-incoming)
        bend=smooth((.919-incoming@outgoing)/1.19)
        rel=(r[1]-q[1])@inside
        factor=(.11+.137*bend)*(.66+.34*smooth((rel+.038)/.076))
        joint[k]+=factor[:,None]*(r[0]+r[2]-2.*r[1])
        p[self.indices]=joint

class Shoulder:
    """Reduce the lateral step from the sleeve binding to the biceps."""
    def __init__(self,b,j):
        tag='RL'[j]
        first=np.flatnonzero(b.z=='Arm.'+tag)[0]
        base=np.flatnonzero(b.z=='Fingers.'+tag)[0]-372
        self.span=b.s
        self.socket=b.sleeves[j,1]
        self.cap=np.arange(first,base).reshape(5,-1)
        from deltoid import loops
        ids,template=loops()
        self.center=base+np.where(np.abs(template[:372,2])<.061)[0]
        self.arm=base+np.where(ids[:372]<6)[0]
        self.stations=ids[self.arm-base]
    def apply(self,p):
        anchor=p[self.socket].mean(0)
        axis=unit(p[self.center].mean(0)-anchor)
        d=p[self.cap[3]].mean(0)-anchor
        offset=d-(d@axis)*axis
        # Blend the displacement across both edges of the joined skin.
        gain=.555*smooth((np.linalg.norm(offset)/self.span-.006)/.019)
        p[self.cap]-=gain*np.array([0.,0.,.325,.948,.993])[:,None,None]*offset
        curve=np.array([.963,.848,.692,.495,.298,.12])
        p[self.arm]-=gain*curve[self.stations,None]*offset

