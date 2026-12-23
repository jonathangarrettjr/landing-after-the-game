"""Hand contact and webbing corrections. Coordinates in local millimetres."""
from functools import lru_cache
import numpy as np
from paper_cup import unit,smooth,knuckle,bend_fingers
from fan_hands import network,ROOT,topology

def phone_frame(p,tag):
    x=unit(p[...,1,:]-p[...,0,:]);y=unit(p[...,2,:]-p[...,1,:]);z=unit(p[...,4,:]-p[...,0,:])
    s=-1. if tag=='R' else 1.
    return p[...,:8,:].mean(-2), np.stack([s*x,y,z],-2)

def flat(key):
    b=knuckle[key+'joints'].astype(float)*1000
    lens=np.linalg.norm(np.diff(b,axis=1),axis=-1)
    for i in range(1,5):
        direction=np.array([(2.46-i)*.027,0,1.])
        # Individual length differences are retained.
        b[i,1:]=b[i,:1]+np.cumsum(lens[i])[:,None]*unit(direction)
    b[0,1:]=[[45.,23.,47.],[51.,43.,70.],[52.,61.,94.]]
    return bend_fingers(key,b*.001,1.).astype(float)*1000.
def blend(q,amount,passes):
    near=network()
    for i in range(passes):q=q+(q[near].mean(1)-q)*amount[:,None]
    return q
def weights(key):
    return knuckle[key+'bind'][:,:60].reshape(-1,5,3,4)[:,:,:,2:].sum((2,3))
@lru_cache(None)
def phone_hand(key):
    # One local frame for each handset, millimetres.
    P=flat(key)
    bind=weights(key)
    x,y,z=P.T
    t=bind[:,0]
    w=smooth((z-23.)/57.)
    depth=y-(4.+8.*w)
    # Roll the palm and the four fingers around the case in one continuous
    # coordinate system. Suppress the wrap at the opposing thumb.
    turn=.215
    from math import sin,cos
    high=x*cos(turn)+z*sin(turn)-38.
    along=z*cos(turn)-x*sin(turn)
    run=along*.937
    depth-=w*(bind[:,1:5]@np.array([3.2,-2.,-4.,-1.7]))
    dy=-69.+run
    r=23.-np.clip(depth*.851,-25.,17.)
    theta=np.clip((dy-8.)/23.,0.,np.pi/2)
    x1=-39.-np.cos(theta)*r+np.maximum(0.,dy-8.-23.*np.pi/2)
    y1=8.+np.sin(theta)*r+np.minimum(0.,dy-8.)
    y1-=11.*smooth((x1+41.)/51.)
    # The thumb reaches the near side of the display.
    depth_t=y
    thumb=np.column_stack([-59.+depth_t,-69.+z*.947-x*.33,high])
    thumb[:,1]-=26.*smooth((thumb[:,1]+28.)/44.)
    thumb[:,2]-=2.0*smooth((y-29.)/21.)
    thumb[:,0]+=1.8*smooth((y-24.)/34.)
    middle=np.column_stack([x1,y1,high])
    on=smooth((x-17.)/20.)*smooth((y-6.)/18.)*smooth((109.-z)/19.)
    mix=np.maximum(t,on)
    q=middle+mix[:,None]*(thumb-middle)
    # The lower heel is blended into the original rig below.
    q=blend(q,.463*smooth((z-21.)/24.)*smooth((152.-z)/33.),13)
    V=q[topology()[0]]
    g=unit(np.cross(V[:,2]-V[:,0],V[:,3]-V[:,1]))
    U=np.zeros_like(q)
    for k in range(4):np.add.at(U,topology()[0][:,k],g)
    for k in range(4):U=U[network()].mean(1)
    q+=unit(U)*(2.1*t*smooth((67.-y)/14.))[:,None]
    # Preserve rounded webbing and set each distal pad against the back.
    # The thumb hovers over the glass, leaving room for the raised bezel.
    gel=smooth((q[:,0]+49.)/28.)
    side=1.-smooth((q[:,1]-6.)/6.)
    pinch=np.maximum(q[:,0]+39.33,0.)*smooth((q[:,1]+23.)/12.)*side*smooth((-q[:,0]-24.)/10.)
    q[:,0]-=pinch
    top=smooth((z-93.)/38.)*smooth((q[:,1]-6.)/10.)*gel
    for j in range(1,5):
        grip=top*smooth((bind[:,j]-.04)/.81)
        ix=grip>.35
        offset=np.min((q[ix,1]-9.074)/grip[ix])
        q[:,1]-=grip*offset
    near=smooth((t-.024)/.833)*smooth((y-27.)/32.)
    pull=np.min((-q[near>.4,1]-14.87)/near[near>.4])
    q[:,1]+=pull*near
    return q
