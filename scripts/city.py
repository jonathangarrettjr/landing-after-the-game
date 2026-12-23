"""Downtown and Southbank context for October 2018. Local meters. +x east, +y north."""
def city():
    r=random.Random(1827)
    S=(-1,1)
    def M(name,c,em=0,rough=.42,metal=0):
        return mat('City | '+name,c,rough,metal,em)
    concrete=M('Ivory precast','#ada9a5',0,.67)
    limestone=M('Warm limestone','#cac2b4',.046,.56)
    granite=M('Plinth granite','#453e44')
    steel=M('Deck iron','#3e4c5c',0,.42,.32)
    alu=M('Satin aluminum','#848c9f',0,.29,.48)
    glass=M('Midnight glazing','#1c2d43',0,.22,.46)
    deep=M('Smoked curtain','#151d32',0,.32,.32)
    sea=M('River glass','#305173',0,.24,.43)
    paving=M('Waterfront','#656772')
    night=M('Louvre shadow','#182031')
    lamp=M('Sodium light','#ffb35c',8)
    cafe=M('Ground floors','#ffb46a',1.7)
    gold=M('Wells Fargo sign','#ffac26',4.0)
    pearl=M('Daylight channel sign','#ffe4b0',2.55)
    stop=M('Beacon','#ff1830',9)
    ice=M('Cool architectural','#76afff',.75)
    blue=M('Blue bridge | base','#103792',.42,.42,.14)
    lit=M('Blue bridge | cobalt wash','#063bfd',1.04)
    edge=M('Blue bridge | uplight','#218aff',1.892)
    trimGold=M('Crown | sodium wash','#ffb455',.76)
    trimWarm=M('Warm cladding','#ffcf98',.34)
    trimCool=M('Cool cladding','#98b4e2',.26)
    trimIce=M('Soft white','#bfdafa',.7)
    overhead=M('Office | reflected strip','#ffedcc',1.65)
    atrium=M('Atrium | reflected sky','#436186',.18,.21,.36)
    shimmer=random.Random(31218)
    offices=[
        M('Office · late shift','#ffcf83',1.14),M('Office · shades','#edbd87',.305),
        M('Office · daylight','#ffe8c8',.921),M('Office · blinds','#9aafc9',.457),
        M('Office · warm spill','#ffae60',.86),M('Office · halls','#d0d2cb',.61),
        M('Office · fluorescent','#ffe9be',1.36),M('Office · cleaning','#b0bac4',.217)]
    closed=[glass,glass,glass,sea,deep,deep,M('Reflected blues','#5c7087',.124,.19,.38),M('Blue shades','#354360',.162,.22,.34)]
    # Interior elevations on the near banks. Cool reflected sky smears between
    # curtain walls and unlit rooms. Desks, soffits and columns are actual planes.
    fen=random.Random(40873)
    steelShadow=M('Tinted division','#212532',.139,.3,.28)
    frost=M('Pulled blinds','#a6957b',.185,.48,.16)
    aqua=M('Cool transom','#90a0a9',.364,.21,.416)
    rib=M('Streetlight reflection','#a37c5a',.18,.27,.33)
    whiteTube=M('Ceiling strip','#ffe9c0',3.63,.33,.16)
    highLamp=M('Luminous ceiling','#fff5e1',1.26,.41,.23)
    medium=[M('Empty rooms '+str(i),c,s,.28,.15) for i,(c,s) in enumerate([('#6f8699',.221),('#514b46',.27),('#917957',.456),('#aea287',.366),('#635042',.516),('#8d8a74',.211)])]
    def line(x,y,z,w,h,n,a=0,density=.27,bar=.11,closedset=None,details=True):
        # A row of bays with common tenant / light color and half-height shades.
        co,si=round(cos(a)),round(sin(a))
        p=w/n
        tones=closedset or closed
        day=r.choice(offices); shade=r.choice(tones)
        active=False
        rate=1.139*density*r.choice([.25,.65,.8,.95,1,1.2,1.55,1.95])
        near=(-330<x<260 and -12<y<343) or 233<x<530 and -565<y<-356
        if x<-210 and y>224 and z>15: rate*=1.59
        if 29<x<85 and 131<y<180:rate*=.74
        bandR=fen.choice([night,metal if 'metal' in globals() else alu,steelShadow,steel])
        bar=max(bar,p*.094)
        gap=bar*.5
        def bay(x1,x2,z1,z2,mat,q=0.):
            poly([(x+x1*co+si*q,y+x1*si-co*q,z1),(x+x2*co+si*q,y+x2*si-co*q,z1),
                  (x+x2*co+si*q,y+x2*si-co*q,z2),(x+x1*co+si*q,y+x1*si-co*q,z2)],mat)
        h0,h1=z-h/2,z+h/2
        for i in range(n):
            if i==0 or r.random()<.47:
                active=r.random()<rate
                if r.random()<.6: day=r.choice(offices)
                if r.random()<.55: shade=r.choice(tones)
            x1=-w*.5+p*i+gap
            x2=x1+p-bar
            if active:
                litHeight=h*r.choice([.4,.7,1,1,1,1])
                if litHeight<h:bay(x1,x2,h0,h1-litHeight,shade)
                ceiling=shimmer.choice([day,day,day,offices[5],offices[6],offices[0]])
                split=h1-litHeight*shimmer.uniform(.15,.45)
                bay(x1,x2,h1-litHeight,split,day)
                bay(x1,x2,split,h1,ceiling)
                bay(x1-gap,x1,h0,h1,night,.012)
                if shimmer.random()<.62:
                    bay(x1,x2,h1-litHeight,h1-litHeight*(1-shimmer.uniform(.12,.39)),shimmer.choice([deep,glass,steel]),.023)
                if details:
                    # Reflected overhead strip and desk-height silhouettes
                    if r.random()>.32:bay(x1+.16*p,x2-.1*p,h1-.21,h1-.06,overhead,.038)
                    if litHeight>h*.82 and r.random()>.49:
                        bay(x1+.08*p,x1+.38*p,h0,h0+r.uniform(.3,.95),granite,.031)
                if near:
                    # Ceiling lamps slightly off centre, silhouette of a filing
                    # cabinet, and fine mullions catching a little of the room light.
                    bs=h1-litHeight
                    inset=min(.036,p*.021)
                    if fen.random()<.717:
                        dx=fen.uniform(.014,.25)*p
                        span=min(p*(.51 if fen.random()<.6 else .61),x2-x1-dx)
                        bay(x1+dx,x1+dx+span,h1-.154,h1-.070,fen.choice([highLamp,whiteTube,overhead]),.058)
                        if fen.random()<.4:bay(x1+dx+.09,x1+dx+span-.09,h1-.314,h1-.260,overhead,.059)
                    if fen.random()<.76 and litHeight>h*.56:
                        btm=bs+fen.uniform(.12,.42)*litHeight
                        bay(x1,x2,bs,btm,fen.choice(medium),.048)
                        if fen.random()<.74:
                            xs=x1+p*fen.uniform(.053,.51)
                            bay(xs,xs+fen.uniform(.15,.304)*p,btm,btm+fen.uniform(.176,.28)*litHeight,steelShadow,.051)
                        if fen.random()<.278:
                            bay(x1,x2,btm,btm+inset,bandR,.06)
                    if fen.random()<.74:
                        u=x1+(x2-x1)*fen.choice([.276,.479,.685,.092])
                        bay(u,u+fen.uniform(.034,.11)*p,bs,h1,fen.choice([steelShadow,frost,steel,alu]),.063)
                    if fen.random()>.613:
                        d=fen.uniform(.13,.389)
                        bay(x2-d*p,x2,h1-litHeight,h1,fen.choice([frost,medium[2],rib,aqua,night]),.071)
                    bay(x1-inset,x1+.008,h0,h1,fen.choice([frost,rib,steelShadow,steel,alu]),.082)
                    bay(x2-.076,x2+.004,h0,h1,bandR,.085)
            else:
                tone=r.choice(tones) if r.random()<.21 else shade
                bay(x1,x2,h0,h1,tone)
                if not near: continue
                # Partial reflections bring a third, intermediate value to rows
                # of glass. Grouping them by floor keeps the verticals distinct.
                if fen.random()<.213:
                    b=fen.uniform(.16,.68)
                    q=fen.choice(medium[:3]+[glass,steelShadow,night,shade])
                    bay(x1+.01,x2-.01,h0+.055,h0+h*b,q,.018)
                if fen.random()<.068:
                    bay(x1+p*.119,x2-p*.221,h1-.21,h1-.13,fen.choice([trimCool,trimWarm,overhead,aqua]),.032)
                if fen.random()<.42:bay(x1-.044,x1+.026,h0,h1,bandR,.023)
        if near:
            bay(-w*.499,w*.499,h0-.021,h0+.055,steelShadow,.065)
            bay(-w*.497,w*.497,h1-.046,h1+.006,fen.choice([steel,alu,trimCool,night,bandR]),.067)
    def wrap(x,y,z,w,d,h,p=2.1,density=.27,higher=False,details=False,backs=False):
        for a in S:
            if (a>0)==higher or backs:
                line(x,y+(d/2+.05)*a,z,w,h,round(w/p),pi if a>0 else 0,density,details=details)
            line(x+(w/2+.05)*a,y,z,d,h,round(d/p),pi/2*a,density,details=details)
    def highrise(x,y,w,d,floors,base=1,story=3.8,skin=glass,trim=alu,pitch=2.35,density=.26,higher=False,fac=.63):
        h=floors*story
        box((x,y,base+h/2),(w,d,h),skin)
        for i in range(floors):
            z=base+story*i
            box((x,y,z+.11),(w+.35,d+.35,(1-fac)*story*.62),trim)
            wrap(x,y,z+story*.53,w,d,story*fac,pitch,density,higher)
        box((x,y,base+h-.2),(w+.55,d+.55,.73),trim)
        if floors>=7:
            for signum in S:
                for end in S:box((x+signum*(w/2-.14),y+end*d/2,base+h*.5),(.48,.53,h-.4),trim)
                box((x,y+signum*(d/2+.24),base+h-1.06),(w+.28,.22,.32),night)
                box((x,y+signum*(d/2+.16),base+h-.45),(w+.28,.31,.12),trimCool)
                if floors>=12:
                    for b in S:
                        box((x+signum*(w/2-.53),y+b*(d/2-.6),base+h+.75),(.24,.24,1.56),alu)
                        if signum==b:box((x+signum*(w/2-.53),y+b*(d/2-.6),base+h+1.6),(.23,.23,.18),stop)
            if floors>10:
                box((x,y,base+h+.88),(w*.42,d*.51,1.92),steel)
                for j in range(4):
                    box((x+w*(j-1.5)*.088,y,base+h+1.83),(w*.087,d*.48,.37),night)
        for i in range(4 if x!=-80 else 0):
            xx=x+r.uniform(-.29,.29)*w
            yy=y+r.uniform(-.29,.29)*d
            box((xx,yy,base+h+.4),(r.uniform(2,6),r.uniform(2.8,8.8),r.uniform(1.7,4)),skin)
    def masts(x,y,z,w,d,n):
        for i in range(n):
            xx=x+r.uniform(-.49,.49)*w
            yy=y+r.uniform(-.41,.41)*d
            h=r.uniform(1.1,5.2)
            box((xx,yy,z+h/2),(.18,.18,h),alu)
            if h>4.5:box((xx,yy,z+h),(.29,.29,.23),stop)
    group('Northbank | riverfront blocks')
    collection('15   •   Main Street Bridge')
    # Vertical lift bridge and through trusses. West sidewalk faces the Landing.
    X=0
    Y=0
    Z=11.5
    D=11
    group('Main St | four lanes + sidewalks')
    box((X,Y-119,Z-.83),(18,528,1.65),steel)
    box((X,Y-119,Z),(14.5,528,.12),granite)
    for a in S:
        box((X+a*8.35,Y-119,Z+.11),(1.9,528,.22),concrete)
        box((X+a*9.18,Y-119,Z-.43),(.31,528,.6),blue)
    for i in (-363,-328,-293,-258,-223,-188,-153,-123,-56,56,128):
        if abs(i)==56:
            box((X,Y+i,.24),(20.53,8.004,3.9),granite)
            continue
        box((X,Y+i,3.5),(17,4,14),concrete)
        box((X,Y+i,8.8),(18.6,5,1.4),granite)
        box((X,Y+i,-.75),(20,6.5,2.9),granite)
    loadfile('through_truss.py')
    jacksonville_truss(blue,lit,edge,steel,alu,night,concrete,granite,stop,lamp)
    loadfile('lift.py')
    historic_lift(blue,lit,edge,steel,alu,night,concrete,granite,stop,lamp)
    group('Main St | river traffic, lanes, handrails')
    for a in S:
        x=X+a*9.2
        for k in range(4):
            box((x,Y-119,Z+.51+.255*k),(.085,528,.061),alu)
        for k in range(212):
            box((x,Y+2.5*(k-153),Z+.79),(.1,.082,1.29),alu)
        box((X+.12*a,Y-119,Z+.073),(.12,528,.018),concrete)
        for k in range(52):
            box((X+3.49*a,Y+(k-37.5)*10,Z+.073),(.11,4,.018),concrete)
        for k in range(-18,8):
            y=Y+20*k
            # Small streetlights, fixture hoods and deck wash
            if abs(k)<=7:
                box((x-a*1.7,y,Z+4.45),(.29,.67,.15),lamp)
                rod((x-a*1.7,y,Z+4.45),(x-a*1.7,y,Z),.083,alu)
            else:
                rod((x,y,Z+.42),(x,y,Z+7.15),.108,alu)
                rod((x,y,Z+6.7),(x-2.1*a,y,Z+7.78),.089,alu)
                box((x-2.1*a,y,Z+7.78),(.76,.53,.22),lamp)
            box((x,y,Z-1.12),(.38,2.44,.32),lit)
            box((x,y,Z-.19),(.11,19.82,.15),lit)
    for k in range(-18,8,2):
        light('Bridge • sodium',(X+4.1,Y+k*20,Z+5.1),'#ffbd75',815,.91)
    for k in range(-6,7):
        light('Bridge • blue batten',(-8.8,k*20,Z-.24),'#1e54ff',386,1.36)
    pivot('Span | 2017 alignment',(163.16,-141.05,0),.1367)
    collection('16   •   Laura / Bay skyline')
    group('01 Independent Square | Wells Fargo')
    x,y=63,166
    box((x,y,82),(54,30,162),glass)
    for a in S:
        box((x+a*26,y,82),(4.2,33.4,162),limestone)
    box((x,y,156.5),(55,32,13),limestone)
    label('WELLS FARGO',(x,y-16.15,156.45),46,gold,font='georgiab')
    for a in S:
        u=x+a*47
        v=x+a*24
        poly([(u,y-47,7),(u,y+47,7),(v,y+15,34),(v,y-15,34)],concrete)
    for a in S:
        poly([(x-47,y+a*47,7),(x+47,y+a*47,7),(x+24,y+a*15,34),(x-24,y+a*15,34)],sea)
    box((x,y,3.2),(95,95,7.2),glass)
    # One Independent Drive, flared glass atrium and continuous piers
    for a in S:
        for b in S:
            rod((x+26*a,y+16*b,34),(x+49*a,y+49*b,7),2.2,limestone,4)
            rod((x+25*a,y+16*b,34),(x+48*a,y+49*b,7),.37,cafe,4)
            box((x+27.6*a,y+16.7*b,94.9),(.28,.25,123.9),concrete)
            box((x+24.05*a,y+16.6*b,94.9),(.19,.32,121.8),alu)
        for j in range(-15,16):
            u=j/15
            rod((x+u*46,y+47.15*a,7),(x+u*24,y+15.15*a,34),.10,alu,4)
            rod((x+47.15*a,y+u*46,7),(x+24.15*a,y+u*14,34),.083,alu,4)
        for j in range(9):
            t=j/9
            box((x,y+a*(47.2-32*t),7+27*t),(94-46*t,.24,.22),steel)
            box((x+a*(47.2-23*t),y,7+27*t),(.23,94-64*t,.24),steel)
        line(x,y+a*47.55,3.75,94,4.7,30,pi if a>0 else 0,.56)
        for j in range(-14,15):
            box((x+3.2*j,y+47.69*a,3.82),(.44,.54,6.2),concrete)
            box((x+3.2*j,y+47.95*a,6.8),(.54,.62,.25),cafe)
        for j in range(7):
            box((x+27.6*a,y+(j-3)*4.5,93.9),(.42,.55,123),limestone)
    for j in range(32):
        z=34.+j*3.625
        line(x,y-15.06,z+1.95,47.75,2.82,31,density=.265,bar=.12)
        box((x,y-15.17,z+.14),(48,.23,.13),steel)
        for a in S:
            line(x+27.66*a,y,z+1.95,28,2.78,15,a*pi*.5,.16)
    for j in range(-15,16):
        box((x+47.75/31*(j+.5),y-15.11,92),(.061,.17,116),steel)
    box((x,y-15.52,149.8),(48,1.2,.55),granite)
    box((x,y-16.05,162),(55,.19,.28),concrete)
    box((x,y-16.1,151.3),(46,.28,.09),cafe)
    box((x,y,163.72),(16,7,1.72),steel)
    masts(x,y,163,49,23,16)
    # Warm parapet spill and cool flared atrium. Thin returns at each vertical.
    box((x,y-16.24,162.73),(55.5,.55,.39),trimWarm)
    box((x,y-16.28,150.25),(49,.64,.43),trimGold)
    for a in S:
        for j in range(18):
            z=34+(j+.5)*6.4
            box((x+26*a,y-16.78,z),(3.86,.19,6.32),trimWarm if j in [0,17] else limestone)
        box((x+24.29*a,y-16.83,92.2),(.36,.38,116.42),trimWarm)
        box((x+27.83*a,y-16.81,97.8),(.31,.25,129.87),trimCool)
        box((x+25.24*a,y-16.87,92.2),(.16,.23,116.6),alu)
        light('One Independent | parapet graze',(x+25*a,y-19.5,149.21),'#ffd5a0',1650,2.1,(x+25*a,y-16,162),54)
        light('One Independent | plaza graze',(x+26*a,y-20,34),'#ffc37d',2350,1.8,(x+26*a,y-16,49),50)
        rod((x+23.68*a,y-16.9,34.05),(x+46.5*a,y-49,7.55),.49,trimWarm,4)
        rod((x+25.89*a,y-17.68,34.05),(x+48.64*a,y-50,7.55),.54,trimGold,4)
        rod((x+23.97*a,y-16.88,34.05),(x+47*a,y-48.91,7.55),.13,overhead,4)
    for j in range(9):
        def atr(i,k):
            t=k/9
            return (x+(i-15)/15*(46-22*t),y-47.16+32*t,7+27*t)
        for i in range(30):
            if True:
                pane=M('Smoked pyramid • '+str((i+j)%4), ['#365b71','#365477','#3c5e75','#48667e'][(i+j)%4],.125+.032*j,.21,.51)
                poly([atr(i,j),atr(i+1,j),atr(i+1,j+1),atr(i,j+1)],pane)
        box((x,y-47.31+32*j/9,7+3*j),(92-44*j/9,.27,.22),alu)
    box((x,y-16.74,34.2),(48,1.8,.54),trimCool)
    group('76 S Laura | 1989 stepped tower')
    x,y=-31,145
    box((x,y,34),(33,53,68),glass)
    box((x,y,9.3),(34,54,18),concrete)
    for j in range(5):
        box((x,y,71.7+j*7.4),(28-5*j,52-3*j,7.4),glass)
    for i in range(24):
        top=18+50*i/13 if i<13 else 68+3.7*(i-13)
        k=max(0,min(4,(i-13)//2))
        w=33.2 if top<68 else 28.2-5*k
        dep=53.2 if top<68 else 52.2-3*k
        box((x,y,top),(w,dep,1.45),concrete)
        box((x,y,top+.53),(w+.16,dep+.16,.21),trimWarm if i>12 else trimCool)
        box((x,y,top-.56),(w+.16,dep+.16,.21),steel)
    box((x,y,61),(2.7,54.5,96),sea)
    for j in range(13):
        wrap(x,y,20.25+j*3.85,33,53,2.01,1.88,.21,details=True)
    for i in range(5):
        w,dep=28-5*i,52-3*i
        for j in range(2):
            wrap(x,y,69.87+i*7.4+j*3.7,w,dep,2.06,1.84,.23,details=True)
        for a in S:
            box((x+a*(w/2-.3),y,75.13+i*7.4),(.42,dep,.23),alu)
    box((x,y,11),(16.7,54.6,20),glass)
    for j in range(5):line(x,y-27.34,2.3+j*3.66,16.4,2.69,7,density=.36)
    for a in S:
        for j in range(5):
            line(x+a*12.5,y-27.07,3.65+3.25*j,6,1.88,3,density=.23)
        box((x+1.35*a,y-27.32,64),(.16,.17,88),alu)
        # Side display inferred from the 2016 view. Exact changeover unknown.
        box((x+1.408*a,y,107.128),(.144,31.41,3.73),deep)
        label('SunTrust',(x+a*1.534,y,107.12),21.155,pearl,a*pi/2,font='timesbd')
        box((x+a*1.41,y,108.94),(.23,53.85,.21),trimCool)
        for j in range(5):
            xx=x+a*(13.3-2.5*j)
            dep=52-3*j
            z=75.42+7.4*j
            box((xx,y,z),(.83,dep+.47,.45),trimWarm)
            box((xx-a*1.18,y-dep/2-.13,z),(2.97,.35,.42),trimGold)
            box((xx-a*1.18,y-dep/2-.08,z+.35),(2.9,.26,.3),trimWarm)
            box((xx+a*.41,y-dep/2-.23,z-3.85),(.38,.46,7.4),trimCool)
            box((xx+a*.41,y-dep/2-.35,z-3.85),(.09,.32,7.4),trimIce)
        for j in range(9):
            box((x+1.37*a,y-27.4,22+j*9.2),(.12,.25,8.89),trimCool)
        for j in range(-8,9):
            box((x+1.44*a,y+j*3,107),(.21,.27,3.77),steel)
    box((x,y,108.96),(2.8,54.65,.25),trimIce)
    group('50 N Laura | Bank of America Tower')
    x,y=-32,282
    box((x,y,79),(45,45,160),deep)
    box((x,y,161),(39,39,14),glass)
    for a in S:
        poly([(x-19.5,y+a*19.5,168),(x+19.5,y+a*19.5,168),(x,y,188)],granite)
        poly([(x+a*19.5,y-19.5,168),(x+a*19.5,y+19.5,168),(x,y,188)],granite)
        for b in S:
            rod((x+a*19.5,y+b*19.5,168),(x,y,188),.41,trimGold)
    for i in range(39):
        z=5.8+3.86*i
        # dark frame: blue curtain glass center, paired corner fins.
        wrap(x,y,z,45,45,2.41,1.94,.215,details=True)
        line(x,y-23.08,z,20.8,2.58,11,density=.23)
        box((x,y-22.56,z-1.44),(45,.25,.22),alu)
    for a in S:
        for b in S:
            box((x+a*21.8,y+21.8*b,82),(2.5,2.5,154),steel)
        box((x+a*10.72,y-22.93,83),(.68,1.2,151),steel)
        box((x+a*21,y-22.91,82),(.48,.6,154),granite)
        for i in range(8):
            box((x+a*(11+i*1.3),y-22.95,164),(.21,.21,7.8),trimCool)
        for i in range(-11,12):
            t=i/11
            rod((x+t*19.5,y+a*19.55,168),(x,y,188),.114,trimWarm if abs(i)<8 else trimGold,4)
            rod((x+a*19.55,y+t*19.5,168),(x,y,188),.114,trimWarm if abs(i)<8 else trimGold,4)
    for j in range(4):
        wrap(x,y,159.73+2.29*j,39,39,1.52,2,.36)
    for j in range(5):
        box((x,y,168.15+3.8*j),(39-7.4*j,39-7.4*j,.32),trimGold if j in [0,4] else steel)
    box((x,y-22.8,79),(21,.48,159),glass)
    for a in S:
        box((x+a*10.55,y-23.37,84),(.29,.32,150),trimCool)
        box((x+a*20.98,y-23.26,84),(.48,.34,150),trimCool)
        box((x+a*15.83,y-22.7,163.33),(10.49,.38,8.73),glass)
        box((x+a*15.83,y-22.79,167.7),(10.63,.43,.43),trimWarm)
        for j in range(3):
            box((x+a*16.09,y-22.99,161.17+2.1*j),(10.3,.37,.22),alu)
        box((x,y+a*19.74,168),(39.44,.42,.61),trimGold)
        light('Laura | pyramid wash',(x+21*a,y-22,168.92),'#ffc475',2450,1.9,(x+9*a,y-10,177),45)
    ball((x,y,188.2),.4,stop)
    # West of Laura: garage, CSX and hotel district. East: Bay and river blocks.
    group('West Bay | office district')
    highrise(-80,162,48,87,7,.2,3.5,concrete,concrete,3.31,.06,fac=.42)
    highrise(-85,258,41,42,12,.2,3.74,steel,granite,2.9,.25)
    highrise(-157,271,45,47,18,.2,3.95,deep,steel,2,.18)
    for a in S:
        for b in (-20,-7,7,20):
            box((-157+b,271+a*23.8,37),(1.09,.94,74),limestone)
            box((-157+a*22.8,271+b,37),(.94,1.1,74),limestone)
    box((-157,271,73.56),(45,47,6),alu)
    label('BB&T',(-157,247.26,73.1),12,pearl,font='timesbd')
    highrise(-176,113,46,54,20,1,4,glass,concrete,2.16,.289)
    for k in range(2):
        box((-176,113,83+4*k),(38-8*k,46-8*k,4),steel)
    highrise(-264,278,102,37,30,0,4.16,glass,alu,2.06,.257)
    box((-264,278,129.4),(102,37,9.2),limestone)
    label('TIAA Bank',(-264,259.27,129.65),36,pearl)
    group('Water Street | CSX headquarters')
    highrise(-200,32,69,44,15,0,3.8,glass,concrete,1.874,.27,fac=.55)
    for i in range(16):
        box((-200,32,i*3.8),(70,45,1.5),limestone)
    box((-200,32,3.95),(77,52,8.1),sea)
    for j in range(19):
        a=j*pi/19
        b=(j+1)*pi/19
        def crown(u,y):
            return (-200+15*cos(u),y,57+12*sin(u))
        poly([crown(a,12),crown(a,53),crown(b,53),crown(b,12)],sea)
        poly([crown(a,12),crown(b,12),(-200,12,57)],concrete)
        rod(crown(a,12),crown(b,12),.32,ice,4)
    box((-200,10.8,58.3),(20,1.7,7),sea)
    label('CSX',(-200,9.8,58.34),15,pearl)
    for j in range(17):
        u=(j-8)*1.7
        box((-200+u,11.89,57.0+sqrt(1-(u/15)**2)*6),(.41,.45,sqrt(1-(u/15)**2)*12),trimCool)
    for a in S:
        box((-200+22.54*a,9.48,56.42),(22.3,.55,.48),trimWarm)
        box((-200+34.5*a,9.48,32),(.32,.55,49),alu)
    loadfile('citywest.py')
    west_lights(M,limestone,night,highLamp,steel,trimGold,stop,glass,alu)
    group('Laura Street | historic blocks')
    for xx,yy,w,d,f in [
        (29,258,44,52,8),(78,260,42,45,12),(116,259,27,38,7),
        (109,303,30,34,14),(27,298,39,47,10),(-87,299,29,42,12),
        (179,200,32,37,7),(210,270,30,47,9),(176,143,29,42,4)]:
        highrise(xx,yy,w,d,f,.1,4.15,concrete,granite,3.26,.21,fac=.53)
        h=f*4.15
        for j in range(-2,3):
            box((xx+.217*j*w,yy-d/2,h*.51),(.73,1.1,h*.95),limestone)
        for k in (0,1):
            box((xx,yy,h+k*.7),(w+2.5-k,d+2.5-k,.64),limestone)
    group('Bay Street | east blocks')
    highrise(318,149,58,71,5,0,3.8,concrete,alu,3.3,.14)
    highrise(308,49,58,53,13,2,3.5,concrete,concrete,2.85,.33)
    highrise(339,-.5,76,32,18,1,3.9,concrete,concrete,3.15,.28)
    for i in range(-5,6):
        box((339+7.2*i,-16.9,33),(.61,1.1,65.9),limestone)
    highrise(383,31,23,48,17,0,4,concrete,alu,3.1,.24)
    for i in range(-10,11):
        x=i*53+r.uniform(-3,3)
        for j in range(2):
            h=r.randint(4,13)
            highrise(x,380+92*j+r.uniform(-7,7),r.uniform(29,48),r.uniform(34,50),h,0,4.3,r.choice([steel,concrete,glass]),alu,4,.21)
    # North waterfront. East and west stand-ins extend from the detailed site.
    foliage=[M('Oak canopy','#203637'),M('Palm canopy','#244535'),M('Live oak','#1f2932')]
    def tree(x,y,h):
        rod((x,y,0),(x+.4,y+.17,h),.31,granite,6,.14)
        for j in range(3):
            ball((x+r.uniform(-1.84,1.84),y+r.uniform(-1.37,1.37),h+r.uniform(-.94,.71)),(3.4,3.27,2.53),r.choice(foliage),6,4)
    collection('17   •   Southbank and promenade')
    group('Southbank | promenade')
    for i in range(-46,65):
        x=15.8*i
        y=margin(x,southpoints)
        if 188<x<218:continue
        box((x,y-1.23,2.44),(.15,.15,5.05),alu)
        box((x,y-1.23,5.16),(.65,.65,.65),pearl if i%3==1 else lamp)
        box((x,y+.19,.04),(1.05,1.3,.52),cafe)
        if r.random()<.76:tree(x,y-7,r.uniform(4,7))
    group('Southbank | Riverplace Tower')
    x,y=431,-517
    highrise(x,y,41,44,28,10,4,glass,limestone,2.1,.27,True,.55)
    box((x,y,4.5),(67,70,9.7),granite)
    box((x,y,8.7),(70,72,1.45),limestone)
    for j in range(29):
        box((x,y,10+4*j),(46.9,48.3,1.23),limestone)
    for a in S:
        for b in S:
            box((x+16.45*a,y+22.88*b,67),(2.83,2.31,117),limestone)
            box((x+21.72*a,y+16.64*b,67),(2.31,2.83,117),limestone)
        for j in range(8):
            box((x,y+a*23.81,122.6+j*.93),(45.5,.33,.38),alu)
    box((x,y,126.5),(45.2,47,8.37),concrete)
    box((x,y,130.57),(47,48,1.5),limestone)
    label('Ameris Bank',(x,y+24.14,126.66),24,pearl,pi,'timesbd')
    masts(x,y,131,36,29,8)
    group('Southbank | hotel and riverwalk')
    highrise(302,-462,57,27,10,1,3.83,granite,granite,3.38,.32,True)
    for i in range(-8,9):
        box((302+i*3.5,-447.88,19.7),(.41,1.68,37.29),concrete)
    box((302,-461,40),(60,33,2.44),limestone)
    box((302,-446.9,5.55),(69,26,11.55),glass)
    line(302,-433.7,8.4,66,4.78,27,pi,.77)
    highrise(542,-512,36,36,26,0,3.56,glass,limestone,2.66,.27,True)
    highrise(611,-527,44,47,36,0,3.44,glass,concrete,2.92,.21,True)
    for j in range(35):
        z=3.44*(j+1)
        box((611,-527,z),(49,53,.68),limestone)
    for a in S:
        box((611+a*20,-502,65),(3.33,5,130),limestone)
        box((611+a*11,-502,65),(1.25,4,130),concrete)
        box((611+a*20,-499.47,117),(.53,.19,24),ice)
    box((611,-527,128),(44,48,7.48),concrete)
    for j in range(4):
        box((611,-527,132+j*1.71),(35-j*6,38-j*4,1.81),glass)
    for x,y,w,d,n in [
        (751,-575,32,34,26),(691,-562,23,33,12),(822,-541,58,34,7),
        (58,-611,48,39,6),(-83,-722,36,57,10),(-241,-921,51,43,21),
        (-309,-953,44,58,17),(-457,-1189,54,31,11),(-599,-1230,66,38,18)]:
        highrise(x,y,w,d,n,.1,3.91,r.choice([glass,steel,concrete]),alu,2.92,.26,True)
    for j in range(-1,16):
        highrise(58*j,-727+r.uniform(-23,23),r.uniform(33,50),r.uniform(21,52),r.randint(2,7),0,3.7,r.choice([steel,concrete]),concrete,4,.2,True)
    group('Southbank | St Johns River Park')
    for x in (87,124,156):
        highrise(x,-552,34,35,2,.1,4.59,granite,limestone,2.71,.4,True)
    # Friendship Fountain. Approximate period silhouettes, not the later light show.
    rod((119,-502,-.45),(119,-502,.87),30,concrete,48)
    rod((119,-502,.82),(119,-502,.92),29.3,ice,48)
    for j in range(24):
        a=tau*j/24
        for k in range(9):
            def jet(t):
                d=22-13*t
                return 119+d*cos(a),-502+d*sin(a),.83+27*t*(1-t)
            rod(jet(k/9),jet((k+1)/9),.15,ice,4)
        t=1.34+.32*cos(a*5)
        rod((119+3*cos(a),-502+3*sin(a),.88),(119+5*cos(a),-502+5*sin(a),9*t),.27,ice,4,.09)
    for j in range(-25,26):
        x=32*j
        if -67<x<149:continue
        y=margin(x,southpoints)-18+r.uniform(-3,2)
        box((x,y,2.55),(19,7,5.13),granite)
        line(x,y+3.62,2.44,18,3.22,8,pi,.65)
        box((x,y,5.47),(20,8.6,.78),concrete)
