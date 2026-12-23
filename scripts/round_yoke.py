"""Fit the shoulder line on a short or long sleeve in the posed garment.

All lengths in shape() are in metres at a reference height of 1.78 m.
Keep each cross-section centred on the same point, and ease the first
four rings of the shoulder cap between the armhole and the lower sleeve.
The armhole join, lower sleeve, cuff, skin and hands stay put.
"""
import numpy as np

def press(q,dz,upper,crest):
    # Four possible triangles accounting for both diagonals of every quad.
    n=dz.shape[-1]
    active=np.flatnonzero((np.max(np.abs(dz),axis=(1,2))>.000003))
    if not len(active):return
    base=np.arange(n*5).reshape(5,n);r=np.roll(base,-1,axis=1)
    corners=np.stack([base,r,r+n,base+n],axis=2).reshape(-1,4)
    faces=corners[:,[[0,1,2],[2,3,0],[1,2,3],[3,0,1]]].reshape(-1,3)
    p=q[active,:6].reshape(len(active),-1,3)
    d=np.zeros_like(p[...,2]);d[:,n:-n]=dz[active].reshape(len(active),-1)
    v=p[:,faces]
    normal=np.cross(v[:,:,1]-v[:,:,0],v[:,:,2]-v[:,:,0])
    axes=v[:,:,[1,2,0],:2]-v[:,:,[2,0,1],:2]
    w=axes[...,0]*normal[:,:,None,1]-axes[...,1]*normal[:,:,None,0]
    w*=((faces>=n)&(faces<n*5))[None]
    mag=(normal**2).sum(2)
    # At a tight fold the two triangle normals can be nearly opposed.
    # Keep the area vector of the entire panel facing the original side too.
    V=p[:,corners]
    N=np.cross(V[:,:,2]-V[:,:,0],V[:,:,3]-V[:,:,1])
    e=V[:,:,[1,2,3,0],:2]-V[:,:,[3,0,1,2],:2]
    bias=e[...,0]*N[:,:,None,1]-e[...,1]*N[:,:,None,0]
    bias*=((corners>=n)&(corners<n*5))[None]
    w=np.concatenate((np.pad(w,((0,0),(0,0),(0,1))),bias),axis=1)
    faces=np.concatenate((faces[:,[0,1,2,0]],corners))
    mag=np.concatenate((mag,(N*N).sum(2)),axis=1)
    denom=(w*w).sum(2).clip(1.e-16)
    # Retain the orientation under either choice of diagonal.
    target=-(.463+.209*smooth((crest[active]-.022)/.017))*mag
    limit=upper[active]
    for k in range(172):
        if k and k<88:
            rings=d[:,n:-n].reshape(-1,4,n)
            # Lower points remaining above the fitted cap, sharing the
            # displacement among the rest of the same course of stitching.
            excess=np.maximum(0.,rings-limit)
            slack=np.clip((limit-rings)*28.,0.,1.)
            transfer=slack*excess.sum(2,keepdims=True)/slack.sum(2,keepdims=True).clip(.01)
            rings+=.47*(transfer-excess)
        debt=target-np.sum(w*d[:,faces],axis=2)
        a,b=np.where(debt>mag*.011)
        if not len(a) and k>3:break
        delta=(debt[a,b]/denom[a,b])[:,None]*w[a,b]
        slots=a[:,None]*n*6+faces[b]
        steps=np.bincount(slots.ravel(),delta.ravel(),minlength=d.size)
        scales=np.bincount(slots.ravel(),(w[a,b]**2/denom[a,b,None]).ravel(),minlength=d.size)
        d+=(steps/np.maximum(1.74,scales*1.42)).reshape(d.shape)
        rings=d[:,n:-n].reshape(-1,4,n)
        rings-=rings.mean(2,keepdims=True)
    dz[active]=d[:,n:-n].reshape(-1,4,n)