@lru_cache(None)
def adjacent():
    with np.load(ROOT/'assets/portraits/grip.npz') as z:
        faces=z['faces'].astype(int)
    a=[set() for i in range(2021)]
    for q,r in zip(faces.ravel(),np.roll(faces,-1,1).ravel()):
        a[q].add(r);a[r].add(q)
    return np.array([sorted(u)+[k]*(9-len(u)) for k,u in enumerate(a)])
def fair(Q,key):
    rest=knuckle[key+'rest'][:,2]*1000
    w=smooth((rest+37.)/25.)*smooth((47.-rest)/21.)
    w*=np.where(rest<.0,1.,.79)
    nbr=adjacent()
    ix=np.where(w>.0)[0]
    L=nbr[ix]
    for i in range(36):
        Q[ix]+=.744*w[ix,None]*(Q[L].mean(1)-Q[ix])
    return Q

def in_palm(Q,key,flex=0.):
    r=knuckle[key+'rest'][372:,2]*1000.
    src=phone_hand(key)
    x=Q[372:2021].copy()
    w=smooth((r+.6)/34.)
    x+=w[:,None]*(src-x)
    # Retain a small independent thumb movement above the record control.
    mask=smooth((weights(key)[:,0]-.05)/.84)*smooth((knuckle[key+'rest'][372:,2]*1000.-54.)/29.)
    x[:,2]+=mask*flex
    Q[372:2021]=x
    return fair(Q,key)

from sidefit import regions
from drape import coordinates
from joint_space import Dressing

def retarget(o,use,keep,operation):
    me=o.data
    storage=[me.vertices]+[k.data for k in me.shape_keys.key_blocks]
    scale=1000./(o['Height m']/1.78)
    if o.get('Rig'):
        old=[coordinates(s) for s in storage]
        def post(p,f,bind):
            loc=p[use]*scale
            operation(loc,f)
            p[use]=loc/scale
            return {}
        Dressing(o,use).retarget(post,())
        for store,u in zip(storage,old):
            u[keep]=coordinates(store)[keep]
            store.foreach_set('co',u.ravel())
    else:
        keys=storage[1:-1];first=None
        for i,k in enumerate(keys):
            f=1.+o['Performance period']*i/len(keys)
            x=coordinates(k);p=x[use].astype(float)*scale
            operation(p,f)
            x[keep]=(p/scale)[np.searchsorted(use,keep)]
            k.foreach_set('co',x.ravel())
            if i==0:first=x
        for k in (storage[0],storage[-1]):k.foreach_set('co',first.ravel())
    me.update()
def device(o):
    z=regions(o)
    M=o.data
    glass=next(k for k,m in enumerate(M.materials) if m.name.startswith('Handset  |  Recording' if o.get('Screen grip') else 'Phone glow'))
    ix=min(min(p.vertices) for p in M.polygons if p.material_index==glass)
    touch=np.arange(ix-8,ix+8)
    side=z[ix][-1]
    f=np.flatnonzero(z=='Fingers.'+side)
    assert len(f)==1649
    arm=f[0]-372+np.arange(2021)
    key='m' if any(' m' in m.name for m in M.materials if m.name.startswith('Arm ')) else 'f'
    return side,arm,touch,key

