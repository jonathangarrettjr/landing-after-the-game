"""Lay the stage hair from the part to the nape, in the coordinates of
each animated head. Dimensions in millimetres. Preserve the original
head turns, the shoulder motion, and the animated meshes and key times."""
import numpy as np
from math import pi,tau
from sidefit import regions
from drape import smooth,unit,coordinates

def frame(o):
    head=o.parent.data.bones['Head']
    u=np.asarray(head.tail_local-head.head_local)
    z=unit(u)
    x=np.asarray(head.matrix_local)[:3,0]
    y=np.cross(z,x)
    origin=np.asarray(head.head_local)+24./187.*u
    axes=np.stack([x,y,z])
    size=np.array([o['Head width factor'],1.,o['Head height factor']])*o['Height m']/1780.
    return origin,axes,size

def guides(o,ids):
    long=o['Role']=='vocal'
    tip=42160 if long else 24912
    cap=ids[:1680].reshape(20,84)
    crest=ids[1680:tip].reshape(-1,11,2)
    back=ids[tip:tip+924].reshape(11,84)
    k=tip+924
    locks=[]
    ribbons=[]
    owners=[]
    for i in range(107):
        locks.append(ids[k:k+98].reshape(14,7))
        k+=98
        count=9 if np.sin(.55-(pi+1.1)*i/106.)>.012 else 4
        ribbons.extend(ids[k:k+28*count].reshape(count,14,2))
        owners.extend([i]*count)
        k+=28*count
    assert len(ids)-k==19536 and ids[tip+924]==o['Comb start']
    return cap,crest,back,np.stack(locks),np.stack(ribbons),np.array(owners)

