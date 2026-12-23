"""Finish coordinated gestures on the stored performance shapes.

Work in each guest's local coordinates. A clap is one event for two hands,
with a common axis and an elbow solution on each side. No props are reset
or parents moved. Distances in the fitting room are in millimetres.
"""
from functools import lru_cache
from pathlib import Path
import numpy as np
from drape import unit,smooth,coordinates
from sidefit import knots, get_template
from headroom import local
from toast import turn
from paper_cup import knuckle, bend_fingers

# A raised sleeve sweeps through more space than a shoulder at rest.
# Dress the lock on the side of the raised arm. Leave the roots alone.
SWEPT={830:1,568:1,355:1,197:-1,125:-1,1063:1}
def sweep(b,k,p):
    d=SWEPT[k]
    ids=np.flatnonzero(b.z=='Hair')
    C,R=local(p,b)
    scale=b.s*.001
    pts=(p[ids]-C)@R.T/scale
    x,y,z=pts.T
    v=np.zeros_like(pts)
    if k==568:
        amount=smooth((x-67.)/44.)*smooth((66.-y)/52.)*smooth((144.-z)/77.)
        v[:,1]-=42.*amount
        v[:,2]+=12.*amount
    else:
        forward=smooth((y-(-20. if k==830 else 3.))/66.)
        lower=smooth((143.-z)/94.)
        amt=smooth((x*d-39.)/50.)*forward*lower
        v[:,0]-=d*(26. if k in (1063,355) else 32.)*amt
        v[:,1]+=12.*amt
    p[ids]+=scale*v@R

@lru_cache(None)
def geometry(key):
    with np.load(Path(__file__).resolve().parents[1]/'assets/portraits/grip.npz') as db:
        t=get_template(db,key)
    rest=knuckle[key+'rest']*1000.
    return t,rest

class Hand:
    def __init__(self,b,j,key):
        self.d=1.-2*j
        self.s=b.s*.001
        self.key=key
        self.scale=1.014 if key=='f' else 1.031
        self.t,self.rest=geometry(key)
        tag='RL'[j]
        self.top=b.sleeves[j]
        fingers=np.flatnonzero(b.z=='Fingers.'+tag)
        arm=np.flatnonzero(b.z=='Arm.'+tag)
        assert len(fingers)==1649
        self.full=int(fingers[0])-372+np.arange(2021)
        self.gear=arm[arm>fingers[-1]]
        self.extra=arm[arm<self.full[0]]
        base=coordinates(b.object.data.vertices)
        span=np.linalg.norm(np.diff(base[self.top].mean(1),axis=0),axis=1).sum()/self.s
        self.long=len(self.top)>16 or (len(self.top)==12 and span>360.)
        self.xt=knots(len(self.top),self.long)
        self.joint=np.flatnonzero(np.abs(self.t-1.)<.04)
        self.cuff=np.flatnonzero(np.abs(self.rest[372:,2])<9.)+372
    def separate(self,p,direction):
        # One onlooker rests two hands above the railing.
        d=direction*self.s*self.d*16.
        p[self.full[:372]]+=d*smooth((self.t-.928)/.87)[:,None]
        p[self.full[372:]]+=d
        p[self.gear]+=d