def phone(o):
    if o.get('Role')!='phone' or o.get('Screen grip') or not o.get('Performance seed'):return
    side,arm,glass,key=device(o)
    ids=np.union1d(arm,glass)
    ha=np.searchsorted(ids,arm);inset=np.searchsorted(ids,glass)
    keep=arm[knuckle[key+'rest'][:,2]>-.093]
    def pose(p,f):
        C,B=phone_frame(p[inset],side)
        q=(p[ha]-C)@B.T
        flex=2.4*np.sin(2.*np.pi*(f-1.)/o['Performance period']+.65*int(o['Performance seed']))
        q=in_palm(q,key,flex)
        p[ha]=q@B+C
    retarget(o,ids,keep,pose)
    import viewfinder
    viewfinder.finish(o,glass,side,phone_frame)
    o['Screen grip']='Rolled over the case, four supporting pads'
    return True

def pads(points,key,role):
    # Soften the shallow demarcation where two phalanges share a web.
    q=points.copy()
    X=knuckle[key+'rest'][372:]*1e3
    x,y,z=X.T
    k=network()
    if role=='clap':
        # The thumb is held alongside the hand. The thenar pad has to
        # flatten a little as the hands come together.
        w=smooth((x-7.)/17.)*smooth((z-23.)/18.)*smooth((110.-z)/18.)
        a,b=rigid(q,key)
        t=knuckle[key+'bind'][:,:12].reshape(-1,3,4)[:,:,2:].sum(2)
        q[372:]+=(t@np.array([.44,1.0,.61]))[:,None]*(a[0]*9.+a[1]*6.-a[2]*3.)
        w*=smooth((61.-x)/17.)*smooth((52.-y)/21.)
        gain=.68
        passes=44
    else:
        w=smooth((z-74.)/18.)*smooth((142.-z)/25.)*smooth((x+4.)/17.)*smooth((48.-x)/17.)
        gain=.66
        passes=15
    keep=w>.000001
    L=k[keep]
    a=gain*w[keep,None]
    h=q[372:]
    for i in range(passes):h[keep]+=a*(h[L].mean(1)-h[keep])
    return q
@lru_cache(None)
def aligner(key):
    P=knuckle[key+'rest'].astype(float)*1000.
    w=weights(key)
    zone=(P[372:,2]>31.)&(P[372:,2]<64.)&(w.sum(1)<.001)
    a=P[372:][zone]
    return P,np.where(zone)[0]+372,np.linalg.pinv(np.column_stack([a,np.ones(len(a))]))
def rigid(q,key):
    # Palm plane in the original hand basis, before articulation.
    pts,sel,inv=aligner(key)
    x=inv@q[sel]
    return x[:3],x[3]

def ridge(points,key,roll):
    # Refill the tissue over the little finger after relaxing its roots.
    Q=points[372:].copy()
    f=topology()[0]
    v=Q[f];net=network()
    N=unit(np.cross(v[:,2]-v[:,0],v[:,3]-v[:,1]))
    N*=np.sign(np.linalg.det(roll))
    n=np.zeros_like(Q)
    for i in range(4):np.add.at(n,f[:,i],N)
    x,y,z=(knuckle[key+'rest'][372:]*1000.).T
    t=weights(key)
    w=(1.95*t[:,4]+.43*t[:,3])*smooth((z-76.)/17.)*smooth((143.-z)/20.)
    for j in range(4):
        n=n[net].mean(1)
        w=w[net].mean(1)
    Q+=unit(n)*w[:,None]
    points[372:]=Q
    return points
