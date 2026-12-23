"""Let the jeans hang from the calf, with a small bias fold at the instep.

Use the unchanged upper calf as the size and orientation reference for the
two panel edges. The lower end takes its pitch from the ankle and sneaker.
Only denim moves. The knit, sole, armature, stride and UVs are preserved.
"""
from math import tau
import numpy as np
from drape import coordinates, unit, smooth
from sidefit import regions
from denim import Bones

class Cloth:
    def __init__(self,o):
        self.seed=int(o['Performance seed'])
        self.size=float(o['Height m'])/1.78
        n=self.n=int(o['Ankle knit'])
        self.count=count={8:4,16:9,20:14}[n]
        # Fourteen sections from t=1.303 to 1.979 for featured walkers.
        # The final three sections are knit, hidden partly inside the shoe.
        a=regions(o)
        legs=[np.flatnonzero(a==z) for z in ('Leg.R','Leg.L')]
        assert all(len(leg)=={8:122,16:418,20:822}[n] for leg in legs),(o.name,n,len(legs[0]))
        self.rows=np.array([leg[-n*(count+3):] for leg in legs]).reshape(2,count+3,n)
        self.ids=self.rows.ravel()
        self.bones=Bones(o,self.ids) if o.get('Rig') else None
        self.phase=p=np.array([.741*self.seed,.741*self.seed+2.481])[:,None,None]
        self.theta=q=np.arange(n)[None,None,:]*tau/n
        self.sign=np.array([1.,-1.])[:,None,None]
        self.f=np.cos(q)
        self.g=np.sin(q)
        self.width=None

    def cut(self,points):
        original=points.astype(float)
        cloth=original[:,:-3]
        # Cross sections in a right-handed basis transported with each shin.
        roll=original.mean(2)
        offset=original-roll[:,:,None]
        basis=lambda u:np.mean(offset*u[...,None],axis=2)*2.
        a,b=basis(self.f),basis(self.g)
        x=unit(a[:,-3:-2])
        down=unit(np.cross(x,b[:,-3:-2]))
        y=np.cross(down,x)
        top=roll[:,:1]
        end=roll[:,-2:-1]
        dot=lambda z,w:np.sum(z*w,axis=-1,keepdims=True)
        # Keep original height to preserve sole clearance and stride.
        h=dot(roll[:,:-3]-top,down)
        d=h[:,-1:]
        v=h/d
        # The trouser mouth is narrower than the calf. Fit each side once,
        # so that the cloth cannot inflate as the weight moves to that side.
        if self.width is None:
            rx=np.linalg.norm(a[:,0:1],axis=-1,keepdims=True)
            ry=np.linalg.norm(b[:,0:1],axis=-1,keepdims=True)
            self.width=(rx,ry)
        rx,ry=self.width
        phi=self.phase
        f,g=self.f,self.g
        side=self.sign*f
        # Pull in below the thickest part of the calf. A small shift towards
        # the front leaves room for the Achilles tendon inside the heel.
        pitch=dot(roll[:,-1:]-end,y)/self.size
        reach=np.clip(-pitch/.029,-1.,1.)
        t=1.-(1.-v)**1.57
        ease=.819+.012*np.cos(1.832*phi)
        w=rx*(1.-t+t*ease)
        depth=ry*(1.-t+t*(ease-.031))
        centre=top+h*down+(end-top-dot(end-top,down)*down)*(.83*t+.17*v)
        # Vertical twill ridges, then a single soft break pulled out of
        # the side seam by the tongue. No complete ring around the leg.
        q=self.theta
        grain=.021*np.sin(3.*q+.67*v+phi)+.016*np.cos(5.*q-.73*v+2.74*phi)
        grain+=.009*np.sin(8.*q+1.71*v+phi)
        rise=(d-h)/self.size
        front=np.maximum(-g,0.)
        crease=rise-(.037+.013*np.cos(phi)+.008*reach+.024*side+.012*np.sin(q+phi))
        ridge=np.exp(-(crease/.0154)**2)-.57*np.exp(-((crease-.024)/.0173)**2)
        pinch=front**1.72*(.035+.008*reach)*ridge
        cloth0=centre[:,:,None]+(f*w*(1.+grain+pinch))[...,None]*x[:,:,None]
        cloth0+=(g*depth*(1.+grain+pinch))[...,None]*y[:,:,None]
        blend=smooth(v/.485)
        return cloth+(cloth0-cloth)*blend[...,None]

    def work(self,p,t):
        b=self.bones
        if b:b.weights(t)
        xyz=p[self.ids].astype(float)
        if b:xyz=b.pose(xyz)
        original=xyz.reshape(2,self.count+3,self.n,3)
        new=original.copy()
        new[:,:-3]=self.cut(original)
        res=new.reshape(-1,3)
        if b:res=b.restored(res)
        # No change in the support course, knit or planted shoes.
        p[self.rows[:,1:-3]]=res.reshape(new.shape)[:,1:-3]

