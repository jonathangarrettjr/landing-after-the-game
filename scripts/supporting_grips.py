"""Reorient the supporting cast's raised cups in the hand. Keep the cup
trajectory, the shoulder, wrist accessories and both segment lengths.
The motion of the elbow is solved on the original shoulder-to-wrist arc.
The close rig is handled separately.
"""
import numpy as np
from functools import lru_cache
from pathlib import Path
from paper_cup import shaped,knuckle,unit,smooth
from math import atan2,acos,asin,cos,sin,hypot,degrees,sqrt
base=Path(__file__).resolve().parents[1]
@lru_cache(None)
def template(key):
    with np.load(base/'assets/portraits/grip.npz') as fp:
        v=fp[key+'l'].astype(float)
        u=fp[key+'u'].astype(float)
        weights=fp[key+'weights'].astype(float)[:,0]
    ix=np.where((u[:,2]>-.47)&(weights<.005))[0]
    a=np.column_stack([u[ix],np.ones(len(ix))])
    upper=np.linalg.pinv(a)
    # Use the straight section of the forearm away from the wrist and
    # elbow. Cancel the radius and ulna offsets before placing the pole.
    iy=np.flatnonzero((v[:,2]>.245)&(v[:,2]<.79)&(weights>.99))
    a0=v[iy,:3]
    lower=np.linalg.pinv(np.column_stack([a0[:,:2],(1.-a0[:,2])]))[2]
    rest=knuckle[key+'rest'].astype(float)*1000.
    palm=shaped(key,spacing=22.67 if key=='f' else 23.62,passes=3)
    return (ix,upper,iy,a0[:,2:3],lower,v,rest,palm)

def axis(g,d):
    rim=g[0].mean(0)
    z=g[-1].mean(0)-rim
    C=rim+z*(.38/1.018)
    x=unit(g[0,0]-rim)
    z=unit(z)
    R=unit(.94*d*x+.126*np.cross(z,x))
    U=d*np.cross(z,R)
    return C,np.array([R,U,z])

def jacket(q):
    return len(q)>=18 or (len(q)==12 and np.linalg.norm(np.diff(q.mean(1),axis=0),axis=1).sum()>360.)

def solve(ps,g,q,key,d,n,phase):
    ix,upper,iy,x0,lower,v,rest,palm=template(key)
    C,B=axis(g,d)
    R,U,z=B
    W=C+58.*R-83.*U
    S0=upper@ps[ix]
    E=lower@(ps[iy]-W*x0)
    S=S0[-1]-S0[-2]
    long=jacket(q)
    if long:S=q[0].mean(0)
    ex,ey,ez=(E-C)@B.T
    phi=atan2(ex,-ey)-asin(min(.97,58./hypot(ex,ey)))
    theta=np.clip(phi+.084,-.18,1.44)
    co,si=cos(theta),sin(theta)
    A=B.T@np.array([[co,-si,0.],[si,co,0.],[0.,0.,1.]])@B
    w=C+A@(W-C)
    L=np.linalg.norm(E-S)
    D=np.linalg.norm(W-E)
    reach=w-S
    dist=np.linalg.norm(reach)
    assert abs(L-D)<dist<L+D,(n,L,D,dist)
    h=(L*L+dist*dist-D*D)/(2.*dist)
    along=reach/dist
    k=.052+.703*smooth((theta-.197)/1.077)
    pole=(1-k)*unit(E-S-along*((E-S)@along))+k*unit(R-.15*U-.52*z)
    elbow=S+h*along+sqrt(max(0.,L*L-h*h))*unit(pole-along*(pole@along))
    return S,E,W,elbow,w,C,B,A

def indices(o):
    me=o.data
    match=[i for i,m in enumerate(me.materials) if '612C1C' in m.name]
    if not match:return
    flag=np.zeros(len(me.polygons),'i')
    me.polygons.foreach_get('material_index',flag)
    where=np.flatnonzero(np.isin(flag,match))
    if not where.size:return
    tip=np.array(me.polygons[int(where[-1])].vertices)
    assert len(tip) in (10,16)
    cup=tip.max()+1-11*len(tip)+np.arange(11*len(tip)).reshape(11,-1)
    natural=next((m.name for m in me.materials if m.name.startswith('Arm ')),None)
    key='m' if natural and ' m' in natural else 'f'
    from drape import Pattern
    cut=Pattern(o)
    d=1 if cut.z[tip[0]]=='Arm.R' else -1
    side='R' if d>0 else 'L'
    ix=np.where(cut.z=='Fingers.'+side)[0]
    assert len(ix)==1649
    j=ix[0]-372
    arm=j+np.arange(2021)
    gear=np.arange(j+2021,cup.min())
    sl=cut.sleeves[int(d<0)]
    b0=np.flatnonzero(cut.z=='Arm.'+side)[0]
    front=np.arange(b0,j)
    return cut,key,d,arm,gear,sl,front,cup