def chords(p,key,role):
    # U along the neck, V across the strings, T out from the board.
    from fingerboard import instrument as fingerboard
    zero,frame,L=fingerboard(role,False)
    h=(p[372:]-zero*1000.)@frame.T
    bind=knuckle[key+'bind'][:,:60].reshape(-1,5,3,4)[:,:,:,2:]
    a=bind.sum((2,3))
    off=h[bind[:,2,0,0]>.48,0].mean()
    h[:,0]-=off
    pose=knuckle[key+'joints'].astype(float)*1e3
    ax=np.array([[1.,0.,0.],[0.,.6131,-.79],[0.,.79,.6131]])
    S=1.031 if key=='m' else 1.014
    origin=np.array([-12.54 if key=='m' else -13.34,-108.6,-19.])
    for j,(u,v,t) in enumerate([(23.62,-42.,33.),(.5,-43.,33.),(-22.3,-44.,33.),(-43.5,-44.,33.)],1):
        tip=bind[:,j,2,1]>.45
        # Use the original four independently animated track positions.
        span=np.clip(h[tip,1].mean()*.834+1.57,-10.,15.4)
        ht=h[tip,2].min()
        l=(21.3,23.,21.,16.8)[j-1]
        angle=np.radians(-83.+(span-4.)*1.29)
        a3=np.array([u-1.8,span,ht+1.89])
        a2=a3-np.array([-.75,l*np.cos(angle),l*np.sin(angle)])
        a0=np.array([u,v,t])
        q=a2[1:]-a0[1:]
        d=np.linalg.norm(q)
        l1,l2=[(31.,23.),(34.,25.5),(32.,24.),(28.,20.)][j-1]
        total=max(d+2.12,l1+l2)
        l1*=total/(l1+l2);l2=total-l1
        dep=.5*(d+(l1*l1-l2*l2)/d)
        a1=a0.copy()
        a1[1:]+=q*dep/d+np.array([-q[1],q[0]])*np.sqrt(max(.0,l1*l1-dep*dep))/d
        a1[0]-=.212
        pose[j]=(np.stack([a0,a1,a2,a3])-origin)@ax.T
    mesh=bend_fingers(key,pose*.001,S)*1000.@ax+origin
    w=a[:,1:].sum(1)
    h=h+(mesh-h)*smooth((w-.05)/.805)[:,None]
    for j in range(1,5):
        mask=a[:,j]*smooth((knuckle[key+'rest'][372:,2]*1000.-100.)/38.)
        tip=bind[:,j,2,1]>.45
        raw=((p[372:][tip]-zero*1000.)@frame.T)[:,2].min()
        move=(raw-h[tip,2].min())
        h[:,2]+=move*mask
    h[:,0]+=off
    p[372:]=h@frame+zero*1000.
    return p