def smooth(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)
def shape(q):
    if q.shape[1]<8:return
    z=q[:,:,:,2]
    high=z.max(2)
    start=high[:,0:1]
    tail=high[:,5:6]-start
    h=high[:,1:5]-start
    crest=h[:,:3].max(1,keepdims=True)-np.maximum(0.,h[:,3:4])
    gain=smooth((crest-.00342)/.01055)
    goal=np.minimum(0.,tail)*np.array([.103,.267,.474,.738])[None]
    goal+=np.maximum(0.,tail)*np.array([.22,.43,.63,.826])[None]
    excess=h-goal
    drop=.5*(excess+np.sqrt(excess*excess+.000006))*gain
    # Ease the top panel gradually into the raised underarm.
    rows=z[:,1:5]
    pos=rows-rows.max(axis=2,keepdims=True)
    scale=np.maximum(.13,rows.max(2)-rows.min(2))
    height=pos/scale[:,:,None]
    bias=((1.+height)*.484+(1.+height)**2.34*1.25)
    bias-=bias.mean(axis=2,keepdims=True)
    bias*=np.maximum(.023,rows.max(2)-rows.mean(2))[:,:,None]/bias.max(2,keepdims=True)
    dz=-np.minimum(.565,drop/(np.maximum(.012,bias.max(2))))[:,:,None]*bias
    limit=rows.max(2)[:,:,None]-rows-(drop*.991)[:,:,None]
    press(q,dz,limit,crest)
    rows+=dz

    # Retain the bite at the underarm as the rest of the sleeve drops.
    # Share the tension on the outside of the shoulder.
    w=smooth((crest-.017)/.021)
    along=np.linalg.norm(q[:,1:2]-q[:,:1],axis=3)
    visible=smooth((along-.029)/.039)*smooth((height+.701)/.504)
    v=visible*smooth((.235-height)/.377)
    weights=v/v.sum(2,keepdims=True).clip(.004)
    raw=q[:,1:5]
    for _ in range(2):
        axial=.5*(q[:,:4]+q[:,2:6])-raw
        curve=.5*(np.roll(raw,1,axis=2)+np.roll(raw,-1,axis=2))-raw
        delta=(axial+.67*curve)*np.array([.395,.283,.178,.091])[None,:,None,None]
        delta[:,:,:,2]*=.23
        delta*=(visible*w[:,:,None])[:,:,:,None]
        delta-=weights[:,:,:,None]*delta.sum(2,keepdims=True)
        raw+=delta

    def length(p):
        return np.linalg.norm(p,axis=-1,keepdims=True)
    # Spread concentrated changes of direction around the shoulder line.
    # The neighbours on the same course take up the slack.
    high=smooth((height+.598)/.473)
    gap=length(raw-q[:,0:1])
    allowed=high[...,None]*smooth((gap-.012)/.030)
    gate=smooth((crest-.005)/.017)[:,:,None,None]
    for _ in range(3):
        A=np.roll(raw,1,axis=2)
        B=np.roll(raw,-1,axis=2)
        U=q[:,:4];V=q[:,2:6]
        c=.5*(A+B)-raw
        d=.5*(U+V)-raw
        N=np.cross((V-U),(B-A))
        N/=length(N).clip(.00001)
        cur=((.96*c+.73*d)*N).sum(axis=3,keepdims=True)*N
        radius=length(cur)
        shortest=np.minimum.reduce([length(U-raw),length(V-raw),length(A-raw),length(B-raw)])
        fraction=.72 if raw.shape[2]<=16 else .31
        budget=fraction*shortest
        bias=smooth((radius-.0035)/.011)*cur*np.minimum(1.,budget/radius.clip(.0001))
        effect=.5*(1.+smooth(-cur[...,2:]/.005))*allowed*gate*bias*np.array([.565,.355,.21,.12])[None,:,None,None]
        # Keep the pivot of each row fixed.
        ease=smooth((height+.86)/.311)
        ease*=smooth((.098-height)/.420)
        ease*=smooth((gap[...,0]-.006)/.032)
        spread=ease/ease.sum(2,keepdims=True).clip(.00001)
        raw+=effect-spread[...,None]*effect.sum(2,keepdims=True)


    # With twelve points per ring the next pass would pull on the
    # inside of the armhole. Keep the first, broader curve on that cut.
    if raw.shape[2]<=12:return
    # Smooth the transition from side to top along each course. Redistribute
    # the lift across the crown, keeping the centres fixed and the lower
    # half of the sleeve unchanged.
    idx=np.arange(raw.shape[2])/raw.shape[2]
    centre=np.clip(1.-np.abs(2*idx-1.),0.,1.)[None,None,:]
    weight=smooth((centre-.41)/.21)*smooth((height+.48)/.29)
    power=(.95 if raw.shape[2]>16 else .34)
    goal=raw[...,2].copy()
    for _ in range(6):
        d=.5*(np.roll(goal,1,axis=2)+np.roll(goal,-1,axis=2))-goal
        goal+=.48*weight*d
    delta=goal-raw[...,2]
    amount=smooth((crest-.0055)/.015)[:,:,None]
    delta*=(amount*np.array([power,.67*power,.38*power,.16*power])[None,:,None])
    space=smooth((centre-.61)/.22)*smooth((height+.55)/.26)*smooth((gap[...,0]-.009)/.014)
    space+=2.8*smooth((.642-centre)/.15)*smooth((height+.824)/.174)*smooth((gap[...,0]-.014)/.022)
    share=space/space.sum(2,keepdims=True).clip(.00001)
    dz=(delta-share*delta.sum(2,keepdims=True))*(space.sum(2,keepdims=True)>.2)
    room=np.maximum(.006,dz+.001)
    press(q,dz,room,crest)
    raw[...,2]+=dz