def finish(o):
    if o.get('Bottom cut')!='jeans' or o.get('Detail')=='Concert':return
    assert not o.get('Shin cut')
    me=o.data
    pattern=Cloth(o)
    keys=list(me.shape_keys.key_blocks) if me.shape_keys else []
    cycle=int(o.get('Performance period',o['Gait period']))
    for i,data in enumerate([me.vertices]+[a.data for a in keys]):
        p=coordinates(data)
        if i==0 or len(keys)<2 or i not in [1,len(keys)]:
            pattern.work(p,1.+cycle*max(0,i-1)/max(1,len(keys)-1))
            if i==0:start=p[pattern.rows[:,1:-3]].copy()
        else:p[pattern.rows[:,1:-3]]=start
        data.foreach_set('co',p.ravel())
    me.update()
    o['Shin cut']='Instep fold'

def inside(o):
    """Form a continuous seam between the two legs, then ease the first
    four rows below it. Work in the pose and transfer the result back to
    the corrective keys, preserving the original armature weights.
    """
    if not o.get('Centre seam') or o.get('Detail')=='Concert':return
    if not o.parent or 'Stair contacts' in o.parent:return
    assert not o.get('Inside leg')
    parts=regions(o)
    rows=np.array([np.flatnonzero(parts=='Leg'+side)[22:22+15*20].reshape(15,20) for side in ('.L','.R')])
    idx=rows.ravel()
    rig=Bones(o,idx)
    keys=o.data.shape_keys.key_blocks
    for k,q in enumerate(keys):
        p=coordinates(q.data)
        if k==len(keys)-1:
            p[idx]=start
            q.data.foreach_set('co',p.ravel())
            continue
        rig.weights(1.+o['Performance period']*k/(len(keys)-1))
        posed=rig.pose(p[idx].astype(float))
        tube=posed.reshape(2,15,20,3)
        # Use the centre meridian of the tilted pelvis.
        m=tube[:,0]
        axis=unit(np.mean(m[0,8:13],axis=0)-np.mean(m[1,np.r_[18:20,0:3]],axis=0))
        fly=m[0,0]
        for side,(leg,sign) in enumerate(zip(rows,(1,-1))):
            base=tube[side]
            cut=base.copy()
            offset=(np.arange(20)+(10 if side==0 else 0))%20-10
            ease=np.clip((8.-abs(offset))/3.25,0.,1.)[:,None]
            for j in range(9):
                step=.5*(cut[:4]+cut[2:6])
                cut[1:5]+=(step-cut[1:5])*.87*ease
            theta=np.maximum(0.,1.-(offset/5.85)**2)
            h=np.arange(1,15)[:,None]
            clearance=(.0007+.0061*np.exp(-((h-3.4)/6.8)**2))*theta[None,:]
            dst=(cut[1:]-fly)@(sign*axis)
            bend=clearance-dst
            cut[1:]+=(.5*(bend+np.sqrt(bend*bend+.000011)))[:,:,None]*(sign*axis)
            base[1:]=cut[1:]
        fresh=rig.restored(posed)
        for s in range(2):
            p[rows[s,1:]]=fresh.reshape(2,15,20,3)[s,1:]
        q.data.foreach_set('co',p.ravel())
        if k==0:
            start=p[idx].copy()
            p0=coordinates(o.data.vertices)
            p0[idx]=start
            o.data.vertices.foreach_set('co',p0.ravel())
    o['Inside leg']='Ease below the seam'
    o.data.update()

