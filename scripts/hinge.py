"""Separate the change in direction at the elbow from the edge of the sleeve."""
from functools import lru_cache
from pathlib import Path
import numpy as np
from drape import Pattern,unit,smooth,coordinates
from cadence import Hand
from sidefit import knots
from deltoid import loops
from armhole import change
from toast import turn
from hinge_test import trace,skin

@lru_cache(None)
def tables(key):
    U,V,T,_=skin(key)
    with np.load(Path(__file__).resolve().parents[1]/'assets/portraits/grip.npz') as h:
        j=h[key+'weights'][:372,0]
    a=(T>.55)&(T<.773)
    c=(T>1.243)&(T<1.687)
    top=np.linalg.pinv(np.column_stack([U[a],np.ones(a.sum())]))
    low=np.linalg.pinv(np.column_stack([V[c,:3],np.ones(c.sum())]))
    return U,V,T,j,a,c,top,low
def frame(L,M):
    # Carry the two radial directions to the new axis.
    line=unit(L)
    x=unit(M[0]-(line@M[0])*line)
    y=unit(np.cross(line,x))
    if y@M[1]<0:y=-y
    return x,y

def sew(cap,up,s0,t):
    # Cross sections of the cloth perpendicular to the axis of the upper
    # arm. Retain the existing hem, double return, weave and seam joins.
    C=cap.mean(1)
    R=cap-C[:,None]
    U=unit(up)
    N=unit(np.cross(R,np.roll(R,1,axis=1)).sum(1))
    N*=np.sign(N@U)[:,None]
    rim=R[-3]@turn(N[-3],U).T
    # Ease the remaining shoulder slope into the curvature of the deltoid.
    arm=cap.copy()
    for k in range(1,len(arm)):
        n=N[k]
        w=(0.,.10,.35,.67,.93)[k] if k<5 else 1.
        line=unit((1.-w)*N[0]+w*U)
        q=R[k]@turn(n,line).T
        if k<=5:
            target=rim@turn(U,line).T
            f=(0.,.44,.76,.92,.965,.82)[k]
            size=(1.,.983,1.,1.019,1.024,1.008)[k]
            q+=(target*size-q)*f
        q-=q.mean(0)
        arm[k]=s0+(t[k]-.012)*up+q
    # Interpolate the first rings of the sleeve between the cap and
    # the straight sleeve. At the underarm allow for a much shorter seam.
    q0=cap[0]
    q1=arm[5]
    size=np.linalg.norm(q1-q0,axis=1,keepdims=True)
    start=unit(.4*(q1-q0)+.6*(cap[1]-cap[0])*8.)
    start=unit(.25*start+.75*unit(q1-q0))
    for i,r in enumerate((.143,.326,.541,.761),1):
        pos=q0+(q1-q0)*smooth(r)
        pos+=size*(r*(1.-r))*((1.-r)*start-r*U)
        # Settle the seam along the pronounced outer deltoid.
        proj=(q1-q0)@U
        near=smooth((proj-.006)/.079)
        w=((.56,.66,.76,.94)[i-1]*near)[:,None]
        arm[i]+=w*(pos-arm[i])
    return arm

def dye(o,b):
    # Continue the orange shirt fabric over the sleeve. Cell 27 is the
    # unprinted knit, with no jersey number or insignia on the material.
    m=o.data
    slot=next((i for i,x in enumerate(m.materials) if x.name.startswith('Stadium ')),None)
    if slot is None:return
    uv=m.uv_layers.active.data
    for rows in b.sleeves:
        count,n=rows.shape;first=rows[0,0]
        for face in m.polygons:
            if len(face.vertices)!=4:continue
            index=face.vertices[2]
            if index<first or index>rows[-1,-1]:continue
            if not m.materials[face.material_index].name.startswith("Knit "):continue
            k,j=divmod(index-first,n)
            # The y-axis goes from the shoulder toward the sleeve edge.
            a=.07+.495*((int(j)-1)%n)/n
            c=.495/n
            d=.124+.294*(k+1)/(count-2)
            h=.294/(count-2)
            for i,(x,y) in zip(face.loop_indices,[(a,d-h),(a+c,d-h),(a+c,d),(a,d)]):
                uv[i].uv=((3.+x)/4.,(1.-y)/7.)
            face.material_index=slot

