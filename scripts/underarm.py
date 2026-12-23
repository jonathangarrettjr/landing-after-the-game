"""Ease the underside of the sleeve where the upper arm meets the shirt."""
import numpy as np
from drape import coordinates,unit,smooth
from response import outfit,Z,horizontal
from joint_space import Dressing

# Small allowances for fitted armholes on the clapping and dancing poses.
SIDES={'535L','508L','361R','218R'}
FRONT={'440L','438L','349R','307L','293L','206L','197L','32L','8L','41R','467R'}
BARE={'503R','503L','304R','304L','159L','30L','13R'}
class Crown:
    def __init__(self,o,a):
        self.a=a
        self.n=len(a.cap)
        self.s=a.s
        self.top=sl=a.cap
        self.tag=a.tag
        self.seam=a.seam
        self.long=a.cut=='long'
        self.key=(str(int(o.name.split()[1])) if o.name.startswith('Fan ') else 'm')+a.tag
        self.t=None if a.vest else a.t
        self.stop=5 if self.long else 9 if self.n==15 else 6 if self.n==12 else 5
        self.keys=o.get('Role')=='keys'
        self.wrist=self.n==22 and o.name.startswith('Fan ') and o.get('Role') in ('dance','clap','cheer')
        if self.keys:self.stop=7
        self.width=sl.shape[-1]
        self.level=min(self.n,11) if self.long and not self.wrist else self.n
        self.affected=sl[:self.level].ravel()
        self.k=sl.ravel()
        self.cap=sl[:self.level]
        self.band=o.name.startswith("Live ")
    def adjust(self,p,x,tb):
        q=p[self.cap].copy()
        root=q[0].mean(0)
        seam=p[self.seam]
        if self.n==2:
            if self.key in BARE:
                q[1]+=.00195*self.s*x
                p[self.cap[0]]=.5*(seam+q[1])
                p[self.cap[1]]=q[1]
            return
        stop=self.stop
        rel=(q-seam[0])/self.s
        front=np.cross(Z,x)
        sx=rel@x
        sy=rel@front
        width=.0098-sy*sy*4.4
        force=width-sx
        amount=.5*(force+np.sqrt(force*force+.000019))
        press=.042 if self.keys else .031 if self.band else .023 if self.long else .0129
        h=np.maximum((sy/.116)**2 + ((rel[:,:,2]+.042)/.201)**2,0.)
        target=press*np.tanh(.74*amount/press)*smooth((1.34-h)/.55)*smooth((.156-rel[:,:,2])/.087)
        if self.long:target*=smooth((.791-self.t[:self.level])/.238)[:,None]
        q+=target[:,:,None]*x*self.s
        # Compress the side of the shirt only where the arm is close.
        # Neither the collar nor the lower body is moved.
        if self.n!=8:
            rel=(p[tb]-seam[0])/self.s
            fall=smooth((.194-np.abs(rel[:,2]+.034))/.093)
            radial=smooth((rel@x+.115)/.085)*smooth((.118-np.abs(rel@front))/.086)
            reach=np.max((force[stop:]*smooth((1.21-h[stop:])/.665)))
            depth=min(.0237,max(0.,.973*(reach+.0021)))
            p[tb]-=x*self.s*depth*(radial*fall)[:,None]
            seam=p[self.seam]
            # Inclination relative to the shirt surface. Shift the cloth
            # on the ribs as well as the inner side of a hanging sleeve.
            sweep=(p[tb]-seam[0])/self.s
            toward=sweep@x
            away=sweep@front
            drop=-sweep[:,2]
            side=smooth((toward+.119)/.084)
            near=smooth((.112-np.abs(away))/.069)
            w=side*near*smooth(drop/.03)*smooth((.164-drop)/.072)
            push=np.maximum(0.,toward+.003+3.5*away**2-.041*drop)
            p[tb]-=(np.minimum(.021,push)*w*smooth((reach+.006)/.019))[:,None]*x*self.s
            seam=p[self.seam]
            # Align the short inner seam with the side of the body.
            g=(q-seam[0])/self.s
            front0=g@front
            rate=g@x
            gain=.013-rate-3.1*(front0**2)
            t=smooth((.152-np.abs(g[:,:,2]+.039))/.076)
            care=smooth((rate+.084)/.066)*smooth((.105-np.abs(front0))/.033)
            pressure=np.maximum(0.,gain)*t*care
            shift=.0158 if self.long else .0096
            q+=shift*np.tanh(pressure/shift)[:,:,None]*x*self.s
        if not self.long and self.n>8 and self.width>=16:
            # Thin turned seam inside jersey. Trim the two inner contours
            # by two millimetres, leaving the visible opening untouched.
            C=q[-2:].mean(1)
            q[-2:]=C[:,None]+np.array([.981,.968])[:,None,None]*(q[-2:]-C[:,None])
        if self.wrist:
            # Compressing the material in front of the cuff can invert a
            # crease. Carry the section across the short span to the binding.
            U=unit(q[-2].mean(0)-q[-7].mean(0))
            x0=q[16:21]@U
            g=x0.copy()
            for j in range(3,-1,-1):g[j]=np.minimum(g[j],g[j+1]-.0019*self.s)
            q[16:21]+=(g-x0)[:,:,None]*U
        tip=q[stop]
        U=unit(tip.mean(0)-root)
        j=seam-root
        f=(j@U)/self.s
        w=smooth((f+.061)/.087)
        # Bring the underarm in toward a straight, gradually widening
        # gusset. Keep the return of the sleeve and its stitched edge.
        d=tip-seam
        v=np.linalg.norm(d,axis=1)
        k0=unit(.58*unit(q[0]-seam)+.83*x)
        scale=(self.t[:stop]-self.t[0])/(self.t[stop]-self.t[0])
        t=(.098+.847*scale)[:,None,None]
        target=seam+d*t
        target+=(np.minimum(v,.088*self.s)[:,None]*.491*k0)*(t*(1.-t))
        src=q[:stop]
        A=src+w[None,:,None]*(target-src)
        # Keep the origin of the arm fixed. Let the upper side give
        # slightly as the side facing the body compresses.
        p[self.cap]=q
        p[self.cap[:stop]]=A
        outer=(1.-w)
        delta=((root-A[0].mean(0))/max(.259,outer.mean()))
        p[self.top[:stop]]+=outer[None,:,None]*delta*(1.-scale[:,None,None])**1.49
        if self.key in ('289R','338R'):
            # Ease the first two courses at the front of the armhole.
            w=smooth((.061-(seam-seam[0])[:,2]/self.s)/.045)
            p[self.cap[:2]]+=x*self.s*.00091*w[None,:,None]*np.array([1.,.47])[:,None,None]
        if self.key in SIDES:
            rel=(p[tb]-seam[0])/self.s
            near=smooth((.126-np.abs(rel@front))/.082)
            weight=near*smooth((rel@x+.117)/.073)*smooth((-rel[:,2]-.008)/.041)*smooth((.173+rel[:,2])/.063)
            p[tb]-=x*self.s*.017*weight[:,None]
        if self.key in FRONT:
            y=p[self.cap].copy()
            t=np.linspace(0.,1.,len(y)-2)[1:-1,None,None]
            depth=.0158 if self.key=='438L' else .018
            B=seam+t*(y[-4]-seam)+x*self.s*depth*4*t*(1-t)
            mask=smooth((.056-(seam-p[self.seam[0]])@x/self.s)/.062)*smooth((.165-(seam-seam[0])[:,2]/self.s)/.084)
            offset=mask[None,:,None]*(B-y[:-4])
            spare=1.-mask
            correction=offset[0].mean(0)/max(spare.mean(),.22)
            y[:-4]+=offset-spare[None,:,None]*correction*(1.-t)**3.3
            if self.key in ('41R','467R','32L','438L','349R'):
                y[-1]+=(.953 if self.key=='32L' else .65)*(y[-2]-y[-1])
            p[self.cap]=y
