"""Pose the two string players at the neck and above the pickups.
The lead and bass onsets come from Northbank, After Dark, rounded to the
nearest film frame. The arrangement, tuning and fingering are artistic choices.

Use play(scene) after the base performance, clothing and armature passes.
Positions in instrument space use millimetres. U points towards the nut,
V runs towards the bass side of the neck and T faces the audience.
The guitar uses a pick. The bass alternates index and middle over its pickups.
The cue names, armature channels and corrections stay in the Blender file.
"""
from pathlib import Path
from functools import lru_cache
from math import sin,cos,pi
import numpy as np
from paper_cup import unit,smooth,knuckle,bend_fingers
from contact_fit import adjacent,rigid
from sidefit import regions,section,knots
from fingerboard import instrument
from toast import turn,around
from joint_space import Dressing

GUITAR=[
    (2401,74),(2415,73),(2420,69),(2425,67),(2435,66),(2443,64),
    (2468,67),(2473,71),(2486,74),(2491,76),(2497,74),(2518,73),
    (2526,69),(2533,66),(2539,64),(2545,69),(2560,71),(2564,73),
    (2572,74),(2587,69),(2593,71),(2611,69),(2619,66),(2641,61),
    (2648,64),(2652,66),(2656,69),(2665,73),(2674,76),(2677,78),
    (2681,76),(2683,74),(2689,76),(2701,74),(2704,71),(2707,69),
    (2713,74),(2719,71),(2722,69),(2725,66),(2728,64),(2731,62),
    (2737,66),(2743,69),(2749,71),(2821,64),(2827,67),(2833,71),
    (2847,69),(2851,67),(2857,69),(2863,71),(2881,74),(2899,76),
    (2905,76),(2924,73),(2929,74),(2940,71),(2947,69),(2965,66),
    (2972,64),(2977,62),(2986,64),(2995,67),(3001,69),(3013,73),
    (3025,74),
]
BASS=[
    (2401,30),(2419,33),(2425,28),(2440,40),(2443,35),(2449,40),
    (2458,28),(2467,30),(2473,31),(2479,31),(2491,38),(2497,33),
    (2515,40),(2521,33),(2533,31),(2539,27),(2545,26),(2563,38),
    (2569,26),(2578,33),(2587,30),(2593,31),(2599,31),(2614,38),
    (2623,43),(2635,38),(2641,33),(2659,40),(2665,33),(2677,31),
    (2683,34),(2689,35),(2701,42),(2707,47),(2713,35),(2725,42),
    (2731,32),(2737,31),(2749,43),(2758,38),(2761,31),(2770,31),
    (2779,31),(2785,30),(2794,33),(2803,33),(2809,33),(2818,45),
    (2827,32),(2833,31),(2845,43),(2851,31),(2863,38),(2869,40),
    (2875,32),(2881,33),(2899,40),(2905,33),(2917,31),(2923,27),
    (2929,26),(2947,38),(2953,26),(2962,33),(2971,30),(2977,31),
    (2995,38),(3001,33),(3013,33),(3025,26),
]
# MIDI pitch to (string from treble, fret, finger). Use B E A D on bass.
g_tabs={61:(3,11,3),62:(3,12,4),64:(2,9,1),66:(2,11,3),67:(2,12,4),
        69:(1,10,2),71:(1,12,4),73:(0,9,1),74:(0,10,2),76:(0,12,4),78:(0,14,4)}
b_tabs={26:(3,3,1),27:(3,4,2),28:(3,5,1),30:(3,7,1),31:(3,8,2),32:(3,9,4),
        33:(3,10,4),34:(2,6,1),35:(2,7,1),38:(2,10,4),40:(1,7,1),42:(1,9,4),
        43:(1,10,4),45:(0,7,1),47:(0,9,4)}

def tune(role):
    return (64,59,55,50,45,40) if role=='guitar' else (38,33,28,23)

def gauge(role,s):
    return .47+.254*s/5. if role=='guitar' else .752+.395*s/3.

def wire_v(role,s):
    return -16.5+33.*s/(len(tune(role))-1)

def height(role,u):
    return 34.-2.66*(u+91.)/((754. if role=='guitar' else 897.)+91.23)

def fingering(role,f,note):
    guitar=role=='guitar'
    if guitar:
        s,i,j=g_tabs[note]
        # Use the ring finger for the two whole-tone bends.
        if f in (2689,2905):j=3
    else:
        s,i,j=b_tabs[note]
        # Take the octave on the A course during the two low D figures.
        if f in (2563,2947):s,i,j=1,5,4
        if f in (2578,2962,3013):s,i,j=2,5,2
        if f in (2533,2917):s,i,j=3,8,4
    assert tune(role)[s]+i==note
    u=-75.+(829. if guitar else 972.)*2.**(-i/12.)+(8. if guitar else 11.)
    return s,i,j,u,wire_v(role,s)

def chart(role,f):
    g=role=='guitar'
    events=GUITAR if g else BASS
    idx=next((i for i,(k,_) in enumerate(events) if k>f),len(events))
    now=events[idx-1];nxt=events[idx%len(events)]
    start=now[0];end=nxt[0] if idx<len(events) else 3073
    a=fingering(role,*now);b=fingering(role,*nxt)
    def shape(t,force):
        s,i,j,u,v=t
        dx=np.array([38.,12.,-13.,-38.]) if g else np.array([39.,12.,-13.,-39.])
        a=u-dx[j-1]
        if g:
            if force and j==3 and i==12:a+=1.6
            elif i!=14:a=.31*a+.69*386.
        return a,dx
    ra,da=shape(a,True);rb,db=shape(b,True)
    # From unweighting, through the shift, to pressure at the new fret.
    span=min(end-start-.16,2.52+max(abs(ra-rb),abs(a[4]-b[4]))/22.)
    phase=smooth(1.-(end-f)/span)
    if a==b:phase=0.
    tail=1.
    if g and start==2749:tail=1.-smooth((f-2758.)/4.6)
    if start==3025:tail=1.-smooth((f-3059.)/5.6)
    push=max(0.,1.-phase*4.82)*tail
    arrive=max(0.,4.82*phase-3.82)
    return idx-1,start,end,a,b,phase,ra,rb,da,db,push,arrive,tail

# Lead tones long enough to carry the recorded vibrato. Start offset,
# duration, depth and take number follow the original instrumental.
LONG={
    2401:(0.0022,0.367,0.124,2),
    2415:(-0.009333,0.1855,0.124,2),
    2420:(0.017933,0.203,0.124,1),
    2425:(0.0014,0.3205,0.124,2),
    2435:(-0.002467,0.2435,0.124,1),
    2443:(-0.0004,0.791,0.124,2),
    2468:(0.001233,0.16,0.124,1),
    2473:(-0.0015,0.378,0.124,1),
    2486:(0.019933,0.1695,0.124,1),
    2491:(0.0079,0.172,0.124,1),
    2497:(0.004,0.531,0.124,2),
    2518:(0.0049,0.2215,0.124,1),
    2526:(-0.001533,0.221,0.124,2),
    2533:(0.0028,0.1805,0.124,2),
    2539:(-0.0188,0.155,0.124,1),
    2545:(0.0003,0.5155,0.124,1),
    2564:(0.003833,0.1925,0.124,2),
    2572:(0.0054,0.5305,0.124,1),
    2593:(0.0037,0.643,0.124,1),
    2611:(-0.0028,0.19,0.124,1),
    2619:(-0.005133,0.217,0.124,1),
    2656:(0.0097,0.2845,0.124,1),
    2665:(0.0024,0.296,0.124,2),
    2683:(0.0026,0.185,0.124,1),
    2689:(0.0026,0.4235,0.134,2),
    2707:(-0.0001,0.1845,0.124,2),
    2713:(0.0015,0.224,0.124,1),
    2731:(0.0038,0.171,0.124,2),
    2737:(0.0037,0.164,0.124,2),
    2743:(-0.0027,0.2055,0.124,2),
    2749:(0.0015,0.4355,0.17,1),
    2821:(0.0036,0.2285,0.124,2),
    2827:(-0.0058,0.156,0.124,1),
    2833:(0,0.4455,0.124,2),
    2857:(0.0114,0.181,0.124,2),
    2863:(0.0145,0.561,0.124,1),
    2881:(-0.0019,0.623,0.124,2),
    2899:(0.0017,0.1745,0.124,1),
    2905:(-0.0022,0.73,0.196,2),
    2929:(-0.004,0.2625,0.124,1),
    2940:(-0.017933,0.1495,0.124,2),
    2947:(-0.0025,0.5015,0.124,1),
    2965:(-0.0137,0.1505,0.124,1),
    2972:(-0.016667,0.1635,0.124,1),
    2977:(0.0036,0.209,0.124,1),
    2986:(0.0105,0.2225,0.124,2),
    2995:(-0.0023,0.207,0.124,1),
    3001:(0.0016,0.3485,0.124,2),
    3013:(0.0031,0.34,0.124,2),
    3025:(-0.0015,1.4535,0.191,2),
}

def mechanics(role,f):
    idx,start,end,a,b,t,ra,rb,da,db,push,arrive,tail=chart(role,f)
    tau=f-start
    bend=0.
    if role=='guitar' and start in LONG:
        lag,duration,vib,rr=LONG[start]
        sec=max(0.,tau/24.-lag)
        pitch=vib*smooth((sec-.134)/.119)*sin(2.*pi*sec*(5.64+.284*rr)+.86)
        if start in (2689,2905,2749):
            full=start!=2749
            pitch+=(2. if full else .284)*smooth((sec-.026)/min(.241,duration*.5))
            dip=.175 if start==2689 else (.915 if start==2905 else .284)
            pitch-=dip*smooth((sec-duration+.075)/.091)
        # Interpret the pitch curve as lateral displacement at the fingertip.
        bend=2.24*pitch
    if role=='bass':
        bend=.22*sin(2.*pi*tau*.185)*smooth((tau-2.)/3.)
    return (a,push,bend*push) if push>=arrive else (b,arrive,0.)