def instrument(points,key,role,side):
    p=points.copy()
    b=knuckle[key+'rest'].astype(float)*1000.
    x,y,z=b.T
    a,b0=rigid(points,key)
    w=weights(key)
    if role in ('guitar','bass') and side=='L':
        p=chords(p,key,role)
    if role=='guitar' and side=='R':
        u=smooth((z[372:]-90.)/45.)
        # Give the pick and index their own space.
        drive=np.array([0.,0.,-10.4,-8.3,-13.7])
        p[372:]+=(u*(w@drive))[:,None]*a[0]
    if role=='bass' and side=='R':
        local=(p[372:]-b0)@np.linalg.inv(a)
        bnd=knuckle[key+'bind'][:,23]>.45
        ht=local[bnd,1].mean()
        y=np.clip(ht-43.,-14.,4.)
        pose=knuckle[key+'joints'].astype(float)*1000.
        pose[0]=[[28.,12.,32.],[47.,22.,53.],[44.,31.,81.],[34.5,36.,104.]]
        pose[1]=[[33.,3.,96.],[28.5,7.+.424*y,121.],[26.7,26.+.712*y,133.],[24.5,46.8+y,140.]]
        v=local[knuckle[key+'bind'][:,35]>.45,1].mean()
        g=np.clip(v-42.,-14.,4.)
        pose[2]=[[10.,2.,92.],[6.,6.2+.327*g,119.],[4.8,24.+.648*g,127.],[5.8,45.1+g,128.]]
        fix=bend_fingers(key,pose*.001,1.)*1000.@a+b0
        p[372:]+=smooth((w[:,0]+w[:,1]+w[:,2]-.05)/.79)[:,None]*(fix-p[372:])
    if role=='drums':
        # The thumb comes up alongside the fulcrum.
        u=smooth((z[372:]-125.)/32.)
        v=smooth((z[372:]-41.)/33.)
        rot=.752
        si,co=np.sin(rot),np.cos(rot)
        p[372:]+=((v*w[:,0]*15.6)-(u*w[:,1]*.57))[:,None]*(co*a[0]+si*a[2])
    if side=='R' and role in ('bass','guitar'):
        # Roll the middle thumb joint towards the pick.
        wsp=knuckle[key+'bind'][:,:12].reshape(-1,3,4)[:,:,2:].sum(2)
        p[372:]+=(wsp@np.array([.6,.92,.087]))[:,None]*(a[0]*6.+a[1]*7.8-a[2]*2.)
    sidepad=smooth((21.-x)/35.)*smooth((z+51.)/31.)*smooth((47.-z)/26.)
    r=smooth((z-19.)/22.)*smooth((104.-z)/18.)
    palm=smooth((x-10.)/18.)*r
    palm*=smooth((60.-x)/18.)*smooth((51.-y)/20.)
    between=smooth((z-68.)/20.)*smooth((134.-z)/24.)
    hand=between*smooth((x+4.)/19.)*smooth((46.-x)/19.) if role not in ("guitar","bass","drums") else between
    near=adjacent()
    def relax(amount,passes):
        ix=amount>.0001
        N=near[ix]
        strength=.719*amount[ix,None]
        for i in range(passes):
            p[ix]+=strength*(p[N].mean(1)-p[ix])
    hand*=smooth((53.-x)/12.)
    relax(palm,45 if side=="L" and role in ("guitar","bass") else 23 if role!="keys" else 12)
    relax(hand,14 if role!='drums' else 47)
    if role in ('bass','guitar') and side=='L':relax(sidepad,18)
    if role!='keys':
        ridge(p,key,a)
        relax(hand*smooth((-x-11.)/17.),12 if role=='drums' else 5)

    if role in ('guitar','bass') and side=='L':
        from fingerboard import instrument as neck
        org,frame,L=neck(role,False)
        u,v,t=((p-org*1000.)@frame.T).T
        under=smooth((t+7.)/21.)*smooth((44.-t)/15.)*smooth((-v-3.)/15.)*smooth((v+62.)/20.)
        p-=(2.59*under)[:,None]*frame[1]
    return p

def fixband(o):
    if not o.name.startswith('Live ') or o.get('Role')=='vocal' or o.get('Hand positions'):return
    z=regions(o);role=o['Role'];key='f' if role=='bass' else 'm'
    assert role in ('guitar','keys','drums','bass')
    for tag in 'LR':
        finger=np.flatnonzero(z=='Fingers.'+tag)
        assert len(finger)==1649+6*int(role=='guitar' and tag=='R')
        arm=finger[0]-372+np.arange(2021)
        def apply(p,f):
            p[:]=instrument(p,key,role,tag)
        retarget(o,arm,arm[knuckle[key+'rest'][:,2]>-.055],apply)
    if role in ('keys','guitar'):gaps(o)
    o['Hand positions']='Contact at the strings, keys or sticks'
    return 2