def refine(o):
    if o.get('Performance seed') is None or not o.name.startswith(('Fan ','Live ')) or o.get('Sleeve alignment') or o.get('Underarm'):return 0
    if not (o.name.startswith('Live ') or o.get('Role') in ('cheer','clap','dance') or o.get('Quay pace')):return 0
    z,arms=outfit(o)
    if arms[0].vest and not any(str(int(o.name.split()[1]))+i in BARE for i in 'RL'):return 0
    caps=[Crown(o,a) for a in arms]
    from sidefit import section
    tb,sl=section(o.data,z=='Coat')
    ids=np.unique(np.r_[tb,*[np.r_[a.seam,a.k] for a in caps]])
    keep=np.unique(np.r_[tb,*[a.affected for a in caps]])
    # The lightest jerseys have only four courses below the sleeves.
    # Keep the second course off the belt as the arm presses the ribs.
    guard=o.name.startswith("Fan ") and o.get("Detail")=="Gallery"
    def pose(p,f,joints):
        if guard:belly=p[tb[:24]].copy()
        X=horizontal(p[arms[0].seam[0]]-p[arms[1].seam[0]])
        for j,a in enumerate(caps):a.adjust(p,X*(1-2*j),tb)
        if guard:p[tb[:24]]=belly
        return {}
    me=o.data
    keys=[me.vertices]+[k.data for k in me.shape_keys.key_blocks]
    if o.get('Rig'):
        length=o['Performance period']
        if o.get('Quay pace'):o['Performance period']=o['Gait period']
        restore=[coordinates(v) for v in keys]
        try:
            Dressing(o,ids).retarget(pose,())
        finally:o['Performance period']=length
        for k,raw in zip(keys,restore):
            q=coordinates(k)
            raw[keep]=q[keep]
            k.foreach_set('co',raw.ravel())
    else:
        for k in keys:
            raw=coordinates(k)
            p=raw.astype(float)
            pose(p,1,{})
            raw[keep]=p[keep]
            k.foreach_set('co',raw.ravel())
    me.update()
    o['Underarm']='Eased through yoke'
    return 2
def finish(s):
    tot=sum(refine(o) for o in s.objects)
    print('Sleeve gussets',tot,flush=True)
    return tot