def cues(role,f):
    idx,start,end,a,b,t,ra,rb,da,db,push,arrive,tail=chart(role,f)
    g=role=='guitar'
    act,power,bend=mechanics(role,f)
    def shape(q,root,delta):
        s,i,j,u,v=q
        pts=np.zeros((4,3))
        pts[:,0]=root+delta
        pts[:,1]=v*.46+np.array([2.,-2.,3.,-1.])
        pts[:,2]=[6.1,7.5,8.1,9.4]
        pts[j-1]=[u,v,0.]
        if g and j==3 and i==12:
            # The index and middle rise behind the bent string.
            pts[:2,1]=[-14.33,-15.37]
            pts[:2,2]=[3.64,2.74]
            pts[3,1]=-10.62
        return pts
    root=ra+(rb-ra)*t
    fingers=mix(shape(a,ra,da),shape(b,rb,db),t)
    release=1.-tail
    fingers[:,2]+=(np.array([4.,5.,6.,5.])*4.*t*(1.-t)+
                    np.array([6.7,7.6,7.2,8.6])*(1.-t)*release)
    fingers[:,2]+=np.clip(fingers[:,2]/4.,0.,1.)*1.43*np.cos(f*pi/9.6+np.arange(4)*1.13)
    s,i,j,u,v=act
    if power>0.:
        # Bring the pad down with the wire until the crown of the
        # selected fret supports it. The neighbouring fingers follow.
        depression=height(role,u)-(28.32+gauge(role,s))
        fingers[j-1,2]-=power*depression
        fingers[:,1]+=bend*np.array([.52,.71,1.,.56])
        fingers[j-1,1]+=bend*(1.-[.52,.71,1.,.56][j-1])
        if g and s==0 and i==12 and j==3:
            # Support the long bends behind the ring finger. Stay a
            # fraction higher than the leading pad and follow the wire.
            x=np.array([398.26,372.147])
            along=(754.23-x)/(754.23-u)
            assist=np.stack([x,v+bend*along,-power*depression*along+[.164,.104]],1)
            fingers[:2]=mix(fingers[:2],assist,smooth(power))
    drift=release*(1.-t)*sin((f-2758.)*pi/24.)*6.01
    fingers[:,0]+=drift
    return root+drift,fingers

@lru_cache(None)
def template(key):
    rest=knuckle[key+'rest'].astype(float)*1000.
    w=knuckle[key+'bind'][:,:60].reshape(-1,5,3,4)[:,:,:,2:].sum(axis=3)
    return rest,w

def rot(R):
    a,_,b=np.linalg.svd(R)
    return a@b

def mix(x,y,t):return x+(y-x)*np.asarray(t)[...,None]

def relax(p,weight,n):
    A=weight>.0001
    near=adjacent()[A]
    for i in range(n):
        p[A]+=(p[near].mean(1)-p[A])*weight[A,None]
    return p

@lru_cache(None)
def topology():
    from paper_cup import qs
    n=2021
    rows=qs.shape[0]
    edges=np.stack([qs,np.roll(qs,-1,1)],axis=2).reshape(-1,2)
    unique,slots=np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True)
    slots=slots.reshape(qs.shape)
    a,b=unique.T
    order=np.argsort(slots.ravel())
    first=np.cumsum(np.r_[0,np.bincount(slots.ravel())])
    f=order[first[:-1]]//4
    g=order[first[1:]-1]//4
    def hood(q):
        ix=q.ravel()
        degree=np.bincount(ix)
        rank=np.argsort(ix)
        table=np.full((len(degree),degree.max()),-1,'i')
        pick=np.arange(len(rank))-np.repeat(np.cumsum(np.r_[0,degree[:-1]]),degree)
        table[ix[rank],pick]=rank
        return degree.astype(float)[:,None],table
    d,loops=hood(qs)
    q1=np.stack([qs,slots+n,np.broadcast_to(np.arange(rows)[:,None]+n+len(unique),qs.shape),np.roll(slots,1,1)+n],axis=2).reshape(-1,4)
    m,rows=hood(q1)
    neighbours=np.roll(qs,-1,1).ravel()
    s=np.roll(q1,-1,1).ravel()
    diag=np.roll(q1,-2,1).ravel()
    return a,b,f,g,d,loops,m,rows,neighbours,s,diag,q1

def limit(c):
    # Catmull–Clark limit at the four corners of every child face.
    # Calibrate on the finished fingertip, keeping the heel independent.
    from paper_cup import qs
    a,b,f,g,d,loops,m,rows,neighbours,s,diag,_=topology()
    C=c[qs].mean(1)
    E=.25*(c[a]+c[b]+C[f]+C[g])
    def gather(values,indices):
        return np.vstack([values,np.zeros((1,c.shape[1]))])[indices].sum(1)
    X=((d-2.)*c+gather(c[neighbours]+C.repeat(4,axis=0),loops)/d)/d
    p=np.vstack([X,E,C])
    return ((m*m)*p+gather(4.*p[s]+p[diag],rows))/(m*(m+5.))

@lru_cache(None)
def zones(key):
    _,w=template(key)
    Q=topology()[-1]
    edges=np.unique(np.sort(np.vstack((Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]],Q[:,[0,2]],Q[:,[1,3]])),axis=1),axis=0)
    lifted=limit(np.vstack((np.zeros((372,5)),w[:,:,2])))
    changes=limit(np.vstack((np.zeros((372,5)),w@[.014,.306,1.])))
    out=[]
    for j in range(5):
        idx=lifted[:,j]>.54
        ed=edges[idx[edges].all(1)]
        out.append((np.flatnonzero(idx),ed[:,0],ed[:,1],changes[:,j],w[:,j]@[.014,.306,1.]))
    return out

def seat(R,cap,zone,dest):
    # Centre the entire pad with a soft minimum. This avoids snapping
    # between individual control vertices when the wrist rolls.
    ix,left,right,w,apply=zone
    pts=cap[ix]
    b=np.exp((pts[:,2].min()-pts[:,2])*1.89)
    avg=(b@pts)/b.sum()
    factor=(b@w[ix])/b.sum()
    x,y,z=dest
    delta=np.array([(x-avg[0] if x is not None else 0.),(y-avg[1] if y is not None else 0.),0.])/factor
    if y is not None:
        # Project the tip edges onto the plane of this string.
        a=cap[left,1]+w[left]*delta[1]-y
        d=cap[right,1]+w[right]*delta[1]-y
        mask=(a*d<=0.)&(abs(a-d)>1.e-7)
        u=a[mask]/(a[mask]-d[mask])
        p=left[mask];q=right[mask]
        h=cap[p,2]+(cap[q,2]-cap[p,2])*u
        weights=w[p]+(w[q]-w[p])*u
        delta[2]=np.max((z-h)/np.maximum(.4,weights))
    else:delta[2]=(z-pts[:,2].min())/w[ix[pts[:,2].argmin()]]
    R[372:]+=apply[:,None]*delta

def arc(start,tip,lengths,bow,ratio=.706):
    """Three segments in a common flexion plane. Solve the proximal
    hinge first, coupling the distal joint to it along the same arc."""
    span=tip-start
    length=np.linalg.norm(span)
    u=unit(span)
    n=unit(np.asarray(bow)-u*(u@bow))
    a,b,c=lengths
    if length>a+b+c-.12:
        factor=(length+.12)/(a+b+c)
        a*=factor;b*=factor;c*=factor
    # Invert the endpoint distance for a chain with coupled rotation.
    lo=0.;hi=1.964
    for i in range(15):
        t=(lo+hi)*.5
        if (a*a+b*b+c*c+2.*(a*b*cos(t)+b*c*cos(t*ratio)+a*c*cos(t*(1.+ratio))))>length*length:
            lo=t
        else:hi=t
    t=(lo+hi)*.5
    alpha=np.arctan2(b*sin(t)+c*sin((1.+ratio)*t),a+b*cos(t)+c*cos((1.+ratio)*t))
    beta=alpha-(1.+ratio)*t
    return np.stack([start,start+a*(cos(alpha)*u+sin(alpha)*n),tip-c*(cos(beta)*u+sin(beta)*n),tip])

