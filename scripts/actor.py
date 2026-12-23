loadfile('harness.py')
loadfile('casework.py')
loadfile('salon.py')
loadfile('falls.py')
loadfile('applause.py')
loadfile('wrists.py')
loadfile('shoelast.py')
loadfile('tailor.py')
loadfile('cap.py')
"""Procedural figurines for the Jacksonville Landing night scene.

Each person is built in metres (local +Y forward, +X right). Positions of
wrists, sleeves, hair, garment panels and digits derive from a single pose.
Uses mesh, poly, box, rod, ball and mat supplied by the scene builder.
"""

def pose_mesh(x, y, z, a, pose='watch', team=None, close=False, h=None, sex=None,
           seed=None, hands=None, frame=0., period=48.):
    """Seat a drummer or stand a fan at xyz, facing (cos(a),sin(a),0).
    hands=(right,left) overrides either palm position at 1.78 m model scale.
    """
    import random as rng
    from math import cos, sin, pi, sqrt
    if seed is None:
        seed = int(1000*x) * 73856093 ^ int(1000*y) * 19349663 ^ int(1000*z) * 83492791
    r = rng.Random(seed)
    pick, u, prob = r.choice, r.uniform, r.random
    team = (team or pick(['GA', 'FL'])).upper()
    band = team == 'BAND'
    female = (sex or pick('mf')).lower()[0] == 'f'
    h = h or (u(1.56, 1.75) if female else u(1.69, 1.94))
    scale = h / 1.78
    width = u(.916, 1.057) if female else u(.931, 1.068)
    physique=math.sin(.73623*seed)*.241+math.cos(.2761*seed)*.143+.093+(.41 if seed%7==1 else .0)
    if seed in (7801,308):physique=.176 if seed==7801 else -.067
    if band:
        width = .907 if female else 1.017
    facing_x, facing_y = cos(a), sin(a)
    def W(p):
        i, j, k = p
        return x + (facing_y*i+facing_x*j)*scale, y + (-facing_x*i+facing_y*j)*scale, z + (k+lift)*scale

    def M(col):
        return mat('Fans • ' + col, '#'+col, .68)
    skin = M(pick(['7B4633','B66C4A','84503E','663D31','F6BA90','EFAB86','D98D67','D79870','A66547','EDB290','5B362B']))
    if close or band:skin=skin_finish(skin,band)
    hair = M(pick(['302221','281E20','D2954F','462822','1B161C','5C3629','9A643F','291D1D','DCB37D','17141B']))
    black, white = M('15141B'), M('F5F3E6')
    if team in ('GA','UGA','GEORGIA','G'):
        main, accent = M(pick(['ED182C','D91027','E50020'])), black
    else:
        main, accent = M('FF611D'), M(pick(['1A4DC0','1743AE','164FE1']))
    top = pick([main, main, main, accent, accent, white])
    trim = accent if top == main else main
    if band:
        top = black if pose != 'vocal' else M('F5E0BC')
        trim = M('A47038')
    jersey = not band and prob() < .506
    pants = black if band else M(pick(['374866','283044','15141B','D4BB8F','5A7292','243049','957D64','303544']))
    skirt = female and not band and prob() < .18
    shorts = not skirt and not band and prob() < .38
    sleeve = 'long' if prob() < .18 else 'short'
    if female and not jersey and not band and prob() < .42:
        sleeve = 'tank'
    shoe = black if band else pick([black,white,white,trim])
    if pose=='transit':
        jersey=seed in (7801,308) or seed%4!=1;skirt=False
        shorts=shorts and seed%3==0
        if seed==7801:top=main;trim=black;hair=M('301b14');pants=M('324463')
        if seed==308:pants=M('303454');hair=M('56291A')
    crew=team in ('GATE','HELP','STAND')
    if crew:
        main,accent,trim=M('151F29'),M('F3C73B'),M('E5D9C3')
        if team=='HELP':main,accent=M('214989'),M('F2B151')
        if team=='STAND':main,accent=M('16504E'),M('E1D3AE')
        top=main;sleeve='short';jersey=False
        pants=M('AF9677') if seed%2 else M('20222B')
        shorts=skirt=False;shoe=M('192633')
    clothing=rng.Random(seed^200841)
    # Casual layers and supporter colours. Vary game shirts with denim, polos,
    # cream knitwear and a few employees in uniform on the edge of the court.
    casual=not (crew or band or jersey)
    polo=casual and close and (seed%4==1 or seed%9==2) and sleeve!='tank'
    hoodie=casual and close and not polo and seed%7 in (1,3) and not skirt
    if hoodie:
        sleeve='long'
        if seed%2:top=M(clothing.choice(['212539','746e74','313544','3d4044','1d2435']))
    elif casual and seed%17 in (0,3,7):
        top=M(clothing.choice(['222b42','f2ebda','484555','454145','7f8790','413637','ceb99b']))
    if not band and not crew and not close and seed%9==1 and pose!='transit':jersey=False
    if pose=='transit' and seed in (7801,308):
        top=main if seed==7801 else accent
        sleeve='short'
    N = 22 if band else 16 if close else 10
    L = 14 if band else 10 if close else 7
    circle = {}
    def unit(n):
        if n not in circle:
            circle[n] = [(cos(2*pi*i/n),sin(2*pi*i/n)) for i in range(n)]
        return circle[n]
    def mix(p,q,t):
        return tuple((1-t)*i+t*j for i,j in zip(p,q))
    def sub(p,q):
        return tuple(i-j for i,j in zip(p,q))
    def offset(p,d,t):
        return tuple(i+t*j for i,j in zip(p,d))
    def dot(p,q):
        return sum(i*j for i,j in zip(p,q))
    def norm(p):
        return sqrt(dot(p,p))
    def direction(p):
        length = max(.00001,norm(p))
        return tuple(i / length for i in p)
    def cross(p,q):
        i,j,k=p
        l,m,n=q
        return j*n-k*m,k*l-i*n,i*m-j*l
    def loft(rows,m,cap=True,smooth=True):
        """Rows ordered along axis, each ccw when viewed back toward start."""
        n = len(rows[0])
        verts = [W(v) for row in rows for v in row]
        ff = []
        if cap:
            ff.append(tuple(range(n-1,-1,-1)))
        for base in range(0,len(verts)-n,n):
            for j in range(n):
                b = base + (j+1)%n
                ff.append((base+j,b,b+n,base+j+n))
        if cap:
            ff.append(tuple(range(len(verts)-n,len(verts))))
        mesh(verts,ff,m,smooth=smooth)
    def oval(p,rx,ry,n=N,yaw=0):
        i,j,k = p
        ca,sa = cos(yaw),sin(yaw)
        return [(i+rx*f*ca-ry*g*sa,j+ry*g*ca+rx*f*sa,k) for f,g in unit(n)]
    def tube(p,q,profile,m,n=L,smooth=True):
        d = direction(sub(q,p))
        left = direction(cross((0,1,0) if abs(d[1])<.95 else (1,0,0), d))
        fore = cross(d,left)
        rows=[]
        for t,rad in profile:
            center=mix(p,q,t)
            rows.append([offset(offset(center,left,f*rad),fore,g*rad) for f,g in unit(n)])
        loft(rows,m,True,smooth)
    def bead(p,size,m,n=8,rings=4,yaw=0):
        ball(W(p),tuple(scale*w for w in size),m,n,rings,a-pi/2+yaw)
    def stick(p,q,rad,m,n=6):
        rod(W(p),W(q),rad*scale,m,n)

    # Spine and pelvis. Compress the legs during a step or dance.
    seated = pose in ('drums','sit')
    walking = pose=='walk'
    rocking = pose in ('dance','cheer')
    side = pick([-1,1])
    stride = side*u(.185,.31) if walking else u(-.085,.085)
    spread = u(.095,.16)
    sway = u(-.05,.05)
    dip = u(.0,.025)
    pitch = u(-.035,.065)
    twist = u(-.18,.18)
    if walking:
        spread = .084
        dip = .046
        pitch = .063
        twist = -.15 * side
    elif rocking:
        spread = u(.15,.245)
        sway = u(.05,.135)*side
        dip = u(.035,.112)
        pitch = u(-.13,.105)
        twist = u(-.37,.37)
    elif pose=='lean':
        pitch = .275
        dip = .083
        twist *= .45
    if band:
        spread = .18 if seated else u(.155,.21)
        sway = pitch = twist = 0.
        dip = .38 if seated else 0.
    rider=66893<=seed<=66898
    if rider:
        stride=.001;spread=.112
    if 40460<=seed<=41080 and 15.2<abs(record['origin'][0])<21.1:
        spread=.0917
    anim=rng.Random(seed ^ 314159)
    def rr(lo,hi):return anim.uniform(lo,hi)
    ph=rr(-pi,pi)
    beat=2*pi*frame/12
    phase=2*pi*frame/period
    timewave=phase+ph
    singing=0.
    blink=max(0.,(cos(timewave-.81)-.98)*50.) if close else 0.
    nod_extra=.045*sin(timewave*2)+.025*sin(timewave)
    yaw_extra=.185*sin(timewave)
    stance=0.
    lift=0.
    if band:
        # The close-up of the drummer is three seconds long. Let him glance
        # back toward the snare and blink as he turns, instead of at centre frame.
        if pose=='drums':blink=.9*max(0.,(cos(phase+.655)-.986)/.014)
        if pose=='vocal':
            sway,pitch,dip=vocal_motion(frame)
            yaw_extra=.102*sin(phase*4+.6)+.193*sin(phase)-.056*cos(3*phase)
            nod_extra=-.046+.075*sin(phase*6)+.026*cos(beat)+.105*cos(2*phase+.29)
            singing=.058+.797*max(0.,.51+.34*sin(beat+1.17)+.287*cos(phase*12)+.109*sin(phase*33))*(1.-.97*max(0,cos(3*phase+.97))**4)
        else:
            rad=.032 if pose in ('guitar','bass') else .023
            sway=rad*sin(phase+ph)
            pitch=rad*.66*(1+sin(phase*2+ph))
            dip+=.012*(1+sin(beat+ph))
            twist=.051*sin(phase+ph)
            yaw_extra=.18*sin(phase+ph)+.07*cos(phase*2)
            nod_extra=-.25+.13*sin(phase*2)+.105*cos(beat+ph)
            if pose=='drums':
                nod_extra+=.163+.039*cos(phase*3+.77)
                yaw_extra-=.116*cos(phase*2+.4)
                singing=.04+.19*max(0.,sin(phase*3+1.14))
            if pose=='guitar':singing=.04+.1*max(0.,sin(phase*3-.18))
            if pose=='guitar':
                nod_extra+=.132*cos(phase-.592)
                yaw_extra+=.216*sin(phase*2+.489)
        hands=band_hands(pose,hands,frame)
    elif pose=='transit':
        walking=True
        spread=.048 if female else .061
        stride=.268*cos(phase)
        twist=.119*cos(phase-.18)
        sway=.023*sin(phase-.097)
        dip=.016+.027*cos(phase)**2
        pitch=.045+.009*sin(phase*2.)
        nod_extra=.035*sin(phase*2)
        yaw_extra=.061*sin(phase)+.041*cos(2*phase*1.)
        if record['period']>period:
            # Stagger conversation, eye saccade and nod over three strides.
            # The passer-by facing the camera gets just one blink per beat.
            track=phase/3.
            partner={7801:1,308:-1,6817:-1,1462:-1,2335:1,9961:1}[seed]
            if sin(a)>0:partner*=-1
            listen=track+{7801:-.34,308:.738,6817:.103,9961:.982,1462:1.93,2335:2.817}[seed]
            turn=(.5+.5*cos(listen))**1.41
            speaking=(.5+.5*cos(listen-.926))**1.7
            twist+=partner*(.032+.053*turn)
            nod_extra=.021*sin(phase*2)+.047*sin(listen-.51)
            yaw_extra=partner*(.068+.446*turn)+.037*sin(phase+.31)
            blink=max(0.,(cos(track-ph-.817)-.9862)/.0138)**1.27
            singing=.024+speaking*(.164+.299*max(0.,cos(5*listen+.381))+.176*max(0.,cos(8*listen)))
        elif seed in [83168,42167,76001,76002]:
            partner={7801:-1,308:1,83168:1,42167:-1,76001:1,76002:-1}[seed]
            yaw_extra+=partner*(.205+.099*cos(phase+.917))
            twist+=partner*.095
            singing=.23*max(0.,cos(phase*2+.61))
    elif rocking:
        drift=rr(-.64,.64)
        # A breath between moves, different for every group.
        singing=.05+.57*max(0.,cos(phase*2+ph))**1.4
        t=phase+ph
        wave=sin(t*2+drift)+.14*sin(t*3)
        amp=rr(.049,.101)
        sway=.026*side+amp*wave
        stance=amp*.49*sin(t*2-.44+drift)
        pitch=.014+rr(.025,.065)*sin(t*2+1.46)
        twist=.127*side+rr(.14,.312)*sin(2*t+.42)
        dip=.017+rr(.045,.098)*(.5+.47*cos(t*4+drift)+.03*sin(t*2))
        yaw_extra=-twist*.51+.18*sin(t)
        nod_extra=.075*cos(t*4-.6)
        if pose=='cheer' and anim.random()<.316:
            lift=.087*max(0,cos(2*t+drift+pi))**2
    elif pose=='sit':
        dip=.306+.007*cos(timewave)
        pitch=.13+.094*cos(timewave)
        sway=.033*cos(timewave*2)
        twist=.174*sin(timewave)
        yaw_extra=.2*sin(timewave+.51)
        nod_extra=-.116+.12*cos(timewave)
        singing=.26*max(0,sin(timewave*3))
        shorts=not female and seed%5==1
        skirt=False
    elif pose=='chat':
        pitch+=.035*sin(timewave)
        sway+=.043*cos(timewave)
        twist+=.22*sin(timewave+.42)
        dip+=.009*(1+cos(timewave*2))
        yaw_extra=.35*cos(timewave-.74)
        nod_extra=.095*sin(timewave*3)-.055
        singing=.4*max(0,sin(timewave*4))
    elif pose=='lean':
        pitch+=.028*cos(timewave)
        sway+=.034*sin(timewave)
        yaw_extra=.38*cos(timewave)
    else:
        pitch+=.023*sin(timewave)
        sway+=.038*cos(timewave)
        twist+=.105*sin(timewave+.74)
        dip+=.011*(1+cos(timewave*2))
        if pose=='watch' and seed%4 in (1,2):
            look=(.5+.5*cos(timewave-.717))**3
            yaw_extra+=side*.518*look
            twist+=side*.126*look
            nod_extra-=.046*look
        if pose=='phone':nod_extra=-.157+.072*cos(timewave*2)
        if pose=='drink':nod_extra+=.22*max(0,cos(timewave))**4

    def body(i,j,k):
        f = max(-.161,(k-.922)/.51)
        angle = twist*min(1,max(0.,f))
        return (stance+sway*min(1.,f)+i*cos(angle)-j*sin(angle),
                pitch*f + i*sin(angle)+j*cos(angle), k-dip)
    side_tag=lambda d:'.L' if d<0 else '.R'
    joint('Hips',W(body(0,0,.82)),W(body(0,0,.99)),lat=W(body(.18,0,.82)))
    joint('Spine',W(body(0,0,.932)),W(body(0,0,1.489)),'Hips',W(body(.23,0,.932)))
    cut_at('Waist')
    # Trousers and seated/standing legs. Tailoring follows the joint lines.
    cut = rng.Random(int(seed) ^ 0x58A7)
    dress = band or close
    if band:
        sleeve='long' if pose in ('vocal','guitar','keys') else 'short'
        skirt=shorts=False
        palette = {'vocal': ('821B30','F4D9AA','201C26'),
                   'guitar': ('28405E','A5B2B5','1B212B'),
                   'bass': ('162236','EFD8B4','304256'),
                   'keys': ('592344','B6AC8A','252231'),
                   'drums': ('1C2028','865241','3E5269')}
        top,trim,pants = [M(k) for k in palette[pose]]
        shoe=mat('Wardrobe / leather boots','#28191E',.36,.06)
    if dress:
        if top==main:main=woven(main)
        if top==accent:accent=woven(accent)
        if top==white:white=woven(white)
        top,pants,trim=[woven(m) for m in (top,pants,trim)]
        edge = M('D9D5C9')
        stud = mat('Wardrobe / polished brass','#D6A04B',.23,.75)
    if not dress:
        top,pants=woven(top),woven(pants)
    FN=20 if band else 12 if close else 8
    fitted = female or (band and not seated)
    rad = width*((.938 if female else 1.014)+.071*physique) if not band else width*(.94 if fitted else 1.035)
    pocket_w = .185 if female else .177
    def zone(k,rx,ry,back=0):
        return [body(rx*width*f,ry*g+back,k)
                for f,g in unit(16 if band else N)]
    # Transport radial frames through each bend.  One mesh per clothed joint.
    V=Vector
    def limb_guide(start,joint,finish,rest,radial,n,amp):
        p0,p1,p2=map(V,(start,joint,finish))
        u=(p1-p0).normalized();v=(p2-p1).normalized()
        A=V(rest);R=V(radial)
        R1=A.rotation_difference(u)@R
        R2=u.rotation_difference(v)@R1
        def ring(t,r,bias=1.,shift=0.,warp=0.):
            c=p0.lerp(p1,t) if t<=1 else p1.lerp(p2,t-1)
            if pose=='drink' and sleeve=='long' and abs(t-1.)<.31 and abs(rest[2])<.1:
                # Sweep an arc through the bend at the elbow rather than a
                # single miter. The inner sleeve compresses on a deep fold.
                q=(t-.69)/.62
                turn=u.rotation_difference(v)
                t0=Quaternion().slerp(turn,q)
                norm=t0@u;rad=t0@R1
                c=(p0.lerp(p1,.69)*(1.-q)**2 + p1*2.*q*(1.-q) + p1.lerp(p2,.31)*q**2)
                c+=(p1-c)*(.31*4.*q*(1-q))
            elif t<.789:norm=u;rad=R1
            elif t>1.211:norm=v;rad=R2
            else:
                norm=u.lerp(v,(t-.789)/.422).normalized()
                rad=u.rotation_difference(norm)@R1
            around=norm.cross(rad)
            return [tuple(c+rad*(r*amp*f)+around*((r*bias*g+shift)*amp)+norm*(warp*g*f*2)) for f,g in unit(n)]
        return ring
    if not skirt:
        if band and seated:loft([zone(*q) for q in [(.855,pocket_w,.114,-.009),(.914,pocket_w*.958,.116,-.006),(.977,.152,.105,0)]],pants)
        else:loft([zone(.927,pocket_w*.961,.106,-.004),zone(.968,pocket_w*.916,.105,-.003)],pants)
    if skirt:
        spread=min(spread,.12);dip=min(dip,.062)
        loft([zone(*q) for q in [(.591,.263,.236),(.604,.262,.233),
                                 (.803,.216,.176),(.876,.169,.125),(.941,.148,.101)]],trim)
        if close:
            loft([zone(.604,.264,.236),zone(.616,.26,.234)],top,False)
    for d in [-1,1]:
        su=side_tag(d)
        cut_at('Leg'+su)
        hip = stance+d*(.095 if female and not band else .089)*width,0,.90-dip
        ankle = d*spread,d*stride,.103
        footup=0.;flex=0.
        if pose=='transit':
            step=(frame/period + (.5 if d<0 else 0))%1
            footup=.073*max(0.,-sin(2*pi*step))**1.29
            # Heel leads at contact, toes leave the ground last. Pivot about
            # the sole only in the swing phase. Translation matches the strike.
            flex=.292*max(0.,-sin(2*pi*step))**.95*sin(2*pi*step+1.619)
            ankle=(d*spread,(.268-1.072*step) if step<=.5 else .268*cos(2*pi*step),.103+footup)
        if seated:
            knee = (d*.205,.419,.49) if band else (d*.147,.398,.511)
            ankle=(d*.21,.516,.103) if band else (d*.155,.393+d*.052,.103)
        else:
            bend = sqrt(max(.0005,.401**2-(norm(sub(ankle,hip))*.5)**2))
            knee = offset(mix(hip,ankle,.50), (d*(.059 if walking else .126),.964,-d*stride/.814), bend)
        joint('Thigh'+su,W(hip),W(knee),'Hips')
        joint('Shin'+su,W(knee),W(ankle),'Thigh'+su)
        ll=20 if band or record['rig'] else 16 if close else 8
        leg=limb_guide(hip,knee,ankle,(0,0,-1),(1,0,0),ll,rad)
        if not skirt:
            seat=[body(f*pocket_w*width if d*f>=0 else 0,-.113*g-.009,.855+.063*min(d*f,0)) for f,g in unit(ll)]
            step0=leg(.259,.094,1.13,.006)
            thigh=[seat,[mix(a,b,.415) for a,b in zip(seat,step0)],step0]
            if not seated:
                for i,(f,g) in enumerate(unit(ll)):
                    v0=thigh[1][i]
                    thigh[1][i]=(v0[0]+.006*f,v0[1]-.008*max(0,g),v0[2]-.009*max(0,g))
        if shorts or skirt:
            if shorts:
                hem=cut.uniform(.384,.55) if female else cut.uniform(.71,.886)
                thigh+=[leg(hem-.06,.092,1.111,.003),leg(hem-.042,.094,1.114,.002),leg(hem,.093,1.113,.002)]
                if not band:
                    ts=[.281+f*(hem-.368) for f in (.0,.349,.72,1.)] if close else [.291]
                    thigh=thigh[:3]+[leg(t,.0925+.002*sin(33*t),1.105,.004) for t in ts]+thigh[3:]
                    drape_legs(thigh,pants,d,pocket_w,ts+[hem-.06,hem-.042,hem],W,mix,leg,unit,body,seed,female,True,hem,close,band,width)
                else:loft(thigh,pants,False)
                if band:loft([thigh[-1],leg(hem-.006,.08,1.11,.002)],pants,False)
            bare=[(.28,.079,1.16),(.48,.072,1.158),(.72,.055,1.21),(.92,.048,1.057),
                  (1.01,.05,1.05),(1.09,.047,1.08),(1.28,.052,1.193),
                  (1.42,.049,1.14),(1.72,.033,1.16),(1.87,.029,1.06),(2.04,.034,1.15)]
            if not close:bare=[bare[j] for j in [0,2,4,6,9,10]]
            if shorts:
                # Tuck the quad inside the hem. Avoid buried thigh skin ever
                # escaping through the top of the shorts on long strides.
                r0=min(.071,.090-.042*hem)
                bare=[(hem-.088,r0,1.104),(hem-.034,r0+.002,1.131)]+[row for row in bare if row[0]>hem-.019]
            loft([leg(k,r,b,-.007 if k<.9 else .006 if k>1.15 else 0) for k,r,b in bare],skin,False)
            if not female and close:
                loft([leg(1.634,.043,1.196),leg(1.78,.039,1.179),leg(2.046,.041,1.19)],white,False)
                for h0 in [1.655,1.701]:
                    loft([leg(h0,.045,1.155),leg(h0+.027,.044,1.191)],trim,False)
        else:
            if dress:
                folds=[(.38,.091,1.13,.005,.01),(.568,.079,1.16,.002,.01),
                       (.738,.068,1.14,0,.009),(.785,.067,1.12,0,-.015),(.815,.07,1.09,.002,-.015),
                       (.872,.061,1.014,-.002,.016),(.913,.061,1.123,.001,.008),
                       (1.013,.058,1.11,-.002,0),(1.084,.056,1.087,.0,.004),(1.152,.061,1.044,.001,-.017),
                       (1.296,.062,1.096,.008,0),(1.56,.052,1.119,.007,0),
                       (1.731,.045,1.11,.003,.013),(1.801,.051,1.05,0,-.012),(1.852,.048,1.09,.0,-.013),
                       (1.946,.053,1.06,0,.003),(2.036,.054,1.082,-.001,.008)]
            else:folds=[(.518,.083,1.16),(.86,.065,1.119),(1.,.062,1.1),(1.298,.066,1.09),(1.744,.05,1.12),(2.063,.054,1.122)]
            if not band or not seated:
                folds=[(.379,.091,1.117,.002),(.566,.08,1.139,.006),(.698,.071,1.132,.002),(.748,.07,1.104,.0),
                       (.827,.065,1.134,.0),(.902,.064,1.11,-.002),(.968,.063,1.096,-.002),
                       (1.027,.061,1.081,-.002),(1.106,.059,1.12,.003),(1.181,.062,1.117,.003),
                       (1.303,.064,1.112,.007),(1.54,.057,1.086,.004),(1.674,.052,1.098,.002),
                       (1.737,.051,1.11,.003),(1.826,.054,1.073,0),(1.874,.054,1.081,.002),
                       (1.93,.051,1.063,0),(1.958,.051,1.072,0),(1.979,.052,1.083,0)]
                if not dress:folds=[folds[i] for i in (0,2,5,7,10,12,14,17)]
                if record['rig']:
                    dense=[]
                    for a0,b0 in zip(folds,folds[1:]):
                        dense.append(a0)
                        if b0[0]-a0[0]>.049:dense.append(mix(a0,b0,.5))
                    folds=dense+[folds[-1]]
                cut_width=.941 if female else 1.102 if seed%5==1 else 1.049
                types=[(t,r*(1.+min(1.,max(0.,(t-.34)*2.1))*(cut_width-1)),b,c) for t,r,b,c in folds]
                thigh.extend(leg(*row) for row in types)
                drape_legs(thigh,pants,d,pocket_w,[k[0] for k in folds],W,mix,leg,unit,body,seed,female,False,1,close,band,width)
            else:
                thigh.extend(leg(*row) for row in folds)
                loft(thigh,pants,False)
            if band and seated:
                seam=shadeof(pants,'Denim seam',(.671,.613,.602))
                j=0 if d>0 else ll//2
                strip=[[W(offset(row[j],(d,1,0),.00156)),W(offset(row[j],(d,-1,0),.002))] for row in thigh]
                mesh([v for row in strip for v in row],[(i,i+1,i+3,i+2) for i in range(0,len(strip)*2-2,2)],seam)
        yaw = -d * (u(.027,.137) if walking else u(.041,.288))
        if rider:yaw=-d*.055
        def footwear_pos(i,j,k):
            if flex:j,k=j*cos(flex)-(k-.089)*sin(flex),.089+j*sin(flex)+(k-.089)*cos(flex)
            return (ankle[0]+i*cos(yaw)-j*sin(yaw),
                    ankle[1]+j*cos(yaw)+i*sin(yaw),k+ankle[2]-.103)
        if not band and not shorts and not skirt:
            # Ribbed ankle sock. The cuff starts 50 mm under the denim.
            # Its lowest row follows the foot inside the sneaker. Local
            # ring axes are +X and -Y because the shin points down.
            cotton=mat('Socks • charcoal knit','#343740',.841)
            cuff=leg(1.851,.0326,1.155)
            bridge=leg(1.978,.0315,1.128)
            heel=[footwear_pos(.0293*f,.001-.0334*g,.0559) for f,g in unit(ll)]
            loft([cuff,bridge,heel],cotton,True)
            if record['basis']:record['data']['Ankle knit']=ll
        cut_at('Shoe'+su)
        joint('Foot'+su,W(ankle),W(footwear_pos(0,.173,.049)),'Shin'+su,W(footwear_pos(.081,0,.103)))
        if not band:
            trainers(seed,d,record['rig'],close,female,shoe,trim,top,white,black,M,footwear_pos,W,unit,loft,stick,bead)
            continue
        def sole(k,rx,ry,cy,heelbias=0.):
            return [footwear_pos(rx*f*(1+.16*g),g*ry+cy,
                                 k+max(-g,0)*heelbias) for f,g in unit(FN)]
        heel = .011 if band else .0
        base=sole(.034,.059,.142,.067,heel)
        loft([sole(.00135,.055,.14,.067),base],black if band else edge if close else white,True,False)
        vamp=[base,sole(.064,.057,.137,.067,heel),
                   sole(.081,.055,.119,.054,heel),sole(.132,.051,.077,.004)]
        if dress:
            vamp.insert(3,sole(.103,.052,.092,.018,heel))
            loft([sole(.025,.0595,.143,.067,heel),sole(.035,.060,.143,.067,heel)],
                 M('704432') if band else (trim if shoe==white else shoe),False)
        loft(vamp,shoe)
        if close and not band:
            # Padded tongue and a narrow outsole stripe. Different heel counters
            # break up repeated silhouettes in the walk down to the stage.
            for k in [.045,.053]:
                if seed%4<2:loft([sole(k,.0585,.143,.066),sole(k+.004,.0585,.143,.066)],trim,False)
            if seed%2==1:
                poly([W(footwear_pos(i,-.071,.068+j)) for i,j in [(-.019,0),(.019,0),(.012,.022),(-.012,.021)]],white if shoe!=white else trim)
        if band:
            # Ankle boot shaft wraps around the lower leg.
            tube(knee,ankle,[(.695,.061),(.741,.061),(.84,.056),(1.04,.064)],shoe,14)
            tube(knee,ankle,[(.77,.063),(.821,.062)],black,14)
            for j in range(3):
                bead(footwear_pos(d*.054,.056,.117+.018*j),(.006,.006,.006),stud,6,3)
        if close and (not band or not female):
            for j in range(4):
                cy=.062+.018*j
                height=.132-.009*j+heel
                stick(footwear_pos(-.026,cy,height),footwear_pos(.026,cy,height-.003),
                      .003,black if band else white,4)
            if not band:
                poly([W(footwear_pos(d*.057,j,k)) for j,k in
                      [(-.023,.065),(.017,.099),(.072,.07),(.024,.083)]],trim)

    cut_at('Layers')
    # Tailored shirts with a continuous seam from the clavicle to the cuff.
    chest=(.168 if female else .183) if band else (.161 if female else .175)
    loose=0 if fitted else cut.uniform(-.002,.019)
    waist=(.143 if female else .158)+loose
    if jersey:waist+=.005
    if hoodie:waist+=.023;loose+=.017
    hem=.887 if skirt else .962 if pose=='vocal' else .95 if band else .912 if female and not jersey else .876+.014*cos(2.344*seed)
    edge_width=((.174 if female else .181) if band else .194 if jersey else .191 if female else .188)+loose*.76
    depth=.129 if band else .134+loose*.76
    profile=[(hem,edge_width,depth,-.005)]
    if dress:
        profile.extend([(hem+.013,edge_width+.002,depth+.002,-.005),
                (hem+.024,edge_width-.002,depth-.001,-.005),
                (hem+(.043 if band else .056),edge_width-.002,depth-.001,-.005)])
        if hem<.9:
            profile.extend([(.954,.18+loose,.145+loose,0),(.972,.173+loose,.132+loose,.003),
                            (1.005,.17+loose,.119+loose,0)])
    profile.extend([(1.061,waist,.106+loose,-.001),(1.152,chest*.934,.113+loose,.0)])
    if dress:
        # Gather the knit slightly where the hem sits over a belt. Additional
        # tailored rings at the abdomen and waist give fabric a fold silhouette.
        ix=next(i for i,row in enumerate(profile) if row[0]>=1.06)
        if not band:
            profile[ix:ix]=[(1.013,waist+.007,.128+loose,.005),(1.029,waist+.009,.122+loose,.007),
                             (1.04,waist-.002,.114+loose,.002)]
        else:
            profile[ix:ix]=[(1.018,waist+.006,.128+loose,.004),(1.034,waist+.007,.124+loose,.006),
                            (1.051,waist+.001,.109+loose,-.001)]
    if not band and dress:
        # Waist knit rests close to the body, with progressively more
        # material toward the hem. Densify where folds cross.
        rim=profile[0][0]
        A=profile[0][1];B=profile[0][2]
        lower=[(rim,A,B,-.004),(rim+.008,A+.001,B+.001,-.004),(rim+.015,A-.001,B-.0015,-.004)]
        if rim+.027<.943:lower.append((rim+.027,A-.0015,B-.0017,-.004))
        lower.extend([(.954,.182+loose,.136+loose,-.002),(.976,.178+loose,.126+loose,0.),
            (.996,.171+loose,.118+loose,.0),(1.014,waist+.004,.116+loose,.001),(1.031,waist+.006,.118+loose,.001),
            (1.053,waist+.002,.111+loose,.001),(1.071,waist+.001,.109+loose,.001),
            (1.104,waist*.522+chest*.477,.109+loose,.001),(1.148,chest*.978,.114+loose,.0),
            (1.189,chest*.98,.115+loose,.003),(1.216,chest*.99,.121+loose*.68,.003)])
        if record['rig']:
            dense=[]
            for left,right in zip(lower,lower[1:]):
                dense.append(left)
                if right[0]-left[0]>.016:dense.append(mix(left,right,.5))
            lower=dense+lower[-1:]
        profile=lower
    armhole=len(profile)
    profile.extend([(1.244,chest*.976,.132 if female else .121,.012 if female else .003),
               (1.301,chest,.138 if female else .124,.01 if female else .005),
               (1.368,chest+.004,.117,.003),
               (1.411,chest,.103,-.003),
               (1.451,chest-.025,.087,-.006),
               (1.463,.131,.08,-.006),(1.478,.096,.074,-.002),(1.496,.067,.061,0)])
    TN=40 if band else 44 if record['rig'] else 28 if dress else 12
    shift=cut.uniform(-3.14,3.14)
    def chest_loop(row):
        k,rx,ry,cy=row
        pts=[]
        for j,(f,g) in enumerate(unit(TN)):
            edgewave=sin(shift+j*1.67+k*13)*(.0041+.0031*sin(2*shift+j*.8+k*35))*abs(f)**4*min(1,max(0,(1.41-k)*7))
            ripple=sin(shift+j*.83)*.009*max(0,min(1,(1.12-k)*7)) if dress else 0
            if dress and k<1.121:
                amt=(.79 if band else 1.)*(.46+.54*abs(f))
                ripple+=amt*(sin(shift+f*3.233+k*12.165+g*.75)*.0092+.0043*sin(4*shift+f*6.9+k*22))
                edgewave+=amt*max(0,1.-abs(k-1.027)*8.5)*.0049*sin(shift+f*5.33+k*131+g*1.3)
            if band:
                ripple*=.44
                # Shallow diagonal cloth folds in the lower coat and sleeves
                edgewave+=.0036*cos(67*k+f*4.3+shift)*abs(f)*max(0.,min(1.,(1.35-k)*11))
            # The front of the neck has a dropped rib.
            fall=min(1,max(0,(k-1.432)/.064))**1.5*max(0,g)**2
            ripple-=fall*(.046 if band else .026)
            pts.append(body((rx+edgewave)*width*f,(ry+edgewave)*g+cy,k+ripple))
        return pts
    hole_span=4 if record['rig'] else 2 if dress else 1
    Nring=hole_span*4+8
    sleeves={}
    stripes=[]
    if band:torso=[chest_loop(row) for row in profile]
    else:
        if record['basis']:
            cut0=cut_fabric(profile,TN,seed,shift,jersey,female,hoodie,close,physique,pose)
            record['knit']=cut0.tolist()
        dyn=.0053*cos(phase+shift) if walking or rocking else .0014*sin(phase)
        torso=[[body(i*width,j,k+dyn*i*4.31*max(0.,min(1.,(1.19-k)*4.32))) for i,j,k in row] for row in record['knit']]
    def stitch_shirt():
        vs0=[W(pt) for row in torso for pt in row]
        ff=[tuple(range(TN-1,-1,-1))]
        for i in range(len(torso)-1):
            for j in range(TN):
                if armhole<=i<armhole+4 and (j+hole_span)%(TN//2)<hole_span*2:continue
                a=i*TN+j;b=i*TN+(j+1)%TN
                ff.append((a,b,b+TN,a+TN))
        print_stop=len(ff)
        dye_rows=[]
        for side0,rows in sleeves.items():
            # Trace each armhole counterclockwise from under the arm.
            def index(x,y):
                return TN*(armhole+y)+((0 if side0==1 else TN//2)+x)%TN
            last=([index(x,0) for x in range(hole_span)]+[index(hole_span,y) for y in range(4)]
                   +[index(x,4) for x in range(hole_span,-hole_span,-1)]+[index(-hole_span,y) for y in range(4,0,-1)]
                   +[index(x,0) for x in range(-hole_span,0)])
            for row_idx,row in enumerate(rows):
                for slot,cloth0 in stripes:
                    if slot==row_idx:dye_rows.append((len(ff),cloth0))
                rr=list(range(len(vs0),len(vs0)+Nring))
                vs0.extend([W(pt) for pt in row])
                ff.extend((last[i-1],last[i],rr[i],rr[i-1]) for i in range(Nring))
                last=rr
            ff.append(tuple(last))
        if record['basis']:
            record['panels']=(TN*len(torso),{di:len(rows)*Nring for di,rows in sleeves.items()})
        relax_tailoring(vs0,ff,TN*len(torso),TN,armhole,Nring,[len(r) for r in sleeves.values()],5 if band else 4 if dress else 3)
        print_start=len(ms)
        mesh(vs0,ff,top,True)
        if record['basis']:
            for k,col in dye_rows:
                ms[print_start+k:print_start+k+Nring]=[mats.setdefault(col,len(mats))]*Nring
        if record['basis'] and not band:
            outfitter(ga,jersey,top,main,accent,trim,white,seed,crew,casual,polo,hoodie,digits if jersey else None,
                      print_start,ff,print_stop,[k for k,*_ in profile],TN)
        if pose in ('guitar','bass'):
            cut_at('Harness')
            shoulder_harness(vs0,ff,pose=='bass',W,body,fabric,stick,loft,stud,bead)
        if not band and not crew and close and (seed%6==2 or female and seed%7==1):
            cut_at('Satchel')
            satchel(seed,width,body,fabric,W,stick,loft,bead,stud,M,mat,shadeof,record['rig'],vs0,ff)
    if dress and not band:
        def border(idx,off):
            return [(x+off*(f*cos(twist)-g*sin(twist)),y+off*(g*cos(twist)+f*sin(twist)),z) for (x,y,z),(f,g) in zip(torso[idx],unit(TN))]
        hem_tone=shadeof(top,'Selvedge',(.843,.825,.862),.657)
        loft([border(0,.0005),border(1,.00084)],hem_tone,False)
    if band:
        loft([chest_loop((row[0],row[1]+.001,row[2]+.001,row[3]))
              for row in profile[:2]],top,False,False)
    def fabric(i,k,face,dist=.006):
        if not band:k=min(max(k,profile[0][0]),profile[-1][0])
        for cut_i,(row,row2) in enumerate(zip(profile,profile[1:])):
            if row[0]<=k<=row2[0]:
                rel=(k-row[0])/(row2[0]-row[0])
                _,rx,ry,cy = mix(row,row2,rel)
                if not band or abs(i)<rx*width:
                    t=acos(max(-.987,min(.987,i/(rx*width))))*TN/tau
                    if face<0:t=TN-t
                    j0=int(t)%TN;j1=(j0+1)%TN
                    left=mix(torso[cut_i][j0],torso[cut_i][j1],t%1)
                    right=mix(torso[cut_i+1][j0],torso[cut_i+1][j1],t%1)
                    p=mix(left,right,rel)
                    return offset(p,(-sin(twist)*face,cos(twist)*face,0),dist)
                f=min(1.,abs(i/(rx*width)))
                aa=acos(f)*TN/tau
                ny=sin(floor(aa)*tau/TN)*(1-aa%1)+sin((1+floor(aa))*tau/TN)*(aa%1)
                return body(i,cy+face*(dist+ry*ny),k)
        return body(i,.104*face,k)
    def panel(rows,m,face=1,dist=.006):
        # fanned ribbons and appliqué. The end rows can taper to a point.
        verts=[W(fabric(i,k,face,dist)) for k,l,r in rows for i in (l,r)]
        ff=[(j,j+2,j+3,j+1) if face>0 else (j,j+1,j+3,j+2)
            for j in range(0,len(verts)-2,2)]
        mesh(verts,ff,m,True)
    if casual and close:
        tone=shadeof(top,'Seam',(.64,.644,.682))
        # Polo placket, folded collar and two buttons, or a lined hood resting
        # behind the shoulders with two drawstrings over the front.
        if polo:
            for d0 in (-1,1):
                panel([(1.248,0,.016*d0),(1.365,0,.017*d0),(1.427,.035*d0,.056*d0)],tone,1,.0053)
                # Fold and stitch the two faces of the collar into one welt.
                # Narrowest row is buried inside the neck opening.
                rows=[(1.354,.046,.043,.010),(1.394,.032,.103,.012),
                      (1.446,.057,.122,.009),(1.468,.064,.108,.004),
                      (1.478,.064,.091,-.002),(1.475,.056,.085,-.009)]
                def loop(k,l,r,out):
                    w0=fabric(l*d0,k,1,out)
                    w1=fabric(r*d0,k,1,out)
                    a0=(-.0034*sin(twist),.0034*cos(twist),.00098)
                    pts=[w0,w1,offset(w1,a0,1),offset(w0,a0,1)]
                    return pts if d0>0 else pts[::-1]
                welt=[loop(*row) for row in rows]
                first=len(ms)
                loft(welt,top)
                if record['basis']:
                    for j in range(len(welt)-1):ms[first+2+4*j]=mats.setdefault(trim,len(mats))
            for k in [1.268,1.312,1.356]:bead(fabric(0,k,1,.0068),(.0045,.003,.0045),white,6,4)
        if hoodie:
            forms=[]
            for zz,rx,ry,dy in [(1.228,.032,.027,-.113),(1.284,.117,.027,-.141),
                                  (1.369,.141,.046,-.124),(1.433,.156,.069,-.093),
                                  (1.491,.116,.074,-.056),(1.501,.104,.066,-.056)]:
                forms.append([body(rx*f,dy+ry*g,zz-.013*cos(f*8.7+zz*27.1)) for f,g in unit(16)])
            loft(forms,top,True)
            loft([[body(.118*f,-.056+.068*g,k) for f,g in unit(16)] for k in [1.493,1.504]],tone,False)
            for d0 in [-1,1]:
                for k in [1.295,1.342,1.389,1.436]:
                    x0=d0*(.049-(1.44-k)*.071)
                    stick(fabric(x0,k,1,.022),fabric(x0-.003*d0,k-.047,1,.021),.0032,white,4)
                bead(fabric(d0*.049,1.433,1,.023),(.009,.006,.008),stud,6,4)
                panel([(.941,0,d0*.149),(.989,0,d0*.148),(1.038,0,d0*.094),(1.057,0,d0*.089)],tone,1,.013)
    # Bind the collar to the actual lowered neck opening.
    cuff=trim if jersey else (shadeof(top,'Rib',(.702,.737,.747)) if not band else top)
    co1,co2=torso[-2],torso[-1]
    edging=[]
    for ratio in (.116,.255,.852,.994):
        row=[]
        for p,q,(f,g) in zip(co1,co2,unit(TN)):
            x2,y2,z2=mix(p,q,ratio)
            row.append((x2+.0028*(f*cos(twist)-g*sin(twist)),y2+.0028*(g*cos(twist)+f*sin(twist)),z2+.0018))
        edging.append(row)
    loft(edging,cuff,False)
    # Bridge the slight gap to the neck along the inside of the rib.
    loft([edging[-1],[body(.049*f,.044*g+.003,1.483-.031*max(0,g)**2) for f,g in unit(TN)]],cuff,False)
    if band:
        # A different stage costume for each musician. Pearl shirt and
        # oxblood cropped jacket for the lead, blue denim for guitar.
        leather=M('19171F')
        jacket=M('5A1222') if pose=='vocal' else M('354D68') if pose=='guitar' else top
        undershirt=trim if pose in ('vocal','bass') else M('21202A')
        # Turned collar and a scoop-neck underlayer. Leave the neck surface intact.
        if pose in ('vocal','guitar'):
            piping=mat('Wardrobe / brushed cream silk','#f7eac2',.318,.19) if pose=='vocal' else mat('Wardrobe / indigo serge','#151b27',.492,.17)
            def neckcloth(q,k,bias=.0126):
                w=.065+.002*((k-1.377)/.103)
                return fabric(q*w,k,1,bias)
            def neckline(q):
                return (1.421 if pose=='vocal' else 1.433)+.044*abs(q)**2.615
            def facing_sample(e):
                return [W(neckcloth(q,1.385+e*(neckline(q)-1.385),.01317)) for q in [ii/14 for ii in range(-14,15)]]
            facing=sum([facing_sample(i/6) for i in range(7)],[])
            mesh(facing,[(k,k+29,k+30,k+1) for i in range(6) for j in range(28) for k in [i*29+j]],undershirt,True)
            for i in range(-14,14):
                a0=i/14;a1=(i+1)/14
                stick(neckcloth(a0,neckline(a0),.0134),neckcloth(a1,neckline(a1),.0134),.00251,piping,7)
                if pose=='vocal':
                    stick(neckcloth(a0,neckline(a0)-.0043,.01293),neckcloth(a1,neckline(a1)-.0043,.01293),.00061,stud,4)
        if pose=='drums':
            # Faded print, like the stripes on the drum heads.
            fog=M('91929B')
            for j in range(-7,8):
                hh=.009+.033*abs(cos(j*1.02)+.06)
                xx=j*.0115
                panel([(1.271-hh,xx-.003,xx+.003),(1.271+hh,xx-.003,xx+.003)],fog,1,.0061)
            for k in [1.207,1.334]:
                for i in range(-4,4):
                    panel([(k,i*.022,(i+1)*.022),(k+.003,i*.022,(i+1)*.022)],trim,1,.0054)
            beadtrim=mat('Wardrobe / bronze box chain','#ba9154',.266,.68)
            last_q=None
            for i in range(-18,19):
                u0=i/18
                chain=fabric(u0*.057,1.398+.072*abs(u0)**1.66,1,.011)
                if i%3==0:bead(chain,(.0029,.0034,.0028),stud,7,5)
                if last_q is not None:stick(last_q,chain,.00123,beadtrim,6)
                last_q=chain
            for j in range(24):
                a0=j*pi/12;a1=a0+pi/12
                def ribbed(theta):
                    return body(.099*cos(theta),.082*sin(theta)+.005,1.477-.029*max(0,sin(theta))**1.41)
                stick(ribbed(a0),ribbed(a1),.0059,shadeof(top,'T-shirt binding',(.535,.545,.553)),7)
        if pose in ('vocal','guitar','bass','keys'):
            if pose in ('vocal','guitar'):
                shirt_line=[(.95 if pose=='guitar' else .969,.056),
                            (1.004,.059),(1.018,.061),(1.029,.062),
                            (1.034,.063),(1.051,.064),(1.061,.064),
                            (1.15,.069),(1.228,.073),(1.288,.077),
                            (1.351,.077),(1.385,.065)]
                for d in (-1,1):
                    panel([(k,0.,d*w) for k,w in shirt_line],undershirt,1,.01317)
                    panel([(k,d*w,d*(w+.005)) for k,w in shirt_line],stud,1,.0163)
                    panel([(1.225,d*.074,d*.079),(1.29,d*.064,d*.101),
                           (1.347,d*.055,d*.136),(1.407,d*.064,d*.096),
                           (1.474,d*.079,d*.094)],jacket,1,.017)
                    panel([(1.367,d*.136,d*.133),(1.407,d*.067,d*.123),
                           (1.455,d*.066,d*.13),(1.478,d*.071,d*.075)],top,1,.023)
                    bead(fabric(d*.105,1.357,1,.024),(.008,.006,.008),stud,8,4)
                    for h0 in [1.0,1.06,1.12,1.18]:
                        bead(fabric(d*.087,h0,1,.021),(.005,.004,.005),stud,6,4)
            if pose in ('keys','bass'):
                for d in (-1,1):
                    panel([(1.286,0,.003*d),(1.34,.008*d,.039*d),(1.408,.037*d,.07*d),
                           (1.462,.063*d,.085*d),(1.486,.072*d,.078*d)],trim,1,.014)
            if pose=='vocal':
                pearl=mat('Wardrobe / ivory beading','#e7c3a8',.18,.41)
                jewel=mat('Wardrobe / chrysoprase','#117072',.177,.58)
                for d in (-1,1):
                    pt=fabric(0,1.392,1,.025)
                    for j in range(1,22):
                        t=j/21
                        q=fabric(d*(t*.068),1.392+.079*t**1.456,1,.024)
                        stick(pt,q,.00086,stud,5)
                        if j%2:bead(q,(.00261,.00301,.00275),stud if j%4==1 else pearl,9,5)
                        pt=q
                bead(fabric(0,1.386,1,.026),(.00986,.00466,.0128),stud,14,9)
                bead(fabric(0,1.386,1,.028),(.00781,.00485,.0106),jewel,12,7)
            else:
                for j in range(6):
                    bead(fabric(.005,1.013+j*.064,1,.018),(.005,.004,.005),edge,6,3)
        loft([zone(.917,.166,.129),zone(.933,.166,.127),zone(.967,.166,.124)],leather,False)
        for d in (-1,1):
            for j in range(5):
                t=.15+j*.20
                bead(body(.17*width*sin(t)*d,.131*cos(t),.941),(.004,.005,.004),stud,6,3)
        for k in [.924,.958]:
            stick(body(-.038,.132,k),body(.038,.132,k),.004,stud)
        for d in (-1,1):
            stick(body(d*.038,.132,.924),body(d*.038,.132,.958),.004,stud)
    if jersey:
        digits = pick(['1','2','3','5','7','8','9','10','11','12','15','17','21','22','24','27','32','34','44','51','88'])
    ga=team in ('GA','UGA','GEORGIA','G')
    if crew:
        for sig in [-1,1]:
            for d0 in [-1,1]:
                panel([(1.302,d0*.021,d0*.035),(1.36,d0*.046,d0*.061),(1.457,d0*.068,d0*.082)],accent,sig,.018)
        for d0 in [-1,1]:
            stick(fabric(0.,1.285,1,.032),fabric(d0*.049,1.479,1,.012),.0055,accent,7)
        panel([(1.24,-.047,.047),(1.306,-.047,.047)],white,1,.021)
        panel([(1.284,-.046,.046),(1.31,-.046,.046)],accent,1,.024)
        for h0 in [1.252,1.264,1.274]:panel([(h0,-.032,.032),(h0+.003,-.032,.032)],main,1,.026)
    # Arms use two-bone IK. Reach either the given instrument grip or a pose goal.
    cup_side = side if pose=='drink' or (pose=='chat' and prob()<.39) else 0
    phone_side = side if pose=='phone' else 0
    for d in [1,-1]:
        su=side_tag(d)
        cut_at('Arm'+su)
        shoulder=body(d*(chest+.001)*width,.006,1.367 if band else 1.361+.006*sin(phase+d+shift))
        goal=body(d*u(.231,.266)*width,u(-.016,.132),u(.719,.773))
        pole = (d*.36,-.74,-1)
        if walking and pose!='transit':
            goal = body(d*.248,-d*stride*1.12,.917 if d*stride>0 else 1.03)
        elif pose=='chat' and d==-side:
            goal = body(d*u(.17,.37),u(.224,.382),u(1.03,1.331))
        elif pose=='lean':
            goal = d*.13,.487,1.116
            pole = (d*1.,.12,-1.)
        elif rocking:
            # Keep the clothing palette and the rest of the cast on their
            # existing random streams, even when changing the acting choices.
            if d!=side and pose!='cheer':prob()
            for k in range(3):prob()
        elif pose in ('bass','guitar'):
            goal = (.115,.24,1.053) if d==1 else (-.506,.22,1.171)
        elif pose=='keys':
            goal = d*.207,.431,1.005
        elif pose=='vocal':
            goal = (.039,.243,1.565) if d==1 else (-.384,.405,1.393)
        elif seated:
            goal = d*.25,.36,.80 if d==1 else 1.015
        if d==cup_side:
            goal = body(d*.166,.285,u(1.12,1.266))
        if d==phone_side:
            goal = body(d*.124,.391,u(1.422,1.873))
        if not band:
            if pose=='sit':
                goal=(d*(.161+.046*sin(timewave)),.411-.037*cos(timewave),.914+.081*cos(timewave+d))
                pole=(d*.71,-.54,-1)
            elif pose=='clap':
                half=.032+.207*(.5-.5*cos(phase*4+ph))
                goal=body(d*half,.451-half*.33,1.382+.106*sin(phase*2+ph)+.064*d)
                pole=(d*.81,-.32,-1)
            elif pose=='transit':
                swing=-d*(.201*cos(phase-.151)+.009*sin(3*phase+.491))
                goal=body(d*(.233+.017*sin(2.*phase+d))*width,swing+.048,.723+.043*cos(phase-.151)**2+.033*max(0,swing/.246))
                pole=(d*.231,-1.,-.544)
            elif rocking:
                shoulder,raised_joint,goal,action=supporter_arm(seed,female,d,pose,side,t,twist,shoulder)
            elif d==phone_side:
                goal=offset(goal,(.046*cos(timewave),.045*sin(timewave),.112*sin(timewave)),1)
            elif d==cup_side:
                sip=max(0.,cos(timewave))**2.37 if pose=='drink' else 0.
                # Lift the elbow to the side as the glass reaches the lips.
                # This keeps a forward bend and clearance from the ribs.
                pole=(d*(.58+.35*sip),-.388+.266*sip,-1.)
                goal=mix(goal,body(d*.057,.181,1.502),sip)
            elif pose=='chat' and d==-side:
                goal=offset(goal,(.113*cos(timewave),.074*sin(timewave*2),.135*sin(timewave*2)),1)
            elif pose!='lean':
                goal=offset(goal,(.012*cos(timewave),.065*d*sin(timewave),.035*sin(timewave*2)),1)

        if d==phone_side:shoulder,goal=record_phone(seed,female,d,twist,shoulder,goal)
        if hands is not None and hands[int(d<0)] is not None:
            goal = tuple(hands[int(d<0)])
        natural=band or close and (seed in priority_cast or record['rig']) or d in (cup_side,phone_side) or pose=='clap'
        engaged=None;anchor=None
        if band:engaged=instrument_hand(pose,goal,d,frame,phase)
        elif natural and (d in (cup_side,phone_side) or pose=='clap'):
            delta=sub(goal,shoulder)
            if norm(delta)>.656:goal=offset(shoulder,direction(delta),.656)
            engaged,anchor=fan_gesture(goal,d,cup_side,phone_side,pose,phase,female)
        def carry_item():
            if d==cup_side:
                p = anchor if anchor is not None else offset(goal,(-d,1,0),.046)
                tube(p,offset(p,(0,0,1),.133),[(-.38,.036),(-.331,.036),(-.32,.037),(.08,.042),(.13,.041),(.48,.047),(.61,.048)],main,N)
                tube(p,offset(p,(0,0,1),.133),[(.58,.05),(.634,.05)],white,N,False)
                tube(p,offset(p,(0,0,1),.133),[(.636,.047),(.638,.047)],M('612C1C'),N,False)
            elif d==phone_side:
                p = anchor if anchor is not None else offset(goal,(0,1,1),.042)
                box(W(p),(.078*scale,.018*scale,.149*scale),black,a-pi/2)
                lit = mat('Phone glow','#80b0e1',.25,0,.985)
                box(W(offset(p,(0,-1,0),.01)),(.07*scale,.004*scale,.132*scale),lit,a-pi/2)
                if close:
                    def display(x0,z0,wi,he,col,b=.0127):
                        box(W((p[0]+x0,p[1]-b,p[2]+z0)),(wi*scale,.0011*scale,he*scale),col,a-pi/2)
                    purple=mat('Phone • live view','#262241',.38,0,.61)
                    mark=mat('Phone • record','#fe3c2f',.27,.0,1.31)
                    display(0,.011,.068,.078,purple)
                    display(0,.009,.049,.011,lit,.014)
                    for d1 in [-1,1]:
                        display(d1*.02,-.009,.004,.029,lit,.014)
                        display(d1*.014,-.013,.007,.017,mark,.014)
                    display(0,-.048,.062,.027,purple)
                    display(0,-.048,.011,.012,mark,.014)
                    bead((p[0]-.02,p[1]+.009,p[2]+.054),(.008,.004,.008),trim,7,4)
    
        if engaged:
            goal=tuple(engaged[0])
            if pose=='drums' and d<0:pole=(-.167,-.124,-.244)
            elif pose=='vocal':pole=(.73,-.19,-1.)
            elif pose in ('guitar','bass'):
                pole=(.81,.841,-.19) if d>0 else (-.181,-.46,-1.)
        line=direction(sub(goal,shoulder))
        pole=direction(offset(pole,line,-dot(line,pole)))
        length=norm(sub(goal,shoulder))
        if not band and not engaged and length>.665:
            goal=offset(shoulder,line,.665)
            length=.665
        relaxed=pose not in ('clap','cheer','dance','lean','sit') and not band and goal[2]<1.
        reach0=.306 if relaxed and walking else .309 if relaxed else .331
        offset_elbow=sqrt(max(.0018,reach0**2-(.48*length)**2))
        elbow=offset(mix(shoulder,goal,.48),pole,offset_elbow)
        if pose=='phone' and d!=phone_side:
            upper,reach=supporter_segments(seed,female)
            along=direction(sub(goal,elbow))
            elbow=offset(shoulder,direction(sub(elbow,shoulder)),upper)
            goal=offset(elbow,along,reach/.829)
            line=direction(sub(goal,shoulder))
        if rocking:elbow=raised_joint
        if engaged:
            upper=.308 if female else .323
            reach=.249 if female else .266
            if d==phone_side:upper,reach=supporter_segments(seed,female)
            mid=min(length*(1. if d==phone_side else .684),(length*length+upper*upper-reach*reach)/(2*max(.06,length)))
            elbow=offset(offset(shoulder,line,mid),pole,sqrt(max(.0013,upper*upper-mid*mid)))
            goal=mix(elbow,goal,1/.829)
        joint('Upper arm'+su,W(shoulder),W(elbow),'Spine')
        wrist=mix(elbow,goal,.829)
        joint('Forearm'+su,W(elbow),W(wrist),'Upper arm'+su)
        joint('Hand'+su,W(wrist),W(offset(goal,line,.048)),'Forearm'+su)
        size=width*((.862 if female else .981) if band else (.882 if female else .951)+.061*physique)
        axis0=(d*cos(twist),d*sin(twist),0)
        limb=limb_guide(shoulder,elbow,goal,axis0,(0,0,-1),Nring,size)
        ax=V(axis0)
        aim=(V(elbow)-V(shoulder)).normalized()
        def caprow(blend,r,depth,advance,offsetZ=0):
            normal=ax.lerp(aim,blend).normalized()
            radial=ax.rotation_difference(normal)@V((0,0,-1))
            around=normal.cross(radial)
            pt=V(shoulder)+advance*aim+.013*size*ax+V((0,0,offsetZ))
            return [tuple(pt+radial*(f*r*size)+around*(g*depth*size)-aim*(.02*min(0,f))) for f,g in unit(Nring)]
        if sleeve=='tank':
            sleeves[d]=[caprow(.19,.085,.071,-.014,-.012),caprow(.379,.081,.074,.006,-.009)]
        else:
            rows=[caprow(.158,.077,.069,.0005,-.006),caprow(.328,.078,.072,.013,-.005),
                      caprow(.59,.077,.074,.031,-.003),caprow(.786,.075,.075,.059,-.001),limb(.257,.074,1.024)]
            if sleeve=='long':
                levels=[(.41,.074),(.548,.07),(.738,.063),(.801,.066,1.,0,.013),(.845,.061,1.,0,.014),
                        (.91,.062,1.,0,-.011),(1.003,.058),(1.11,.059),(1.176,.0615,1.,0,.009),
                        (1.236,.058),(1.388,.055),(1.54,.047),(1.662,.0475,1.,0,.01),(1.713,.042),
                        (1.728,.039),(1.759,.038),(1.827,.037)]
                if band and dress:
                    # The piping and the ribbing are part of the continuous sleeve,
                    # so neither can penetrate the cuff when the wrist twists.
                    levels[-1:]=[(1.766,.03822),(1.78,.03826),(1.817,.03756),(1.827,.037)]
                    if d==1:
                        rib=shadeof(top,'Rib cuff',(.846,.816,.832))
                        n=len(rows)+len(levels)
                        stripes.extend([(n-5,rib),(n-4,rib),(n-3,stud),(n-2,rib),(n-1,rib)])
                if not dress:
                    levels=[levels[i] for i in ((0,1,2,4,5,6,7,8,9,10,11,13,16) if pose=='drink' else (0,2,6,9,11,13,16))]
                if pose=='drink':levels=[(q[0],q[1],1.,0.,.249*q[4]) if len(q)>3 else q for q in levels]
                rows.extend(limb(*l) for l in levels)
                if dress and not band:
                    loft([limb(1.736,.0398),limb(1.817,.038)],shadeof(top,'Rib cuff',(.846,.816,.832)),False)
            else:
                stop=.635 if jersey else .54 if band else .51 if not female else .497
                if not band and jersey:
                    start=len(rows)
                    if d==1:stripes.extend([(start+1,trim),(start+2,white if top!=white else accent),(start+3,trim)])
                    spec=[(.342,.0735),(.395,.0734),(.467,.0731),(.514,.0731),(.544,.0729),(.592,.0733),(.618,.0746),(.635,.0735)]
                    if not dress:spec=spec[:4]+[spec[-1]]
                    rows.extend([limb(at,sz,1.048,0,.0021*sin(at*8.+shift)) for at,sz in spec])
                else:
                    rows.extend([limb(stop-.066,.073,1.032),limb(stop-.033,.0732,1.036),limb(stop,.074,1.04)])
                if not band:
                    tail_slot=len(rows)
                    if d==1:
                        stripes.extend([(tail_slot,shadeof(top,'Sleeve seam',(.76,.731,.75),.613)),
                            (tail_slot+1,shadeof(top,'Below sleeve',(.41,.416,.45),.74))])
                    rows.extend([limb(stop-.003,.06981,1.044),limb(stop-.078,.0681,1.039)])
            if dress:
                # Break the cylindrical look of the sleeves with two
                # rows of folds that compress toward the inside elbow.
                vc=np.array(rows)
                ct=vc.mean(1,keepdims=True)
                j0=np.arange(len(rows))[:,None]
                v0=tau*np.arange(Nring)[None,:]/Nring
                press=np.clip((j0-1.)/5,0.,1.)*np.clip((len(rows)-j0-1)/3,0.,1.)
                ripple=.032*np.sin(5*v0+j0*.46+phase*.073+shift)+.023*np.cos(3*v0-.7*j0+seed*.53)
                if sleeve=='long':
                    ripple+=.069*np.sin(2.4*j0+1.75*np.sin(v0-.31*j0))*(.6+.4*np.cos(v0+.42))
                vc+=press[:,:,None]*ripple[:,:,None]*(vc-ct)
                rows=vc.tolist()
            sleeves[d]=rows
        if natural:
            if not dress:stud=mat('Wardrobe / polished brass','#D6A04B',.23,.75)
            if sleeve=='tank':
                loft([caprow(.155,.061,.053,-.018),caprow(.491,.067,.059,.023),caprow(.793,.065,.064,.057),limb(.249,.061,1.008),limb(.518,.0562,1.021)],skin)
            if band and sleeve=='long':
                for j in range(3):
                    slot=1.687-j*.039
                    k=next(k for k,l in enumerate(levels) if l[0]>=slot)
                    t=(slot-levels[k-1][0])/(levels[k][0]-levels[k-1][0])
                    bead(mix(rows[k+4][0],rows[k+5][0],t),(.004,.004,.004),stud,8,5)
            skin_arm(shoulder,elbow,goal,d,female,size,pose,sleeve,phase,seed,skin,su,W,unit,loft,bead,trim if d<0 else M('E8C677') if seed%2 else M('42AC8B'),stud,black,engaged,action if rocking else None)
            carry_item()
            continue
        if sleeve!='long':
            rows=[caprow(.155,.061,.053,-.018),caprow(.491,.067,.059,.023),caprow(.793,.065,.064,.057),
                  limb(.249,.066,1.008)] if sleeve=='tank' else [limb(.218,.063,1.049)]
            levels=[(.431,.061,1.044),(.558,.058,1.012),(.785,.046,1.016),(.91,.0435,.992),(.956,.0436,1.027),
                    (1.,.043,.967),(1.128,.047,.977),(1.254,.048,.942),(1.453,.041,.956),
                    (1.642,.031,1.001),(1.791,.0255,1.137),(1.88,.028,1.09)]
            if not dress:levels=[levels[i] for i in (0,2,5,7,9,-1)]
            if not band and sleeve!='tank':
                rows=[limb(stop-.131,.0585,1.035)]
                levels=[lev for lev in levels if lev[0]>stop-.087]
            rows.extend(limb(*l) for l in levels)
            if not band:
                ar=np.array(rows)
                ar[1:-1]=ar[1:-1]*.711+(ar[2:]+ar[:-2])*.1445
                rows=ar.tolist()
            loft(rows,skin,True)
        if close and d==-1 and sleeve!='long':
            loft([limb(1.709,.034,1.106),limb(1.783,.033,1.102)],trim,False)
            if seed%3==1 or pose=='drums':
                loft([limb(1.559,.038,1.089),limb(1.636,.036,1.091)],black,False)
                watch=limb(1.596,.038,1.101)[0]
                bead(watch,(.02,.023,.015),stud if seed%2 else black,10,6)
        if band and sleeve=='long':
            # Cuff buttons with a brass piping seam.
            for j in range(3):
                bead(limb(1.687-j*.039,.045+.0017*j,1.06)[0],(.004,.004,.004),stud,6,4)
            loft([limb(1.766,.039,1.034),limb(1.775,.0388,1.029)],stud,False)
        if close and not band and d==1 and sleeve!='long' and seed%5!=0:
            loft([limb(1.695,.035,1.101),limb(1.748,.0341,1.114)],M('F2D079') if seed%2 else M('42C19B'),False)
        cut_at('Fingers'+su)
        gesture=None
        if rocking:
            kind,roll=supporter_hand(action,seed,d,phase)
            fore=(V(goal)-V(elbow)).normalized()
            hinge=(V(elbow)-V(shoulder)).cross(fore).normalized()
            thumb=hinge.cross(fore)
            inward=-d*hinge
            gesture=thumb*cos(roll)+inward*sin(roll),inward*cos(roll)-thumb*sin(roll),kind
        # Palm and fingers are oriented from the wrist and the particular grip.
        if band or close:
            V=Vector
            palm=V(goal);along=(palm-V(elbow)).normalized()
            drive=along
            polevec=V((0,0,1)) if abs(along.z)<.8 else V((0,1,0))
            axis=along.cross(polevec).normalized()
            into=along.cross(axis).normalized()
            curled=.47
            if pose=='clap':
                drive=V((0,.35,.92));axis=V((0,1,0));into=V((-d,0,0));curled=.115
            elif pose in ('guitar','bass'):
                drive=V((-d*.46,-.2,-.5 if d>0 else .46)).normalized()
                axis=V((.87,0,-d*.46)).normalized() if d==1 else V((.91,0,-.42)).normalized()
                into=V((0,-1,0))
                curled=.78 if d==-1 else .48
            elif pose=='keys':
                drive=V((0,1,-.18)).normalized();axis=V((1,0,0));into=V((0,0,-1))
                curled=.61
            elif pose=='drums' or (pose=='vocal' and d==1):
                axis=V(band_stick(d,frame)[1] if pose=='drums' else band_mic(frame)[1]).normalized()
                drive=V((-d,.06,-.12)).normalized()
                into=drive.cross(axis).normalized()*d
                if into.z>0:into=-into
                curled=1.34
            elif pose in ('vocal','cheer','dance'):
                curled=.15 if (seed+d)%3 else 1.
                # Stable plane through the palm. Keep it aligned even at the
                # ends of the move, when the fingers curl over on a downbeat.
                if pose=='vocal':
                    drive=(along*.681+V((-.241,.316,.179+.19*cos(phase*4)))).normalized()
                    axis=drive.cross(V((0,-.74,.53))).normalized()
                    into=axis.cross(drive).normalized()
                    curled=.291+.152*sin(phase*4-.716)
                else:
                    axis=d*gesture[0]
                    into=gesture[1]
                    curled=.985 if kind in ('one','fist') else .24 if kind=='loose' else .62 if kind=='curl' else .072
            elif d in (cup_side,phone_side):
                axis=V((0,0,1));drive=V((0,1,.061));into=V((-d,0,0));curled=.66
            else:
                # Thumb remains on the outside of the relaxed hand.
                axis=V((0,1,.386)) if pose in ('transit','watch','drink') else V((1.,.064,-.11))
                axis=(axis-drive*axis.dot(drive)).normalized()
                into=-d*drive.cross(axis).normalized()
            wrist=mix(elbow,goal,.81)
            tube(wrist,palm,[(0,.028*size),(.71,.034*size),(1.17,.027*size)],skin,9)
            bead(palm,((.029 if band else .035)*size,.026*size,(.028 if pose=='drums' else .034)*size),skin,12,8)
            for it in range(4):
                if rocking and kind=='one':curled=.06 if it==(3 if d>0 else 0) else .985
                ln=[.068,.076,.071,.055][it]*size
                if pose=='vocal' and d<0:
                    curled=.11+.11*it+.237*(.5+.5*sin(phase*4+.858*it))
                    ln*=1.07
                gap=(it-1.5)*.018*size
                p0=palm+axis*gap+drive*.014
                fwd=drive+axis*gap*(4.6 if curled<.21 else .87)
                if pose=='keys':ln*=1.12
                p1=p0+ln*(fwd*.56+into*(.26*curled))
                p2=p1+ln*(fwd*(.47-.54*curled)+into*(.51*curled))
                if pose=='keys':
                    p2.z-=.013*(.5+.5*sin(beat+it*1.75+d))
                if pose in ('guitar','bass') and d==-1:
                    theta=.39 if pose=='bass' else .28
                    frets=V((-cos(theta),0,sin(theta)))
                    wide=V((sin(theta),0,cos(theta)))
                    att=it-1.5
                    p0=palm+frets*(att*.017)-.006*wide+V((0,.006,0))
                    p1=palm+frets*(att*.019)+wide*.021+V((0,.025,0))
                    p2=palm+frets*(att*.018-.003)+wide*(.038+.01*cos(it*2+phase*4))+V((0,.008,0))
                if d==cup_side:
                    p0=palm+V((.002*d,.018,gap))
                    p1=palm+V((0,.053,gap))
                    p2=palm+V((-.027*d,.081,gap))
                if pose=='vocal' and d==1:
                    sidev=axis.cross(V((0,0,1))).normalized()
                    sidev=-sidev if sidev.x<0 else sidev
                    frontv=axis.cross(sidev).normalized()
                    if frontv.y<0:frontv=-frontv
                    p0=palm+axis*gap+sidev*.019+frontv*.012
                    p1=palm+axis*gap+sidev*.001+frontv*.026
                    p2=palm+axis*(gap+.0015)-sidev*(.0215-.00121*abs(it-1))+frontv*(.015-.0015*it)
                    bead(p2+frontv*.0037-sidev*.0017,(.00415,.0037,.0045),mat('Stage • rose lacquer','#811b32',.21),12,6)
                if pose=='drums':
                    around=axis.cross(V((0,0,1))).normalized()*d
                    under=V((0,0,-1))
                    p0=palm+axis*gap+around*.023+under*.001
                    p1=palm+axis*gap+around*.009+under*.024
                    p2=palm+axis*gap-around*.011+under*.009
                if pose in ('guitar','bass') and d==1:
                    p0=palm+V((-gap*.831,.002,gap))
                    p1=palm+V((-.025-gap*.362,-.016,gap-.006))
                    p2=palm+V((-.022-gap*.219,-.032,gap+.01))
                if pose in ('vocal','guitar','bass','drums','keys'):
                    bead(p1,(.0096*size,.0094*size,.0093*size),skin,8,5)
                    if pose=='vocal' and d<0:
                        bead(p2-into*.0024,(.0038,.0043,.004),mat('Stage • rose lacquer','#811b32',.21),10,5)
                    if it in [1,2] and (pose=='guitar' and d==1 and it==2 or pose=='vocal' and d<0 and it==1):
                        tube(p0,p1,[(.228,.0117*size),(.344,.0118*size)],stud,12)
                tube(p0,p1,[(-.06,.0103*size),(.61,.009*size),(1.15,.0089*size)],skin,6)
                tube(p1,p2,[(-.14,.0091*size),(.78,.0078*size),(.916,.0069*size),(1.083,.00321*size)],skin,9 if band else 6)
            p0=palm-drive*.016+axis*d*.023
            p1=palm+axis*d*.047+into*.021
            p2=p1+drive*.034-axis*d*.012+into*.012
            if pose in ('guitar','bass') and d==-1:
                p0=palm+frets*.018-V((0,.008,0))
                p1=palm+frets*.024+wide*.026-V((0,.028,0))
                p2=palm+frets*.029+wide*.047-V((0,.027,0))
            if pose=='vocal' and d==1:
                p0=palm+axis*.013+sidev*.018-frontv*.01
                p1=palm+axis*.031+sidev*.006-frontv*.017
                p2=palm+axis*.041-sidev*.019-frontv*.012
            if pose=='drums':
                p0=palm+axis*.003+around*.016-under*.014
                p1=palm+axis*.037-around*.006-under*.011
                p2=palm+axis*.045-around*.014+under*.006
            if pose in ('guitar','bass') and d==1:
                p0=palm+V((.007,-.002,.018))
                p1=palm+V((-.013,-.012,.027))
                p2=palm+V((-.032,-.02,.027))
                if pose=='guitar':
                    poly([W(p2+V(x)) for x in ((.004,.005,.006),(-.012,.003,-.001),(-.005,-.014,-.017))],M('DDC284'))
            if d==cup_side:
                p0=palm+V((0,0,.017))
                p1=palm+V((-.043*d,0,.027))
                p2=palm+V((-.07*d,.008,.021))
            tube(p0,p1,[(-.11,.017),(1.16,.012)],skin,7)
            tube(p1,p2,[(-.2,.012),(.77,.011),(1.1,.005)],skin,7)
        else:
            swept_hand(goal,elbow,d,cup_side,phone_side,pose,skin,size,loft,unit,phase,gesture)

        carry_item()

    cut_at('Coat')
    stitch_shirt()
    cut_at('Face')
    # Facial anatomy in millimetres, anchored just above the chin.
    # Every control keeps vertex order stable across the shape-key cycle.
    hr = rng.Random(int(seed) ^ 0x719AE3)
    hf, hp = hr.uniform, hr.choice
    hd = close or band
    yaw = 0. if band else twist + hf(-.25,.25)
    nod = 0. if band else -.23 if pose=='lean' else .118 if pose=='cheer' else hf(-.084,.071)
    if pose=='transit' and record['period']>period:
        yaw=.308*twist
        nod=-.012 if not female else .031
    yaw += yaw_extra
    nod += nod_extra
    head=body(0,.03 if band else .017,1.575 if band else 1.557 if female else 1.554)
    cyh,syh,cnh,snh=cos(yaw),sin(yaw),cos(nod),sin(nod)
    hx=hf(.991,1.027) * (1.004 if female else 1.028)
    hz=hf(.976,1.011)
    def H(i,j,k):
        i,j,k=i*hx*.001,j*.001,k*hz*.001
        j,k=j*cnh-k*snh,k*cnh+j*snh
        return (head[0]+cyh*i-syh*j,head[1]+syh*i+cyh*j,head[2]+k)
    joint('Head',W(H(0,0,-24)),W(H(0,0,163)),'Spine',W(H(134,0,-24)))
    if record['basis']:
        record['data'].update({'Height m':round(h,4),'Team palette':team,'Head width factor':round(hx,4),'Head height factor':round(hz,4),'Sole clearance mm':round(scale*1.35,2)})
    def hball(pos,radii,m,n=8,v=4):
        bead(H(*pos),tuple(q*.001 for q in radii),m,n,v,yaw)
    def ribbon(rows,m,flip=False):
        n=len(rows[0]); v=[W(H(*p)) for row in rows for p in row]
        ff=[(a,a+n,a+n+1,a+1) if flip else (a,a+1,a+n+1,a+n)
            for j in range(len(rows)-1) for a in range(j*n,j*n+n-1)]
        mesh(v,ff,m,True)
    def strand(points,rs,m,n=6):
        if not isinstance(rs,(tuple,list)):rs=[rs]*len(points)
        rows=[]
        for i,(p,rad) in enumerate(zip(points,rs)):
            tangent = direction(sub(points[min(i+1,len(points)-1)],points[max(i-1,0)]))
            across=direction(cross(tangent,(0,1,0) if abs(tangent[1])<.95 else (0,0,1)))
            along=cross(tangent,across)
            rows.append([H(*offset(offset(p,across,rad*f),along,rad*g)) for f,g in unit(n)])
        loft(rows,m,True)
    # Accessories and basic skin pigments.
    lipdark=M('722E34' if female else '743B37')
    lip=M('AC4545' if female else '9D5548')
    inner=M('361C23')
    tooth=M('DED3BF')
    eyeliner=M('2E1C19')
    brow=M('492B20') if female else M('402A23')
    eye=M(hp(['30201C','4F3524','3D443F','3E302B','485269']))
    sclera=M('D2C6BB')
    glint=mat('Eyes | reflected light','#F5EED5',.25,.1,.4)
    gold_h=mat('Stage | hoop earrings','#E9B763',.28,.76)
    if band:
        hair=M({'vocal':'301916','guitar':'30201C','bass':'704326','keys':'261C17','drums':'231C1D'}[pose])
    if seed==308:hair=M('4B2B20')
    # Cooler multi-tonal blondes under the sodium and tungsten practicals.
    if not band and hair.name in ('Fans • DCB37D','Fans • D2954F'):
        hair=M('9B775B' if hair.name.endswith('DCB37D') else '946344')
    hair=comb_finish(hair)
    sheen=shadeof(hair,'Light catch',(1.68,1.78,1.72),.371)
    jaw=hf(.91,1.07)*(1. if female else 1.072)
    widen=hf(.94,1.045)
    smile=.74 if rocking or pose=='chat' else hf(.1,.59)
    if pose=='transit' and record['period']>period:smile=.661 if seed in (7801,308) else .476
    opening=max(0.,min(1.,singing)) if pose=='vocal' else (.27 if pose=='cheer' else .06 if pose=='chat' else .0)
    shut=min(1.,(.097 if pose=='vocal' else .026 if band else .078 if female else .104)+blink)
    if pose=='vocal':shut=min(1.,shut+.043+.084*max(0.,sin(phase*3))+.65*max(0.,sin(7*phase-.98))**10)
    if hd:
        beard=not female and (pose in ('guitar','keys','drums') or (not band and hr.random()<.296))
        if seed==7801:beard=True
        mouth=.073+.721*opening if pose=='vocal' else .132+.18*smile+.436*singing if pose=='cheer' else .038+.387*singing if pose in ('chat','transit','guitar','drums','dance') else .084*smile
        headstart=len(vs)
        browpaths,whiskers,lashes,skinpoints=portrait_surface(H,W,body,seed,female,skin,pose,smile,mouth,shut,lipdark,inner,eyeliner,tooth,hair,beard,.092+.174*smile+.086*sin(timewave*2))
        iris=mat('Irises • sepia','#4c3024',.206) if pose=='vocal' else shadeof(eye,'Amber',(1.76,1.89,1.65),.236)
        shine=mat('Eyes • reflected stage bulbs','#d7c9bc',.192,.0,.123)
        white_eye=mat('Eyes • ivory','#978176',.369,.0,.0)
        hr1=rng.Random(781936+seed)
        if not band and pose in ('cheer','dance','chat','transit'):
            # Soft ivory upper teeth under the top lip. A continuous arch
            # reads better at typical distance than stark separated incisors.
            _,by,bz=skinpoints[520]
            for u0 in range(-4,4):
                def lippt(u,zz):
                    x0=u*4.136
                    return W(H(x0,by-7.11-x0*x0*.022,bz+zz+.0041*x0*x0))
                poly([lippt(u0,-2.617),lippt(u0+1,-2.617),lippt(u0+1,2.31),lippt(u0,2.31)],tooth)
        if band:
            brow=shadeof(hair,'Brow warm',(1.2,1.23,1.26),.585)
            # Six small, rounded upper incisors. Follow the top lip at the
            # philtrum while the jaw moves, with the brightest edge in shadow.
            enamel=mat('Portrait • enamel','#cec1ad',.32,.0,.019)
            if pose=='vocal':
                _,by,bz=skinpoints[520]
                for sign in [-1,1]:
                    for ix,depth0,ww in [(3.88,.0,3.76),(10.457,.351,2.819),(15.617,1.14,2.289)]:
                        iy=by-6.41-ix**2*.022
                        bottom=bz-2.918+depth0+.251*sin(.47*ix)
                        cells=[]
                        for height,sz in [(0,.741),(.38,.915),(1.26,1.),(6.739,.973),(8.416,.846)]:
                            cells.append([H(ix*sign+ww*sz*f,iy+1.214*sz*g-.037*ix*sign*f*ww,bottom+height) for f,g in unit(10)])
                        loft(cells,enamel,True)
            elif beard:
                # A short cut, using skin-anchored tapered strokes rather than a
                # separate geometric beard. Sampling always follows the same faces.
                live=HeadInputs['stubble']
                rest=HeadInputs['caucasian-female-young']
                candidates=HeadInputs['faces'][live]
                mid=rest[candidates].mean(1)
                valid=(mid[:,1]>39)&(mid[:,2]>-27)&(mid[:,2]<3+.83*np.maximum(0,abs(mid[:,0])-29))
                sel=candidates[valid]
                rng0=np.random.default_rng(seed^13513)
                amt=1137 if pose!='drums' else 733
                chosen=rng0.integers(0,len(sel),size=amt)
                region=skinpoints[sel[chosen]]
                ws=rng0.uniform(.025,.75,(amt,4))
                cc=np.einsum('ijk,ij->ik',region,ws/ws.sum(1)[:,None])
                normal=np.c_[cc[:,0]*.0137,np.ones(amt),np.minimum(0,cc[:,2]*.0259)]
                normal/=np.linalg.norm(normal,axis=1)[:,None]
                xyz=cc+normal*.61
                g=.715 if pose!='drums' else .41
                wisps=np.stack([xyz+np.array([.287*g,0,0]),xyz-np.array([.287*g,0,0]),
                                xyz+normal*.489+np.c_[cc[:,0]*.016,np.zeros(amt),rng0.uniform(-1.9,-.64,size=amt)*g]],axis=1)
                v0=np.array(W(H(0,0,0)));aa=np.array([W(H(1,0,0)),W(H(0,1,0)),W(H(0,0,1))])-v0
                mesh((wisps.reshape(-1,3)@aa+v0).tolist(),np.arange(3*amt).reshape(amt,3).tolist(),hair,True)
        # One draw per pair. Consume both previous draws to preserve
        # the wardrobe random stream (including hairstyle and cap).
        studs=female and (band or any([hr.random()<.47,hr.random()<.47]))
        for j,d in enumerate((-1,1)):
            rq=[1.44,2.295,2.52,2.31,1.891,1.621,.936,.176]
            mask=.921 if female else 1.42
            if band:
                cpath=browpaths[j]
                if not record.get('plate'):ribbon([[(q[0],q[1]+.814+.24*(1-a*a),q[2]+v*a*mask) for q,v in zip(cpath,rq)] for a in (-.87,0.,1.)],brow,j==0)
                for k in range(4 if record.get('plate') else 14):
                    wav=hr1.uniform(-1.,.94)
                    strand([(q[0]+hr1.uniform(-.26,.25),q[1]+hr1.uniform(.812,1.469),q[2]+v*mask*(wav+.12*sin(i*1.43+k*2.))+.14*cos(k*i)) for i,(q,v) in enumerate(zip(cpath,rq))],[.087,.179,.186,.158,.143,.134,.095,.012],sheen if k%5==0 else brow,3)
                # Eyeliner and individual lashes are bound to the upper lid.
                curve=lashes[j]
                strand([(q[0],q[1]+.736,q[2]+.097) for q in curve],[.182,.361,.441,.519,.535,.41,.2] if female else [.091,.24,.271,.266,.323,.211,.074],eyeliner,5)
                for k in range(19 if female else 12):
                    t=1.2+4.785*k/(18 if female else 11)
                    idx=int(t)
                    q=curve[idx]*(1-t%1)+curve[idx+1]*(t%1)
                    length=hr1.uniform(2.71,4.7) if female else hr1.uniform(1.33,2.37)
                    strand([(q[0]+d*length*(.22*t-.37)*a,q[1]+.48+length*a,q[2]+a*length*(.69*a-.16-shut*.567)) for a in [0,.471,1]],[.17,.12,.021],eyeliner,3)
            else:
                hairb=shadeof(hair,'Temple',(.711,.79,.84),.604) if hair.diffuse_color[0]<.19 else M('764233')
                path=browpaths[j]
                if not record.get('plate'):ribbon([[(q[0],q[1]+.81+.29*(1-v*v),q[2]+v*w*mask) for q,w in zip(path,rq)]
                        for v in (-.91,.11,.923)],hairb,j==0)
                if record['rig']:
                    for k in range(2 if record.get('plate') else 6):
                        wav=hr1.uniform(-1.06,1.08)
                        strand([(q[0]+hr1.uniform(-.24,.18),q[1]+hr1.uniform(.826,1.676),q[2]+w*mask*(wav+.24*sin(i*1.832+k*3.))) for i,(q,w) in enumerate(zip(path,rq))],[.052,.226,.197,.179,.151,.14,.086,.031],hairb if k%3 else brow,3)
                curve=lashes[j]
                strand([(q[0],q[1]+.697,q[2]+.14) for q in curve],[.08,.381,.531,.537,.481,.376,.215] if female else [.049,.205,.279,.301,.291,.226,.097],eyeliner,4)
                if female and record['rig']:
                    for k in range(14):
                        t=1.25+4.661*k/13
                        idx=int(t);q=curve[idx]*(1-t%1)+curve[idx+1]*(t%1)
                        length=hr1.uniform(2.58,4.648)
                        strand([(q[0]+d*length*(.20*t-.41)*a,q[1]+.55+length*a,q[2]+a*length*(.632*a-.17-shut*.569)) for a in [0,.55,1.]],[.147,.103,.022],eyeliner,3)
            if beard and pose!='drums':
                if not band and seed%6==0:
                    strand([(q[0],q[1]+.639,q[2]-.24) for q in whiskers[j]],[.53,.914,1.02,1.094,.737,.561,.06],brow,5)
            # Cornea, iris and pupil. The two eyes share a moving distant focus.
            xx=d*(29.12 if female else 29.63)
            yy=73.651
            zz=71.861 if not band else 71.83
            glance=0.228*sin(2*phase+.93) if not band else .503*sin(phase*4-.56)-.084
            eye_res=24 if band or record['rig'] else 12
            def eye_ring(t,offset=0,shift=0):
                return [H(xx+14.78*f*cos(t)+shift,yy+15.263*sin(t)+offset,zz-14.32*g*cos(t)+glance*min(1,offset*4)) for f,g in unit(eye_res)]
            loft([eye_ring(tt) for tt in [-1.39,-.28,.453,.82,1.08,1.156,1.29,1.41,1.568]],white_eye,True)
            sq=-.433*d+1.79*sin(timewave+.571)+.561*sin(phase*4+.694)
            if pose=='transit' and record['period']>period:
                look=.5+.5*math.tanh(3.77*cos(listen+.298))
                sq=-.351*d-partner*(.284+2.209*look)+.287*sin(phase+.27)
            elif seed==7801:sq+=1.38-.428*cos(phase)
            elif seed==308:sq-=1.53+.58*cos(phase+.41)
            if band or record['rig']:
                loft([eye_ring(tt,.215,sq*.571) for tt in (1.129,1.192,1.291,1.434,1.568)],mat('Eyes • limbal ring','#211a18',.276))
            ts=(1.143,1.192,1.261,1.374,1.456,1.563)
            shade=2 if seed in (7801,92) else 3 if seed==308 else 3 if band or skin.diffuse_color[0]<.26 else (seed+7)%4
            ir=iris_mesh(ts,eye_res,shade,len(ms)) if record['rig'] or seed in priority_cast else iris
            loft([eye_ring(tt,.304,sq*.583) for tt in ts],ir)
            loft([eye_ring(tt,.43,sq*.614) for tt in (1.378,1.439,1.569)],mat('Eyes • pupil','#0a0706',.203))
            if hd:
                hball((xx-1.723+.54*sq,89.438,73.179+glance),(.346,.273,.364*(1-.972*shut)),shine,8,4)
            if studs or seed==308:
                # Pierce the actual lobe vertex, including shape variation and both rotations.
                lx,ly,lz=skinpoints[1917 if d>0 else 4055]
                first=len(vs)
                hball((lx+1.46*d,ly+.87,lz),(3.058,3.077,3.077),gold_h,12,8)
                if record['basis']:
                    record['data']['Lobe '+('R' if d>0 else 'L')]=[headstart+(1917 if d>0 else 4055),first,len(vs)-first]
                if pose=='vocal':
                    strand([(lx+d*(1.3+3.8*cos(k*pi/10)),ly+.52+11*cos(k*pi/10),lz-14.4+14.5*sin(k*pi/10)) for k in range(21)],1.15,gold_h,6)
    else:
        patron_sample(seed,female,skin,pose,W,H)
        shirt_to_jaw(female,skin,body,W,H)
    cut_at('Hair')
    # Scalp follows a swept hairline with a variable part. Locks and curls
    # are anchored below its shell so neck and scalp remain covered on turns.
    cap=not band and hr.random()<(.17 if female else .319)
    if crew:cap=team!='HELP' or seed%2==0
    style=({'vocal':'waves','bass':'bob','keys':'crop','drums':'tapered','guitar':'swept'}.get(pose)
           or hp(['bob','bun','pony','waves','long','curl'] if female else ['crop','swept','swept','crop','curl','fade']))
    bulky=1 if style=='curl' else .5 if style in ('bob','waves','long') else .17
    if pose=='transit' and seed%3:
        style=hp(['pony','bob','waves','long']) if female else 'swept'
        cap=not female
    if cap:
        bulky=.02
        if style in ('crop','swept','fade','curl'):style='fade'
    if not female and not band and style=='swept' and seed%4==0:style='fade'
    if record['basis']:
        record['data'].update({'Hair':style,'Ball cap':cap})
    nh=84 if band else 60 if record['rig'] else 36 if hd else 24
    def drape(first,front=False):
        fit_hair(first,front,W,body,width,hoodie,profile,dip,lift,twist,scale,facing_x,facing_y,x,y,z)
    tilt=hp([-1,1])
    def scalp(t,v):
        F,G=cos(t),sin(t)
        fore=min(1.,max(0.,(G-.168)/.662))
        fore=fore*fore*(3.-2.*fore)
        edge=42.7+88.3*fore**.729-40.*max(0,-G)+3.014*F*tilt+3.11*sin(t*8.571)+1.49*sin(15.0*t)
        edge+=(47.85 if cap else 52.14)*exp(-((G+.057)/.215)**2)
        if female:edge+=4.3+8.6*fore*(.86-fore)
        if not female:edge-=8.9*exp(-((G-.243)/.101)**2)
        if cap:edge+=6.2*sin(t)**2
        if style in ('pony','bun'):
            edge+=4.37*cos(4.31*t)+1.47*sin(10.79*t)+.78*sin(21.1*t)
            if not cap:edge=(1.-fore)*edge+fore*(137.21+5.7*cos(t*3.077+1.36)+1.61*sin(7.87*t+.62)+2.18*sin(t*5.13))
        if style=='swept':edge+=4.38*sin(t*5+tilt)*fore
        if band and female:
            edge=28+106*max(0,G)**.98-22*max(0,-G)+7*F*tilt+2.738*sin(t*5)
            edge+=28.5*exp(-((G+.005)/.192)**2)
        if pose=='keys':edge+=8.355+3.12*sin(11.*t)
        if style=='tapered':
            edge=34+97*max(0,G)**1.461-39*max(0,-G)+1.81*cos(8*t)
        if pose=='guitar':
            edge+=7.886+3.13*sin(4*t)*max(0,G)+1.29*sin(t*11.21)
        if pose=='vocal':
            edge+=3.41*sin(t*7-3.232)+1.262*sin(t*15+.336)+2.01*max(0.,G)
        if pose=='drums':edge+=4.83*sin(t*4.37)+1.955*sin(t*22.)
        elevation=(edge-94)*.0103
        lat=elevation+(pi*.5-elevation)*v
        ca=cos(lat)
        ripple=(2.7+bulky*3)*sin(9*t+lat*3)*ca
        depth=7+bulky*14+ripple
        if hd:depth-=max(0.,1-v*5.47)*max(0.,G)*13.3
        if style=='tapered':
            depth=1.21+5.86*min(1,v*6)+2.9*min(1,abs(F)*1.6)
        if cap:depth=7
        if style=='fade' and not cap:depth=8
        if G<0:depth+=8
        if not hd:depth+=10 if not cap else 6
        elif cap:depth+=3*max(0.,1-v)**3
        point=(F*(81+depth)*ca+tilt*9*v*v,
                -3+G*(105+depth)*ca,88+(102+depth)*sin(lat)) if hd else (F*(83+depth)*ca+tilt*4*v*v,-7+G*(109+depth)*ca,94+(111+depth)*sin(lat))
        return scalp_anchor(seed,point,t,v,pose,cap)
    step_list=([0,.035,.071,.113,.17,.215,.291,.339,.398,.443,.52,.57,.64,.698,.72,.78,.82,.86,.93,.999] if band else [0,.017,.043,.093,.157,.242,.368,.479,.608,.758,.904,.996] if record['rig'] else [0,.053,.17,.31,.51,.689,.87,.996] if hd else [0,.23,.47,.69,.872,.996])
    salon_crown(scalp,step_list,nh,hd,cap,hair,H,W,loft,tilt,style)
    swept_groom(scalp,style,cap,seed,hair,H,W,tilt,pose)
    if style=='tapered' and hd:
        # Temple fade, high line at the brow and irregular textured curls.
        rng0=rng.Random(29316)
        glow=shadeof(hair,'Tips',(1.55,1.383,1.36),.469)
        for i in range(746):
            a0=2.399963*i
            c0=.009+.972*((i+.5)/746)**1.278
            P=Vector(scalp(a0,c0))
            b0=(P-Vector((0,-3,93))).normalized()
            b1=Vector((sin(a0),-cos(a0),.05)).normalized()
            b2=b0.cross(b1).normalized()
            depth0=3.14+9.67*min(1,c0*3.31)*rng0.uniform(.63,1.26)
            w0=(.98+c0*.27)*rng0.uniform(.79,1.17)
            phi=rng0.uniform(-pi,pi)
            curve=[P+b0*(sin(t*pi)*depth0-.97)+b1*(t-.61)*w0*18+b2*(sin(phi+t*7.71)*w0*4.13) for t in (0,.16,.315,.469,.63,.832,1)]
            strand(curve,[w0*v for v in (.67,4.79,5.43,6.07,5.85,4.07,1.483)],hair if i%8 else glow,5)
            for k in [0]:
                q0=[p+b0*(4.96*w0*sin(j*pi/6))+b2*(sin(k*1.37+j*.847)*1.66) for j,p in enumerate(curve)]
                strand(q0,[.07,.22,.407,.42,.41,.351,.033],hair if (i+k)%4 else glow,3)
    elif not record['rig'] and style in ('long','waves','bob'):
        end=-hf(201,239) if style=='long' else -hf(97,121) if style=='bob' else -hf(156,209)
        shoulder_hair(style,seed,cap,hd,H,W,body,hoodie,phase,hair,sheen,end,loft,unit,dip)
        # Keep accessory choices on their deterministic stream.
        if hd or not cap:
            for _ in range(3*(31 if hd else 19)):hr.random()
    elif style in ('long','waves','bob'):
        end=-hf(201,239) if style=='long' else -hf(97,121) if style=='bob' else -hf(156,209)
        main_start=len(vs)
        # Add support rings through the area where strands fall over the shoulders.
        levels=[(end,118,51,-127),(-61,110,71,-89),(35,100,81,-72),(113,85,68,-41)]
        denser=[]
        for ii,(A,B) in enumerate(zip(levels,levels[1:])):
            ndiv=(4,4,2)[ii]
            for jj in range(ndiv):
                denser.append(tuple(q+(r-q)*jj/ndiv for q,r in zip(A,B)))
        loft([[H(rx*f,ry*g+yy,z+7*sin(i*1.21)) for i,(f,g) in enumerate(unit(nh))]
              for z,rx,ry,yy in denser+[levels[-1]]],hair)
        drape(main_start)
        if hd or not cap:
            locks=107 if band else 31 if hd else 19
            for i in range(locks):
                t=.55-(pi+1.1)*i/(locks-1)
                front=sin(t)>.012
                lock_start=len(vs)
                v0=hf(.4,1.)
                length=end+hf(-29,31)
                xx=cos(t);yy=sin(t)
                rt=hf(.83,1.09)
                path=[];rr=[]
                num=14 if band else 11 if hd else 9
                for j in range(num):
                    v=j/(num-1)
                    turn=sin(v*10+t*3+v0+(.328*sin(phase*3)*v if band else .035*sin(phase)))
                    X=xx*(84+v*31)+7.2*turn
                    Y=-16+yy*105-(0 if front else v*42)+8*cos(v*9-t*4)
                    if front:
                        Y+=max(0.,v-.46)*196
                        X+=xx*max(0.,v-.52)*39
                    Z=147+(length-147)*v
                    if band:
                        X+=6.51*sin(3.17*t+v*10.66+.56*turn)*sin(pi*v)+3.13*cos(2.58*i+v*9)
                        Y+=4.77*sin(4.21*t+v*13.416+.19*i)*sin(pi*v)
                        X+=3.66*xx*sin(pi*v)
                        t0=max(0.,1.-3.81*v)
                        if t0:
                            a1,b1,c1=scalp(t,.431)
                            X+=(a1-X)*t0;Y+=(b1-Y)*t0;Z+=(c1-Z)*t0
                    path.append((X+v*v*(7.*sin(2*phase+t) if band else 4.*sin(phase)),Y,Z))
                    rr.append(rt*(.683+(7.76 if band else 13.6)*sin(pi*v)**.45))
                if band:stage_tresses(path,rr,front,t,i,hair,sheen,H,W,strand)
                else:strand(path,rr,sheen if i%5==0 else hair,4)
                drape(lock_start,front)
    elif style=='curl' and not cap:
        # Connected, varied coils. Both roots return below the continuous scalp.
        curls=136 if hd else 82
        curl_rng=rng.Random(seed^812911)
        for i in range(curls):
            t=i*2.39996323
            p=Vector(scalp(t,.067+(i+.5)/curls*.83))
            m=(p-Vector((0,-4,81))).normalized()
            n=Vector((sin(t),-cos(t),0.))
            c=m.cross(n).normalized()
            amplitude=curl_rng.uniform(5.7,15.1)
            w=curl_rng.uniform(4.5,8.1)
            start=curl_rng.uniform(-2,2)
            path=[];rr=[]
            for v in (0,.144,.313,.516,.721,.91,1.) if hd else (0,.221,.397,.64,.834,1.):
                q=v*8.63+start
                path.append(p+n*(9.*cos(q)+12.*(v-.5))+c*(9.8*sin(q)+9*v)+m*(-3.+sin(v*pi)**.62*amplitude))
                rr.append(w*(.54+.57*sin(v*pi)))
            strand(path,rr,hair if i%8 else sheen,5 if hd else 4)
    elif style in ('bun','pony'):
        if cap:
            # A low knot needs a gathered section between the occiput and
            # the tie. Its roots penetrate the scalp, rolling into the band
            # 10 mm below the curved edge of the cap even on a bowed head.
            bundle=[(-30,29,24,41),(-43,51,28,41),(-59,57,30,41),
                    (-71,49,29,39),(-82,34,27,34),(-96,26,23,31),(-110,22,21,30)]
            loft([[H(f*rx,y0,z1+g*rz) for f,g in unit(18 if hd else 12)]
                  for y0,rx,rz,z1 in bundle],hair)
            if hd:
                for j in range(15):
                    line=[]
                    for i,(y0,rx,rz,z1) in enumerate(bundle):
                        t=tau*j/15+.39*sin(i*.48+j)
                        line.append(((rx+1.)*cos(t),y0,z1+(rz+1.)*sin(t)))
                    strand(line,[.51,1.1,1.5,1.6,1.7,1.2,.47],sheen if j%4==2 else hair,4)
        if style=='bun':
            if cap:hball((0,-104,30),(48,49,40),hair,14 if hd else 9,7 if hd else 5)
            else:hball((0,-91,106),(52,58,54),hair,14 if hd else 9,7 if hd else 5)
            if hd:
                rx=rng.Random(seed^8917)
                for j in range(12 if record['rig'] else 6):
                    phi=tau*j/12
                    line=[]
                    for k in range(10):
                        u=k/9
                        a=u*3.7+phi
                        if cap:line.append((49*cos(a)*sin(pi*u),-75-76*u,29+42*sin(a)*sin(u*pi)))
                        else:line.append((55*cos(a)*sin(pi*u),-72-78*u,108+57*sin(a)*sin(u*pi)))
                    strand(line,[2.34+2.73*sin(pi*k/9) for k in range(10)],sheen if j%4==0 else hair,4)
        else:
            tail_start=len(vs)
            length=266.+13.*cos(seed*.136)
            def tendril(f,g,w,jitter,t,s):
                # The hair falls away from the elastic, then swings out
                # behind the moving head with a phase lag along its length.
                ww=(24.+26.*sin(t*pi)**.719)*(1.-.63*t**3)*w
                dx=(8.71*sin(t*6.11)+2.1*sin(13.1*t+s))*t
                dx+=(14.5*sin(phase-1.41*t)+5.16*sin(phase*2-t*3.18))*t**1.25
                dy=-(74.226+96.6*(1.-exp(-t*5.34))+24.*t)
                dy+=7.21*sin(9.*t+1.132)*t+8.*t*sin(2.*phase-2.19*t)
                z=117.-(length+jitter)*t**1.123+6.1*sin(pi*t*2)
                if cap:z-=81.1*(1.-.715*t)
                return (dx+ww*f+.13*ww*g*sin(4.17*t),dy-ww*g*(.079+.803*t**.539),z+ww*g*(1.-t)**5)
            # Main tapered volume and narrow individual bundles.
            nc=14 if hd else 8
            levels=13 if hd else 7
            loft([[H(*tendril(f,g,.73,-16.3,idx/(levels-1),0.)) for f,g in unit(nc)] for idx in range(levels)],hair)
            roll=rng.Random(seed^15037)
            K=39 if record['rig'] else 13 if hd else 6
            for j in range(K):
                c=j*2.399963
                rootradius=roll.uniform(.79,1.07)
                l=roll.uniform(-32.,19.)
                amp=roll.uniform(.027,.425)
                tint=hair if j%6 else sheen
                line=[]
                rline=[]
                for a0 in range(levels):
                    t=a0/(levels-1)
                    phi=c+amp*sin(4.5*t+5.7*c)
                    p=tendril(cos(phi),sin(phi),rootradius,l,t,c)
                    line.append(p)
                    thick=6.4 if record['rig'] else 10.3
                    rline.append((.7+thick*(.49+.71*sin(pi*t)**.69))*(1.-.957*t**4))
                strand(line,rline,tint,4)
                if record['rig']:
                    strand([(x+r*cos(c)*1.045,y-r*sin(c),z+.08*r) for (x,y,z),r in zip(line,rline)],
                           [r*.062 for r in rline],sheen if j%4==2 else hair,3)
            # Black elastic lies around the root and is part of the same head group.
            loft([[H(f*rad,y1,g*rad+(30.74 if cap else 111.53)) for f,g in unit(20 if hd else 10)] for y1,rad in
                [(-92.61,27.1),(-99.71,33.4),(-109.81,34.11),(-113.,31.36)]],black)
            drape(tail_start)
    if not cap and style not in ('curl','tapered'):
        for i in range(138 if band else 43 if record['rig'] else 46 if hd else 23):
            theta=(i*2.399963+.0137*sin(5.21*i))%tau
            path=[];rr=[]
            n=10 if band else 6
            for j in range(n):
                v=j/(n-1)
                t=theta+tilt*(.459+.079*sin(6.*theta))*v
                P=scalp(t,v*(.948 if band else .935))
                path.append(P)
                rr.append(.096+(.72 if style=='fade' else .713 if record['rig'] else 1.16 if hd else 2.675)*(.961+.421*sin(6.793*i))*sin(pi*v)**.78)
            strand(path,rr,sheen if i%6==0 else hair,5 if band else 4 if hd else 3)
            if band:
                for k in [0,1]:
                    line=[]
                    for j,p in enumerate(path):
                        v=j/(len(path)-1)
                        o=Vector(p)
                        n0=(o-Vector((0,-3,88))).normalized()
                        s0=Vector((-sin(theta+v*.87),cos(theta+v*.87),.0613))
                        line.append(o+n0*((3.12+1.11*sin(theta*2.+j*.89))*sin(pi*v)**.71+2.79*(1-v)**10)+s0*(1.43*cos(k*1.4+i+j*.52)))
                    strand(line,[.076+.183*sin(pi*(j+.106)/len(line)) for j in range(len(line))],sheen if (i+k)%3==0 else hair,3)
    if pose=='guitar':
        rr0=rng.Random(seed+119)
        for j in range(164):
            angle=.761+j*.01411+rr0.uniform(-.106,.11)
            lean0=rr0.uniform(.375,.924)
            length0=rr0.uniform(.38,.763)
            bulge=rr0.uniform(1.2,4.386)
            pts=[]
            for m in range(10):
                t=m*.11111
                p=Vector(scalp(angle+lean0*t,max(0,t*length0-.011)))
                across0=(p-Vector((0,9,60))).normalized()
                pts.append(p+across0*bulge*sin(pi*t*.88)**1.061+Vector((-1.731*sin(pi*t),.43*cos(t*8+j*2),2.1*cos(t*6+j)*t)))
            strand(pts,[.036,.211,.48,.791,.816,.649,.529,.41,.272,.044],hair if j%5 else sheen,4)
    if (band or (record['rig'] and not cap)) and style!='tapered':
        # Finer wisps break up the edge of the combed hairline, including
        # individual tapered hairs a fraction of a millimetre across.
        rx0=rng.Random(seed+6552)
        nx=222 if band else 108 if female else 82
        for j in range(nx):
            angle=.216+j*(2.713/nx)+rx0.uniform(-.013,.014)
            offs=rx0.uniform(-.044,-.002)
            lean0=rx0.uniform(.031,.16)*tilt
            line=[]
            for v in (0,.11,.27,.53,.77,1.):
                a0=angle+v*lean0
                pt=Vector(scalp(a0,v*.232+offs))
                norm0=(pt-Vector((0,-4,83))).normalized()
                line.append(pt+norm0*(.213+2.262*sin(v*pi)+.533*sin(.38*j+v*4.)))
            strand(line,[.041,.168,.293,.269,.196,.027],hair if j%6 else sheen,3)
    if female and hd and (not cap) and style in ('bun','pony','bob','waves','long'):
        # Fine temple wisps are seated at the front edge, clear of the earring.
        rx=rng.Random(seed^13710)
        for side0 in (-1,1):
            for j in range(10 if record['rig'] else 3):
                a=.31+.0031*j+.031*sin(5*j)
                if side0<0:a=pi-a
                root0=scalp(a,.058)
                sz=rx.uniform(18.,44.)
                bend=rx.uniform(2.,7.)
                line=[]
                for k in range(6):
                    q=k/5
                    line.append((root0[0]+side0*bend*sin(q*3.711),root0[1]+7*sin(q*3.)+q*3.13,root0[2]-q*sz))
                strand(line,[.19,.328,.37,.29,.176,.021],hair if j%3 else sheen,3)
    cut_at('Accessories')
    if close and not band and (seed%14==5 or seed%37==14) and pose!='lean':
        # Thin spectacle rims, temples tucked behind the ears. No opaque lens
        # in this clear-glass pair. A small highlight follows the upper rim.
        acetate=mat('Eyewear • tortoise','#361c12',.247,.371)
        for sign0 in [-1,1]:
            loop=[]
            for i in range(21):
                theta=tau*i/20
                a0=sign0*(31.36+25.9*cos(theta))
                loop.append((a0,98.31-.00619*a0*a0,71.76+17.18*sin(theta)))
            strand(loop,1.641,acetate,6)
            strand(loop[1:8],.598,stud,4)
            strand([(sign0*56,79.73,78.41),(sign0*69.39,59.686,74.89),
                    (sign0*75.39,6.412,63.81),(sign0*73.6,-12.451,53.36)],1.718,acetate,6)
        strand([(-6.216,98.14,74.99),(0.,100.124,77.66),(6.218,98.14,74.99)],1.617,acetate,6)
    if cap:
        capm=hp([main,accent,white])
        ballcap(seed,team,hd,record['rig'],H,W,capm,main,trim,accent,white,black,hball,loft,unit,strand)