@lru_cache(None)
def neighbors():
    with np.load(Path(__file__).resolve().parents[1]/'assets/portraits/grip.npz') as h:
        F=h['faces']
    a=np.column_stack([F.ravel(),np.roll(F,1,axis=1).ravel()])
    m=np.unique(np.vstack([a,a[:,::-1]]),axis=0)
    i,j=m[(m<372).all(1)].T
    return i,j,np.maximum(np.bincount(i,minlength=372),1)[:,None]
def inner_fold(X,e,u,fore,T):
    f=unit(fore)
    axis=unit(f+u)
    s=(X-e)@axis
    # Recede into the crease as the elbow closes. At full flexion stop the
    # inside of the forearm pressing through the biceps. The point on the
    # back of the elbow keeps its full length.
    t=T-1.
    ramp=t*np.linalg.norm(fore)*.202
    edge=.0028
    signed=np.where(t>=0,1.,-1.)
    diff=(ramp-s)*signed
    mask=smooth((.565-abs(t))/.133)
    q=X+axis*(mask*signed*(diff+np.sqrt(diff*diff+edge*edge))*.5)[:,None]
    inside=unit(f-u)
    mix=smooth((.326-abs(t))/.16)*smooth(((q-e)@inside+.007)/.028)
    # Redistribute the fine rings where the two inner surfaces meet.
    # The bony point and both ends of the mesh stay clear of this pass.
    i,j,c=neighbors()
    for k in range(6):
        avg=np.column_stack([np.bincount(i,weights=v[j],minlength=372) for v in q.T])/c
        q+=(.665*mix[:,None])*(avg-q)
    return q

def align(p,arm,s):
    cap=p[arm.top].astype(float)
    outward=unit((p[arm.b.sleeves[0,0]].mean(0)-p[arm.b.sleeves[1,0]].mean(0))*[1.,1.,0.])
    foredir=np.cross(np.array([0.,0.,1.]),outward)
    step=s*(.008*foredir+[0.,0.,.018])
    cap[:4]+=np.array([1.,1.,.7,.5])[:,None,None]*step
    s0=cap[0].mean(0)
    X=p[arm.full[:372]].astype(float)
    h=arm.handline@p[arm.handid]
    e=h[4];w=h[-1]
    up=e-s0
    fore=w-e
    u=unit(up)
    U,V,T,j,a,c,top,low=tables(arm.key)
    A=top@X[a]
    F=low@X[c]
    # Keep the wrist and accessories intact. Let the elbow move a few
    # millimetres toward the extrapolated shaft of the forearm.
    offset=F[3]-e
    offset=offset-unit(fore)*(offset@unit(fore))
    e=e+offset*min(.504,.012*s/max(.0001,np.linalg.norm(offset)))
    up=e-s0;fore=w-e;u=unit(up)
    x,y=frame(up,A)
    v,z=frame(fore,F)
    # Fit the exposed upper arm and proximal forearm in those joint frames.
    width=np.clip(np.mean(np.linalg.norm(A[:2],axis=1))/s,.91,1.17)*s
    width2=np.clip(np.mean(np.linalg.norm(F[:2],axis=1))/s,.854,1.113)*s
    r=width*(U[:,0,None]*x+U[:,1,None]*y)
    b=width2*(V[:,0,None]*v+V[:,1,None]*z)
    above=e+up*U[:,2:3]+r
    below=e+fore*V[:,2:3]+b
    desired=above+(below-above)*j[:,None]
    taper=1.-smooth((T-1.265)/.357)
    result=X+(desired-X)*taper[:,None]
    result=inner_fold(result,e,u,fore,T)
    p[arm.full[:372]]=result
    # Align the drape to the finished elbow, after rounding the joint.
    q=arm.handline@p[arm.handid]
    d=q[4]-s0
    # Carry the broad surface of the arm on the same straight line.
    # Preserve the natural contour at the elbow and the crease itself.
    for idx,t0 in [(1,.535),(2,.655),(3,.797)]:
        v=q[idx]-s0
        if idx==1:continue
        x=unit(d)
        offset=v-x*(x@v)
        band=np.exp(-((T-t0)/.112)**2)
        band*=smooth((.958-T)/.136)
        p[arm.full[:372]]-=offset*(.777*band[:,None])
    p[arm.top]=sew(cap,d,s0,arm.xt)
    rim=loops()[0][:372]
    change(p,arm.top,arm.full[:372][rim<6],rim[rim<6],s,False)

