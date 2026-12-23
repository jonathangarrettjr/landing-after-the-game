"""Carry the open edge of a short-sleeved arm all the way into the lining."""
import numpy as np
from drape import coordinates, unit, smooth
from sidefit import regions, section
from deltoid import loops
from joint_space import Dressing

def plane(cap):
    origin=cap[-1].mean(0)
    radial=cap[-1]-origin
    axis=unit(np.cross(radial,np.roll(radial,1,axis=0)).sum(0))
    direction=cap[-3 if len(cap)>2 else 1].mean(0)-cap[0].mean(0)
    if direction@axis<0:axis=-axis
    return origin,axis,np.linalg.norm(radial,axis=1).min()

def sites(o):
    z=regions(o)
    _,sl=section(o.data,z=='Coat')
    rows=sl.shape[1]
    if rows>16:return
    v=coordinates(o.data.vertices)
    for i,tag in enumerate('RL'):
        hand=np.flatnonzero(z=='Fingers.'+tag)
        if len(hand)!=1649:continue
        cap=sl[i]
        if rows==12 and np.linalg.norm(np.diff(v[cap].mean(1),axis=0),axis=1).sum()>.36:continue
        if rows==2:
            if not o.get('Rig'):continue
            n=sl.shape[2]
            ids=np.flatnonzero(z=='Arm.'+tag)[:2*n]
            ranks=np.repeat(np.arange(2),n)
        else:
            rank=loops()[0][:372]
            ids=hand[0]-372+np.flatnonzero(rank<6)
            ranks=rank[rank<6]
        yield tag,cap,ids,ranks

def change(p,cap,ids,ranks,s,drink):
    c,axis,r=plane(p[cap])
    arm=p[ids]-c
    d=arm@axis
    h=d[ranks==0].max()
    # Keep even the lowest part of the skin boundary behind the opening.
    # Follow its motion with a soft onset before the safety margin.
    # Leave extra depth during the large turn of a lifted drink.
    margin=(.009 if len(cap)==2 else .0125 if drink else .0072)*s
    if h<-margin-.002*s:return 0.
    u=(h+margin)/(.002*s)
    shift=(u if u>1. else .25*(1.+u)**2)*.002*s
    amount=d+margin+.41*(h-d)
    smooth_min=np.minimum(.0045*s,shift*.36)
    depth=np.minimum(shift,.5*(amount+np.sqrt(amount*amount+4.*smooth_min*smooth_min)))
    weight=np.array([1.,.733,.46,.241,.084,.017])[ranks]
    displacement=weight*depth
    a=arm-displacement[:,None]*axis
    if len(cap)>2:
        v=a@axis
        radial=a-v[:,None]*axis
        length=np.linalg.norm(radial,axis=1)
        denom=np.maximum(.00001*s,length)
        excess=np.maximum(length-.793*r,0.)
        scale=smooth(shift/(.026*s))*smooth((.039*s-v)/(.029*s))
        a-=(scale*excess/denom)[:,None]*radial
        # Follow the inclination of the cloth above the opening. This
        # matters at the table, where a forward elbow turns the cuff.
        guide=p[cap[4]].mean(0)-c
        drift=guide-(guide@axis)*axis
        inward=np.clip((.006*s-v)/max(.024*s,-guide@axis),0.,.86)
        a+=drift*(.79*inward*smooth(shift/(.023*s)))[:,None]
    p[ids]=a+c
    return shift

def tailor(o):
    if o.get('Underlap'):return {}
    pairs=list(sites(o))
    if not pairs:return {}
    me=o.data
    scale=o['Height m']/1.78
    stats={}
    patches=[]
    v=[coordinates(k.data) for k in me.shape_keys.key_blocks]
    for tag,cap,ids,ranks in pairs:
        peak=-10.
        for p in v:
            c,axis,_=plane(p[cap].astype(float))
            peak=max(peak,((p[ids[ranks==0]]-c)@axis).max())
        if peak<(-.0145 if o.get('Role')=='drink' else -.009)*scale:continue
        patches.append((tag,cap,ids,ranks))
    if not patches:return {}
    def proceed(p,f,J):
        for tag,cap,ids,ranks in patches:
            d=change(p,cap,ids,ranks,scale,o.get('Role')=='drink')
            if d>0:stats[tag]=round(max(stats.get(tag,0.),float(d)*1000),4)
        return {}
    if o.get('Rig'):
        ix=np.unique(np.concatenate([np.r_[cap.ravel(),ids] for _,cap,ids,_ in patches]))
        backup=coordinates(me.vertices)
        keep=np.setdiff1d(np.arange(len(backup)),np.concatenate([vtx for _,_,vtx,_ in patches]))
        locked=[q[keep].copy() for q in [backup,*v]]
        Dressing(o,ix).retarget(proceed,())
        for a,old in zip([me.vertices]+[k.data for k in me.shape_keys.key_blocks],locked):
            p=coordinates(a)
            p[keep]=old
            a.foreach_set('co',p.ravel())
    else:
        for b in [me.vertices]+[k.data for k in me.shape_keys.key_blocks]:
            p=coordinates(b).astype(float)
            proceed(p,0,{})
            b.foreach_set('co',p.astype('f').ravel())
    if stats:o['Underlap']='The open upper arm extends inside the cuff'
    me.update()
    return stats

def finish(s):
    out={}
    for o in s.objects:
        if o.name.startswith('Fan ') and o.get('Performance seed') is not None:
            result=tailor(o)
            if result:out[o.name]=result
    print('Under the sleeves',len(out),'people',sum(map(len,out.values())),'arms',flush=True)
    return out