from joint_space import Dressing,garment_period
from response import outfit
from drape import coordinates
def strap_clearance(points,src):
    # On the two stage coats, let the leather rest on the original
    # panel at the back of the left shoulder. Fade out the protection
    # towards the outside of the arm, and over the following courses.
    n=points.shape[2]
    assert n==24
    arc=np.abs((np.arange(n)-5.5+n*.5)%n-n*.5)
    clear=smooth((arc-1.05)/3.55)
    protect=(1.-clear)[None,None,:,None]*np.array([1.,1.,.56,.19])[None,:,None,None]
    share=smooth((arc-1.85)/3.1)
    share=share[None,None,:,None]/share.sum()
    loss=(points-src)[:,1:5]*protect
    points[:,1:5]+=share*loss.sum(2,keepdims=True)-loss

def fit(o):
    if not o.get('Performance seed') or o.get("Shoulder relief"):return 0
    z,arms=outfit(o)
    if arms[0].vest:return 0
    sel=np.stack([np.vstack([a.seam[None],a.cap[:7]])for a in arms])
    ix=np.unique(sel.ravel())
    me=o.data
    scale=o['Height m']/1.78
    storage=[me.vertices]+[k.data for k in me.shape_keys.key_blocks]
    raw=np.stack([coordinates(k) for k in storage])
    posed=raw[:,ix].copy()
    if o.get('Rig'):
        d=Dressing(o,ix)
        mats=[]
        for j,v in enumerate(posed):
            m=d.blend(d.skin(1+(max(0,j-1)%(len(storage)-2))*garment_period(o)/(len(storage)-2)))[d.map]
            v[:]=np.einsum('nij,nj->ni',m[:,:3,:3],v)+m[:,:3,3]
            mats.append(m)
    dv=np.zeros_like(posed,dtype=float);active=""
    for tag,side in zip("RL",sel):
        pick=np.searchsorted(ix,side)
        points=posed[:,pick].astype(float)/scale
        src=points.copy()
        shape(points)
        if tag=="L" and np.any(z=="Harness"):strap_clearance(points,src)
        if np.max(abs(points-src))<=.000003:continue
        assert np.max(abs(points[:,1:5].mean(2)-src[:,1:5].mean(2)))<.000001
        active+=tag
        dv[:,pick]=(points-src)*scale
    if not active:return 0
    if o.get('Rig'):
        for j,m in enumerate(mats):dv[j]=np.einsum('nij,nj->ni',np.linalg.inv(m[:,:3,:3]),dv[j])
    raw[:,ix]+=dv
    for x,q in zip(storage,raw):x.foreach_set('co',q.ravel())
    me.update()
    o['Shoulder relief']=active
    return len(active)
def finish(s):
    total=sum(fit(o) for o in s.objects)
    print('Rounded sleeve heads',total,flush=True)
    return total