def curve_palm(key,role,root,cue,f):
    """Index metacarpal frame, wrist and finger bone centres."""
    g=role=='guitar'
    rest,w=template(key)
    # Turn the palm in the direction of the radius. The first metacarpal
    # leads into the web behind the neck, the other four rise in front.
    _,_,_,aa,bb,t,*_=chart(role,f)
    vfocus=aa[4]+t*(bb[4]-aa[4])
    vrest=(-42.67+.32*vfocus) if g else (-41.05+.464*vfocus)
    reach=smooth((root-523.)/169.)
    aim=np.array([root,vrest,46.2])
    h=unit(np.array([np.clip((root-(363. if g else 415.))*.00172,-.13,.574),.351 if g else .325-.15*reach,.91]))
    x=unit(np.array([1.,0.,0.])-h*h[0]);y=unit(np.cross(h,x))
    Q=np.array([x,y,h])
    W=aim-(90. if g else 87.)*h-2.*y
    bones=np.empty((5,4,3))
    base=W+18.6*x+6.3*y+16.9*h
    pad=np.array([root+20.8,5.47+6.7*reach,-19.])
    bones[0]=arc(base,pad,(27.,32.,26.),np.cross(pad-base,[0.,0.,1.]),.728)
    for j,(u,v,lift) in enumerate(cue):
        mcp=aim+np.array([31.,10.,-11.,-30.])[j]*x+np.array([0.,1.5,.1,-5.4])[j]*h
        # Make each tip approach from above the playing surface.
        mcp[1]-=np.array([1.,1.,2.,3.2])[j]
        mcp[2]=max(mcp[2],36.5)
        t=34.-2.66*(u+91.)/((754. if g else 897.)+91.23)
        tip=np.array([u,v,t+lift+1.6])
        lengths=[(28.,23.6,23.),(32.,26.,24.),(29.6,24.,23.),(22.5,17.,18.)][j]
        bones[j+1]=arc(mcp,tip,lengths,np.cross([1.,0.,0.],tip-mcp),.724)
    mesh=bend_fingers(key,(bones-W)@Q.T*.001,.918)*1000.@Q+W
    # Smooth the tissue between each pair of knuckles without losing a nail.
    z=rest[:,2]
    raw=rest@Q+W
    raw[372:]=mesh
    xr,yr,zr=rest[372:].T
    thumbzone=smooth((xr+1.)/30.)*smooth((zr-16.)/18.)*smooth((106.-zr)/31.)*smooth((65.-xr)/18.)
    relax(raw,np.r_[np.zeros(372),thumbzone*.684],35)
    weight=smooth((z-42.)/22.)*smooth((136.-z)/23.)
    weight[372:] *= 1.-np.minimum(1.,w[:,:,2].sum(1)+w[:,0,1])
    weight*=.653
    relax(raw,weight,13)
    # The thumb presses against the back while the playing finger
    # follows its string down to the raised fret.
    detail=limit(raw)
    sn=zones(key)
    i=np.flatnonzero((sn[0][3]>.247)&(abs(detail[:,1])<21.)&(detail[:,2]<-3.))
    offset=np.min((-8.933-detail[i,2])/sn[0][3][i])
    raw[372:,2]+=sn[0][4]*offset
    s,i,active,_,_=mechanics(role,f)[0]
    for j,(u,v,lift) in enumerate(cue):
        radius=gauge(role,s) if j+1==active or (g and s==0 and i==12 and active==3 and j<2) else gauge(role,(len(tune(role))-1)*(v+16.5)/33.)
        t=height(role,u)
        seat(raw,detail,sn[j+1],(u,v,t+radius+lift+.079))
    # Leave space at the lower edge of the board.
    u,v,t=raw.T
    width=28.-7.*(u-135.)/((754. if g else 897.)-135.)
    edge=smooth((t+11.)/7.)*smooth((37.-t)/10.)*smooth((-v-3.)/16.)
    edge[372:]*=1.-np.clip(1.6*w[:,1:].sum((1,2)),0.,1.)
    raw[:,1]-=np.maximum(0.,v+width+3.6)*edge
    # Leave a channel at the fret ends for the base of the index
    # when the forearm reaches out to the first position.
    lift=smooth((-v-16.45)/5.)*smooth((v+width+6.1)/5.2)*smooth((t-14.)/10.)
    lift[372:]*=1.-smooth(w[:,1:,2].sum(1)*1.45)
    raw[:,2]+=lift*np.maximum(0.,30.86-t)
    return W,Q,raw

def solve(s,e,w,w2,ideal):
    # Intersect the upper-arm and forearm spheres and choose the point
    # nearest a relaxed elbow, with its outward pole continuous through shifts.
    r,l=(323.,266.) if np.linalg.norm(e-s)>316. else (308.,249.)
    D=w2-s;d=np.linalg.norm(D);u=unit(D)
    assert abs(r-l)<d<r+l
    depth=.5*(d+(r*r-l*l)/d)
    ctr=s+depth*u
    pole=ideal-ctr
    E=ctr+unit(pole-u*(pole@u))*np.sqrt(r*r-depth*depth)
    return E,turn(e-s,E-s),turn(w-e,w2-E)

@lru_cache(None)
def route(role):
    g=role=='guitar'
    L=754. if g else 897.
    step=8. if g else 11.
    out=[-91.,-15.,34.,84.,154.]
    for i in range(14 if g else 10,(8 if g else 2),-1):
        x=-75.+(L+75.)*2.**(-i/12.)
        out.extend([x,x+step])
    out.append(L+.23)
    return np.array(out)

@lru_cache(672)

def contact_wire(f):
    """Deflection of a second wire when the player's pad reaches it.

    Work on the finished thumb and fingertip surface. Intersect its edges
    with strips across the round winding. Solve in the direction the string
    can yield, at the same anchor and nut as the primary course.
    """
    role='guitar'
    (s,i,j,u,v),amount,bend=mechanics(role,f)
    lateral=s==0 and i==12 and j==3 and bend>.36
    if not lateral and (s==0 or amount<=.01):return 0.,0.
    _,_,skin=curve_palm('m',role,*cues(role,f),f)
    p=limit(skin)
    q=topology()[-1]
    edges=np.vstack([q[:,[0,1]],q[:,[0,2]],q[:,[1,3]]])
    U,V,T=p.T
    if lateral:
        wire=s+1
        across=T-height(role,U)
        clearance=V-wire_v(role,wire)
    else:
        wire=s-1
        across=V-wire_v(role,wire)
        clearance=height(role,U)-T
    # A small working clearance covers the faceted winding and the
    # interpolation of the skin between camera samples.
    radius=gauge(role,wire)+(.155 if lateral else .236)
    near=(abs(U-u)<(76. if lateral else 27.))&(T>24.)&(T<42.)&(abs(across)<4.)
    a,b=edges[near[edges].any(1)].T
    if not len(a):return 0.,0.
    x=across[a]
    d=across[b]-x
    hit=0.
    for angle in np.linspace(-pi/2.,pi/2.,17):
        offset=radius*sin(angle)
        mask=((x-offset)*(x+d-offset)<=0.)&(abs(d)>1.e-8)
        l=a[mask];r=b[mask]
        if not len(l):continue
        k=(offset-x[mask])/d[mask]
        length=U[l]+k*(U[r]-U[l])
        depth=clearance[l]+k*(clearance[r]-clearance[l])
        gain=np.interp(length,[-91.,u-8.,u,754.23],[0.,1.,1.,0.]) if not lateral else np.interp(length,[-91.,u,754.23],[0.,1.,0.])
        hit=max(hit,float(np.max((depth+radius*cos(angle))/np.maximum(.5,gain))))
    return (hit,0.) if lateral else (0.,hit)

def paths(role,f):
    U=route(role)
    g=role=='guitar'
    n=6 if g else 4
    pts=np.empty((n,len(U),3))
    pts[:,:,0]=U
    pts[:,:,1]=np.linspace(-16.5,16.5,n)[:,None]
    h=height(role,U)
    pts[:,:,2]=h
    (s,i,j,u,v),amount,bend=mechanics(role,f)
    fret=u-(8. if g else 11.)
    press=np.interp(U,[-91.,fret,u,U[-1]],[0.,1.,1.,0.])
    r=gauge(role,s)
    move=np.interp(U,[-91.,u,U[-1]],[0.,1.,0.])
    down=amount*(height(role,u)-(28.32+r))
    pts[s,:,1]+=move*bend
    pts[s,:,2]-=press*down
    if g:
        sideways,downward=contact_wire(f)
        if sideways:pts[s+1,:,1]+=move*sideways
        if downward:pts[s-1,:,2]-=press*downward
    return pts

def timeline(k):
    # Frame 1 of the rig's cycle and frame 2689 of the film share a pose.
    return (int(k)-1+288)%672+2401

def pickmotion(role,f):
    g=role=='guitar'
    i,then,later,low,high,*_=chart(role,f)
    lo,hi=low[4],high[4]
    tt=min(later-then,5.3)
    a=smooth(1.-(later-f)/tt)
    v=lo+(hi-lo)*a
    active=i%2
    stroke=1. if active else -1.
    if g:
        # Cross the string obliquely and draw the pick back outside the courses.
        dv=12.*stroke*min(1.,sin(min(1.,(f-then)*.57)*pi/2),sin(min(1.,(later-f)*.57)*pi/2))
        b=smooth((v+16.5)*.03)
        yaw=.063*sin(f*pi/12.-.6)-.04*(b-.5)
        _,pressure,deflect=mechanics(role,f)
        uplay=34.+3.6*cos(pi*f/48)
        rise=smooth((min(f-then,later-f)-1.)/4.)
        v+=deflect*(uplay+91.)/(low[3]+91.)+rise*(3.1+2.92*sin(pi*f/12.))
        t=33.595+.47+.254*b+5.4*smooth(min(later-f,f-then)/1.49)
        x,_,_=mechanics(role,f)
        drop=(height(role,x[3])-28.32-gauge(role,x[0]))*(uplay+91.)/(x[3]+91.)
        t+=rise*2.53*cos(pi*f/24.)-pressure*drop-.006
        if f==then:
            # Put the blade against the surface of the tilted wire.
            pos=paths(role,f)[low[0]]
            v=np.interp(uplay,pos[:,0],pos[:,1])
            t=np.interp(uplay,pos[:,0],pos[:,2])+gauge(role,low[0])+.024
        return v+dv,t,yaw
    empty=[(-5.,9.),(-6.,9.)]
    for j in range(2):
        vel=(f-then) if j==active else (f-later)
        start=smooth(1.-abs(vel)/(5.4 if vel>=0 else 4.2))
        amount=smooth(abs(vel)/1.42)
        move=(11.8 if vel>=0 else -8.75)*start*amount
        clear=9.55+1.4*cos(f*pi/8.+.73*j)
        empty[j]=(-6.1*(1.-start)+move,(1.-start)*clear+start*5.47*amount)
    return v,empty