def sweep(o):
    m=o.data
    long=o['Role']=='vocal'
    ids=np.flatnonzero(regions(o)=='Hair')
    cap,crest,fall,bundles,ribbons,owners=guides(o,ids)
    O,A,size=frame(o)
    def read(p):return (p-O)@A.T/size
    def place(p):return O+(p*size)@A
    p=coordinates(m.vertices)
    basis=read(p)
    crown=basis[cap]
    # The first half of each guide follows a geodesic on the actor's scalp.
    # Sample its changing contour, including the slightly uneven part.
    def upper(az,latitude):
        a=(az/tau*84.)%84.
        i=a.astype(int)%84
        q=(a-np.floor(a))[...,None]
        c=crown[:,i]+q*(crown[:,(i+1)%84]-crown[:,i])
        radius=np.linalg.norm((c-[0,-3,90])[...,:2],axis=-1)
        arc=np.arctan2(c[...,2]-90.,radius)
        r=(np.sum(arc<=latitude,axis=0)-1).clip(0,18)
        x,y=np.indices(r.shape)
        z=(latitude-arc[r,x,y])/np.maximum(.005,arc[r+1,x,y]-arc[r,x,y])
        z=z.clip(0.,1.)[...,None]
        return c[r,x,y]*(1.-z)+c[r+1,x,y]*z

    def path(i,t,salt,layer,plush=1.):
        v,j=np.broadcast_arrays(t,i)
        rng=i+salt
        # Angle over both temples and the nape.
        border=.578 if long else .643
        theta=border-(pi+2*border)*j/106.
        X=np.cos(theta)
        front=smooth((np.sin(theta)+.17)/.729)
        offset=(.91*np.sin(rng*3.714)+.37*np.sin(1.411*rng+2.))
        part=.165*np.cos(2.1*theta)+.016*np.sin(14.*theta+1.2)
        ends=(-169. if long else -41.)+(13. if long else 4.7)*np.cos(theta*1.87)
        ends+=3.86*np.sin(5.16*theta)+3.1*np.cos(.67+theta*3.1)+2.68*offset
        ends+=front*((19. if long else 9.)+4.*X+3.2*np.sin(3.171*rng))
        root=1.26+part+.129*offset
        span=root*104.+90.-ends
        ang=root-v*span/104.
        lat=np.maximum(0.,ang)
        down=np.minimum(0.,ang)*104.
        H=90.+104.*np.sin(lat)+down
        low=smooth((144.-H)/64.)
        T=smooth((158.-H)/182.)
        swirl=(.047+.018*np.cos(4.*theta))*np.sin(7.7*v+2.1*theta+.191*salt)
        trace=theta+.031*np.sin(9.*v+theta*6.43+offset*.419)+swirl
        trace+=.125*np.cos(theta)*np.exp(-((v-.285)/.194)**2)
        trace+=.114*v*front*np.cos(theta)
        if long:trace+=.037*np.cos(17.*v+2.7*theta)*T
        # A wave is shared by the strands either side of its centre.
        ripple=2.15*np.sin(13.4*theta+v*5.)+1.462*np.sin(theta*25.06-4.71*v)+.977*np.cos(12.*v+salt+4.18*rng)
        ripple+=(8.36 if long else 3.19)*np.sin((19.2 if long else 10.47)*v+2.3*theta+.7)*T
        tuck=smooth((v-.731)/.285)
        rx=93.9+ripple-15.67*tuck
        ry=115.8+ripple-18.3*tuck
        d=np.stack([np.cos(trace)*rx,np.sin(trace)*ry-5.1-9.7*T,H],axis=-1)
        pt=upper(trace,lat)
        pt+=(3.6*np.sin(v*pi)+.59*ripple)[...,None]*unit(pt-[0,-3,90])
        pt=pt+(d-pt)*low[...,None]
        u=unit((pt-[0,-3,90])*np.array([1.,1.,.66])+np.stack((np.zeros_like(H),np.zeros_like(H),-.66*down),axis=-1))
        if long:
            # Round the ear and clear the rear seam of the concert jacket.
            turn=smooth((132.-H)/230.)
            sweep=tau*.5*j/106.
            curtain=np.stack([(104.+ripple-3.3*tuck)*np.cos(sweep)+7.7*np.cos(12.*v+2.14*theta),
                            -131.-17.4*np.sin(sweep)-ripple-1.8*smooth((9.-H)/122.),H],axis=-1)
            pt+=turn[...,None]*(curtain-pt)
            n=np.stack([np.cos(sweep),-1.25*np.sin(sweep),np.zeros_like(sweep)],axis=-1)
            u=unit(u+turn[...,None]*(n-u))
        else:
            pt[...,1]+=((21.3-6.7*front)*T+.6*np.sin(7.*theta)+2.*front*tuck)
            pt[...,2]+=(1.-front)*(-14.+3.6*np.sin(theta+1.58))*T+front*2.7*np.sin(7.*theta)
        lift=-6.8+(6.8+layer+.89*offset+1.27*ripple*.44)*smooth((v-.005)/.284)
        out=pt+u*(lift*plush)[...,None]
        return out,u

    # A dark, continuous underlayer is visible only between the locks.
    j=np.linspace(1.13,104.87,42)[:,None]
    u=np.linspace(.981,.057,11)[None,:]
    center,radial=path(j,u,.02,-.4)
    half=1.04+7.05*np.sin(pi*u)**.72
    shell=np.concatenate([center+(half[...,None]-3.3)*radial, (center-(half[...,None]+3.3)*radial)[::-1]],axis=0).transpose(1,0,2)
    # Individual locks taper, varying in diameter, direction and length.
    j=np.arange(107)[:,None]
    t=np.linspace(0.,1.,14)[None,:]
    drift=1.77*np.sin(1.586*j+.9)+.4*np.sin(j*2.734)+2.1*np.cos(2.467*j+6.*t)
    spread=4.47+(4.1+drift)*np.sin(t*pi)**.51
    mid,radial=path(j,t,.024,spread)
    tangent=unit(np.gradient(mid,axis=1))
    lateral=unit(np.cross(radial,tangent))
    normal=unit(np.cross(tangent,lateral))
    phi=np.arange(7)*tau/7.
    width=(.19+5.72*np.sin(pi*t)**.562)*(.83+.27*np.sin(3.91*j)**2)
    bank=1.72*lateral[:,:,None]*np.cos(phi)[None,None,:,None]+.82*normal[:,:,None]*np.sin(phi)[None,None,:,None]
    outer=mid[:,:,None]+bank*width[:,:,None,None]
    # Use the fine hair geometry already attached to each bundle. Fine
    # strands follow the same tangent and travel slightly beyond the tips.
    k=np.arange(len(owners))[:,None]
    f=2.399963*k+1.11*np.cos(k*1.289)+1.1*np.sin(t*6.031+.17*k)
    span=width[owners]*(1.1+.31*np.sin(7.*t+k))
    near=normal[owners];side=lateral[owners]
    wisp=mid[owners]+span[...,None]*(1.38*np.cos(f)[...,None]*side+.86*np.sin(f)[...,None]*near)
    wisp+=tangent[owners]*((1.09+4.2*np.cos(4.18*k))*t**4)[...,None]
    wing=(.046+.233*np.sin(pi*t)**.751)[...,None]*side
    pair=np.stack([wisp-wing,wisp+wing],axis=2)
    # Repurpose only the crown filaments on the back and sides. Fine hairs
    # around the face stay rooted on the actual actor's hairline.
    scalp=basis[crest].mean(2)
    chosen=crest[(scalp[:,0,1]<47.)&(np.arange(len(crest))%4!=0)]
    v=np.linspace(0.,1.,11)[None,:]
    j=np.arange(len(chosen))[:,None]
    course=((j*.6180339887+.284)%1.)*106.
    u=v*(.964+.046*np.sin(j*7.91))
    over=5.39+(7.63+3.67*np.cos(3.412*j+4.*v)+1.97*np.cos(6.03*v+j))*np.sin(pi*v)**.6
    flow,radial=path(course,u,.81,over)
    across=unit(np.cross(radial,np.gradient(flow,axis=1)))
    edge=(.061+.168*np.sin(pi*v)**.67)[...,None]*across
    fine=np.stack([flow-edge,flow+edge],axis=2)
    # The whole cut takes its pose from the existing armature and keys.
    shape=basis.copy()
    shape[fall]=shell
    shape[bundles]=outer
    shape[ribbons]=pair
    shape[chosen]=fine
    # Lift the fringe at the part. Keep the fine roots against the contour.
    use=ids
    P=shape[use]
    x,y,z=P.T
    side=1. if long else -1.
    root=np.exp(-((x+side*23.)/36.)**2)
    g=smooth((y-40.)/39.)*smooth((z-84.)/44.)*smooth((178.-z)/37.)
    height=g*(7.8+7.*root+1.84*np.cos(x/10.5))
    P[:,2]+=height
    P[:,1]-=height*.278
    P[:,0]+=g*side*(2.3+5.41*root)
    shape[use]=P
    turn=smooth((84.-shape[use,2])/(185. if long else 136.))
    x=shape[use,0]
    raw=shape[use].copy()
    et=np.clip(x/118.,-1.,1.)[:,None]
    line=basis[fall[0]]
    from joint_space import Dressing
    rig=Dressing(o,ids[:1])
    bones=list(rig.bones)
    count=len(m.shape_keys.key_blocks)-1
    saved=None
    for keyno,b in enumerate([m.vertices]+[key.data for key in m.shape_keys.key_blocks]):
        p=coordinates(b)
        move=read(p[fall[0]])-line
        d=.5*((1.+et)*move[0]+(1.-et)*move[42])
        d+=.27*(1.-et**2)*(move[63]-move.mean(0))
        bias=turn[:,None]*d*(.32 if long else .49)
        # The shorter hair swings with the pitch of the head. The lower
        # lengths on the singer slide over the jacket as the spine turns.
        pose_index=max(0,keyno-1)%count
        f=1.+pose_index*o['Performance period']/count
        mats=rig.skin(f)
        H=mats[bones.index('Head')]
        torso=mats[bones.index('Spine')]@np.asarray(o.parent.data.bones['Spine'].matrix_local)
        x=torso[:3,0].copy()
        if x[0]<0:x=-x
        x[2]=0.
        x=unit(x)
        Q=np.array([x,(-x[1],x[0],0.),(0.,0.,1.)])
        mix=A@H[:3,:3].T@Q.T
        v=smooth((35.-raw[:,2])/155.)
        R=raw+bias
        at=R@mix
        if long:
            u=smooth((89.-raw[:,2])/159.)
            flow=R.copy()
            flow[:,1]-=43.*v+7.*v**2
            flow[:,0]+=np.clip(mix[1,0]*-65.,-12.,12.)*v
            at+=u[:,None]*(flow-at)
        else:
            at[:,2]+=4.1*v
        p[use]=place(at@mix.T)
        if keyno==0:saved=p[use].copy()
        if not pose_index:p[use]=saved
        b.foreach_set('co',p.ravel())
    # Match the density and direction of the shader over the underlayer.
    slot=next(i for i,a in enumerate(m.materials) if ' / Cuticle ' in a.name)
    chart(m,fall,slot)
    o['Flow']='Stage cut • sweep from part into ends'
    m.update()