def stairs(o):
    """Blend the seat into the thigh over several rows. The steeper rotation
    as weight moves to a higher tread would otherwise pull on a single
    row at the back. Keep the shared centre seam fixed to the pelvis.
    """
    if not o.parent or 'Stair contacts' not in o.parent:return
    assert o.get('Rig') and o.get('Centre seam') and not o.get('Seat ease')
    parts=regions(o)
    hip=o.vertex_groups['Hips']
    for side in ('.R','.L'):
        upper=o.vertex_groups['Thigh'+side]
        lines=np.flatnonzero(parts=='Leg'+side)[22:122].reshape(5,20)
        rear=(np.arange(20)+(10 if side=='.L' else 0))%20-10
        falloff=np.exp(-(np.maximum(abs(rear)-4,0)/2.45)**2)
        seed=int(o['Performance seed'])
        back=(0.,.61,.475,.286,.116)
        support={8525:(0.,)*5,7157:(.652,.598,.47,.258,.105),3915:(.965,.87,.694,.46,.228)}.get(seed,(.872,.69,.483,.276,.103))
        # Blend the shorter courses up to the waistband as well.
        top=np.flatnonzero(parts=='Leg'+side)[:22]
        bands=[(top,np.full(22,min(support[0],.682)))]
        for row,amount,pull in zip(lines,back,support):
            target_ring=np.maximum(amount*falloff,pull)
            if seed==3915:
                j=np.arange(20)
                high=np.exp(-((j-16.)/2.78)**2)
                target_ring+=high*np.interp(pull,[.228,.46,.694,.87,.965],[.107,.107,.072,.03,0.])
            bands.append((row,target_ring))
        for row,target_ring in bands:
            for ix,target in zip(row,target_ring):
                v=o.data.vertices[int(ix)]
                weights={g.group:g.weight for g in v.groups}
                if target<=weights.get(hip.index,0.) or target<.001:continue
                assert abs(weights.get(hip.index,0.)+weights.get(upper.index,0.)-1.)<1.e-4
                hip.add([int(ix)],float(target),'REPLACE')
                upper.add([int(ix)],float(1.-target),'REPLACE')
    # Preserve the front silhouette at high knee angles by taking in
    # the loose material just under the side of the shirt.
    if seed in (7157,3915):
        left=np.flatnonzero(parts=='Leg.L')
        ids=left[:142]
        ix=np.arange(len(ids))
        wave=(ix-22)%20
        weight=np.zeros(len(ids))
        if seed==7157:
            weight[22:]=(np.exp(-((wave[22:]-13.3)/2.21)**2)*.0158*
                          np.exp(-((ix[22:]//20-1)/1.6)**2))
            weight[22:28]=0.
            weight[37:42]=0.
            weight[16:22]=[.0021,.005,.009,.011,.007,0.]
        else:
            weight[42:]=.008*np.exp(-((wave[42:]-16.5)/2.01)**2-
                            ((ix[42:]//20-4)/1.6)**2)
        pattern=weight[:,None]*np.array([-.373,.927,0.])
        for buf in [o.data.vertices]+[q.data for q in o.data.shape_keys.key_blocks]:
            p=coordinates(buf)
            p[ids]+=pattern
            buf.foreach_set('co',p.ravel())
    legs=[np.flatnonzero(parts=='Leg'+side)[22:22+13*20].reshape(13,20) for side in ('.L','.R')]
    for buf in [o.data.vertices]+[q.data for q in o.data.shape_keys.key_blocks]:
        p=coordinates(buf)
        for side,(leg,sign) in enumerate(zip(legs,(1,-1))):
            base=p[leg].astype(float)
            m=base.copy()
            q=(np.arange(20)+(10 if side==0 else 0))%20-10
            # Relax the interior of the rise and let the inside knees
            # move independently below the stitched centre line.
            a=np.clip((8.75-abs(q))/3.95,0.,1.)[:,None]
            for z in range(7):
                per=m[1:5].copy()
                toward=.5*(m[:4]+m[2:6])
                m[1:5]=per+(toward-per)*a*.87
            theta=np.maximum(0.,1.-(q/5.75)**2)
            h=np.arange(1,13)[:,None]
            cover=np.maximum(.001,.0082*np.exp(-((h-3.1)/6.)**2))*theta[None,:]
            x=m[1:,:,0]*sign
            bend=cover-x
            m[1:,:,0]=sign*(x+.5*(bend+np.sqrt(bend*bend+.000014)))
            p[leg[1:]]=m[1:]
        buf.foreach_set('co',p.ravel())
    group=o.vertex_groups.new(name='Ease | Leg panels')
    for i,leg in enumerate(legs):
        q=(np.arange(20)+(10 if i==0 else 0))%20-10
        edge=leg[0][6:15] if i==0 else leg[0][np.r_[16:20,0:5]]
        group.add(edge.tolist(),.545,'REPLACE')
        for j,w in enumerate([0.,1.,1.,.76,.48,.251,.12]):
            if not w:continue
            for idx,factor in zip(leg[j],w*np.clip((9.5-abs(q))/3.5,.07,1.)):
                group.add([int(idx)],float(factor),'REPLACE')
    mod=o.modifiers.new('Drape | Thigh to pocket','SMOOTH')
    mod.factor=1.04
    mod.iterations=6
    mod.vertex_group=group.name
    o['Seat ease']='Stair ascent'
    o.data.update()