def plectrum(f):
    v,t,theta=pickmotion('guitar',f)
    C=cos(.832+theta);S=sin(.832+theta)
    Q=np.array([[C,S,0.],[0.,0.,-1.],[S,-C,0.]])
    # Three corners of the plectrum. Tilt the blade with the attack.
    blade=np.array([[40.,38.,124.],[40.,39.,99.],[40.,67.,110.]])
    n=unit(np.cross(blade[1]-blade[0],blade[2]-blade[0]))
    W=np.array([34.+3.6*cos(pi*f/48),v,t])-blade[2]@Q
    T=np.array([
     [[28.,9.,33.],[52.,25.,49.],[54.67,38.,87.],[45.59,48.,117.]],
     [[32.,2.,95.],[32.,8.,119.],[32.59,33.,118.],[31.70,48.,97.]],
     [[9.,3.,97.],[9.,14.,127.],[7.,38.,142.],[6.,55.,126.]],
     [[-12.,3.,94.],[-14.,12.,121.],[-16.,34.,135.],[-17.,53.,119.]],
     [[-32.,6.,84.],[-34.,12.,105.],[-35.,28.,114.],[-36.,45.,106.]]])
    T[2:,2:,2]+=np.cos(f*pi/8.+np.arange(3))[:,None]*np.array([.81,2.17])
    for j,lengths in enumerate(((32.,26.,24.),(29.,24.,23.),(21.,16.,18.)),2):
        T[j]=arc(T[j,0],T[j,3],lengths,[0.,0.,1.],.699)
    return W,Q,T,np.r_[blade+.64*n,blade-.64*n]@Q+W

def basshand(f):
    v,c=pickmotion('bass',f)
    h=.347+.021*sin(f*pi/24)
    u=np.array([cos(h),sin(h),0.])
    dir=np.array([sin(h),-cos(h),0.])
    Q=np.array([u,np.array([0.,0.,-1.]),dir])
    W=np.array([-8.5+1.1*cos(f*pi/24),103.+.203*v,103.82+1.11*cos(f*pi/12)])
    T=np.zeros((5,4,3))
    T[0]=arc(W+np.array([41.,-18.,-14.]),np.array([81.,23.2,34.]),(32.,38.,31.),[.64,.72,-.43],.525)
    for j in range(2):
        dv,raise_t=c[j]
        mcp=W+np.array([35.46-21.1*j,5.3,95.+1.7*j])@Q
        a=55.22-21.06*j+1.06*cos(f*pi/24.)
        target=np.array([a,v+dv,35.35+raise_t])
        lengths=(27.,23.6,26.) if not j else (32.,26.,26.)
        T[j+1]=arc(mcp,target,lengths,[.054,-1.,0.],.68)
    for j,(from0,offset,lengths) in enumerate([
            ([-13.9,4.,94.],[-27.5,58.,109.],(29.,24.,23.)),
            ([-34.,6.,86.],[-47.,46.,100.],(21.,16.,18.))]):
        shift=1.46*sin(f*pi/6.+j*.37)+1.06*cos(f*pi/12.)
        origin=W+np.array(from0)@Q
        tip=W+(np.array(offset)+[0.,.43*shift,shift])@Q
        T[j+3]=arc(origin,tip,lengths,Q[2],.706)
    return W,Q,(T-W)@Q.T,c

def pickhand(p,role,key,pick,f):
    g=role=='guitar'
    if g:
        W,Q,T,blade=plectrum(f)
        p[pick]=blade
    else:W,Q,T,c=basshand(f)
    rest,wt=template(key)
    R=rest@Q+W
    R[372:]=W+bend_fingers(key,T*.001,.92 if g else .91)*1000.@Q
    weight=smooth((rest[:,2]-39.)/25.)*smooth((139.-rest[:,2])/22.)
    weight[372:]*=1.-np.minimum(1.,wt[:,:,2].sum(1)+wt[:,0,1])
    relax(R,weight*.61,10)
    if not g:
        web=smooth((rest[:,0]-8.)/14.)*smooth((rest[:,2]-66.)/23.)*smooth((131.-rest[:,2])/21.)
        web[372:]*=1.-smooth(wt[:,0,2]*1.8)
        relax(R,web*.681,19)
        # The thumb follows the pickup; the plucking pads pass in turn.
        detail=limit(R)
        sn=zones(key)
        seat(R,detail,sn[0],(None,None,30.016))
        x,power,deflect=mechanics(role,f)
        for j in [1,2]:
            a=T[j,3]@Q+W
            wave=(height(role,x[3])-28.32-gauge(role,x[0]))*(a[0]+91.)/(x[3]+91.)
            base=height(role,a[0])+gauge(role,x[0])+c[j-1][1]-power*wave
            seat(R,detail,sn[j],(None,a[1],base+.032))
    return W,Q,R

def seat_buttons(p,ids,cloth,E,W):
    """Mount the three brass studs on the outside sleeve seam."""
    beads=p[ids].reshape(3,34,3)
    d=unit(W-E)
    h=beads.mean(1)
    strip=p[cloth[16:20]]
    mid=strip.mean(1)
    base=strip[:,0]
    r=unit(base-mid)
    level=(base-W)@d
    t=(h-W)@d
    # Ride the turned fabric so the first stud sits as high as the last.
    for j in range(3):
        k=int(np.clip(np.searchsorted(level,t[j])-1,0,len(level)-2))
        a=np.clip((t[j]-level[k])/(level[k+1]-level[k]),0.,1.)
        point=base[k]+a*(base[k+1]-base[k])
        out=unit(r[k]+a*(r[k+1]-r[k]))
        beads[j]+=point+1.1*out-h[j]
    p[ids]=beads.reshape(-1,3)

def turn_sleeve(p,ids,S,E,W,jacket):
    from sleeve_fit import long_curve
    q=p[ids]
    u=unit(E-S)
    # Leave the top edge set into the shoulder, ease the next four
    # rings gently down the arm and remove reversals at the armpit.
    dist=(q[:6]-S)@u
    between=np.diff(dist,axis=0)
    delta=np.maximum(2.8,between)
    lifted=np.concatenate((dist[:1],dist[:1]+np.cumsum(delta,axis=0)),axis=0)
    ratio=np.clip((dist[-1]-dist[0])/np.maximum(1.,lifted[-1]-lifted[0]),.55,1.)
    eased=dist[0]+(lifted-dist[0])*ratio
    q[1:5]+=np.expand_dims(eased[1:5]-dist[1:5],2)*u
    # The armpit follows the bias cut of the shoulder cap. Ease
    # the longest points back into the torso before the sleeve turns.
    a=(q[:6]-S)@u
    short=smooth((a[0]-33.)/45.)
    start=a[0]-np.maximum(a[0]-79.,0.)*.594
    stop=a[5]+4.75*short
    line=start+(stop-start)*np.arange(6)[:,None]/5.
    q[:6]+=((line-a)*short)[:,:,None]*u
    if jacket:
        # Relax the corner that is covered by the body at the axilla.
        for k in range(3):
            w0=np.roll(q,-1,axis=1)+np.roll(q,+1,axis=1)
            q[:4]+=(w0[:4]*.5-q[:4])*np.array([.14,.29,.285,.14])[:,None,None]
        for i,y in enumerate((.187,.434,.705)):
            q[i+1]=mix(q[i+1],mix(q[0],q[4],y),.76*short)
        d0=q[5]-S
        guide=unit(d0-(d0@u)[:,None]*u)
        path=(q[:5]-S)@u
        region=q[:5]-S-path[:,:,None]*u
        match=np.linalg.norm(region,axis=2)[:,:,None]*guide[None,:,:]
        follow=smooth((a[0]+5.)/49.)
        q[:5]+=follow[None,:,None]*(match-region)*.785
        # A cubic on each side of the elbow, between sections 5 and
        # 16, with room for compressed cloth inside the bend.
        q[11]+=E-q[11].mean(0)
        d=unit(W-E)
        mid=q[16].mean(0)
        off=E+d*((mid-E)@d)-mid
        q[16]+=.52*off
        alt=long_curve(q[None,:,:,:]*.001)[0]*1000.
        rad=q[6:16]-q[6:16].mean(1)[:,None,:]
        r=np.linalg.norm(rad,axis=-1)
        bias=.56*(r-r.mean(1)[:,None])
        q[6:16]=alt+bias[:,:,None]*unit(alt-alt.mean(1)[:,None,:])
        for _ in range(2):
            q[8:14]=.55*q[8:14]+.225*(q[7:13]+q[9:15])
    else:
        q[-2]=mix(q[-2],q[-1],.72)
    # Use the last row for the folded edge of an open cuff.
    if jacket:
        at=(q[17:].mean(1)-W)@d
        hem=max(0.,float(at[-1])+20.)
        q[17:]-=hem*((at-at[0])/(at[-1]-at[0]))[:,None,None]*d
        mid=q[-1].mean(0)
        out=E+d*((mid-E)@d)-mid
        q[21:]+=out*np.array([.057,.22,.515,.74])[:,None,None]
        for r,a0 in ((20,.992),(21,.977),(22,.953),(23,.922)):
            q[r]=mix(q[r].mean(0),q[r],a0)
    q[-1]=mix(q[-1].mean(0),q[-1],.789 if jacket else .946)
    p[ids]=q