def dancing(o):
    if not o.name.startswith('Fan ') or o.get('Hand positions'):return
    role=o['Role']
    if role=='phone':
        if phone(o):return 1
    if role not in ('dance','cheer','clap'):return
    key='m' if any('Arm • m' in m.name for m in o.data.materials) else 'f'
    z=regions(o);count=0
    for tag in 'LR':
        finger=np.flatnonzero(z=='Fingers.'+tag)
        if len(finger)<1000:continue
        assert len(finger)==1649
        arm=finger[0]-372+np.arange(2021)
        def apply(p,f):p[:]=pads(p,key,role)
        retarget(o,arm,finger,apply)
        count+=1
    if count:o['Hand positions']='Web and joint contour'
    return count

def finish(scene):
    out={}
    for o in scene.objects:
        if not o.get('Performance seed'):continue
        n=fixband(o) or dancing(o)
        if n:out[o.name]=n
    print('Contact fits',len(out),sum(out.values()),flush=True)
    return out

def clearance(points,key,role,side):
    if role=='keys' or (role=='guitar' and side=='L'):
        # Release the two neighbouring proximal joints. Keep the tips
        # over their original keys and strings.
        a,_=rigid(points,key)
        t=knuckle[key+'rest'][372:,2]*1e3
        w=weights(key)
        metacarpal=smooth((t-92.)/24.)*smooth((162.-t)/20.)
        space=metacarpal*(1.62*w[:,1]-.71*w[:,2])
        points[372:]+=space[:,None]*unit(a[0])
def gaps(o):
    role=o['Role']
    if role not in ('keys','guitar') or o.get('Finger space'):return
    z=regions(o)
    for tag in ('LR' if role=='keys' else 'L'):
        ids=np.flatnonzero(z=='Fingers.'+tag)
        arm=ids[0]-372+np.arange(2021)
        keep=arm[knuckle['mrest'][:,2]>.088]
        def move(p,f):clearance(p,'m',role,tag)
        retarget(o,arm,keep,move)
    o['Finger space']='Correction after the tendon displacement'

# Recover the heel of the palm in the final, fitted pose. Positions
# within the case frame are in mm at the costume reference height.
@lru_cache(None)
def heel_form(key):
    z=knuckle[key+'rest'][:,2].astype(float)*1000.
    # Restrict the field to a few rows either side of the wrist.
    with np.load(ROOT/'assets/portraits/grip.npz') as mesh:
        F=mesh['faces'].astype(int)
    faces=F[(z[F].min(1)<98.) & (z[F].max(1)>-81.)]
    at,ref=np.unique(faces,return_inverse=True)
    ref=ref.reshape((-1,4))
    rel=[set() for k in at]
    for u,v in zip(ref.ravel(),np.roll(ref,-1,axis=1).ravel()):
        rel[u].add(v);rel[v].add(u)
    cap=max(len(a) for a in rel)
    nbr=np.array([sorted(a)+[n]*(cap-len(a)) for n,a in enumerate(rel)])
    return z[at],at,ref,nbr

def ease(x):
    u=np.clip(x,0.,1.)
    return u*u*(3.-2.*u)

def root_pad(q,key,cuff=False):
    z,ix,f,nbr=heel_form(key)
    X=q[ix]
    x=X[f]
    raw=unit(np.cross(x[:,2]-x[:,0],x[:,3]-x[:,1]))
    normals=np.zeros_like(X)
    for j in range(4):np.add.at(normals,f[:,j],raw)
    normals=unit(normals)
    for j in range(4):normals=unit(normals[nbr].mean(1))
    root=np.abs(z)<11.
    origin=X[root].mean(0)
    if ((X-origin)*normals)[root].sum()<0.:normals*=-1.
    # Estimate how much tissue remains after fitting the fingers around
    # the case. Heavy sleeves conceal one side of the opening.
    ref=np.mean(((X-origin)*normals).sum(1)[root])
    gain=np.clip((19.55 if key=='m' else 18.82)-ref,1.5,5.88)
    start=-33. if cuff else -27.
    T=ease((z-start)/(-start+3.))
    end=ease((48.-z)/26.)
    w=T*end*(gain+(3.61-gain)*ease((z-4.)/19.))
    dist=np.linalg.norm(np.maximum(np.abs(X)-[39.,9.,74.5],0.),axis=1)
    w*=ease((dist-.1)/7.)
    # In deep flexion, neighbouring rows on the inside of the wrist
    # move together. Measure their separation in the posed surface.
    sel=np.flatnonzero(w>0)
    near=np.flatnonzero((z>-59.) & (z<71.))
    D=X[sel];B=X[near]
    r2=(D*D).sum(1)[:,None]+(B*B).sum(1)[None,:]-2.*D@B.T
    kernel=np.exp(-r2/205.)
    normals[sel]=unit(kernel@normals[near])
    result=q.copy()
    result[ix]=X+w[:,None]*normals
    return result

