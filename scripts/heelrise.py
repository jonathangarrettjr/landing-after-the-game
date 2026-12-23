"""Give the upward accent of a cheer a fixed point on the ground.

A stationary fan pushes through the ball of each foot. The raised heel,
knit, trouser and ankle all turn together. The toe box stays planted.
"""
from math import pi
from random import Random
import numpy as np
from drape import smooth,coordinates,unit
from sidefit import regions

UP=np.array([0.,0.,1.])

class Sole:
    def __init__(self,o,z,side,p,base):
        # First row of the local last. The widest point across the shoe
        # is parallel to the crease along which the sole flexes.
        self.shoe=np.flatnonzero(z=='Shoe.'+side)
        self.leg=np.flatnonzero(z=='Leg.'+side)
        n=16 if o.get('Detail')=='Portrait' else 12
        self.rim=self.shoe[:n]
        self.mobile=np.r_[self.leg,self.shoe]
        a=p[self.rim]
        axis=unit(a[0]-a[n//2])
        self.f=unit(np.cross(UP,axis))
        toe=a[n//4]
        heel=a[3*n//4]
        assert (toe-heel)@self.f>.18
        self.s=o['Height m']/1.78
        self.center=.65*toe+.35*heel
        self.center[2]=base
        self.length=(toe-heel)@self.f
    def delta(self,q,t):
        f=self.f
        proj=(q-self.center)@f
        across=q[...,2]-self.center[2]
        # Blend from the instep to the toe flex zone.
        zone=np.minimum(.106,.046+.84*np.maximum(0.,across/self.s))
        turn=t*smooth((.005-proj/self.s)/zone)
        sine=np.sin(turn)
        ct=np.cos(turn)-1.
        return np.expand_dims(ct*proj+sine*across,-1)*f+np.expand_dims(ct*across-sine*proj,-1)*UP
    def ankle(self,t):
        return self.delta(self.center-.395*self.length*self.f+UP*.103*self.s,t)
    def push(self,q,p,step,t):
        r=p[self.mobile]
        share=smooth((r[:,2]/self.s-.076)/.137)
        delta=self.delta(r,t)
        # Each lower shin comes forward with its own ankle. The sock
        # follows the lower leg inside the flexing shoe.
        j=len(self.leg)
        angle=self.ankle(t)
        delta[:j]=angle
        share[:j]=smooth((r[:j,2]/self.s-.103)/.271)
        w=share[:,None]
        q[self.mobile]=r+delta+w*(step-delta)
def refine(o):
    if o.get('Role')!='cheer' or o.get('Heel rise') or o.get('Rig') or not o.name.startswith('Fan '):return 0
    z=regions(o)
    keys=list(o.data.shape_keys.key_blocks)
    k=len(keys)-1
    base=np.flatnonzero(z=='Shoe.R')[:12]
    h=np.array([min(b.data[i].co.z for i in base) for b in keys[:k]])
    if np.ptp(h)<.018:return 0
    # Anchor both shoes to the same ground plane they use at rest.
    name=int(o.name.split()[1])
    raw=np.stack([coordinates(b.data) for b in keys[:k]]).astype(float)
    shoe=np.flatnonzero(np.isin(z,['Shoe.R','Shoe.L']))
    hz=raw[:,shoe,2].min(1)
    top=float(hz.min())
    assert 0.<top<.002 and k in (12,16)
    raw[:,:,2]-=(hz-top)[:,None]
    soles=[Sole(o,z,side,raw[0],top) for side in 'RL']
    # Vary the beat, the delay and the amount of the second push.
    # Weight goes onto the forefoot as the knees straighten.
    t=np.arange(k)/k
    rnd=Random(3827+name)
    ht=raw[:,np.flatnonzero(z=='Waist')[:16],2]
    if not ht.shape[1]:ht=raw[:,np.flatnonzero(z=='Coat')[:12],2]
    signal=ht.mean(1)
    rise=(signal-signal.min())/max(.001,np.ptp(signal))
    first=t[np.argmax(rise+.426*(hz-top)/np.ptp(hz))]+rnd.uniform(-.033,.017)
    if rnd.random()<.5:first+=.5
    beat=.5+.5*np.cos(4*pi*(t-first))
    boost=rnd.uniform(.32,.8)
    lead=.5+.5*np.cos(2*pi*(t-first))
    peak=rnd.uniform(.159,.233)
    theta=peak*beat*(boost+(1.-boost)*lead)
    for i,p in enumerate(raw):
        step=sum(foot.ankle(theta[i]) for foot in soles)*.5
        q=p+step
        for foot in soles:foot.push(q,p,step,theta[i])
        raw[i]=q
    for i,b in enumerate(keys):b.data.foreach_set('co',raw[i%k].astype('f').ravel())
    o.data.vertices.foreach_set('co',raw[0].astype('f').ravel())
    o.data.update()
    o['Heel rise']='Heel lift with the forefoot planted'
    return 1
def finish(s):
    n=sum(refine(o) for o in s.objects)
    print('Forefoot push',n,flush=True)
    return n