class Timing:
    def __init__(self,b,k):
        self.b=b
        self.k=k
        self.size=.001*b.s
        self.pair=b.role=='clap'
        self.strands=k in SWEPT
        self.rail=k==868
        self.waves=[]
        if b.role in ('cheer','dance'):
            for side in ('R','L'):
                ids=np.flatnonzero(b.z=='Fingers.'+side)
                if len(ids)==140:
                    skin=np.flatnonzero(b.z=='Arm.'+side)
                    self.waves.append((ids,skin,clock(b,ids,skin) if len(skin) else None))
        self.live=self.strands or self.pair or self.rail or bool(self.waves)
        if not self.live:return
        if self.pair or self.rail:
            key='m' if any(m.name.startswith('Arm ') and ' m' in m.name for m in b.object.data.materials) else 'f'
            self.hands=[Hand(b,j,key) for j in range(2)]
        if self.pair:self.setup()
    def apply(self,p):
        if not self.live:return
        if self.strands:sweep(self.b,self.k,p)
        if self.rail:
            q=p[self.b.sleeves[:,0]].mean(1)
            axis=q[0]-q[1];axis[2]=0.
            for arm in self.hands:arm.separate(p,unit(axis))
        if self.pair:self.clap(p)
        for ids,skin,at in self.waves:curl(p,ids,skin,at)

    @staticmethod
    @lru_cache(None)
    def reference(key):
        # Reference a patch of the metacarpals to find each wrist
        # independently of the pose of the elbows or the shoulder pads.
        pose=knuckle[key+'joints'].astype(float).copy()
        rest=knuckle[key+'rest'][:,2]
        for i in range(1,5):
            line=pose[i].copy()
            for j in range(1,4):
                length=np.linalg.norm(line[j]-line[j-1])
                u=(2.25-i)*.069
                phi=.107*(0.,.588,1.482,1.927)[j]
                pose[i,j]=pose[i,j-1]+length*unit(np.array([u,np.sin(phi),np.cos(phi)]))
        pose*=.952
        pose[0,1:]=[[.043,.003,.052],[.054,.009,.078],[.064,.019,.091]]
        scale=1.014 if key=='f' else 1.031
        ref=bend_fingers(key,pose,scale)*1000.
        ix=np.where((rest>.024)&(rest<.093))[0]
        centre=ref[ix-372].mean(0)
        return ix,ref[ix-372]-centre,centre
    def orient(self,p,arm):
        v=p[arm.full].astype(float)/self.size
        ix,r,c=self.reference(arm.key)
        mean=v[ix].mean(0)
        h,_,t=np.linalg.svd(r.T@(v[ix]-mean))
        axes=h@t
        w=mean-c@axes
        return v,axes,w
    def setup(self):
        # Shift the lowest point of each beat to the closing position.
        # The original phase and duration remain specific to each actor.
        blocks=self.b.object.data.shape_keys.key_blocks
        assert len(blocks)==25 and not self.b.rig
        w=[]
        for k in list(blocks)[1:]:
            p=coordinates(k.data)
            _,q,a=self.orient(p,self.hands[0])
            _,v,b=self.orient(p,self.hands[1])
            x=unit(v[1]-q[1])
            w.append((a-b)@x)
        self.closing=min(w)
        self.light=1. if self.hands[0].key=='f' else 0.
        self.phase=self.b.phase
        # The minimum distance between palms can occur *between* the keys.
        # Measure the interpolated knuckle and finger positions, then adjust
        # the wrist targets before solving the two arms a second time.
        self.delay=0.
        positions=[]
        for block in blocks:
            p=coordinates(block.data)
            axis=self.clap(p)
            tips=[p[h.full[372:]].astype(float)/self.size for h in self.hands]
            positions.append(tips)
        points=np.asarray(positions)@axis
        A,B=points[:-1],points[1:]
        before=np.concatenate([points[:1],points[:-2]])
        after=np.concatenate([points[2:],points[-1:]])
        speed0=.5*(B-before)
        speed1=.5*(after-A)
        gap=1.e5
        for u in np.linspace(0.,1.,33):
            row=(1.-smooth(u))*A+smooth(u)*B+u*(1.-u)*((1.-u)*speed0-u*speed1)
            gap=min(gap,float((row[:,0].min(1)-row[:,1].max(1)).min()))
        self.delay=max(0.,.5*(1.86-gap))
    def clap(self,p):
        pair=[self.orient(p,a) for a in self.hands]
        v0,q0,w0=pair[0]
        v1,q1,w1=pair[1]
        x=unit(q1[1]-q0[1])
        x[2]=0.
        x=unit(x)
        y=np.array([-x[1],x[0],0.])
        up=np.array([0.,0.,1.])
        spread=(w0-w1)@x
        # The palms are slightly cupped as the hands come together.
        free=np.clip((spread-self.closing)/387.,0.,1.)
        gap=.92*max(0.,spread-self.closing-1.5)
        centre=(w0+w1)*.5
        shoulder=p[self.b.sleeves[:,0]].mean(1).astype(float)/self.size
        mid=shoulder.mean(0)
        centre-=y*np.clip(((centre-mid)@y-327.)*.481,-4.,34.)
        # Alternate which palm leads. Vary both pitch and height.
        for j,arm in enumerate(self.hands):
            d=arm.d
            v,Q,W=pair[j]
            s=shoulder[j]
            E=v[arm.joint].mean(0)
            lead=np.sin(self.phase)*d
            angle=.524+lead*.14+.084*np.cos(self.phase)+.108*free
            axis=np.sin(angle)*y+np.cos(angle)*up
            U=unit(np.cross(axis,x))
            # Right and left hands use mirrored rest coordinates.
            a=.156*free
            face=-d*x*np.cos(a)+axis*np.sin(a)
            reach=axis*np.cos(a)+d*x*np.sin(a)
            R=np.stack([-U,face,reach])
            assert np.linalg.det(Q)*np.linalg.det(R)>0.
            hand=(v-W)@Q.T
            # Take a little of the curl out of the extended fingertips.
            depth=hand[:,1]
            t=arm.rest[:,2]
            push=np.maximum(depth-12.9,0.)
            hand[:,1]-=(push-6.92*np.tanh(push/6.92))*smooth((t-2.)/27.)*(1.-.65*free)
            posed=hand@R
            extra=(-d*posed[t>3.]@x).max()
            offset=np.clip(extra,18.2,24.)+.79+self.delay*smooth((.655-free)/.28)
            w=centre+d*(offset+.5*gap)*x+lead*(9.5*y+17.*up)+d*7.2*free*up
            L=316.-13.*self.light+3.73*np.cos(self.phase)
            D=262.-10.*self.light+3.42*np.sin(self.phase)
            e=unit(w-s)
            dist=np.linalg.norm(w-s)
            if dist>L+D-17.:
                dist=L+D-17.
                w=s+e*dist
            h=(L*L-D*D+dist*dist)/(2.*dist)
            pole=unit(E-s-e*((E-s)@e))
            elbow=s+h*e+np.sqrt(max(0.,L*L-h*h))*pole
            self.bend(p,arm,v,s,E,W,elbow,w,posed)
        return x
    def bend(self,p,arm,v,s,E,W,e,w,posed):
        # Reorient two bones with very little radial scaling. Blend at
        # the elbow, the cuff and the heel of the hand. Keep the watch
        # and the skin underneath it on the same moving segment.
        u=unit(E-s)
        f=unit(W-E)
        up=turn(E-s,e-s)
        low=turn(W-E,w-e)
        inc=np.linalg.norm(e-s)-np.linalg.norm(E-s)
        dif=np.linalg.norm(w-e)-np.linalg.norm(W-E)
        def upper(q):
            t=((q-s)@u)/np.linalg.norm(E-s)
            return s+((q-s)+(t*inc)[...,None]*u)@up.T
        def lower(q):
            t=((q-E)@f)/np.linalg.norm(W-E)
            return e+((q-E)+(t*dif)[...,None]*f)@low.T
        def sleeve(q,t):
            if not len(q):return q
            a=smooth((t-.101)/.376)
            b=smooth((t-.75)/.541)
            return q+(a-b)[...,None]*(upper(q)-q)+b[...,None]*(lower(q)-q)
        t=arm.t
        r=arm.rest[:,2]
        upv=upper(v)
        fore=lower(v)
        m=smooth((t-.784)/.42)
        body=fore.copy()
        body[:372]=upv[:372]+m[:,None]*(fore[:372]-upv[:372])
        k=smooth((r+28.)/57.)
        body+=k[:,None]*(w+posed-body)
        p[arm.full]=body*self.size
        edge=p[arm.top].astype(float)/self.size
        p[arm.top]=sleeve(edge,arm.xt[:,None])*self.size
        if len(arm.extra):
            q=p[arm.extra].astype(float)/self.size
            t=((q-s)@u)/np.linalg.norm(E-s)
            p[arm.extra]=(lower(q) if arm.long else sleeve(q,t))*self.size
        if len(arm.gear):p[arm.gear]=lower(p[arm.gear].astype(float)/self.size)*self.size

