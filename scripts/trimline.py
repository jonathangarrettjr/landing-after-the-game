"""Lay flyaways close to the two lead walkers' actual hair surfaces.

Use the cut already defined by the hair mesh. Trace a little below the first
row at the roots, follow the curved surface away from the face and tuck the
tips down. Keep the silhouette, animated ponytail, elastic, beard, ear studs
and baseball cap separate. Dimensions are in the local head millimetres.
"""
import numpy as np
from math import pi
from sidefit import regions
from drape import coordinates,unit,smooth
from combing import fan_axes

def sample(shell,u,v):
    # Bilinear position in a swept strip of sixty sections around the head.
    u,v=np.broadcast_arrays(u,v)
    a=np.floor(u).astype(int)
    b=np.floor(v).astype(int).clip(0,len(shell)-2)
    i=(u-a)[...,None]
    j=(v-b)[...,None]
    return ((1.-j)*((1.-i)*shell[b,a%60]+i*shell[b,(a+1)%60])+
             j*((1.-i)*shell[b+1,a%60]+i*shell[b+1,(a+1)%60]))

class Dressing:
    def __init__(self,o,p,seed):
        hair=np.flatnonzero(regions(o)=='Hair')
        assert np.all(np.diff(hair)==1)
        self.seed=seed
        self.get=fan_axes(o)
        org,r=self.get(p)
        self.local=(p-org)@np.linalg.inv(r)
        self.shell=self.local[hair[:720]].reshape(12,60,3)
        self.rng=np.random.default_rng(seed+1941267)
        self.keys=[]
        self.values=[]
        if seed==7801:
            assert len(hair)==8484
            # Blend the temple under the cap. Round the corners at the
            # sideburn and tuck the edge behind the lower half of the ear.
            for sign,temple in [(1,59),(-1,31)]:
                for step,strength in [(-1,.356),(0,1.),(1,.713),(2,.264)]:
                    self.shell[1:6,(temple+step*sign)%60,0]+=sign*strength*np.array([.38,.64,1.19,1.37,.371])
                i=(temple+3*sign)%60
                self.shell[:3,i,1]+=[1.215,.517,.206]
                self.shell[:3,i,2]+=[1.688,1.093,.319]
                j=(temple-3*sign)%60
                self.shell[:3,j,0]+=np.array([1.397,.842,.315])*sign
                self.shell[:3,j,1]+=[.557,.285,.074]
                self.shell[:3,j,2]+=[1.741,.824,.314]
                # Carry the taper in a continuous arc around the ear
                # instead of leaving an abrupt change at the nape.
                for k,dx,dy,dz in [(0,.97,1.06,-.65),(1,1.086,1.013,1.095),(2,2.368,1.708,1.125),(3,1.724,.916,.987),(4,.826,.553,.48)]:
                    weight=np.array([1.,.81,.546,.247])
                    col=(temple-(2+k)*sign)%60
                    self.shell[:4,col]+=np.outer(weight,[sign*dx,dy,dz])
            self.keys.append(hair[:720])
            self.values.append(self.shell.reshape(720,3))
            group=hair[720:].reshape(647,6,2)
            # Three quarters of the cut is under the cap. Follow the
            # actual dip at each temple, ending back below its band.
            rand=np.random.default_rng(73291)
            order=rand.permutation(len(group))
            fringe=group[order[:178]]
            u=np.r_[self.rng.uniform(1.86,5.33,89),30.-self.rng.uniform(1.86,5.33,89)]
            self.place(fringe,u,1.33,3.44,.191,.287,.099,.253,.392)
            others=group[order[178:]]
            u=(self.rng.uniform(26.41,63.59,len(others)))%60.
            self.place(others,u,1.72,5.74,.44,.86,.094,.319,.175)
        else:
            assert seed==308 and len(hair)==48347
            strokes=hair[720:41200].reshape(1840,11,2)
            perm=np.random.default_rng(31874+seed).permutation(1840)
            # The leading fraction follows the animated ponytail. Leave
            # those guides and their attachment points intact.
            free=strokes[perm[int(.2462*1840):]]
            edges=free[:398]
            u=self.rng.uniform(2.12,27.88,len(edges))
            self.place(edges,u,2.11,5.27,.804,.755,.074,.284,.357)
            crown=free[len(edges):]
            u=self.rng.uniform(0.,60.,len(crown))
            self.place(crown,u,4.18,10.1,1.346,1.18,.107,.472,.197,spread=True)
            # Shorter accents are real tubes. Their rings close inside
            # the main hair volume at both ends.
            wide=hair[45011:46043].reshape(43,6,4)
            self.place(wide,((np.arange(43)*.61803399+.01)%1.)*60.,6.17,10.24,1.183,.72,.425,.213,.0,spread=True)
            bangs=hair[46043:47987].reshape(108,6,3)
            self.place(bangs,self.rng.uniform(2.08,27.92,len(bangs)),1.79,3.68,.642,.61,.202,.114,.16)
            temples=hair[47987:].reshape(20,6,3)
            base=self.rng.uniform(1.1,3.65,10)
            self.place(temples,np.r_[30.-base,base],1.71,3.52,.391,.58,.196,.13,.143)
        self.ids=np.concatenate(self.keys)
        self.pts=np.concatenate(self.values)
        assert len(np.unique(self.ids))==len(self.ids) and np.isfinite(self.pts).all()
    def place(self,ids,columns,lo,hi,lean,variation,width,lift,below,spread=False):
        n,k,m=ids.shape
        t=np.linspace(0,1,k)[None,:]
        phi=np.sin(pi*t)
        a=columns[:,None]
        def rand(x,y):return self.rng.uniform(x,y,(n,1))
        side=-np.cos(a*pi/30.)
        slip=side*lean+rand(-.56,.56)*variation
        # A fraction of a millimetre of unevenness is visible in
        # close-up. Keep ends off the face and away from the ear.
        u=a+slip*t+rand(-.112,.121)*phi
        v0=rand(.129,1.719) if spread else rand(-below,.075)
        v=v0+(rand(lo,hi)-v0)*t**1.07
        q=sample(self.shell,u,v)
        radial=unit(q-[0.,-3.,77.])
        du=sample(self.shell,u+.13,v)-sample(self.shell,u-.13,v)
        dv=sample(self.shell,u,v+.063)-sample(self.shell,u,v-.063)
        normal=unit(np.cross(du,dv))
        normal*=np.where((normal*radial).sum(-1)<0.,-1.,1.)[...,None]
        turn=unit(np.gradient(q,axis=1))
        a0=unit(np.cross(turn,normal))
        a1=np.cross(turn,a0)
        # A fine arc breaks up the highlight. The tip finishes below
        # the hair surface so the rim light cannot leave a bright spike.
        w=width*rand(.632,1.14)*(.151+.891*phi**.74)
        top=lift*rand(.736,1.19)*phi**.81
        depth=top-(.056 if below>.32 else .414)*(1.-smooth(t/.197))-.693*smooth((t-.771)/.225)
        core=q+normal*depth[...,None]
        theta=2.*pi*np.arange(m)/m
        offset=a0[:,:,None]*np.cos(theta)[None,None,:,None]+a1[:,:,None]*np.sin(theta)[None,None,:,None]
        self.keys.append(ids.ravel())
        self.values.append((core[:,:,None]+offset*w[:,:,None,None]).reshape(-1,3))
    def apply(self,block):
        p=coordinates(block)
        org,r=self.get(p)
        p[self.ids]=self.pts@r+org
        block.foreach_set('co',p.ravel())

def groom(o):
    seed=int(o.get('Performance seed',0))
    if seed not in (308,7801):return False
    if o.get("Fine hairline"):return True
    me=o.data
    fit=Dressing(o,coordinates(me.vertices),seed)
    for b in [me.vertices]+[x.data for x in me.shape_keys.key_blocks]:fit.apply(b)
    me.update()
    o["Fine hairline"]="Hairline follows the crown and temples"
    print('Fine cut',seed,len(fit.ids),'guide vertices',flush=True)
    return True
