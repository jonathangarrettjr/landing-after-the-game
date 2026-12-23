"""Fit the lower side seams over a moving belt and soften the hip line.

All distances in the fitting pattern refer to an adult 1.78 metres tall.
The cut changes with the individual garment and each pose. Use the same
deformation for the lower shirt, its trim and the fabric inside the shirt.
Leave shoes, knee, wrists, grip, neck, hair and rig controls undisturbed.
"""
import numpy as np
from collections import Counter
import time
import drape
from drape import coordinates,unit,smooth,cross

def half(q):
    n=q.shape[1]//2
    return .5*np.linalg.norm(q[:,:n,:2]-q[:,n:,:2],axis=2)

def skirt_fit(p,b):
    # The skirt is open at the bottom. Its centre follows the thighs on
    # a bent knee, with a little independent swing at the bound edge.
    # Keep each leg inside the sloping front and back panels above it.
    cloth=b.belt[:5]
    edge=p[cloth].astype(float)
    center=edge.mean(1)
    size=b.s
    legs=[]
    stride=20 if b.rig else 16 if b.full else 8
    for name in ('Leg.R','Leg.L'):
        leg=np.flatnonzero(b.z==name)
        rows=leg[:4*stride].reshape(4,-1)
        legs.append(rows)
    hip=p[np.stack(legs)].mean((0,2))
    tip=np.clip((hip[1,:2]-center[1,:2])*.63,-.091*size,.091*size)
    arc=np.clip((hip[0,:2]-center[2,:2])*.47,-.046*size,.046*size)
    movement=np.array([tip,tip,arc,.05*arc,[0,0]])
    edge[:,:,:2]+=movement[:,None]
    angle=np.arange(edge.shape[1])*np.pi*2./edge.shape[1]
    weight=np.array([1.,1.,.61,.051,.0])[:,None]
    grain=.020*np.sin(5*angle+b.phase)+.014*np.sin(4*angle+b.twist)
    # A light bias cut. Keep the skirt close to the hips and allow the
    # folds to open gently lower down. Match the edge tape to the grain.
    flare=.101+.029*np.sin(b.phase+1.27)
    ease=1.+weight*(grain-flare)
    ease[2]+=.006
    ease[3]-=.041
    c=edge.mean(1)
    edge[:,:,:2]=c[:,None,:2]+ease[:,:,None]*(edge[:,:,:2]-c[:,None,:2])
    if len(b.belt)>5:
        trim=p[b.belt[5:]].astype(float)
        shift=trim[:,:,:2]-center[1,:2]
        p[b.belt[5:],:2]=c[1,:2]+shift*ease[1,:,None]
    p[cloth]=edge
    # Intersect a line from each point in the fabric cross section with
    # each of the polygon's edge planes. Also allow for coarse tessellation
    # in the space between two courses on the gallery performers.
    for leg in legs:
        ids=leg.ravel()
        pts=p[ids].astype(float)
        verts=np.stack([np.interp(pts[:,2],c[:,2],v) for v in c[:,:2].T],axis=1)
        u=pts[:,:2]-verts
        extent=np.linalg.norm(u,axis=1)
        ray=unit(u)
        normal=cross(ray)
        count=edge.shape[1]
        x=unit(edge[1,0,:2]-edge[1,count//2,:2])
        y=cross(x)
        key=np.arctan2((u@y)*1.18,u@x)
        j=np.floor(key*count/(np.pi*2.)).astype(int)%count
        origin=edge[:,j];diff=edge[:,(j+1)%count]-origin
        pos=origin[:,:,:2]-c[:,None,:2]
        t=-np.sum(normal*pos,axis=-1)/np.maximum(.00001,(diff[:,:,:2]*normal).sum(2))
        layer=origin+np.clip(t,-.41,1.41)[:,:,None]*diff
        heights=layer[:,:,2]
        lo=np.clip(np.sum(heights<pts[:,2],axis=0)-1,0,3)
        nc=np.arange(len(lo))
        f=np.clip((pts[:,2]-heights[lo,nc])/np.maximum(.001,heights[lo+1,nc]-heights[lo,nc]),0,1)
        point=layer[lo,nc,:2]*(1.-f[:,None])+f[:,None]*layer[lo+1,nc,:2]
        allowed=np.sum((point-verts)*ray,axis=1)
        inside=smooth(((pts[:,2]-heights[0])/size+.123)/.094)
        fall=inside*np.maximum(0.,extent-allowed+.012*size)
        p[ids,:2]-=fall[:,None]*ray

class Cut:
    def __init__(self,o):
        self.o=o
        self.b=b=drape.Pattern(o)
        self.scale=b.s
        self.c=b.rows
        self.n=b.n
        self.mid=self.n//2
        self.long=o.get('Bottom cut')=='jeans'
        self.area=np.unique(np.concatenate([b.rows.ravel(),b.lower,b.extras,b.bag]))
        self.hem=b.tape
        self.seed=b.seed
        self.raised=b.role in ('dance','cheer','phone','clap') and not b.seat
        self.flex=b.role in ('cheer','dance')
        self.heavy=b.hood
        self.phase=b.phase
        # The two half-rings at the belt come together above the fly.
        # The next ring has both a front and an inseam. Follow the outside
        # of each leg, never averaging across to the other leg.
        self.panels=[]
        if not b.seat and not b.skirt and not b.rig:
            ll=16 if b.full else 8
            m=ll//2+1
            j=np.arange(-ll//4,ll//4+1)
            # Set the fabric on a slight diagonal at the front hip,
            # leaving the seam at the centre of the fly untouched.
            w=np.cos(j*np.pi*2./ll).clip(0.,1.)**1.18
            for tag,side in (('R',1),('L',-1)):
                leg=np.flatnonzero(b.z=='Leg.'+tag)
                k=(j+(ll//2 if side<0 else 0))%ll
                origin=m+np.argsort(np.argsort(k))
                depth=5 if (b.full or self.long) else 4
                bands=np.vstack([origin,2*m+np.arange(depth)[:,None]*ll+k])
                self.panels.append((side,leg[bands],w))
        from armspan import FreeArm, Shoulder
        self.arms=[FreeArm(int(o.name.split()[1]),b,j) for j in (0,1)]
        if b.sleeves.shape[1]==2 and not b.rig:
            for j,tag in enumerate('RL'):
                if (b.z=='Fingers.'+tag).sum()==1649:
                    self.arms.append(Shoulder(b,j))
        from cadence import Timing
        self.timing=Timing(b,int(o.name.split()[1]))
        self.guard=None
        if self.seed==-217432217313:
            # Sleeveless dancer. The inside of the deltoid comes close to
            # the shirt when both shoulders swing to the left.
            self.guard=np.flatnonzero(b.z=='Arm.L')[:80].reshape(5,16)
            assert b.sleeves.shape==(2,2,16)
    def side(self,p):
        rows=self.c
        b=self.b
        s=self.scale
        cloth=p[rows].astype(float)
        centre=cloth.mean(1)
        base=centre[0]
        x=unit(cloth[0,0,:2]-cloth[0,self.mid,:2])
        y=cross(x)
        widths=half(cloth)/s
        h=(centre[:,2]-base[2])/s
        k=int(np.argmin(np.abs(h-.157)))
        before=widths[0]
        mid=widths[k]
        # Shirts hang near the waistband with room for the movement of
        # the cloth. The fleeces stay a little fuller than the cotton shirts.
        a=before[0]
        j=self.n//4
        d=before[j]
        dw=np.clip(.0038+.55*(a-mid[0]-.002),.0017,.019)
        dv=np.clip(.0021+.54*(d-mid[j]),.0012,.0095)
        if self.heavy:dw*=.92
        if b.skirt:
            # Avoid a second flare at the waist over the skirt.
            dw=np.clip(dw+.55*max(0.,a-mid[0]-.019),.002,.0275)
        if b.seat:dw*=.36;dv*=.39
        if b.rig:dw*=.84;dv*=.86
        # Continuous displacement in the neighbourhood of the waistband.
        # Every piece takes the same change, including the inner rim.
        A=self.area
        p0=(p[A]-base)/s
        z=p0[:,2]
        top=smooth((.202-z)/.209)
        foot=smooth((z+.221)/.184)
        if b.seat:foot=smooth((z+.136)/.118)
        t=top*foot
        x0=p0[:,:2]@x
        y0=p0[:,:2]@y
        p[A,:2]-=s*t[:,None]*(np.outer(x0*dw/a,x)+np.outer(y0*dv/d,y))
        # Shape the final rows on a bias. Residual folds should be narrow
        # and local, without a broad shelf below the waist. The sewn edging
        # follows its corresponding two rows, including the offset in Z.
        q=p[rows].astype(float)
        line=q.mean(1)
        rad=q[:,:,:2]-line[:,None,:2]
        amp=np.linalg.norm(rad,axis=-1)/s
        uv=unit(rad)
        t0=h[:,None]/max(.08,h[k])
        plane=amp[0]+(amp[k]-amp[0])*t0
        soft=1.-smooth((h[:,None]-.094)/.078)
        pinch=(amp-plane)*soft*(.43 if b.full else .0)
        # Keep the last millimetres flat where the thread turns around.
        pinch+=.0019*(1.-smooth((h[:,None]+.007)/.057))
        correction=np.zeros_like(q)
        correction[:,:,:2]=-s*pinch[:,:,None]*uv
        if self.raised and not b.rig:
            lift=[]
            for ids in b.sleeves:
                w=p[ids].mean(1)
                out=w[min(len(w)-1,5)]-w[0]
                lift.append(float(smooth((unit(out)[2]+.26)/1.12)))
            u=b.a[:,0]
            tug=lift[0]*(.5+.5*u)**1.61+lift[1]*(.5-.5*u)**1.61
            pull=(.022 if self.flex else .0125)*tug
            pull*=.946+.088*np.sin(b.span[0]*3.+self.phase)
            if b.skirt:pull*=.74
            correction[:,:,2]+=s*pull[None,:]*(1.-smooth(h[:,None]/.257))
        if self.seed==378635:
            # Leave a little more underarm ease for the arm folded back
            # to the left shoulder during the conversation.
            spot=np.linspace(0.,np.pi*2,self.n,endpoint=False)
            focus=np.maximum(0.,np.cos(spot-13.7*np.pi*2/self.n))**6
            sleeve=np.exp(-((h-.316)/.061)**2)
            correction[:,:,:2]-=.0041*s*(sleeve[:,None]*focus)[:,:,None]*uv
        p[rows]+=correction
        if self.hem is not None:p[self.hem]+=correction[:2]
        # Ease the outseam on both sides. The upper thigh used to start
        # abruptly below the belt. Move the lower edge of the rise along
        # the curve toward the first natural bend in the walking leg.
        for side,idx,w in self.panels:
            a=p[idx].astype(float)
            vx=(a[:,:,:2]-base[:2])@(x*side)/s
            height=(a[:,:,2]-base[2])/s
            distance=np.maximum(.036,height[0]-height[-1])
            v=np.clip((height[0]-height)/distance,0.,1.)
            span=vx[-1]-vx[0]
            ref=vx[0]+span*v+.006*np.sin(np.pi*v)
            # Avoid pushing the hip through the binding at the lower edge.
            delta=np.clip(ref-vx,-.026,.019)
            delta*=w[None,:]*(.778 if self.long else .692)
            delta*=np.where(delta>0,smooth((-height-.008)/.062),1.)
            delta[[0,-1]]=0.
            p[idx,:2]+=s*delta[:,:,None]*(x*side)
            # Soften the corner visible at three quarters when a knee bends
            # forward. Follow the material lines from the front pocket over
            # the quadriceps. A straight or seated leg needs no forward push.
            front=(a[:,:,:2]-base[:2])@y/s
            ux=np.linspace(-1,1,len(w))
            peak=smooth((front[-1]-.013)/.075)
            ease=peak*np.sin(np.pi*(.5+.5*ux))**.37
            rel=front[0]+(front[-1]-front[0])*v
            diff=np.clip(rel-front,-.034,.014)*ease*.714
            diff*=np.where(diff>0,smooth((-height-.012)/.061),smooth((-height+.021)/.066))
            diff[[0,-1]]=0.
            p[idx,:2]+=s*diff[:,:,None]*y
            # Let the front of the leg turn into the pocket gradually.
            # Blend in the height direction as well as across the twill.
            shape=p[idx].astype(float)
            q=shape.copy()
            affected=np.maximum(0.,np.sin(np.linspace(0.,np.pi,len(w))))**.46
            cover=smooth((front-.003)/.061)*affected
            for _ in range(2):
                A=q[1:-1]
                relax=.474*cover[1:-1,:,None]
                A+=relax*(.5*(q[:-2]+q[2:])-A)
            diff=q-shape
            if not self.long:diff*=.89
            diff[:,:,:2]*=smooth((-height+.016)/.053)[:,:,None]
            p[idx]+=diff
        if b.skirt and not b.rig:skirt_fit(p,b)
        if not b.skirt:
            # Keep the waistband under the outer shirt during the lift.
            b.darts(p)
        if self.seed in (83168,16543,36516):
            # The right rear hip can brush the inside of a low hem when
            # one leg goes forward, particularly with both knees bent.
            # Account for the triangle that spans the two rows either side.
            ids=np.flatnonzero(b.z=='Leg.R')
            rel=(p[ids]-base)/s
            out=unit(rel[:,:2])
            if b.seat:
                region=smooth((out@x-.45)/.46)*smooth((.45-out@y)/.50)
                strength=.010*smooth((rel[:,2]+.146)/.066)
            else:
                region=smooth((out@x-.206)/.36)*smooth((-out@y-.24)/.34)
                strength=.0073*smooth((rel[:,2]+.124)/.074)
            strength*=smooth((.099-rel[:,2])/.062)
            p[ids,:2]-=s*((strength*region)[:,None])*out
        for arm in self.arms:arm.apply(p)
        if self.guard is not None:
            cap=self.guard
            axis=unit(p[b.sleeves[1,0]].mean(0)-p[b.sleeves[0,0]].mean(0))
            p[cap]+=s*np.array([.011,.009,.006,.003,.0])[:,None,None]*axis
        self.timing.apply(p)
        return dw,dv
    def apply(self):
        me=self.o.data
        visits=[me.vertices,*[k.data for k in me.shape_keys.key_blocks]]
        for row in visits:
            p=coordinates(row)
            self.side(p)
            # Retain 1/262144 m resolution for the moving lower panels.
            # Repeatable binary coordinates ease storage of shared edges.
            if not self.b.rig:
                ids=self.area
                p[ids]=np.rint(p[ids]*262144.)/262144.
            assert np.isfinite(p).all()
            row.foreach_set("co",p.ravel())
        # The hidden closing polygon should never pull the lower side
        # normals in under the belt on the lightweight gallery meshes.
        closures=[p for p in me.polygons if len(p.vertices)==self.n and int(p.vertices[0]) in self.c[0]]
        assert len(closures)==1,(self.o.name,len(closures))
        for poly in closures:poly.use_smooth=False
        me.update()
        if self.timing.waves:
            from cadence import join
            join(self.o,self.timing)
        self.o['Shirt fall']='Hem, waist and outer hip'
def finish(scene,whole=True):
    tic=time.monotonic()
    counts=Counter()
    for o in scene.objects:
        if not (o.name.startswith('Fan ') and o.get('Performance seed') is not None):continue
        if not o.get('Shirt fall'):
            assert o.get('Lower panels')
            Cut(o).apply()
        counts[o['Role']]+=1
        if sum(counts.values())%200==0:print('Waist',sum(counts.values()),round(time.monotonic()-tic,1),flush=True)
    print('Side seam and waist',dict(counts),round(time.monotonic()-tic,1),flush=True)
    if whole:assert sum(counts.values())==1116