# Lightweight cheering hands retain the original 140 vertices. Turn the
# cross section at each knuckle with its two neighbours, even when a finger
# folds all the way back toward the palm.
PHI=np.arange(5)*np.pi*.4
TUBE=np.stack([np.cos(PHI),np.sin(PHI)],axis=1)
LEN=np.array([58.,73.5,79.,72.])
JOINT=LEN[:,None]*np.array([.452,.348,.20])
def curl(p,ids,skin,at):
    h=p[ids].astype(float)
    tab=h[:40].reshape(5,8,3)
    rings=h[40:].reshape(5,4,5,3)
    ctr=tab.mean(1)
    forward=unit(ctr[-1]-ctr[2])
    across=unit(tab[3,0]-tab[3,4])
    normal=unit(np.cross(forward,across))
    across=np.cross(normal,forward)
    hand=np.stack([across,normal,forward])
    size=np.linalg.norm(tab[3,0]-tab[3,4])/82.
    origin=ctr[3]-forward*18.*size
    digits=(rings.mean(2)-origin)@hand.T/size
    side=1. if digits[4,0,0]>0 else -1.
    bend=(digits[:4,3,1]-digits[:4,0,1])/44.
    close=np.clip(bend/1.28,.015,1.)
    squeeze=np.mean(close[:3])
    # Free hands spread and relax. A pointed index remains long while
    # the other three fingers fold around the distal crease.
    angle=close[:,None]*np.array([.78,2.055,3.204])
    angle+=np.array([.002,.021,.021])+(1.-close[:,None])*np.array([-.038,.049,.104])
    splay=(np.arange(4)-1.5)*(.121-.113*close)
    head=unit(np.stack([np.broadcast_to(splay[:,None],(4,3)),np.sin(angle),np.cos(angle)],axis=-1))
    x=np.zeros((5,4,3))
    x[:4,0,0]=[-27.9,-9.95,9.1,28.]
    x[:4,0,1]=[2.,0.,-.5,1.]
    x[:4,0,2]=[10.8,14.9,16.7,14.3]
    x[:4,1:]=x[:4,:1]+np.cumsum(JOINT[:,:,None]*head,axis=1)
    # The thumb opposes the fingers on the outside of a fist.
    a=np.array([[25.,2.,-40.],[45.,11.,-19.],[55.,24.,2.],[61.,29.,21.]])
    b=np.array([[25.,3.,-40.],[42.,19.,-22.],[47.,44.,-6.],[25.,61.,3.]])
    x[4]=a+(b-a)*smooth((squeeze-.155)/.789)
    x[:,:,0]*=side
    span=unit(np.diff(x,axis=1))
    tangent=np.concatenate([span[:,:1],unit(span[:,1:]+span[:,:-1]),span[:,-1:]],axis=1)
    minor=unit(np.cross(tangent,[1.,0.,0.]))
    major=unit(np.cross(minor,tangent))
    radius=np.array([8.21,9.43,9.72,9.04,12.0])[:,None]*np.array([1.01,.962,.813,.556])
    rings[:]=origin+size*((x[:,:,None]+radius[:,:,None,None]*(
        TUBE[:,0,None]*major[:,:,None]+TUBE[:,1,None]*minor[:,:,None]))@hand)
    # A shallow arch across the knuckles. Round the heel into the wrist.
    q=(tab-origin)@hand.T/size
    q[1:, :,0]*=np.array([.955,.976,1.,.934])[:,None]
    q[1:, :,1]*=np.array([.93,.89,.839,.785])[:,None]
    q[2:,:,1]+=3.8*(q[2:,:,0]/40.)**2
    q[4,:,2]+=2.2-6.7*(q[4,:,0]/40.)**2
    tab[1:]=origin+size*(q[1:]@hand)
    if len(skin):
        # Turn into a flatter oval across the wrist. Phase the final arm
        # ring to agree with the first palm ring, distributing the twist
        # over the exposed forearm. The join itself is added after posing.
        idx=skin[-24:].reshape(2,12)
        a=(p[idx].astype(float)-origin)@hand.T/size
        z=unit(a[0,:,:2]-a[0,:,:2].mean(0))
        phi=np.arange(12)*np.pi/6.+at*np.pi/4.
        target=np.stack([np.cos(phi),np.sin(phi)],axis=1)
        a[0,:,:2]=unit(.616*z+.384*target)*[32.1,27.4]+a[0,:,:2].mean(0)*.28
        a[0,:,2]=.48*a[0,:,2]-.52*109.
        a[1,:,:2]=target*[28.5,22.7]
        a[1,:,2]=-80.
        p[idx]=origin+size*(a@hand)
        q[0:2,:,:2]=unit(q[0:2,:,:2])*np.array([[28.65,21.25],[32.7,21.1]])[:,None,:]
        q[0,:,2]=-60.
        q[1,:,2]=-43.
        tab[0:2]=origin+size*(q[0:2]@hand)
    p[ids]=h