class Plain:
    """Lightweight arms use regular loops from the shoulder to the wrist."""
    def __init__(self,o,b,j,tag,src,key):
        self.b=b
        self.top=b.sleeves[j]
        n=self.top.shape[1]
        coat,kind,idx,lookup=trace(o,b.z,b.sleeves,src,tag,key)
        self.long=coat=='long'
        self.vest=coat=='vest'
        self.idx=idx
        self.mat=lookup
        self.xt=knots(len(self.top),self.long)
        self.tag=tag
        self.place=int(o.name.split()[1])
        self.boat=self.place>=1112
        self.squeeze=int(o.name.split()[1])==1036 and tag=='L'
        if self.long:
            self.skin_ids=None
            if kind=='mesh':
                stop=np.flatnonzero(b.z=='Fingers.'+tag)[0]
                self.skin_ids=stop-372+np.arange(372)
                self.arm_t=skin(key)[2]
            return
        arm=np.flatnonzero(b.z=='Arm.'+tag)
        z=np.array([.431,.558,.785,.91,.956,1.,1.128,1.254,1.453,1.642,1.791,1.88])
        if n==12:z=z[[0,2,5,7,9,11]]
        self.z=np.r_[-.028,.018,.114,.249,z] if self.vest else np.r_[self.xt[-3]-.131,z[z>self.xt[-3]-.087]]
        self.skin=arm[:len(self.z)*n].reshape(-1,n)
        self.end=np.r_[arm[len(self.z)*n:],np.flatnonzero(b.z=='Fingers.'+tag)]

    def tailored(self,p,s):
        # The elbow sits inside a soft fabric curve. Fit the two shafts
        # up to that curve and leave the last folds over the wrist intact.
        q=p[self.top].astype(float)
        count=len(q)
        a,_,_,_,e,*_,w=self.mat@p[self.idx]
        a=a.astype(float)
        outward=unit((p[self.b.sleeves[0,0]].mean(0)-p[self.b.sleeves[1,0]].mean(0))*[1.,1.,0.])
        fdir=np.cross(np.array([0.,0.,1.]),outward)
        a+=s*(.009*fdir+[0.,0.,.016])
        if self.place==1095 or (self.boat and self.tag=='L'):
            direction=outward*(1 if self.tag=='R' else -1)
            ray=unit(w-a)
            center=a+ray*((e-a)@ray)
            radius=np.linalg.norm(e-center)
            pole=unit(e-center+s*(.072 if self.boat else (.068 if self.tag=='L' else .058))*(direction-ray*(direction@ray)))
            e=center+radius*pole
        u=unit(e-a)
        v=unit(w-e)
        bend=unit(u+v)
        L=np.linalg.norm(e-a)
        t=self.xt
        C=q.mean(1)
        R=q-C[:,None]
        N=unit(np.cross(R,np.roll(R,1,axis=1)).sum(1))
        out=q.copy()
        for i,h in enumerate(t):
            if i>=count-4 or h>1.61:continue
            if i<5:continue
            f=smooth((h-.693)/.614)
            line=unit((1.-f)*u+f*v)
            d=R[i]@turn(N[i]*np.sign(N[i]@line),line).T
            # Loft along the straight axes and ease onto a small bend
            # at the inside of the joint. Keep the excess fabric outside.
            if h<=1.02:
                distance=L*(h-1.)
                center=e+u*distance
            else:
                old=(C[i]-e)@v
                distance=old*.71+np.linalg.norm(w-e)*((h-1.)/.84)*.29
                center=e+v*distance
            out[i]=center+d
            if abs(h-1.)<.433:
                pos=(out[i]-e)@bend
                plane=distance*.147
                diff=plane-pos
                regular=(diff**2+(.003*s)**2)**.5
                if h<.99:out[i]+=.5*(diff-regular)[:,None]*bend
                if h>1.01:out[i]+=.5*(diff+regular)[:,None]*bend
            if h>1.236:
                gain=smooth((h-1.236)/(min(1.65,t[-4])-1.236))
                out[i]+=gain*(q[i]-out[i])
        # Pin the crease to the bisecting plane through the joint.
        # Spread the compressed inner folds monotonically along that plane.
        inner=unit(v-u)
        row=np.where((t>=.731)&(t<=1.246))[0]
        b=out[row].copy()
        span=(b-e)@bend
        inside=(b-e)@inner
        tight=smooth((inside+.011*s)/(.043*s))
        flex=smooth((1.-float(u@v))/.66)
        stop=(t[row,None]-1.003)*L*.23
        target=stop+np.minimum(0.,span-stop)*(t[row,None]<.994)+np.maximum(0.,span-stop)*(t[row,None]>1.01)
        goal=span+.96*tight*(stop-span)
        span2=span+flex*(goal-span)
        span2=np.where(t[row,None]<.995,np.minimum(span2,stop),np.maximum(span2,stop))
        span2[t[row]==1.003]=0.
        # Fold spacing at the inner elbow stays positive even in profile.
        pivot=np.argmin(abs(t[row]-1.003))
        for j in range(pivot-1,-1,-1):span2[j]=np.minimum(span2[j],span2[j+1]-.0031*s)
        for j in range(pivot+1,len(row)):span2[j]=np.maximum(span2[j],span2[j-1]+.0031*s)
        b+=(span2-span)[:,:,None]*bend
        # Soften the ridge over the middle three rings.
        for j in range(4):
            avg=.34*(b[:-2]+b[2:])+.16*(np.roll(b[1:-1],1,axis=1)+np.roll(b[1:-1],-1,axis=1))
            b[1:-1]+=(.61*(.47+.53*tight[1:-1]))[:,:,None]*(avg-b[1:-1])
        out[row]=b
        out[0]=a+R[0]
        # Roll the seam down the upper arm and remove the short diagonal
        # ledge in the fabric between the cap and the biceps.
        Q=out[0]
        q1=out[5]
        delta=q1-Q
        distance=np.linalg.norm(delta,axis=1)
        start=unit(.6*unit(q[1]-q[0])+.4*unit(delta))
        for i in range(1,5):
            r=(t[i]-.012)/(.41-.012)
            pos=Q+smooth(r)*delta
            pos+=distance[:,None]*(r*(1.-r))*((1.-r)*start-r*u)
            out[i]=pos
        if self.skin_ids is not None:
            # Continue the arm under the elbow cloth. Preserve the hand
            # and the exposed length below the cuff.
            xyz=p[self.skin_ids].astype(float)
            z=self.arm_t
            centers=out.mean(1)
            cen=np.column_stack([np.interp(z,t[:16],r) for r in centers[:16].T])
            blend=smooth((1.54-z)/.284)
            xyz+=.545*blend[:,None]*(cen-xyz)
            p[self.skin_ids]=xyz
        p[self.top]=out

    def dress(self,p,s):
        if self.long:return self.tailored(p,s)
        cap=p[self.top].astype(float)
        h=self.mat@p[self.idx]
        e,w=h[4],h[-1]
        outward=unit((p[self.b.sleeves[0,0]].mean(0)-p[self.b.sleeves[1,0]].mean(0))*[1.,1.,0.])
        foredir=np.cross(np.array([0.,0.,1.]),outward)
        step=s*(.008*foredir+[0.,0.,.018])
        if not self.vest:cap[:4]+=np.array([1.,1.,.7,.5])[:,None,None]*step
        a=cap[0].mean(0)
        if self.vest:
            a=h[0]
        elif self.boat or self.squeeze:
            # Keep elbow on its natural reach circle. Swing the point
            # of the elbow outboard while holding both ends in place.
            side=outward*(1 if self.tag=='R' else -1)
            ray=unit(w-a)
            center=a+ray*((e-a)@ray)
            radius=np.linalg.norm(e-center)
            dist=((.157 if self.tag=='R' else .072) if self.boat else .027)*s
            pole=unit(e-center+dist*(side-ray*(side@ray)))
            e=center+radius*pole
        up=e-a
        fore=w-e
        v=unit(fore)
        u=unit(up)
        if self.boat and not self.vest:
            # Align the circumference of the folded edge to the shoulder.
            # A large twist at a short seam doubles the cloth back on itself.
            start=p[self.seam].astype(float)-a
            at=cap[-3]-cap[-3].mean(0)
            along=unit(np.cross(at,np.roll(at,1,axis=0)).sum(0))
            if along@u<0:along=-along
            rim=at@turn(along,u).T
            phi=np.arctan2(np.sum(np.cross(rim,start)@u),np.sum(rim*start))
            angle=np.clip(phi*.93,-1.05,1.05)
            center=cap[5:].mean(1,keepdims=True)
            ring=cap[5:]-center
            cap[5:]=center+ring*np.cos(angle)+np.cross(along,ring)*np.sin(angle)+np.outer(ring@along,along).reshape(ring.shape)*(1-np.cos(angle))
        q=p[self.skin].astype(float)
        C=q.mean(1)
        R=q-C[:,None]
        N=unit(np.cross(R,np.roll(R,1,axis=1)).sum(1))
        bis=unit(u+v)
        target=q.copy()
        for i,t in enumerate(self.z):
            if t>=1.63 or (self.vest and t<.10):continue
            f=smooth((t-.715)/.57)
            line=unit((1.-f)*u+f*v)
            axis=N[i]
            if axis@line<0:axis=-axis
            r=R[i]@turn(axis,line).T
            if t<.6 and not self.vest:
                # Settle the inserted edge under the folded portion.
                r*=min(1.,.0527*s/np.linalg.norm(r,axis=1).max())
            center=a+up*t if t<=1 else e+fore*((t-1.)/.818)
            pts=center+r
            if t>.54:
                # Round the outside of the elbow, compress the inside.
                pos=(pts-e)@bis
                plane=min(1.,abs(t-1.)/.195)*.003
                if t<1.:
                    pts-=np.maximum(pos+plane,0.)[:,None]*bis
                elif t>1.:
                    pts+=np.maximum(plane-pos,0.)[:,None]*bis
            if self.vest and t<.4:pts=q[i]+smooth((t-.074)/.291)*(pts-q[i])
            target[i]=pts
        if self.boat:
            # On the lower deck the elbow rolls away from the torso.
            # Carry the whole forearm around the wrist with it.
            rot=turn(w-h[4],w-e)
            end=self.z>=1.63
            old=q[end]
            spun=w+(old-w)@rot.T
            c=spun.mean(1,keepdims=True)
            dev=c-e-((c-e)@v)[:,:,None]*v
            target[end]=spun-.876*dev
            p[self.end]=w+(p[self.end]-w)@rot.T
        p[self.skin]=target
        if self.vest:
            # Ease the cap into the armhole without moving the rolled edge.
            outer=unit(p[self.top[1]].mean(0)-p[self.seam].mean(0))
            p[self.top[1]]+=.004*s*outer
            p[self.top[0]]=.5*(p[self.seam]+p[self.top[1]])
            return
        p[self.top]=sew(cap,up,a,self.xt)