def deform(ps,ornaments,cloth,tape,cup,key,d,n,phase):
    from toast import turn
    from sidefit import knots
    ix,upper,iy,x0,lower,v,rest,palm=template(key)
    S,E,W,e,w,C,B,A=solve(ps,cup,cloth,key,d,n,phase)
    R,U,z=B
    up=turn(E-S,e-S)
    low=turn(W-E,w-e)
    D=np.linalg.norm(w-e)
    def upper_arm(q):return S+(q-S)@up.T
    def forearm(q):return e+(q-E)@low.T
    def around(q):return C+(q-C)@A.T
    rows=len(cloth)
    long=jacket(cloth)
    t=knots(rows,long)[:,None,None]
    pu=upper_arm(cloth)
    pf=forearm(cloth)
    a=smooth((t-.029)/.322)
    b=smooth((t-.763)/.515)
    cloth2=cloth+a*(pu-cloth)+b*(pf-pu)
    band=tape.copy()
    if len(tape):
        if long:band=forearm(tape)
        else:
            u=(tape-S)@unit(E-S)/np.linalg.norm(E-S)
            band=tape+smooth((u[:,None]-.029)/.322)*(upper_arm(tape)-tape)
    upper2=upper_arm(ps)
    fore=forearm(ps)
    u=v[:,2]
    w0=smooth((u+.236)/.472)
    p2=upper2+w0[:,None]*(fore-upper2)
    # Keep the forearm and the watch as a rigid pair to the far side of
    # the strap. Ease from the rotating forearm into a neutral hand around
    # the wrist bones, then into the curled fingers at the knuckles.
    t0=rest[:,2]
    forward=unit(w-e)
    X=unit(z-forward*(z@forward))
    Y=unit(-d*np.cross(forward,X))
    tangent=A@U
    normal=A@R
    row=np.array([z,-normal,tangent])
    target=w+rest@row
    inner=(.716+.282*smooth((u-.662)/.312))[:,None] if long else 1.
    base=w+np.column_stack([v[:,:2]*1000.*inner,(v[:,2]-1.)*D+v[:,3]*1000.])@np.array([X,Y,forward])
    pressure=smooth((t0+36.)/65.)
    surface=base+pressure[:,None]*(target-base)
    follow=smooth((t0-1.)/24.)
    posed=C+(palm@B)@A.T
    shape=surface+follow[:,None]*(posed-surface)
    if long:cover=smooth((t0+114.)/62.)
    else:cover=smooth((t0+26.)/26.) if len(ornaments) else smooth((t0+45.)/35.)
    body=p2+cover[:,None]*(shape-p2)
    if long:
        offset=cloth2[-1].mean(0)-w
        middle=offset-forward*(offset@forward)
        cloth2-=middle*smooth((t-1.32)/.38)
        band-=middle
    return body,forearm(ornaments),cloth2,band,around(cup)

def fit(o):
    from drape import coordinates
    n=int(o.name.split()[1])
    if n==864 or o.get('Cup wrist'):return False
    data=indices(o)
    if data is None:return False
    cut,key,d,arm,gear,sl,front,cup=data
    size=cut.s*.001
    assert not cut.rig
    for i,b in enumerate([o.data.vertices]+[k.data for k in o.data.shape_keys.key_blocks]):
        points=coordinates(b)
        who=(arm,gear,sl,front,cup)
        out=deform(*[points[idx].astype(float)/size for idx in who],key,d,n,i)
        for idx,q in zip(who,out):points[idx]=q*size
        b.foreach_set('co',points.ravel())
    o.data.update()
    o['Cup wrist']='Two-segment reach, palm follows drink'
    return True

def finish(scene,whole=True):
    count=0
    for o in scene.objects:
        if o.name.startswith('Fan ') and o.get('Role') in ('drink','chat'):
            count+=int(fit(o))
    if whole:assert count==276,count
    print('Cups',count,flush=True)