@lru_cache(None)
def anatomy(key):
    with np.load(Path(__file__).resolve().parents[1]/'assets/portraits/grip.npz') as h:
        return [np.asarray(h[key+k],float) for k in ('u','l','weights')]

def reseat(p,role,key,side,s,e,w,skin,pick,sleeve,hardware,f):
    old=p[skin]
    rest,fw=template(key)
    g=role=='guitar'
    prev,_=rigid(old,key)
    prev=rot(prev)
    if side=='L':
        root,cue=cues(role,f)
        target,Q,hand=curve_palm(key,role,root,cue,f)
        # Keep elbows below the board and outside the body of the instrument.
        ideal=np.array([(346. if g else 404.)+.23*(root-(380. if g else 574.)),-150.,-269.])
        E,R,B=solve(s,e,w,target,ideal)
    else:
        target,Q,hand=pickhand(p,role,key,pick,f)
        ideal=np.array([-205.,240.,96.]) if g else np.array([-105.,320.,95.])
        E,R,B=solve(s,e,w,target,ideal)
    def upper(xs):return s+(xs-s)@R.T
    def lower(xs):return E+(xs-e)@B.T
    # Follow the sleeve through the elbow. Set his studs into the turned seam.
    cloth=p[sleeve]
    t=np.r_[knots(22,True)[:-1],1.766,1.78,1.817,1.827] if g else np.r_[knots(10,False)[:5],.474,.507,.54]
    sh=mix(cloth,upper(cloth),smooth((t[:,None]-.012)/.234))
    p[sleeve]=mix(sh,lower(cloth),smooth((t[:,None]-.774)/.461))
    if len(hardware):p[hardware]=lower(p[hardware])
    turn_sleeve(p,sleeve,s,E,target,g)
    if g and len(hardware):seat_buttons(p,hardware,sleeve,E,target)
    z=rest[:,2]
    ru,rv,M=anatomy(key)
    p0=mix(upper(old),lower(old),M[:,0])
    if g:
        U=unit(E-s);F=unit(target-E)
        across=unit(np.cross(U,F))
        up=np.cross(across,U)
        down=np.cross(across,F)
        X=across if side=='L' else -across
        offset=np.arctan2(Q[0]@X,Q[0]@down)
        roll=offset*smooth((rv[:,2]-.14)/.66)
        cos0=np.cos(roll)
        sin0=np.sin(roll)
        a=rv[:,0]*cos0-rv[:,1]*sin0
        b=rv[:,0]*sin0+rv[:,1]*cos0
        r=.54+.40*smooth((rv[:,2]-.56)/.3)
        old_high=E+(ru*[506.,506.,np.linalg.norm(E-s)])@np.array([up,X,U])
        old_low=E+np.stack([a*r*1000.,b*r*1000.,rv[:,2]*np.linalg.norm(target-E)+rv[:,3]*1000.],1)@np.array([down,X,F])
        p0=mix(old_high,old_low,M[:,0])
    # Carry the carpus smoothly between the two bases. The heel of
    # the hand emerges over a full section rather than a single ring.
    fore=unit(target-E)
    R1=turn(Q[2],fore)
    L=Q@R1.T
    q=rest.copy()
    q[:,0]+=smooth((-z-16.)/71.)*(1.8 if g else 3.5)
    q[:,1]+=smooth((-z-4.)/34.)*2.8
    d=np.clip((z+37.)/71.,0.,1.)
    axis=unit(mix(np.broadcast_to(fore,(len(z),3)),Q[2],smooth(d)))
    radius=unit(mix(np.broadcast_to(L[0],(len(z),3)),Q[0],smooth(d)))
    palmar=unit(np.cross(axis,radius))*np.sign(np.linalg.det(Q))
    radius=unit(np.cross(palmar,axis))*np.sign(np.linalg.det(Q))
    bridge=target+q[:,0:1]*radius+q[:,1:2]*palmar+(np.minimum(z,0.)[:,None]*fore+np.maximum(z,0.)[:,None]*Q[2])
    # A smooth rounded centreline and full width even at maximum turn.
    bridge+=(8.7*np.maximum(0.,1.-abs(z)/37.)**2)[:,None]*(Q[2]-fore)
    contour=mix(p0,bridge,smooth((z+134.)/87.))
    final=mix(contour,hand,smooth((z-1.)/29.))
    weight=smooth((z+52.)/30.)*smooth((47.-z)/22.)
    relax(final,weight*.516,8)
    p[skin]=final
    A=Q.T@prev
    return E,target,R,B,A

def strap_load(o):
    """Settle the leather on the shoulder at the top of the strap.

    Preserve the buckle, jacket, both instrument fixings and every arm
    channel. The profile gives inward travel in mm per harness station.
    Binding and stitching follow the same stations as the curved leather.
    """
    from drape import coordinates
    from overcoat import points
    role=o['Role']
    idx=np.flatnonzero(regions(o)=='Harness')
    assert len(idx)==1908 and role in ('guitar','bass')
    station=points()
    pressure=np.zeros(47)
    if role=='guitar':
        # Folded lapel.
        pressure[9:33]=[0.61,2.71,5.33,7.56,8.98,8.87,7.46,6.06,6.48,7.95,7.56,5.87,
                        3.63,2.61,2.17,1.88,1.56,1.59,1.47,1.28,1.21,1.05,0.66,0.22]
    else:
        # Wider spread of bearing on the short sleeve.
        pressure[9:33]=[0.55,1.31,2.14,2.84,3.32,2.97,1.91,1.41,1.86,2.51,2.52,2.18,
                        2.76,2.91,2.39,1.78,1.72,1.92,1.79,1.53,1.49,1.29,0.81,0.28]
    for state in [o.data.vertices]+[key.data for key in o.data.shape_keys.key_blocks]:
        coords=coordinates(state)
        h=coords[idx]
        sections=h[:188].reshape(47,4,3).astype(float)
        rise=sections[:,2:].mean(1)-sections[:,:2].mean(1)
        rise/=np.linalg.norm(rise,axis=1,keepdims=True)
        shift=-rise*pressure[:,None]*.001
        coords[idx]+=shift[station]
        assert np.array_equal(coords[idx[station<=8]],h[station<=8])
        assert np.array_equal(coords[idx[station>=33]],h[station>=33])
        state.foreach_set('co',coords.ravel())
    o.data.update()
    o['Harness fit']='Shoulder pressure • continuous binding and stitching.'

