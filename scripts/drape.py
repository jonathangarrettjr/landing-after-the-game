"""Fit the stadium shirts over the actual rise of each pair of trousers.

The first row at the hips controls how wide the cut can be. The upper row
under the arm sets the grain through the rib cage. Preserve the angular
offsets of the original pattern for walking and twisting figures. All fitting
is done once on the native shape keys. UVs, vertex groups and skinning stay
editable. The stage jackets have a different construction and their own fit.
"""
from __future__ import annotations
from math import tau
import time, collections
import numpy as np
import sidefit

def smooth(v):
    t=np.clip(v,0.,1.)
    return t*t*(3.-2.*t)
def unit(a):
    return a/np.maximum(1.e-8,np.linalg.norm(a,axis=-1,keepdims=True))
def cross(a):
    return np.stack([-a[...,1],a[...,0]],axis=-1)
def angle(k):
    a=tau*np.arange(k)/k
    return np.array([np.cos(a),np.sin(a)]).T
def coordinates(data):
    u=np.empty((len(data),3),'f')
    data.foreach_get('co',u.ravel())
    return u

class Pattern:
    def __init__(self,o):
        self.object=o
        self.role=o['Role']
        self.seat=self.role=='sit'
        self.seed=int(o['Performance seed'])
        self.s=float(o['Height m'])/1.78
        self.rig=bool(o.get('Rig'))
        self.full=o.get('Detail')=='Portrait'
        self.numbered=o.get('Jersey no.') is not None
        self.style=o.get('Top design','')
        m=o.data
        self.z=z=sidefit.regions(o)
        locate=lambda part: np.flatnonzero(z==part)
        self.bag=locate('Satchel')
        self.extras=locate('Layers')
        self.lower=np.flatnonzero(np.isin(z,['Waist','Leg.R','Leg.L']))
        self.belt=locate('Waist').reshape(-1,16 if self.full else 10)
        self.skirt=len(self.belt)>2
        self.torso,self.sleeves=sidefit.section(m,z=='Coat')
        self.hood=not self.numbered and self.sleeves.shape[1]>=18
        self.n=n=44 if self.rig else 28 if self.full else 12
        hole=(self.sleeves.shape[2]-8)//4
        self.nr,r=divmod(len(self.torso)+6*(2*hole-1),n)
        assert r==0,(o.name,len(self.torso),self.nr,r)
        self.rows=self.torso[:(self.nr-7)*n].reshape(-1,n)
        self.tape=self.extras[:2*n].reshape(2,n) if self.full else None
        self.a=angle(n)
        self.phase=tau*(self.seed%2053)/2053.
        self.twist=tau*((self.seed*37)%373)/373.
        self.size=1.+.0042*np.sin(self.phase*.79)
        self.class_name='pullover' if self.hood else 'jersey' if self.numbered else 'shirt'
        self.make_folds()

    def make_folds(self):
        # In the fabric coordinates the lengthwise ripples should leave the
        # lower edge at different angles. Avoid matching profiles all around
        # the waist, in particular a second horizontal roll above the belt.
        a=tau*np.arange(self.n)[None,:]/self.n
        d=self.phase;b=self.twist
        c,g=np.cos(a),np.sin(a)
        self.span=a
        self.ridge=.58*np.sin(5*a+d)+.27*np.sin(7*a-b)+.19*np.sin(10*a-1.32*d)
        self.hang=np.sin(a*3.-b)*.0026+.00136*np.sin(6*a+d)
        self.gathers=[]
        if self.full:
            for i in range(4):
                phase=b+1.69*i
                origin=.097+.057*np.cos(phase*4.021)
                grad=.097*np.cos(i*1.08+d)+.038*np.sin(3.*a+phase)
                centre=(i%2)*np.pi+(.31 if i<2 else -.38)+.32*np.cos(phase)
                taper=np.exp(-((np.sin(.5*(a-centre))/.362)**2))
                w=.014+.0046*np.cos(phase*.74)
                self.gathers.append((w,taper,origin+grad*np.sin(a-centre)))

    def shape(self,p):
        u=self.s
        ring=p[self.rows].astype(float)
        a=self.a
        side=a[:,0][None,:]
        along=a[:,1][None,:]
        center=ring.mean(1)
        h=(center[:,2]-center[0,2])[:,None]/u
        total=h[-1,0]
        assert .236<total<.475,(self.object.name,total,self.s)
        local=ring[:,:,:2]-center[:,None,:2]
        # First harmonics of each section give the breadth and orientation
        # independently of the 3D inclination of the upper figure.
        T=(a.T@local)*(2./self.n)
        x=unit(T[:,0]-cross(T[:,1]))
        y=cross(x)
        dx=np.sum(local*x[:,None,:],axis=2)/u
        dy=np.sum(local*y[:,None,:],axis=2)/u
        w=2.*(dx*side).mean(1,keepdims=True)
        v=2.*(dy*along).mean(1,keepdims=True)
        # Read scale and breadth from the top of the actual trousers.
        belt=p[self.belt[0 if not self.skirt else 3]].astype(float)
        base=np.linalg.norm(.5*(belt[0,:2]-belt[len(belt)//2,:2]))/u
        hip=base/(.961 if not self.skirt else .919)
        phase=self.phase
        heavy=self.hood
        extra=.0063 if self.numbered else .0116 if heavy else .0051
        # Retain the difference between heavier and slighter builds at the
        # navel. Keep positive ease over the hip bone and the normal belt.
        A=float(w[-1,0])
        B=float(v[-1,0])
        if self.full:
            weight=(w[(h>.126)&(h<.208)].mean() if ( (h>.126)&(h<.208) ).any() else w[1,0])
        else:weight=w[1,0]
        room=np.clip(weight-(hip*.695+A*.305),-.044,.04)
        hem=hip+extra+.0026*np.sin(2.1*phase)+max(room,0.)*.291
        if self.skirt:hem+=.0025
        if not self.full:
            hem-=.0021+.0065*smooth((hip-A-.009)/.017)
        if self.seat:hem+=.0017
        if self.full and not self.skirt:hem-=.005*smooth((hip-A-.007)/.017)
        # Reduce material at the seat and below the navel, not at the ribs.
        # Blend the seam from hip to the unaltered row below each armscye.
        rise=smooth((h+.008)/(.228 if not self.seat else .178))
        peak=max(A+.31*room+.0026,hip-(.0175 if self.numbered or heavy else .024))
        sidewall=hem+(peak-hem)*rise
        top=smooth((h-.153)/max(.091,total-.153))
        sidewall+=top*(A-sidewall)
        # Arm clearance and personal build. Don't prescribe the same waist.
        sidewall+=(-.0023+.0032*np.sin(phase))*np.sin(np.pi*h/total)**2
        sidewall-=.17*np.maximum(0.,sidewall-w)*smooth((h-.055)/.131)
        sidewall-=.6*np.maximum(0.,sidewall-w-.0117)*smooth((h-.04)/.092)
        if not self.full:
            # Four courses in the gallery garment. Fit along the bias to
            # avoid bending the whole hem out at its single low station.
            weight=smooth((h-.026)/(total-.049))
            relaxed=hem+(A-hem)*weight
            relaxed+=.13*room*np.sin(np.pi*h/total)
            sidewall=sidewall+.827*(relaxed-sidewall)
        # Depth of the cloth above the fly. Staggered ridges take a diagonal
        # path across the obliques. Small turns at each seam replace rolls.
        waist_depth=np.clip(float(v[0,0])-.141,-.014,.054)
        skirt=.005 if self.skirt else 0.
        toe=(.1284 if self.full else .1297)+(.0018 if self.numbered else .0)+.0027*np.sin(1.54*phase)+.279*waist_depth+skirt
        lower=toe+(B-.0018-toe)*smooth((h+.016)/total)
        lower+=np.clip(waist_depth*.19,-.002,.008)*np.sin(np.pi*h/total)**2
        lower=np.minimum(v+(.005 if self.full else .0117),lower)
        if self.seat:lower+=.013*(1.-rise)
        z=(ring[:,:,2]-center[0,2])/u
        # Give each long fold its own turn and tension with height.
        wave=self.span
        vertical=.0014*np.sin(4.*wave-1.5*phase+z*8.7)
        vertical+=.0023*np.sin(7.*wave+self.twist-z*4.61)
        vertical+=.00128*np.sin(11.*wave-1.19*phase-z*6.58)
        pleat=.0029*self.ridge+vertical
        small=np.zeros_like(pleat)
        for width,taper,line in self.gathers:
            r=(z-line)/width
            small+=(np.exp(-r*r)-.62*np.exp(-((r-1.39)/1.315)**2))*taper
        pleat+=.006*small
        if not self.full:pleat*=.411
        if self.full:
            pleat[1]+=.00075
            pleat[2]-=.00048
        # The old pose contains the original irregular creases as well as its
        # walking rhythm. Dampen its radial component below the belt.
        fade=1.-smooth((h-.156)/max(.09,total-.156))
        if not self.full:fade=1.-smooth((h-.18)/max(.09,total-.18))
        keep=.249+.052*np.cos(phase)
        dx1=(sidewall+pleat)*side+keep*(dx-w*side)
        dy1=(lower+pleat)*along+keep*(dy-v*along)
        shift_x=fade*(dx1-dx)
        shift_y=fade*(dy1-dy)
        delta=np.zeros_like(ring)
        delta[:,:,:2]=u*(shift_x[:,:,None]*x[:,None,:]+shift_y[:,:,None]*y[:,None,:])
        delta[:,:,2]=u*fade*(self.hang+.0012*small)
        # Weighted smoothing of the local horizontal silhouette, using a
        # linear fit on unevenly spaced rows. A straight fall stays straight,
        # even where extra knots have been inserted beside the waistband.
        if self.full:
            step=h.T-h
            weight=np.exp(-(step/.026)**2)
            a0=weight.sum(1,keepdims=True)
            a1=(weight*step).sum(1,keepdims=True)
            a2=(weight*step**2).sum(1,keepdims=True)
            filt=weight*(a2-a1*step)/np.maximum(1.e-12,a0*a2-a1*a1)
            cloth=ring[:,:,:2]+delta[:,:,:2]
            silk=(filt@cloth.reshape(len(cloth),-1)).reshape(cloth.shape)
            blend=(.708+.12*np.sin(self.phase))*fade*smooth((h+.012)/.048)
            delta[:,:,:2]+=blend[:,:,None]*(silk-cloth)
        self.underarm(delta,ring,center,h)
        return delta,center,x,y

    def underarm(self,delta,ring,center,h):
        # The seam at the top of the shirt stays well above the changes
        # at the hem. Leave room at the axilla on two close arm gestures.
        cut={378635:(13.7,.316,.0025),-629907135494:(.0,.301,.0028)}
        if self.seed not in cut:return
        azimuth,height,width=cut[self.seed]
        angle=(np.arange(self.n)-azimuth)*tau/self.n
        coverage=np.maximum(0.,np.cos(angle))**6
        factor=np.exp(-((h-height)/.058)**2)
        inward=unit(center[:,None,:2]-ring[:,:,:2])
        delta[:,:,:2]+=width*self.s*(factor*coverage)[:,:,None]*inward

    def seated_cut(self,p,delta):
        # For a bent leg the front of the shirt gathers above the lap.
        # Raise its centre line in a shallow arch. Taper the adjustment
        # toward the side seams, leaving the back of the shirt unaltered.
        r=p[self.rows].astype(float)+delta
        s=self.s
        a=self.a
        f=smooth((a[:,1]+.108)/.660)
        bottom=p[self.belt[0]].mean(0)
        z0=bottom[2]
        target=-.041+.107*f
        target+=.0048*np.sin(self.span[0]*3.+self.phase)
        shift=np.maximum(0.,target-(r[0,:,2]-z0)/s)
        # Avoid a pinched fold where a wide key interval meets a narrow
        # interval above a leaning hip. Lift in material coordinates.
        rel=(r[:,:,2]-r[0,:,2])/(r[-1,:,2]-r[0,:,2])
        v=np.median(rel[:,a[:,1]<-.06],axis=1)
        ref=(r[0,:,2]+s*shift)[None,:]
        folded=ref+v[:,None]*(r[-1:,:,2]-ref)
        press=.883*smooth((a[:,1]+.269)/.841)
        adj=s*shift*(1.-smooth(rel))
        delta[:,:,2]+=adj+press*(folded-r[:,:,2]-adj)
        # Draw the top of the trousers up underneath the front as well.
        row=p[self.belt]
        forward=unit(row[0,len(row[0])//4,:2]-row[0,3*len(row[0])//4,:2])
        vec=(row[-1,:,:2]-bottom[:2])@forward
        up=.044*s*smooth((vec+.017*s)/(.072*s))
        p[self.belt[-1],2]+=up
        ctr=row[:,:,:2].mean(1,keepdims=True)
        p[self.belt,:2]=ctr+.918*(row[:,:,:2]-ctr)

    def darts(self,p):
        # Ease the side seams on the *inside* of the jersey. Measure a
        # trouser vertex against both sides of the nearby quad of cloth.
        # Only the fabric that rises into the top can need adjustment.
        s=self.s
        r=p[self.rows].astype(float)
        b=r[0]
        pts=p[self.lower]
        near=(pts[:,2]>b[:,2].min()-.062*s)
        if not near.any():return
        ii=self.lower[near]
        t=pts[near].astype(float)
        c=r.mean(1)
        pos=(t[:,2]-c[0,2])/s
        center=np.stack([np.interp(t[:,2],c[:,2],ax) for ax in c[:,:2].T],axis=1)
        u=t[:,:2]-center
        radial=np.linalg.norm(u,axis=1)
        unitdir=unit(u)
        normal=cross(unitdir)
        # Use the silhouette of each horizontal course of fabric. Solve
        # the signed side of a ray at the actual vertices. This respects
        # flat polygon faces as well as the varying height of the edge.
        x=unit(b[0,:2]-b[self.n//2,:2])
        y=cross(x)
        ratio=np.linalg.norm(b[0,:2]-b[self.n//2,:2])/np.linalg.norm(b[self.n//4,:2]-b[3*self.n//4,:2])
        k=np.arctan2((u@y)*ratio,u@x)
        j=(np.floor(k*self.n/tau).astype(int))%self.n
        nr=min(7,len(r))
        i=np.arange(nr)
        a=r[:nr,j];d=r[:nr,(j+1)%self.n]-a
        offset=a[:,:,:2]-center
        axis=(normal*d[:,:,:2]).sum(2)
        along=-(normal*offset).sum(2)/np.maximum(axis,1.e-6)
        surface=a+d*np.clip(along,-.53,1.53)[:,:,None]
        height=surface[:,:,2]
        row=np.maximum(0,np.minimum(nr-2,(height<t[:,2]).sum(0)-1))
        v=np.arange(len(t))
        fraction=np.clip((t[:,2]-height[row,v])/np.maximum(1.e-5,height[row+1,v]-height[row,v]),0.,1.)
        target=surface[row,v,:2]+(surface[row+1,v,:2]-surface[row,v,:2])*fraction[:,None]
        bound=((target-center)*unitdir).sum(1)
        low=(t[:,2]-height[0])/s
        # The leg disappears behind the moving edge. Allow a few millimetres
        # for the distance between a vertex and its adjacent triangle.
        fall=smooth((low+.063)/.043)
        if self.seat:fall=smooth((low+.016)/.014)
        gap=(.0055 if self.full else .0079)*s
        excess=np.maximum(0.,radial-bound+gap)
        pressure=fall*np.minimum(excess,.026*s if not self.seat else .023*s)
        p[ii,:2]-=pressure[:,None]*unitdir

    def lining(self,p,delta,c,x,y):
        if not self.full:return
        # Both bands of the separate thin edge live just outside the shirt.
        p[self.tape]+=delta[:2]
        hidden=self.extras[2*self.n:]
        if self.hood:
            ids=hidden[p[hidden,2]<c[-1,2]-.031*self.s]
        else:ids=np.empty(0,int)
        if not len(ids) and not len(self.bag):return
        def disp(t):
            # Bilinear displacement, using the angular station of the yarn,
            # rather than a view-space projection.
            row=np.interp(t[:,2],c[:,2],np.arange(len(c)))
            i=np.minimum(row.astype(int),len(c)-2)
            at=row-i
            def point(j):
                w=t[:,:2]-c[j,:2]
                ang=np.arctan2(1.31*(w*y[j]).sum(1),(w*x[j]).sum(1))
                k=(ang/tau*self.n)%self.n
                l=k.astype(int)
                return delta[j,l%self.n]+(delta[j,(l+1)%self.n]-delta[j,l%self.n])*(k-l)[:,None]
            a=point(i)
            return a+(point(i+1)-a)*at[:,None]
        if len(ids):p[ids]+=disp(p[ids])
        if len(self.bag):
            if not hasattr(self,'leather'):
                from webbing import Strap
                self.leather=Strap(self)
            self.leather.adjust(p)

    def correct(self,p):
        delta,c,x,y=self.shape(p)
        if self.seat:self.seated_cut(p,delta)
        p[self.rows]+=delta
        self.darts(p)
        self.lining(p,delta,c,x,y)
        return p

    def apply(self):
        me=self.object.data
        if self.seed==80741:release_wrist(self.object)
        for block in [me.vertices,*[key.data for key in me.shape_keys.key_blocks]]:
            old=coordinates(block)
            new=self.correct(old)
            block.foreach_set('co',new.ravel())
        import pockets
        pockets.place(self.object)
        me.update()
        self.object['Lower panels']=self.class_name+' / cut to hip and rib cage'
        return self.class_name

def release_wrist(o):
    """Turn the resting forearm clear of the thigh during the toast.
    Keep the glass in the opposite hand and the fingers in their own pose.
    Reorient the forearm's keyed channels as one rotation at each knot.
    """
    from mathutils import Quaternion
    owner=o.parent
    arm='Forearm.L'
    action=owner.animation_data
    curves=action.action.layers[0].strips[0].channelbag(action.action_slot).fcurves
    def bone(name):
        path='pose.bones["'+name+'"].rotation_quaternion'
        found=sorted((f for f in curves if f.data_path==path),key=lambda fc:fc.array_index)
        assert len(found)==4
        return found
    rest={b.name:b.matrix_local.to_quaternion() for b in owner.data.bones}
    def carry(name,f):
        parent=owner.data.bones[name].parent
        base=carry(parent.name,f) if parent else Quaternion()
        turn=Quaternion([c.evaluate(f) for c in bone(name)]).normalized()
        return base@rest[name]@turn@rest[name].inverted()
    adjust=Quaternion((0.,1.,0.),.1166)
    channels=bone(arm)
    result=[]
    parent=owner.data.bones[arm].parent.name
    for keys in zip(*[c.keyframe_points for c in channels],strict=True):
        frame=keys[0].co.x
        assert all(k.co.x==frame for k in keys)
        first=Quaternion([k.co.y for k in keys])
        old=carry(parent,frame)@rest[arm]
        revised=old.inverted()@adjust@old@first
        if first.dot(revised)<0:revised.negate()
        result.append((keys,revised.normalized()))
    for group,values in result:
        for k,v in zip(group,values):
            d=v-k.co.y
            k.co.y=v
            k.handle_left.y+=d
            k.handle_right.y+=d
    for ch in channels:ch.update()
    owner.update_tag()
    owner['Forearm sweep']='Resting hand by left pocket'

def dress(s):
    start=time.perf_counter()
    all_people=[o for o in s.objects if o.get('Performance seed') is not None and o.get('Detail')!='Concert']
    assert not any(o.get('Lower panels') for o in all_people)
    report=collections.Counter()
    for i,o in enumerate(all_people):
        report[Pattern(o).apply()]+=1
        if (i+1)%100==0:print('Fitted',i+1,'of',len(all_people),'in',round(time.perf_counter()-start,2),'s',flush=True)
    print('Apparel',dict(report),'in',round(time.perf_counter()-start,2),'s',flush=True)
    return sum(report.values())