def get_seams(o,b):
    edges=np.empty((len(o.data.edges),2),'i')
    o.data.edges.foreach_get("vertices",edges.ravel())
    edges=np.vstack([edges,edges[:,::-1]])
    links=edges[np.isin(edges[:,0],b.sleeves[:,0])&np.isin(edges[:,1],b.torso)]
    assert len(links)==2*b.sleeves.shape[2]
    return links[np.argsort(links[:,0]),1].reshape(2,-1)

def ease(p,arm,s):
    # The side seam extends below the shoulder pivot in a relaxed pose.
    # Let the rows travel a shorter path on this side of the arm.
    sl=arm.top
    q=p[sl].astype(float)
    seam=p[arm.seam].astype(float)
    e=q[-3]
    root=q[0].mean(0)
    u=unit(e.mean(0)-root)
    N=len(q)
    side=((seam-root)@u)/s
    w=smooth((side+.025)/.079)
    # Finish easing before the folded return.
    h=arm.xt
    end=5 if getattr(arm,'long',False) else N-5 if N!=15 else 9
    k0=unit(q[0]-seam)
    pivot=q[end]
    g=pivot-seam
    lf=np.linalg.norm(g,axis=1)
    for k in range(end):
        t=.119+.845*((h[k]-h[0])/(h[end]-h[0]))
        x=seam+g*t
        x+=np.minimum(lf,.082*s)[:,None]*(.39*t*(1.-t))*k0
        q[k]+=w[:,None]*(x-q[k])
    p[sl]=q