def chart(m,fall,slot):
    index=np.zeros((len(m.vertices),3))
    u=np.arange(fall.shape[1])[None,:]/fall.shape[1]
    v=np.arange(fall.shape[0])[:,None]/(fall.shape[0]-1)
    index[fall,0]=u
    index[fall,1]=v
    index[fall,2]=1
    loops=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',loops)
    n=np.empty(len(m.polygons),'i');m.polygons.foreach_get('loop_total',n)
    start=np.empty(len(n),'i');m.polygons.foreach_get('loop_start',start)
    pos=np.flatnonzero((n==4)&(index[loops[start],2]>0))
    ptr=start[pos,None]+np.arange(4)
    a,b,f=index[loops[ptr]].transpose(2,0,1)
    assert f.min()==1.
    a+=((np.ptp(a,axis=1)[:,None]>.6)&(a<.25))
    uv=np.empty((len(m.loops),2),'f')
    data=m.uv_layers['Tailoring'].data
    data.foreach_get('uv',uv.ravel())
    uv[ptr,0]=.06+.961*a+.0017*np.sin(b*8.01+a*17.5)+.0021*np.sin(a*39.2+b*7.14)
    uv[ptr,1]=b*.842
    data.foreach_set('uv',uv.ravel())
    lut=np.empty(len(n),'i')
    m.polygons.foreach_get('material_index',lut)
    lut[pos]=slot
    m.polygons.foreach_set('material_index',lut)

def finish(scene):
    dressed=[]
    for o in scene.objects:
        if o.get('Performance seed') and o['Role'] in ('bass','vocal') and not o.get('Flow'):
            sweep(o)
            dressed.append(o['Role'])
    print('Stage hair',dressed,flush=True)
    return dressed
