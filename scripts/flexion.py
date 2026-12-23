"""The two shafts and the crease between them.

The fitting list records sides picked in a surface review of all arms.
e  inside of the moving elbow
v  upper arm under a sleeveless binding
w  wrist end of the forearm
u  sleeve edge
The band’s existing rigs, wrist orientation, props and timing are retained.
"""
import json
from pathlib import Path
import numpy as np
from drape import unit,smooth,coordinates
from sidefit import regions,section,knots
from hinge_test import trace,skin
from hinge import inner_fold
from joint_space import Dressing
from toast import turn

TAGS=json.loads(Path(__file__).with_name('flexion.json').read_text(encoding='utf-8-sig'))

def transverse(p,u):
    return p-(p@u)[...,None]*u

class Bend:
    def __init__(self,o,z,sl,co,key,side,flags):
        self.flags=flags
        self.role=o['Role']
        self.scale=float(o['Height m'])/1.78
        self.band=o.name.startswith('Live ')
        self.cap=cap=sl['RL'.index(side)]
        self.tag=side
        self.fingers=hand=np.flatnonzero(z=='Fingers.'+side)
        arm=np.flatnonzero(z=='Arm.'+side)
        self.cut,kind,idx,m=trace(o,z,sl,co,side,key)
        self.idx=idx;self.mat=m
        self.full=kind=='mesh'
        self.tank=self.cut=='vest'
        self.long=self.cut=='long'
        self.ids=idx
        n=cap.shape[1]
        change=[]
        if self.long:
            self.t=np.r_[knots(22,True)[:-1],1.766,1.78,1.817,1.827] if len(cap)==25 else knots(len(cap),True)
            change.append(cap[(self.t>=.257)&(self.t<=1.54)].ravel())
        if self.full:
            self.arm=hand[0]-372+np.arange(372)
            self.z=skin(key)[2]
            self.ids=np.r_[self.ids,self.arm]
            change.append(self.arm)
            if self.tank:
                self.peak=arm[:n*5].reshape(-1,n)
                self.ids=np.r_[self.ids,self.peak.ravel()]
                change.append(self.peak[2:].ravel())
        elif not self.long:
            x=np.array([.431,.558,.785,.91,.956,1.,1.128,1.254,1.453,1.642,1.791,1.88])
            if n==12:x=x[[0,2,5,7,9,11]]
            k=knots(len(cap),False)
            if self.tank:self.z=np.r_[-.028,.018,.114,.249,x]
            else:self.z=np.r_[k[-3]-.131,x[x>k[-3]-.087]]
            self.arm=arm[:n*len(self.z)].reshape(-1,n)
            self.ids=np.r_[self.ids,self.arm.ravel()]
            change.append(self.arm[2 if self.tank else 1:].ravel())
        self.keep=np.unique(np.concatenate(change))
        self.ids=np.unique(np.r_[self.ids,self.keep,cap.ravel()])
    def do(self,p):
        h=self.mat@p[self.idx]
        a,e,w=h[0],h[4],h[-1]
        u=unit(e-a)
        v=unit(w-e)
        s=self.scale
        if self.long:
            self.sleeve(p,h,u,v,s)
            return
        X=p[self.arm].copy()
        z=self.z
        if self.tank:
            # The cap remains round. Give the exposed muscle a straight
            # axis after the shoulder. The original binding is unchanged.
            if self.full:
                high=p[self.peak].copy()
                bias=transverse(high[-1].mean(0)-a,u)
                high[2:]-=np.array([.14,.537,.773])[:,None,None]*bias
                p[self.peak]=high
                target=transverse(h[2]-a,u)
                m=smooth((.898-z)/.298)
                X-=m[:,None]*(.753*target+(.77*bias-.753*target)*smooth((.694-z)/.139)[:,None])
            else:
                C=X.mean(1)
                shift=transverse(C-a,u)
                m=smooth((z-.052)/.323)*smooth((.99-z)/.189)
                X-=(.849*m[:,None]*shift)[:,None,:]
        if self.full:
            if 'e' in self.flags:X=inner_fold(X,e,u,w-e,z)
        else:
            C=X.mean(1)
            # Preserve the wrist turn but remove an S-curve in the long
            # exposed section left by blending the waving and rest poses.
            if 'w' in self.flags:
                diff=transverse(C-e,v)
                gain=.86*smooth((z-1.09)/.31)
                if self.arm.shape[1]==16:gain*=smooth((1.91-z)/.31)
                limit=.019*s
                gain*=np.minimum(1.,limit/np.maximum(.0001,np.linalg.norm(diff,axis=1)))
                X-=(gain[:,None]*diff)[:,None,:]
            if 'e' in self.flags or self.tank or 'w' in self.flags:
                # Round the inner fold without letting the two portions
                # of the skin cross. Keep both long bones straight.
                norm=unit(u+v)
                levels=(z>.619)&(z<1.482)
                i=np.argmin(abs(z-1.))
                rel=z[levels,None]-1.
                band=X[levels]
                q=(band-e)@norm
                lo=rel*s*.067
                d=lo-q
                mask=np.where(rel<0.,np.minimum(d,0.),np.maximum(d,0.))
                mask[rel[:,0]==0.]=-q[rel[:,0]==0.]
                band+=mask[:,:,None]*norm
                X[levels]=band
        p[self.arm]=X

    def sleeve(self,p,h,u,v,s):
        # The elbow is captured between two straight sections even when
        # the real corner is hidden on the inside of a rolled jacket.
        q=p[self.cap].astype(float)
        C=q.mean(1); R=q-C[:,None]
        t=self.t
        row=np.where((t>.517)&(t<1.417))[0]
        mid=np.argmin(abs(t-1.))
        a=C[0];e=C[mid]
        u=unit(C[5]-a)
        v=unit(h[8]-h[6])
        if np.linalg.norm(v)<.5:v=unit(h[9]-e)
        # Use the larger span of the forearm to avoid surface noise.
        v=unit(.45*v+.55*unit(h[9]-h[5]))
        bend=unit(u+v);inside=unit(v-u)
        flex=smooth((1.-u@v)/.92)
        strength=.93 if self.band else .35
        if len(t)>12:
            # Carry a small diagonal tension fold across the outside,
            # fading into the underside of a relaxed elbow.
            for i in range(5,mid+5):
                radial=unit(R[i])
                f=radial@inside
                wave=radial@unit(np.cross(bend,inside))
                t0=t[i]-.051*wave
                profile=np.interp(t0,[.41,.58,.71,.79,.852,.90,.955,1.028,1.09,1.138,1.202,1.27,1.394],[0.,.0007,-.002,.0024,-.0032,.0041,-.0043,.0014,.0035,-.004,.0022,-.0009,0.])
                wr=strength*(.32+.68*flex)*smooth((f+1.08)/.85)
                q[i]+=(s*wr*profile)[:,None]*radial
        # A monotone series of sections through the compressed elbow.
        p0=q[row].copy()
        v0=(p0-e)@bend
        height=(p0-e)@inside
        weight=smooth((height+.012*s)/(.032*s))
        target=(t[row,None]-1.003)*s*.062
        distance=np.abs(t[row,None]-1.003)
        edge=.001+.999*smooth((.34-distance)/.228)
        blend=.747*weight*flex*edge
        vv=v0+(target-v0)*blend
        k=np.argmin(abs(t[row]-1.003))
        vv[k]*=.115
        for i in range(k-1,-1,-1):
            vv[i]=np.minimum(np.minimum(vv[i],target[i]),vv[i+1]-.0044*s)
        for i in range(k+1,len(row)):
            vv[i]=np.maximum(np.maximum(vv[i],target[i]),vv[i-1]+.0044*s)
        p0+=(vv-v0)[:,:,None]*bend
        for j in range(4):
            avg=.39*(p0[:-2]+p0[2:])+.11*(np.roll(p0[1:-1],1,axis=1)+np.roll(p0[1:-1],-1,axis=1))
            p0[1:-1]+=(.54*weight[1:-1])[:,:,None]*(avg-p0[1:-1])
        q[row]=p0
        if 'w' in self.flags and not self.band:
            far=unit(h[-1]-p0[-1].mean(0))
            for j in np.where((t>1.266)&(t<=1.55))[0]:
                diff=transverse(C[j]-h[-1],far)
                q[j]-=diff*min(.58,.0065*s/max(.001,np.linalg.norm(diff)))
        p[self.cap]=q
        if self.full:
            # The liner inside a long sleeve moves with the fabric.
            z=self.z
            X=p[self.arm].astype(float)
            end=min(len(t),np.searchsorted(t,1.63)+1)
            midline=np.column_stack([np.interp(z,t[:end],j) for j in q[:end].mean(1).T])
            gain=.41*smooth((z-.434)/.26)*smooth((1.538-z)/.311)
            p[self.arm]=X+gain[:,None]*(midline-X)