def fit_phone_wrist(o):
    if o.get('Role')!='phone' or not o.get('Performance seed') or o.get('Palm heel'):return 0
    assert o.get('Screen grip')
    from sleeve_fit import anatomy
    tag,arm,phone,key=device(o)
    cuff=next(a['cut']=='long' for a in anatomy(o) if a['tag']==tag)
    ids=np.union1d(arm,phone)
    a=np.searchsorted(ids,arm)
    b=np.searchsorted(ids,phone)
    z=knuckle[key+'rest'][:,2]*1000.
    sel=(z>(-33. if cuff else -27.))&(z<48.)
    keep=arm[sel]
    def pose(p,f):
        c,frame=phone_frame(p[b],tag)
        q=(p[a]-c)@frame.T
        heel=root_pad(q,key,cuff)
        p[a[sel]]+=(heel[sel]-q[sel])@frame
    retarget(o,ids,keep,pose)
    o['Palm heel']='Fitted to the turn of the wrist under the phone'
    return len(keep)

def finish_phones(scene):
    done={o.name:n for o in scene.objects if (n:=fit_phone_wrist(o))}
    print('Phone wrists',len(done),sum(done.values()),flush=True)
    return done

def cuff_opening(q,key):
    # The buried end of a long sleeve includes a hidden taper. Continue
    # the wrist profile down to the point where the fabric covers it.
    z,ix,f,nbr=heel_form(key)
    X=q[ix]
    V=X[f]
    n=unit(np.cross(V[:,2]-V[:,0],V[:,3]-V[:,1]))
    g=np.zeros_like(X)
    for j in range(4):np.add.at(g,f[:,j],n)
    g=unit(g)
    for j in range(3):g=unit(g[nbr].mean(1))
    near=(z<-9.)&(z>-25.)
    far=(z<-54.)&(z>-74.)
    axis=unit(X[near].mean(0)-X[far].mean(0))
    d=unit(g-(g@axis)[:,None]*axis)
    if ((X[near]-X[near].mean(0))*d[near]).sum()<0.:d*=-1.
    gain=(3.55 if key=='m' else 5.54)
    height=np.clip((-z-23.)/25.,0.,1.)
    amount=ease((z+75.)/24.)*ease((-z+4.)/30.)*(gain+3.12*height*height)
    result=q.copy()
    result[ix]=X+amount[:,None]*d
    return result

def covered_wrist(o):
    if not o.get('Palm heel') or o.get('Covered wrist'):return 0
    from sleeve_fit import anatomy
    tag,arm,case,key=device(o)
    if not any(a['tag']==tag and a['cut']=='long'for a in anatomy(o)):return 0
    z=knuckle[key+'rest'][:,2].astype(float)*1000.
    sel=(z>-75.)&(z<4.)
    def pose(p,f):p[:]=cuff_opening(p,key)
    retarget(o,arm,arm[sel],pose)
    o['Covered wrist']='Continuous contour through the opening'
    return int(sel.sum())

def cuffs(scene):
    ready={o.name:n for o in scene.objects if (n:=covered_wrist(o))}
    print('Covered wrists',len(ready),sum(ready.values()),flush=True)
    return ready
