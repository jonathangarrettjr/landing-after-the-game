"""Upper-body acting for the court, in the moving axes of each shirt.
Lengths are at a nominal 1.78 metres before the character's overall scale.
Elevation starts with the upper arm hanging down. The forearm swings about a
moving elbow hinge. All curves are periodic and use the actor's original beat.
"""
import math as _gesture_math
from random import Random as _GestureRandom

def supporter_segments(seed,female):
    # One set of proportions for both sides, irrespective of pose or time.
    build=_GestureRandom(seed^0xB2437)
    return ((.305 if female else .314)+build.uniform(-.004,.004),
            (.245 if female else .253)+build.uniform(-.003,.003))

def supporter_action(seed,role,side,d):
    g=_GestureRandom(seed^0xA145)
    if role=='cheer':
        lead=g.choice(('wave','salute','pump','wave','salute','pump','bounce','reach'))
        second=g.choice(('rhythm','ease','pump','salute','rhythm','bounce','wave','ease','rhythm'))
    else:
        lead=g.choice(('bounce','wave','rhythm','bounce','pump','rhythm','reach','ease'))
        second=g.choice(('ease','rhythm','ease','bounce','rhythm','ease','groove','groove'))
    # A call with one hand often gets a reply on the next downbeat.
    if second==lead and lead in ('wave','salute','pump'):second='bounce'
    if seed==78485099215:lead,second='wave','rhythm'
    if seed==61537:lead,second='pump','bounce'
    return lead if d==side else second

def supporter_arm(seed,female,d,role,side,t,turn,base):
    m=_gesture_math
    s,c=m.sin,m.cos
    action=supporter_action(seed,role,side,d)
    # Different hands can follow the same beat a little early or a little late.
    r=_GestureRandom(seed+41578*d).uniform
    p=t+(r(-.5,.5) if d==side else r(-2.5,2.5))
    nod=s(p+.3)
    accent=.68*s(2.*p-.22)+.32*nod
    swing=.72*c(p-.53)+.28*s(2*p+.81)
    if action=='wave':
        up=r(113,137)+21*nod+7*accent
        az=r(43,62)+9*swing
        bend=r(174,188)-up+7*swing
        curl=18+26*s(p+.64)+12*accent
    elif action=='salute':
        up=r(103,138)+18*nod+9*accent
        az=r(27,56)+5*swing
        bend=r(167,184)-up+4*swing
        curl=22+10*s(p+.86)
    elif action=='pump':
        up=r(94,122)+29*accent+13*nod
        az=r(27,51)+7*swing
        bend=r(172,184)-up+8*c(2.*p)
        curl=10+12*nod
    elif action=='bounce':
        up=r(63,92)+18*accent+12*nod
        az=r(33,56)+10*swing
        bend=r(73,94)-15*accent+6*c(p)
        curl=r(18,33)+11*s(p+1.02)
    elif action=='reach':
        up=r(99,121)+14*nod+9*accent
        az=r(23,42)+9*swing
        bend=r(33,51)-11*nod+9*c(2*p)
        curl=r(15,35)+9*nod
    elif action=='rhythm':
        up=r(31,54)+10*nod+9*accent
        az=r(34,58)+8*swing
        bend=r(76,91)+10*accent-6*nod
        curl=r(37,49)+14*s(p-.33)
    elif action=='groove':
        up=r(22,37)+7*accent
        az=r(42,65)+11*swing
        bend=r(47,68)+16*accent+9*swing
        curl=26+13*nod
    else:
        up=r(14,21)+3*nod+3*accent
        az=r(52,76)+7*swing
        bend=r(18,42)+7*accent+3*nod
        curl=48+11*swing
    # Slightly lift and protract the shoulder girdle as the humerus rises.
    # The first sleeve rows move with the deltoid and meet the existing yoke.
    lift=(1.-c(m.radians(up)))*.5
    e,a,b,q=map(m.radians,(up,az,max(13.,min(103.,bend)),curl))
    outward,forward=(-.005*lift*d,.004+.024*lift*c(a))
    h=(base[0]+outward*c(turn)-forward*s(turn),
       base[1]+outward*s(turn)+forward*c(turn),base[2]+.005+.039*lift)
    upper=(s(e)*s(a),s(e)*c(a),-c(e))
    tangent=(c(e)*s(a),c(e)*c(a),s(e))
    inside=(-c(a),s(a),0.)
    lower=tuple(u*c(b)+(v*c(q)+w*s(q))*s(b) for u,v,w in zip(upper,tangent,inside))
    def extend(x,axis,dist):
        right,front,z=axis
        return (x[0]+dist*(right*d*c(turn)-front*s(turn)),
                x[1]+dist*(right*d*s(turn)+front*c(turn)),x[2]+dist*z)
    l0,l1=supporter_segments(seed,female)
    elbow=extend(h,upper,l0)
    # The sleeve sweep ends at a virtual palm. Its .829 station is the wrist.
    return h,elbow,extend(elbow,lower,l1/.829),action

def record_phone(seed,female,d,turn,base,palm):
    m=_gesture_math
    # Solve the phone, hand and forearm together. Keep a few degrees of
    # flexion at full extension and ease in before reaching the limit.
    shoulder=(base[0]-.016*m.sin(turn),base[1]+.016*m.cos(turn),base[2]+.025)
    delta=tuple(a+b-h for a,b,h in zip(palm,(.059*d,-.027,.004),shoulder))
    reach=m.sqrt(sum(k*k for k in delta))
    upper,lower=supporter_segments(seed,female)
    limit=upper+lower-.008
    if reach<.343:
        palm=tuple(g+x*(.343/reach-1.) for g,x in zip(palm,delta))
    width=.052
    if reach>limit-width:
        dist=limit-width*m.exp((limit-width-reach)/width)
        palm=tuple(g+x*(dist/reach-1.) for g,x in zip(palm,delta))
    return shoulder,palm

def supporter_hand(action,seed,d,phase):
    """Articulate the hand in the elbow's transported frame."""
    if not action:return 'free',0.
    g=_GestureRandom(seed-929*d)
    if action=='pump':kind='fist'
    elif action=='salute':kind=g.choice(('one','fist','one','fist','open'))
    elif action=='wave':kind='open'
    elif action=='rhythm':kind=g.choice(('loose','fist','loose','curl'))
    elif action=='bounce':kind=g.choice(('one','fist','curl','loose','open'))
    elif action=='reach':kind=g.choice(('one','open','open'))
    else:kind='loose'
    base=g.uniform(-.42,.17) if kind in ('one','fist') else g.uniform(-.15,.6)
    if action=='ease':base=g.uniform(.28,.59)
    spin=g.uniform(0.,6.28)
    turn=base+.12*_gesture_math.sin(phase+spin)+.057*_gesture_math.cos(2.*phase-spin)
    return kind,turn