def phrase(o):
    """Associate each arm curve and the corrective cloth with the same note."""
    from mathutils import Matrix,Quaternion
    from drape import coordinates
    if o.get('Fretwork'):return
    strap_load(o)
    role=o['Role']
    key='m' if role=='guitar' else 'f'
    base,axes,length=instrument(role,False)
    z=regions(o)
    _,sleeves=section(o.data,z=='Coat')
    parts=[];names=[];arms=[]
    first=0
    for side in 'LR':
        sleeve=sleeves['RL'.index(side)]
        free=np.flatnonzero(z=='Fingers.'+side)
        arm=np.flatnonzero(z=='Arm.'+side)
        assert arm[-1]+1==free[0] and len(arm)>=372
        ids=np.r_[arm,free,sleeve.ravel()]
        arms.append(ids)
        loc=first+np.arange(len(ids))
        skin=loc[len(arm)-372:len(arm)+1649]
        pick=loc[len(arm)+1649:len(arm)+len(free)]
        hardware=loc[:len(arm)-372]
        tags=['Upper arm.'+side,'Forearm.'+side,'Hand.'+side]
        names.extend(tags)
        parts.append((side,skin,pick,loc[-sleeve.size:].reshape(sleeve.shape),hardware,tags))
        first+=len(ids)
    ids=np.concatenate(arms)
    assert len(ids)==len(np.unique(ids))
    ctl=Dressing(o,ids)
    keys=o.data.shape_keys.key_blocks
    period=len(keys)-1
    assert period==o['Performance period'] and not o.data.shape_keys.use_relative
    assert 672%period==0
    slots={n:i for i,n in enumerate(ctl.bones)}
    # Cache a single body cycle. Only six bone channels and the related
    # arm and cuff points need a longer period for the musical phrase.
    base_rows=[]
    for k,kb in enumerate(keys[:-1]):
        frame=coordinates(kb.data)
        skinm=ctl.skin(k+1)
        T=ctl.blend(skinm)[ctl.map]
        p=np.einsum("nij,nj->ni",T[:,:3,:3],frame[ids])+T[:,:3,3]
        p=(p-base)@axes.T*1000.
        J={n:(np.array((Matrix(skinm[slots[n]])@ctl.bones[n][1]).translation)-base)@axes.T*1000. for n in names}
        base_rows.append((skinm,p,J))
    samples=np.empty((672,len(ids),3),'f')
    records={n:[] for n in names}
    def tr(M,before,after):
        return around(axes.T@M@axes,base*1000.+before@axes,base*1000.+after@axes,.001)
    for k in range(672):
        src,buf,J=base_rows[k%period]
        M=src.copy();p=buf.copy()
        f=timeline(k+1)
        for side,skin,pick,sleeve,hardware,tags in parts:
            s,e,w=[J[n] for n in tags]
            E,T,R,B,A=reseat(p,role,key,side,s,e,w,skin,pick,sleeve,hardware,f)
            for name,v in zip(tags,[tr(R,s,s),tr(B,e,E),tr(A,w,T)]):
                M[slots[name]]=v@M[slots[name]]
            r,l=(323.,266.) if role=="guitar" else (308.,249.)
            err=max(abs(np.linalg.norm(E-s)-r),abs(np.linalg.norm(T-E)-l))
            assert err<1.e-4
        for name in names:
            parent,rest,inv,channels=ctl.bones[name]
            raw=Matrix(M[slots[name]])
            par=Matrix(M[slots[parent]])
            rel=(par@rest).inverted()@raw@rest
            q=rel.to_quaternion().normalized()
            prev=Quaternion(records[name][-1][3:] if k else [fc.evaluate(1.)for fc in channels[3:]])
            if q.dot(prev)<0.:q.negate()
            records[name].append([*rel.translation,*q])
        pos=.001*p@axes+base
        inv=np.linalg.inv(ctl.blend(M))[ctl.map]
        pts=np.einsum("nij,nj->ni",inv[:,:3,:3],pos)+inv[:,:3,3]
        # A common reference keeps the shorter torso keys' cubic interpolation
        # out of the arms. Only these points move on the longer musical cycle.
        samples[k]=pts
        if k<period:
            frame=coordinates(keys[k].data)
            frame[ids]=samples[0]
            keys[k].data.foreach_set('co',frame.ravel())
            if not k:
                keys[-1].data.foreach_set('co',frame.ravel())
                o.data.vertices.foreach_set('co',frame.ravel())
        if (k+1)%168==0:print('Frets',role,k+1,'of 672',flush=True)
    for name,rows in records.items():
        rows.append(rows[0])
        assert min(np.dot(a[3:],b[3:]) for a,b in zip(rows,rows[1:]))>.85
        for values,fc in zip(zip(*rows),ctl.bones[name][-1],strict=True):
            pts=fc.keyframe_points
            pts.add(len(rows)-len(pts))
            pts.foreach_set('co',np.column_stack([1.+np.arange(len(rows)),values]).astype('f').ravel())
            for point in pts:point.interpolation='LINEAR'
            if not any(m.type=='CYCLES' for m in fc.modifiers):fc.modifiers.new('CYCLES')
            fc.update()
    o.parent.update_tag()
    o.data.update()
    # A rigid turn interpolated together with an inverse-skinned pose can
    # slide the thumb a fraction of a millimetre. Sample the actual armature
    # between frames and seat the hands at the midpoint of the two surfaces.
    # Keep the existing skin weights and the artist's editable joint curves.
    count=len(samples)
    fade=np.zeros(len(ids))
    for side,skin,pick,sleeve,hardware,tags in parts:
        fade[skin]=smooth((template(key)[0][:,2]+129.)/89.)
        if len(pick):fade[pick]=1.
    selected=np.flatnonzero(fade>0.)
    regions0=ctl.map[selected]
    def surface(k):
        m=ctl.blend(ctl.skin(1+k))[regions0]
        return np.einsum('nij,nj->ni',m[:,:3,:3],samples[k,selected])+m[:,:3,3]
    def offset(k):
        return samples[k]-samples[0]
    def quantize(p):
        return np.rint(p*131072.)/131072.
    left=surface(0)
    offsets=np.empty((count*2,len(ids),3),'f')
    peak=0.
    for k in range(count):
        j=(k+1)%count
        right=surface(j)
        target=(left+right)*.5
        inv=np.linalg.inv(ctl.blend(ctl.skin(k+1.5)))[regions0]
        q=np.einsum('nij,nj->ni',inv[:,:3,:3],target)+inv[:,:3,3]
        delta=(q-.5*(samples[k,selected]+samples[j,selected]))*fade[selected,None]
        peak=max(peak,np.linalg.norm(delta,axis=1).max())
        half=(offset(k)+offset(j))*.5
        half[selected]+=delta
        offsets[k*2]=quantize(offset(k))
        offsets[k*2+1]=quantize(half)
        left=right
    print('Centre sampling',role,round(peak*1000.,4),'mm peak',flush=True)
    support(o,role,ids,offsets)
    o['Fretwork']='Arms and hands • 14 bars at 120 BPM • cue positions at frames 2401–3072'
    o['Fretwork cycle']=672
    o['Instrument tuning']='E A D G B E' if role=='guitar' else 'B E A D'
    o['Pitched cues']=len(GUITAR if role=='guitar' else BASS)
    print('Installed',o.name,len(ids),'points',len(records),'joints',flush=True)