def clock(b,f,skin):
    # Choose the same pair of starting vertices for the full animation.
    assert len(skin) in (72,84,120)
    pts=np.stack([coordinates(k.data) for k in b.object.data.shape_keys.key_blocks])
    tab=pts[:,f[:40]].reshape(len(pts),5,8,3)
    along=unit(tab[:,4].mean(1)-tab[:,2].mean(1))
    x=unit(tab[:,3,0]-tab[:,3,4])
    y=unit(np.cross(along,x))
    x=np.cross(y,along)
    cv=pts[:,skin[-24:]].reshape(len(pts),2,12,3)
    r=cv-cv.mean(2,keepdims=True)
    a=(r*x[:,None,None,:]).sum(-1)
    h=(r*y[:,None,None,:]).sum(-1)
    assert (a*np.roll(h,-1,axis=2)-h*np.roll(a,-1,axis=2)).min()>0
    phi=np.arctan2(h,a)-np.arange(12)*np.pi/6
    centre=np.exp(1j*phi).mean()
    return int(np.rint(np.angle(centre)*4/np.pi))%8

def join(o,timing):
    import bmesh
    from deltoid import new_faces
    seams=[(f[:8],arm[-12:],at) for f,arm,at in timing.waves if len(arm)]
    if not seams:return
    me=o.data
    lock=[coordinates(k.data) for k in me.shape_keys.key_blocks]
    bm=bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    for heel,cuff,at in seams:
        def cap(ring):
            return next(f for f in bm.verts[int(ring[0])].link_faces if len(f.verts)==len(ring))
        palm,stem=cap(heel),cap(cuff)
        assert [v.index for v in stem.verts]==cuff.tolist()
        assert [v.index for v in palm.verts]==heel[::-1].tolist()
        material=stem.material_index
        assert palm.material_index==material
        bm.faces.remove(palm)
        bm.faces.remove(stem)
        new_faces(bm,[cuff,heel,at,material])
    bm.to_mesh(me)
    bm.free()
    me.update()
    assert all(np.array_equal(coordinates(k.data),before) for k,before in zip(me.shape_keys.key_blocks,lock,strict=True))
    o['Open wrist joins']=len(seams)