def code(o):
    if o.name.startswith('Fan ') and o.name.split()[1].isnumeric():return str(int(o.name.split()[1]))
    if o.name.startswith('Live ') and o.get('Performance seed') is not None:return o['Role']
    return ''
def refine(o):
    name=code(o)
    if not name or o.get('Elbow crease'):return 0
    marks={side:TAGS[name+side] for side in 'RL' if name+side in TAGS}
    if not marks:return 0
    z=regions(o)
    _,sl=section(o.data,z=='Coat')
    co=coordinates(o.data.vertices)
    key='m' if any(m.name.startswith('Arm ') and ' m' in m.name for m in o.data.materials) else 'f'
    patches=[Bend(o,z,sl,co,key,j,flags) for j,flags in marks.items()]
    me=o.data
    allowed=np.unique(np.concatenate([a.keep for a in patches]))
    def fit(p,f,bind):
        for arm in patches:arm.do(p)
        return {}
    storage=[me.vertices]+[k.data for k in me.shape_keys.key_blocks]
    if o.get('Rig'):
        ids=np.unique(np.concatenate([a.ids for a in patches]))
        ref=[coordinates(q) for q in storage]
        Dressing(o,ids).retarget(fit,())
        for k,old in zip(storage,ref):
            old[allowed]=coordinates(k)[allowed]
            k.foreach_set('co',old.ravel())
    else:
        for k in storage:
            src=coordinates(k)
            temp=src.astype(float)
            fit(temp,0,{})
            src[allowed]=temp[allowed]
            k.foreach_set('co',src.ravel())
    if o.name.startswith('Live '):
        m=o.modifiers.get('Finish / ease the elbow')
        if m:m.factor=.335;m.iterations=2
    o['Elbow crease']='Upper arm and forearm • '+','.join(marks)
    me.update()
    return len(patches)
def finish(s):
    changed={o.name:n for o in s.objects if (n:=refine(o))}
    print('Contoured arms',sum(changed.values()),'people',len(changed),flush=True)
    return changed