def motion(name,obj,rows,role):
    size=len(rows)
    div=size//672
    assert div in (1,2) and size==672*div
    label=role.title()
    for k in range(size+1):
        j=k%size
        f=timeline(k//div+1)
        note=mechanics(role,f)[0]
        s,fret,which=note[:3]
        keyname=f'{f} • string {s+1}, fret {fret:02d}, finger {which}' if k<size else 'Repeat'
        if k%div:keyname=f'{f}½ • between frames'
        kb=obj.shape_key_add(name=keyname,from_mix=False)
        if not k:
            keys=obj.data.shape_keys
            keys.name=label+'  /  '+name
            keys.use_relative=False
        kb.interpolation='KEY_LINEAR'
        kb.data.foreach_set('co',np.ascontiguousarray(rows[j],dtype='f').ravel())
    assert abs(kb.frame-size*10.)<.1,kb.frame
    for k in [0,672]:
        keys.eval_time=k*10.*div
        keys.keyframe_insert(data_path='eval_time',frame=k+1)
    anim=keys.animation_data
    anim.action.name=label+'  /  '+name+' • 14 bars'
    fcs=anim.action.layers[0].strips[0].channelbag(anim.action_slot).fcurves
    assert len(fcs)==1
    for pt in fcs[0].keyframe_points:pt.interpolation='LINEAR'
    fcs[0].modifiers.new('CYCLES')
    fcs[0].update()
    keys.eval_time=0.
    obj.data.update()
    obj.update_tag()
    keys.update_tag()

def support(o,role,ids,offsets):
    # A small auxiliary with no faces. The offsets are mixed *before*
    # the Armature so posing the wrists and elbows stays possible.
    import bpy
    label=role.title()
    title='Phrasing  /  '+label+' • arm offsets'
    me=bpy.data.meshes.new(title)
    me.vertices.add(len(ids))
    me.vertices.foreach_set('co',offsets[0].ravel())
    me.update()
    ctrl=bpy.data.objects.new(title,me)
    o.users_collection[0].objects.link(ctrl)
    ctrl.hide_render=True
    ctrl.hide_viewport=True
    ctrl.display_type='WIRE'
    ctrl['Purpose']='Pre-skin displacement vectors in metres, film frames and halfway poses. Fretwork point on the player is the index.'
    ctrl['Tempo']=120
    ctrl['Player']=o.name
    motion('Articulation',ctrl,offsets,role)
    attr='Fretwork point'
    look=np.full(len(o.data.vertices),-1,'i')
    look[ids]=np.arange(len(ids))
    o.data.attributes.new(attr,'INT','POINT').data.foreach_set('value',look)
    # Select only the two original solid end caps, retaining every
    # sleeve vertex and the live base surface for further editing.
    caps='Fretwork | open cuff'
    faces=np.zeros(len(o.data.polygons),bool)
    _,sl=section(o.data,regions(o)=='Coat')
    tips=[set(row[-1]) for row in sl]
    for poly in o.data.polygons:
        if len(poly.vertices)==24 and set(poly.vertices[:]) in tips:
            faces[poly.index]=True
    assert int(faces.sum())==2,(role,faces.sum())
    o.data.attributes.new(caps,'BOOLEAN','FACE').data.foreach_set('value',faces)
    nt=bpy.data.node_groups.new('Fingering  /  '+label,'GeometryNodeTree')
    nt.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    nt.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def node(id,x,y,note,width=160):
        q=nt.nodes.new(id);q.location=x,y;q.label=note;q.width=width
        return q
    def connect(a,s,b,t):nt.links.new(a.outputs[s],b.inputs[t])
    before=node('NodeGroupInput',-212,280,'Base gesture')
    after=node('NodeGroupOutput',708,280,'Into armature')
    geom=node('GeometryNodeObjectInfo',-730,-146,'Fourteen bars',215)
    geom.transform_space='ORIGINAL'
    geom.inputs['Object'].default_value=ctrl
    index=node('GeometryNodeInputNamedAttribute',-727,195,'Only arms and sleeves',208)
    index.data_type='INT';index.inputs['Name'].default_value=attr
    test=node('ShaderNodeMath',-419,211,'Ignore other vertices',178)
    test.operation='GREATER_THAN';test.inputs[1].default_value=-.5
    vect=node('GeometryNodeInputPosition',-433,-283,'Displacement')
    sample=node('GeometryNodeSampleIndex',-185,-38,'Hand and cuff detail',188)
    sample.data_type='FLOAT_VECTOR';sample.domain='POINT'
    offset=node('GeometryNodeSetPosition',110,280,'Articulate',174)
    connect(index,'Attribute',sample,'Index')
    connect(index,'Attribute',test,0)
    connect(geom,'Geometry',sample,'Geometry')
    connect(vect,0,sample,'Value')
    connect(sample,'Value',offset,'Offset')
    connect(test,0,offset,'Selection')
    connect(before,0,offset,'Geometry')
    seam=node('GeometryNodeInputNamedAttribute',112,-38,'Open wrist or short sleeve',209)
    seam.data_type='BOOLEAN'
    seam.inputs['Name'].default_value=caps
    cloth=node('GeometryNodeDeleteGeometry',401,264,'Turned edge',182)
    cloth.domain='FACE';cloth.mode='ONLY_FACE'
    connect(offset,0,cloth,'Geometry')
    connect(seam,'Attribute',cloth,'Selection')
    connect(cloth,0,after,0)
    mod=o.modifiers.new('Performance / fingerwork','NODES')
    mod.node_group=nt
    o.modifiers.move(len(o.modifiers)-1,0)
    o.data.update()
    o.update_tag()

def steel(sc,role):
    """Flexible string meshes. Retain saddles, magnets, tuners and wound leaders."""
    import bpy,bmesh
    from luthier import pieces
    label=role.title()
    fine=sc.objects['Band  /  '+label+' • fine hardware']
    main=fine.parent
    if main.get('Moving strings'):return
    n=len(tune(role))
    # Replace only the old straight runs, preserving all their materials.
    orig=main.data
    mesh=bmesh.new()
    mesh.from_mesh(orig)
    inverse=np.array(fine.matrix_basis.inverted())
    co=np.empty((len(orig.vertices),3),'f')
    orig.vertices.foreach_get('co',co.ravel())
    P=1000.*(co@inverse[:3,:3].T+inverse[:3,3])
    gather=[];material=None
    for group,index in pieces(mesh):
        if (np.ptp(P[group,0])>800. and np.ptp(P[group,1])<3. and
                orig.materials[index].name.endswith('Chromed steel')):
            gather.append(group);material=orig.materials[index]
    assert len(gather)==n,(role,len(gather))
    mesh.verts.ensure_lookup_table()
    bmesh.ops.delete(mesh,geom=[mesh.verts[int(k)] for k in np.concatenate(gather)],context='VERTS')
    mesh.to_mesh(orig);mesh.free();orig.update()
    # Identical topology through every slide and bend, with a station
    # at every played fret and the neighbouring pad. Material reused.
    count=10
    q=np.arange(count)*(2.*pi/count)
    axis=np.stack([np.zeros(count),np.cos(q),np.sin(q)],1)
    rad=np.array([gauge(role,j) for j in range(n)])
    g=rad[:,None,None,None]*axis[None,None,:,:]
    frames=np.array([paths(role,timeline(t)) for t in range(1,673)])
    width=frames.shape[2]
    target=((frames[:,:,:,None,:]+g[None,:,:,:,:])*.001).astype('f').reshape(672,-1,3)
    faces=[]
    for i in range(n):
        base=i*width*count
        for j in range(width-1):
            o=base+j*count
            for k in range(count):
                a=o+k;b=o+(k+1)%count
                faces.append([a,b,b+count,a+count])
    title='Band  /  '+label+' • playing strings'
    me=bpy.data.meshes.new(title)
    me.from_pydata(target[0].tolist(),[],faces)
    me.materials.append(material)
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    me.update()
    obj=bpy.data.objects.new(title,me)
    main.users_collection[0].objects.link(obj)
    obj.parent=main
    obj.matrix_basis=fine.matrix_basis.copy()
    obj['Note reference']='String 1 is the highest. Shape keys are named with the film cue frame.'
    obj['Courses']=n
    obj['Section points']=width
    motion('String deflection',obj,target,role)
    main['Moving strings']=obj.name
    print('Replaced',n,'straight strings on',main.name,flush=True)

def play(sc,roles=('guitar','bass')):
    for role in roles:
        phrase(sc.objects['Live • '+role.title()])
        steel(sc,role)
    for ob in sc.objects:
        if ob.name.startswith('Live ') and ob.get('Role') in ('guitar','bass','drums','vocal','keys'):
            beltline(ob)
    if sc.objects.get('Live • Drums'):rebound(sc)
    sc.frame_set(sc.frame_current)

def beltline(o):
    """Lay the belt and the upper trouser panels in the moving pelvis plane.

    The bottom runs just above the hip. The crown slips inside the coat.
    Studs and buckle keep their positions relative to the leather.
    """
    from drape import coordinates
    if o.get('Belt fitting'):return
    role=o['Role']
    z=regions(o)
    idx=np.flatnonzero(z=='Layers')[-236:]
    assert len(idx)==236 and (np.diff(idx)==1).all()
    waist=np.flatnonzero(z=='Waist')
    slim=role in ('bass','vocal')
    seated=role=='drums'
    assert len(waist)==(48 if seated else 32)
    if not seated:
        hips=np.stack([np.flatnonzero(z=='Leg.'+s)[:22].reshape(2,11) for s in 'LR'])
    rest=coordinates(o.data.vertices)[idx].astype(float)
    h=(rest[:,2]-rest[:16,2].mean())/.05
    assert abs(h[:16]).max()<.012 and abs(h[32:48]-1).max()<.012
    old_w=.1506 if slim else .1688
    bottom,top=(.157,.140) if slim else ((.179,.168) if seated else (.174,.162))
    rise=.004 if role=='vocal' else -.003
    # The first strip folds under the outer leather. The second is its face.
    contour=h.copy()
    contour[:32]=0.
    contour[32:48]=1.
    for state in [o.data.vertices]+[key.data for key in o.data.shape_keys.key_blocks]:
        p=coordinates(state)
        k=p[idx].astype(float)
        loops=k[:48].reshape(3,16,3)
        u=loops[:,0,:2]-loops[:,8,:2]
        u/=np.linalg.norm(u,axis=1,keepdims=True)
        c=loops[:,:,:2].mean(axis=1)
        def fixed(t):
            t=np.asarray(t).ravel()[:,None]
            a=u[0]+t*(u[2]-u[0])
            a/=np.linalg.norm(a,axis=1,keepdims=True)
            b=np.stack([-a[:,1],a[:,0]],1)
            return a,b,c[0]+t*(c[2]-c[0])
        a,b,centre=fixed(h)
        d=k[:,:2]-centre
        dx=(d*a).sum(1)*(bottom+(top-bottom)*contour)/old_w
        dy=(d*b).sum(1)*(.119-.008*contour)/(.129-.0055*h)-.007+.001*contour
        # The rail on the front of the belt is straight. Press the middle
        # of the leather flat beneath it. The studs follow the leather,
        # and the two side returns of the buckle meet the belt behind it.
        front=(dy>0.)&(np.arange(len(dy))<188)
        dy[front]-=.00225*np.maximum(0.,1.-abs(dx[front])/.062)
        dy[-48:]-=.00435+.00355*contour[-48:]
        posts=dy[-24:].reshape(4,6)
        depth=posts-posts.mean(1)[:,None]
        posts+=1.8*np.minimum(depth,0.)
        A,B,C=fixed(contour)
        k[:,:2]=C+dx[:,None]*A+dy[:,None]*B
        k[:,2]+=rise+.041*contour-.05*h
        k[:16,:2]=c[0]+(k[16:32,:2]-c[0])*.913
        k[:16,2]=k[16:32,2]+.0011
        p[idx]=k
        def lining(loop,rx,ry):
            q=loop.ravel()
            t=(p[q,2]-k[16:32,2].mean())/.041
            a,b,centre=fixed(t)
            d=p[q,:2]-centre
            x=(d*a).sum(1)
            y=(d*b).sum(1)+.007-.001*t
            scale=np.minimum(1.,1./np.maximum(.1,np.hypot(x/rx,y/ry)))
            p[q,:2]=centre+a*(x*scale)[:,None]+b*(y*scale-.007+.001*t)[:,None]
        lining(waist[-16:],top-.014,.102)
        lining(waist[-32:-16],bottom-(.006 if seated else .013),.108)
        if not seated:
            # Extra room for the singer's larger hip turn and knee lift.
            ease=.0038 if role=='vocal' else .00185
            lining(hips[:,0],top-.016-ease,.099-ease)
            lining(hips[:,1],bottom-.004-.82*ease,.115-.82*ease)
        state.foreach_set('co',p.ravel())
    o.data.update()
    o['Belt fitting']='Crown beneath the hem • buckle, studs and leather as one assembly.'

def solo_angles(sc):
    """Reveal the performers from details of their instruments.

    The rhythm camera has a hard cut on the snare at 116.5 s. The
    discontinuity is between shutter intervals. Its aim, position and
    lens are ordinary keys, so each side can be edited independently.
    """
    lead=[
        (2689, (-3.098438, -17.663334, 2.185749), (-2.885529, -18.550685, 2.26121), 83.95906),
        (2697, (-3.074681, -17.582556, 2.200739), (-2.876587, -18.563514, 2.263084), 80.7916),
        (2705, (-3.030099, -17.397124, 2.247137), (-2.85889, -18.588904, 2.283611), 74.53688),
        (2713, (-2.947253, -17.101908, 2.333882), (-2.836329, -18.621272, 2.319688), 67.17584),
        (2721, (-2.808708, -16.710908, 2.463152), (-2.812795, -18.655036, 2.362429), 60.25906),
        (2729, (-2.615515, -16.289294, 2.624087), (-2.79218, -18.684613, 2.402949), 54.8188),
        (2737, (-2.411838, -15.96971, 2.778032), (-2.778374, -18.704421, 2.432362), 51.53058),
        (2745, (-2.28109, -15.892046, 2.863525), (-2.774312, -18.710249, 2.442), 50.76431),
        (2753, (-2.228848, -15.867133, 2.893507), (-2.772656, -18.712624, 2.442), 50.59186),
        (2761, (-2.192, -15.838, 2.915), (-2.771, -18.715, 2.442), 50.42),
    ]
    bass=[
        (2761, (1.8988, -18.09284, 1.90835), (2.57126, -18.66434, 2.15563), 78),
        (2779, (1.85298, -18.22139, 1.94633), (2.56673, -18.66531, 2.15753), 78),
        (2796, (1.80599, -18.27793, 2.0176), (2.55678, -18.66743, 2.16171), 78),
    ]
    drums=[
        (2797, (-0.257, -19.4485, 3.482), (-0.6595, -21.807, 2.2615), 38.9575),
        (2833, (-1.11, -19.611, 3.181), (-0.641, -21.847, 2.276), 39.115),
    ]
    # Keep both sides of the cut outside the shutter of either frame.
    cut=drums[0][0]
    def track(cam,rows,stop,split=False):
        view=cam.parent
        target=cam.constraints[0].target
        def curves(block):
            ad=block.animation_data
            return ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
        for obj,channel,i in [(view,'location',1),(target,'location',2),(cam.data,'lens',3)]:
            paths=[q for q in curves(obj) if q.data_path==channel]
            assert len(paths)==(1 if i==3 else 3)
            for q in paths:
                def val(r):
                    return r[i] if i==3 else r[i][q.array_index]
                values=[(float(r[0]),val(r)) for r in rows]
                if split:
                    j=len(bass)
                    def between(k,l,t):return (t,values[k][1]+(t-values[k][0])*(values[l][1]-values[k][1])/(values[l][0]-values[k][0]))
                    values[j:j]=[between(j-1,j-2,cut-.67),between(j,j+1,cut-.33)]
                keys=q.keyframe_points
                keys.clear()
                keys.add(len(values))
                for k,pt in enumerate(keys):
                    pt.co=values[k]
                    pt.interpolation='BEZIER'
                    terminal=k in (0,len(values)-1)
                    if split and k in (j-1,j,j+1,j+2):
                        terminal=True
                        if k==j:pt.interpolation='CONSTANT'
                    pt.handle_left_type=pt.handle_right_type='VECTOR' if terminal else 'AUTO_CLAMPED'
                q.update()
            obj.update_tag()
        cam.data.dof.aperture_fstop=stop
        # The original empty follows the moving look target. Its local
        # offset is free for a separate pull without changing the framing.
        mark=cam.data.dof.focus_object
        assert mark and mark!=target and not mark.animation_data
        if split:mark.name='Focus  |  Bass • pickups to drums'
        mark.parent=target
        mark.matrix_parent_inverse.identity()
        mark.location=(0.,0.,0.)
        mark['Use']='Focus offset. Move this mark to change focus independently of Aim.'
        mark.update_tag()
        cam.data.dof.use_dof=True
        cam.data.update_tag()
    camera={m.frame:m.camera for m in sc.timeline_markers if m.camera}
    six,kit=camera[2689],camera[2761]
    track(six,lead,8.6)
    track(kit,bass+drums,9.6,True)
    six['Playing margin']='From the bend at the twelfth fret to the full instrument.'
    kit['Performance cut']='Bass through frame '+str(cut-1)+' • drums from '+str(cut)+'.'
    sc.frame_set(sc.frame_current)


def rebound(sc):
    """Roll the matched grips about the two moving sticks.
    Retain the recorded tip paths and solve both arms in each pose.
    """
    from mathutils import Quaternion
    artist=sc.objects['Live • Drums']
    if artist.get('Rebound'):return
    zones=regions(artist)
    rest,fw=template('m')
    _,rv,M=anatomy('m')
    z=rest[:,2]
    fabric=section(artist.data,zones=='Coat')[1]
    names=[];parts=[];all_ids=[]
    for j,side in enumerate('RL'):
        rod=sc.objects['Band | drumstick '+('snare' if side=='R' else 'hi-hat')]
        action=rod.animation_data
        fc=action.action.layers[0].strips[0].channelbag(action.action_slot).fcurves
        def channels(k):return sorted([t for t in fc if t.data_path==k],key=lambda v:v.array_index)
        location,spin=channels('location'),channels('rotation_quaternion')
        local=np.array(artist.matrix_world.inverted()@rod.parent.matrix_world@rod.matrix_parent_inverse)
        assert np.allclose(local[:3,:3],np.eye(3),atol=1.e-5)
        # Tune the small allowance for the tapered, turned shaft.
        mod=artist.modifiers['Finish / grip • '+side]
        n=next(k for k in mod.node_group.nodes if k.label=='Contact depth')
        n.inputs[0].default_value=.008109
        if side=='R':
            # Broaden the snare bead without moving either endpoint. Its
            # lowest point now meets the head on each of the four strikes.
            from drape import coordinates
            v=coordinates(rod.data.vertices)
            assert v.shape==(122,3) and np.isclose(v[40:82,2].mean(),.292,atol=1.e-5)
            v[40:82,:2]*=1.1925
            rod.data.vertices.foreach_set('co',v.ravel())
            rod.data.update()
        sleeve=fabric[j]
        arm=np.flatnonzero(zones=='Arm.'+side)
        fingers=np.flatnonzero(zones=='Fingers.'+side)
        assert arm[-1]+1==fingers[0] and len(fingers)==1649 and len(arm)>=372
        surface=np.r_[arm[-372:],fingers];hardware=arm[:-372]
        tags=['Upper arm.'+side,'Forearm.'+side,'Hand.'+side]
        names.extend(tags)
        parts.append((side,surface,sleeve,hardware,tags,location,spin,local[:3,3]))
        all_ids.append(np.r_[surface,sleeve.ravel(),hardware])
    ids=np.concatenate(all_ids)
    assert len(np.unique(ids))==len(ids)
    rig=Dressing(artist,ids)
    posed={}
    def beat(p,f,J):
        result={}
        for side,skin,sleeve,hardware,tags,loc,spin,offset in parts:
            roll,weight=((-44.,.28) if side=='R' else (28.,.23))
            s,e,w=[1000.*np.asarray(J[t].translation) for t in tags]
            c=1000.*(offset+np.array([v.evaluate(f)for v in loc]))
            assert 85.<np.linalg.norm(w-c)<109.,(f,w,c)
            axis=np.asarray(Quaternion([v.evaluate(f)for v in spin]).normalized().to_matrix())[:,2]
            # Normal roll of the forearm. Keep the fulcrum under the index finger.
            old=p[skin]*1000.
            prev=rot(rigid(old,'m')[0])
            H=np.asarray(Quaternion(axis,roll*pi/180.).to_matrix())
            target=c+H@(w-c)
            Q=prev@H.T
            r,l=323.,266.
            line=target-s
            d=np.linalg.norm(line)
            u=unit(line)
            height=.5*(d+(r*r-l*l)/d)
            ideal=mix(e,target-l*Q[2],weight)
            elbow=s+u*height+unit(ideal-s-u*((ideal-s)@u))*np.sqrt(r*r-height*height)
            B=turn(e-s,elbow-s)
            A=turn(w-e,target-elbow)
            if side not in posed:posed[side]=Q@np.array(J[tags[-1]].to_3x3())
            face=Q.T@posed[side]@np.asarray(J[tags[-1]].to_3x3()).T
            for k,T in zip(tags,(around(B,s,s,.001),around(A,e,elbow,.001),around(face,w,target,.001))):
                result[k]=T
            def upper(x):return s+(x-s)@B.T
            def lower(x):return elbow+(x-e)@A.T
            cloth=p[sleeve]*1000.
            assert len(sleeve)==8
            rings=np.r_[knots(10,False)[:5],.48,.535,.54][:,None]
            p[sleeve]=.001*mix(cloth,upper(cloth),smooth((rings-.006)/.216))
            if len(hardware):p[hardware]=.001*lower(p[hardware]*1000.)
            fore=unit(target-elbow)
            travel=(l-np.linalg.norm(w-e))*np.clip(rv[:,2],0.,1.)
            arm=mix(upper(old),lower(old)+travel[:,None]*fore,M[:,0])
            L=Q@turn(Q[2],fore).T
            q=rest.copy()
            q[:,0]+=2.65*smooth((-z-16.)/71.)
            q[:,1]+=2.75*smooth((-z-4.)/34.)
            amount=smooth((z+37.)/71.)
            along=unit(mix(np.broadcast_to(fore,(len(z),3)),Q[2],amount))
            outer=unit(mix(np.broadcast_to(L[0],(len(z),3)),Q[0],amount))
            inward=unit(np.cross(along,outer))*np.sign(np.linalg.det(Q))
            outer=unit(np.cross(inward,along))*np.sign(np.linalg.det(Q))
            bridge=target+q[:,0:1]*outer+q[:,1:2]*inward
            bridge+=np.minimum(z,0.)[:,None]*fore+np.maximum(z,0.)[:,None]*Q[2]
            bridge+=(8.7*np.maximum(0.,1.-abs(z)/37.)**2)[:,None]*(Q[2]-fore)
            contour=mix(arm,bridge,smooth((z+131.)/86.))
            hand=target+(old-w)@H.T
            fingers=hand[372:]
            grip=fw[:,:,2]
            thumb=fingers[grip[:,0]>.6].mean(0)-c
            pinch=unit(thumb-axis*(thumb@axis))
            fingers-=((3.67 if side=='R' else 2.75)*(fw[:,0,1]*.56+grip[:,0]))[:,None]*pinch
            final=mix(contour,hand,smooth((z-1.)/27.))
            relax(final,.52*smooth((z+52.)/30.)*smooth((43.-z)/21.),8)
            p[skin]=.001*final
        return result
    rig.retarget(beat,names)
    # Use the same interpolation as the sticks across the fast rebound.
    for name in names:
        for fc in rig.bones[name][-1]:
            for point in fc.keyframe_points:point.interpolation='LINEAR'
            fc.update()
    artist.parent.update_tag()
    artist['Rebound']='Grip about the snare and hi-hat fulcrums. Both elbow paths follow the moving hands.'