def inside_cap(p,arm,s):
    q=p[arm.top]
    o=q[-1].mean(0)
    axis=unit(o-q[0].mean(0))
    size=np.linalg.norm(q[-1]-o,axis=1).min()
    t=arm.t
    ids=arm.full[:372]
    pts=p[ids].astype(float)-o
    r=pts-np.outer(pts@axis,axis)
    factor=np.minimum(1.,.83*size/np.maximum(np.linalg.norm(r,axis=1),.0001))
    weight=smooth((arm.xt[-3]+.112-t)/.176)
    p[ids]+=(r*((factor-1.)*weight)[:,None])

def refine(o):
    if not o.name.startswith('Fan ') or o.get('Role')!='sit' or o.get('Sleeve alignment'):return 0
    b=Pattern(o)
    key='m' if any(m.name.startswith('Arm ') and ' m' in m.name for m in o.data.materials) else 'f'
    src=coordinates(o.data.vertices)
    seams=get_seams(o,b)
    both=[]
    for j,tag in enumerate('RL'):
        cut,kind,idx,mat=trace(o,b.z,b.sleeves,src,tag,key)
        if kind=='mesh' and cut!='long':
            arm=Hand(b,j,key)
            arm.b=b
            arm.handid,arm.handline=idx,mat
        else:
            arm=Plain(o,b,j,tag,src,key)
        arm.seam=seams[j]
        both.append(arm)
    if not both:return 0
    for k in [o.data.vertices]+[y.data for y in o.data.shape_keys.key_blocks]:
        p=coordinates(k)
        for arm in both:
            if isinstance(arm,Plain):arm.dress(p,b.s)
            else:
                align(p,arm,b.s)
                if int(o.name.split()[1]) not in (1026,1027):inside_cap(p,arm,b.s)
            if len(arm.top)>2 and int(o.name.split()[1]) not in (1026,1027):ease(p,arm,b.s)
        assert np.isfinite(p).all()
        k.foreach_set('co',p.ravel())
    if cut=='short':dye(o,b)
    o['Sleeve alignment']='Cap and cuff follow the upper arm'
    o.data.update()
    return len(both)

def finish(s):
    changed={o.name:n for o in s.objects if (n:=refine(o))}
    print("Aligned arms",sum(changed.values()),"visitors",len(changed),flush=True)
    return changed

