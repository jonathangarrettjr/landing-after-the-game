# Set out over the county 2017 orthophoto. Fountain centre is local zero.
def exhaust(x,y,z,h,r):
    profile(x,y,z,[(0,r*1.36),(.16,r*1.14),(.22,r),(.24+h,r),(.24+h,r*1.29),(.31+h,r*1.42),(.44+h,r*1.28),(.455+h,r*.78)],rim,14)
    rod((x,y,z+.434+h),(x,y,z+.468+h),r*.91,iron,12)
def hvac(x,y,z,w,d,h,big=False):
    box((x,y,z+.15),(w+.21,d+.16,.31),iron)
    box((x,y,z+.1+h*.5),(w,d,h),concrete)
    box((x,y,z+h+.085),(w+.08,d+.08,.14),metal)
    n=max(1,round(d/w))
    r=min(d/(2*n),w/2)*.85
    for i in range(n):
        Y=y+d*((i+.5)/n-.5)
        rod((x,Y,z+h+.14),(x,Y,z+h+.2),r,iron,16)
        for j in range(7):
            a=tau*j/7;R=r*.38
            box((x+R*cos(a),Y+R*sin(a),z+h+.215),(r*.97,r*.24,.026),concrete,a+.34)
        rod((x,Y,z+h+.21),(x,Y,z+h+.27),r*.24,metal,10)
        if big:
            for k in range(-5,6):
                l=2*sqrt(r*r-(k*r*.184)**2)
                for sgn in [-1,1]:
                    box((x if sgn<0 else x+k*r*.184,Y+k*r*.184 if sgn<0 else Y,z+h+.34),(l,.039,.056),metal,0 if sgn<0 else pi/2)
    for side in (-1,1):
        X=x+side*w*.501
        box((X,y,z+h*.53),(.06,d*.92,h*.66),dark)
        for k in range(5):box((X+side*.047,y,z+h*(.25+.14*k)),(.073,d*.91,.029),metal)
    rod((x,y-d*.51,z+.34),(x,y-d*.51,z+h+.15),.066,metal)
def periphery(P,top,mt=stucco):
    solidpoly(P,-.05,top,mt)
    solidpoly(P,top-.012,.074,tar)
    for a,b in zip(P,P[1:]+[P[0]]):
        curved(a,b,.193,top,.44,mt)
        curved(a,b,.24,top+.44,.059,painted)
def crown(x,y,z,w,d,t):
    # Low hipped caps over the two river restaurants
    def corner(j,k):
        u,v=[(-1,-1),(1,-1),(1,1),(-1,1)][j%4]
        return Vector((x+u*(w*.5-k*t),y+v*(d*.5-k*t),z+1.84*k))
    for j in range(4):
        a=corner(j,0);b=corner(j+1,0);c=corner(j+1,1);e=corner(j,1)
        poly([a,b,c,e],roof)
        beam(a,b,.32,.32,rim)
        beam(a,e,.19,.21,rim)
        K=round((a-b).length/.54)
        for k in range(1,K):
            p=a.lerp(b,k/K);q=e.lerp(c,k/K)
            beam(p,q,.044,.054,rim)
        q=a.lerp(b,.5)
        area('Corner • roof lantern',q+Vector((0,0,5.46)),q,'#ffae72',798,7.76,6.32)
    box((x,y,z+1.77),(w-2*t+.11,d-2*t+.11,.18),rim)
    for j in range(2):hvac(x-1.35+j*2.7,y,z+1.89,1.32,1.81,.66)
    # dormant dormer ventilator to river
    box((x+1.4,y-d*.419,z+.58),(4.18,2.98,.79),rim)
    box((x+1.4,y-d*.489,z+.61),(3.84,.73,.69),glass)
    for j in range(13):box((x-.39+.3*j,y-d*.512,z+.62),(.059,.099,.75),metal)
def service_roofs():
    group('Shed roofs • service wing west')
    def radial(r,a,b,n):return [ar(a+(b-a)*j/n,r,0)[:2] for j in range(n+1)]
    p=radial(82.8,-1.50,-.92,12)+[(-60.6,45.8),(-53.1,53.6),(-38.7,38.8)]+radial(55.4,-.78,-1.5,12)
    periphery(p,8.05)
    p=radial(77.5,-.049,.56,14)+[(61.4,64),(61.4,54.5),(81.93,54.5),(81.93,11.4),(56.1,11.4)]+radial(55.4,1.37,-.05,19)
    group('Shed roofs • service wing east')
    periphery(p,8.37)
    periphery([(82,1),(92.68,1),(92.68,44.9),(82,44.9)],6.01)
    for k in range(6):
        x=83.66+4*(k%2);y=6.44+12.84*(k//2)
        box((x,y,6.14),(.06,8.8,.12),metal)
    hvac(75,31,8.44,5.89,13.3,2.9,True)
    for x in [70.8,79.25]:
        for k in range(2):
            Y=25.6+4*k
            rod((x,Y,8.84),(x,Y+8,8.84),.2,metal)
            rod((x,Y+8,8.84),(75,Y+8,8.84),.19,metal)
        box((x,30.4,8.59),(1.45,16.9,.19),concrete)
    for y in [46,48]:
        for x in [55,58,61,64,67]:hvac(x,y,8.49,1.12,1.37,.64)
    for side in (-1,1):
        group('Air handling • '+('east' if side>0 else 'west'))
        x1,x2=(54,87.7) if side>0 else (53,71.85)
        periphery([(side*x1,.4),(side*x2,.4),(side*x2,11.95),(side*x1,11.95)],9.54)
        for j in range(3):hvac(side*(67+1.4*j),6.1,9.68,1.17,1.57,.71)
        for j in range(9 if side<0 else 4):
            a=side*(1.31-j*.044)
            x,y,z=ar(a,62.24,8.14 if side<0 else 8.48)
            hvac(x,y,z,1.83,1.63,1.21)
        for j in range(9):
            a=side*(1.39-j*.066)
            x,y,z=ar(a,52.77,13.14)
            if j%4==3:continue
            exhaust(x,y,z,1.16 if j%2 else .71,.37)
        for j in range(6):
            x,y,z=ar(side*(.114+j*.235),33.4,11.36)
            if side<0 and j==1:continue
            exhaust(x,y,z,.98,.247)
        # Mixed heights at the street facade
        for y in [5,9,15,19,23,27,31,35,39,43]:
            if side<0:continue
            box((92.75,y,2.81),(.222,.5,5.63),painted)
            if y in [9,23,35]:
                box((92.8,y+1.91,1.41),(.156,2.98,2.82),iron)
                for k in range(10):box((92.86,y+1.9,.24+.23*k),(.071,2.89,.073),metal)
                box((93.12,y+1.91,3.61),(.5,.63,.14),bulb)
                light('Service doorway',(93.3,y+1.91,3.24),'#ffdbb1',60,.41)
        for j in range(8):
            v=side*(1.45-.09*j)
            x,y,z=ar(v,83.08,6)
            if side>0:continue
            box((x,y,3.26),(.58,.53,6.5),stone,-v)
            if j%2==1:
                x,y,z=ar(v,83.74,5.11);light('Hogan • under trees',(x,y,z),'#ffc280',278,.53);ball((x,y,z),.19,bulb)
        group('River restaurants • roofs '+str(side))
        x1,x2,x3=(54.4,76.39,94.1) if side==1 else (54.4,79.9,102.4)
        periphery([(side*x1,-24.21),(side*x2,-24.21),(side*x2,-8.69),(side*x1,-8.69)],8.86)
        for j in range(3):
            hvac(side*(x1+5+j*5.2),-11.34,9,2.04,2.57,1.12)
            hvac(side*(x1+6+j*3.58),-17.14,9,1.07,1.19,.75)
        for j in range(3):
            X=side*(x1+4+1.11*j)
            rod((X,-22,9.22),(X,-14.65,9.22),.09,metal)
            rod((X,-14.65,9.22),(side*(x2-3),-14.65,9.22),.09,metal)
        box(((x2+x3)*.5*side,-15.86,4.29),(x3-x2-.45,17.32,8.6),stucco)
        crown((x2+x3)*.5*side,-15.86,8.67,x3-x2+.33,18.37,5.74)
        for k in range(5):
            X=side*(64+5*k)
            box((X,.5,3.31),(.76,.46,6.7),stone)
        for k in range(14):
            X=side*(57+2*k)
            box((X,.12,4.52),(1.9,.31,6.88),glass if k%4 else litglass[3])
            box((X,-8.6,4.46),(1.9,.3,7.3),glass if k%4 else litglass[3])
        box((side*55.4,-4.1,8.7),(6.3,9.45,.16),adeck)
        for x in [53.5,56.5]:
            rod((x*side,-.64,8.7),(x*side,-8.58,8.7),.087,metal)
def market_roof():
    group('Concentric roof • lower apron')
    canopy(-pi/2,pi/2,25.1,42.49,9.82,12.51,n=48)
    for i in range(48):
        a=-pi/2+i*pi/48;b=a+pi/48
        for z in (9.66,9.84):
            beam(ar(a,25.13,z),ar(b,25.13,z),.22,.11,painted if z<9.7 else rim)
        beam(ar(a,25.39,9.6),ar(b,25.39,9.6),.127,.097,teal)
        beam(ar(a,31.2,10.39),ar(b,31.2,10.39),.15,.21,teal)
        if not i%2:
            beam(ar(a,25.22,9.55),ar(a,42.5,12.19),.147,.21,teal)
        # shallow clerestory and light trusses
        u=a
        for k in range(3):
            v=u+(b-a)/3
            poly([ar(u,42.30,12.31),ar(v,42.3,12.31),ar(v,42.3,14.03),ar(u,42.3,14.03)],tint)
            beam(ar(u,42.24,12.33),ar(u,42.24,14.1),.103,.125,painted);u=v
        if i%2==0:
            for rr in [25.34,31.03,42.62]:
                z=9.47 if rr<26 else 10.27 if rr<34 else 12.04
                beam(ar(a,rr,z),ar(b+pi/48,rr,z),.12,.147,teal)
    group('Concentric roof • lantern')
    canopy(-pi/2,pi/2,41.67,47.61,13.89,15.33,n=48)
    canopy(-pi/2,pi/2,47.61,59.86,15.33,11.54,n=48)
    for side in (-1,1):
        for j in range(10):
            x=(42.42+j*1.61)*side;z=14.19+(47.61-abs(x))*.29 if abs(x)>47 else 13.78+(abs(x)-42)*.21
            box((x,.01,(z+9.6)/2),(1.54,.11,z-9.6),glass)
            box((x-.773*side,-.04,(z+9.6)/2),(.095,.16,z-9.59),painted)
        for x in [26,31,36,41]:
            X=side*x
            box((X+side*2.5,.01,9.59+(x-23)*.064),(5,.15,.33+.16*(x-23)),glass)
            beam((X,0,9.24),(X,0,9.82+.16*(x-25)),.12,.15,painted)
    if 'tabletop' in arg:group('North facade  |  vertical wall')
    for i in range(-12,12):
        a=i*pi/24;b=a+pi/24;t=(a+b)/2
        beam(ar(a,59.69,11.36),ar(b,59.69,11.36),.19,.27,painted)
        if -6<=i<0:continue
        arc(a,b,57.9,58.3,0,11.79,stucco)
        for j in range(5):
            u=a+(b-a)*j/5;v=u+(b-a)/5
            arc(u,v,58.33,58.42,8.7,11.23,glass if j!=2 or i%3 else litglass[7])
            rod(ar(u,58.49,8.6),ar(u,58.49,11.44),.071,green)
        if i%2==0:
            light('Roof light • rake',ar(a,60.81,16.16),'#ffba8a',826,1.24,ar(a,50.7,13.7),66)
    if 'tabletop' in arg:group('Concentric roof  |  support beams')
    # roof framing above upper concourse
    for i in range(-12,13):
        a=i*pi/24
        for r,R,z,Z in [(41.92,47.61,13.43,14.89),(47.61,59.71,14.89,11.15)]:
            beam(ar(a,r,z),ar(a,R,Z),.23,.28,teal)
        beam(ar(a,32,10.36),ar(a,58.12,10.36),.158,.225,teal)
        beam(ar(a,42.61,10.36),ar(a,47.61,14.82),.15,.15,teal)
        beam(ar(a,47.62,14.82),ar(a,57.68,10.36),.15,.15,teal)
        beam(ar(a,36.81,10.36),ar(a,42,12.15),.15,.15,teal)
        beam(ar(a,42.52,10.36),ar(a,42.52,13.42),.18,.26,teal)
        if i<12:
            beam(ar(a,41.94,13.39),ar(a+pi/24,41.94,13.39),.214,.14,painted)
            beam(ar(a,42.57,10.34),ar(a+pi/24,42.57,10.34),.14,.185,teal)
        if i%2==0:
            area('Courtyard roof • graze',ar(a,28.76,17.42),ar(a,38,11.7),'#ffb18a',958,10.2,6.78)
    group('North facade • shed and vents')
    canopy(-.788,-.06,56,79.97,10.81,7.96,n=18)
    for t in [-.61,-.36,-.133]:
        for j in range(3):
            r=63.9+j*1.7;h=10.81-(r-56)*.119
            box(ar(t,r,h+.162),(1.68,1.71,.31),metal,-t)
            box(ar(t,r,h+.294),(1.53,1.61,.12),glass,-t)
    for t in [-.55,-.485,-.29]:
        x,y,z=ar(t,69.2,9.2);exhaust(x,y,z,.75,.38)
    for t in [-.78,-.06]:
        for r in [57.1,68]:
            h=10.81-(r-56)*.119
            poly([ar(t,r,0),ar(t,r+10.96,0),ar(t,r+10.96,h-1.39),ar(t,r,h)],glass)
        for r in range(58,78,2):beam(ar(t,r,0),ar(t,r,10.81-(r-56)*.119),.17,.182,teal)

loadfile('fascia.py')
group('Skyline letters • river face')
letters=mat('Pylon lettering | opal and green','#d9f5ff',.36,.08,3.6)
nt=letters.node_tree
g=node(nt,'ShaderNodeNewGeometry',-820,150)
sep=node(nt,'ShaderNodeSeparateXYZ',-620,150);link(nt,g,'Normal',sep,0)
rg=node(nt,'ShaderNodeMath',-460,150);rg.operation='LESS_THAN';rg.inputs[1].default_value=-.2;link(nt,sep,1,rg,0)
bs=nt.nodes.get('Principled BSDF')
mx=node(nt,'ShaderNodeMixRGB',-220,230);mx.inputs[1].default_value=(*rgb('#174a42'),1);mx.inputs[2].default_value=(*rgb('#f5faff'),1);link(nt,rg,0,mx,0);link(nt,mx,0,bs,'Base Color')
mscale=node(nt,'ShaderNodeMath',-220,-80);mscale.operation='MULTIPLY';mscale.inputs[1].default_value=3.3;link(nt,rg,0,mscale,0);link(nt,mscale,0,bs,'Emission Strength')
phrase='THE  JACKSONVILLE  LANDING'
# Pitches include a dark air gap, even between the two Ls in Jacksonville.
ink={'D':1.893,'I':.861,'J':1.039,'L':1.532,'H':1.895,'A':1.931,'G':1.918,'N':1.921,
     'E':1.573,'S':1.47,'K':1.915,'O':1.895,'C':1.775,'V':1.953,'T':1.738}
widths=[1.342 if c==' ' else ink[c]+.304 for c in phrase]
u=-sum(widths)*.5
for c,w in zip(phrase,widths):
    t=(u+w*.5)/43.42;u+=w
    if c==' ':continue
    ob=fascia_text(c,ar(t,43.42,17.284),ink[c],2.029,letters,'timesbd',-t,depth=.313,bevel=.0036)
    ob.data.materials.append(green)
    for h in [16.51,17.991]:rod(ar(t,43.505,h),ar(t,43.706,h),.05,green,8)
for i in range(-13,13):
    a=i*pi/64;b=a+pi/64
    for z in [16.08,18.44]:rod(ar(a,43.69,z),ar(b,43.69,z),.066,painted,10)
    rod(ar(a,43.69,16.02),ar(b,43.69,18.49),.034,metal)
    rod(ar(a,43.69,18.49),ar(b,43.69,16.02),.034,metal)
    rod(ar(a,43.69,16.09),ar(a,43.69,18.5),.05,metal)
    if i%2:
        rod(ar(a,43.69,14.1),ar(a,43.69,18.49),.083,painted)
        rod(ar(a,46.75,15.23),ar(a,43.69,18.41),.067,metal)
        rod(ar(a,43.61,16.3),ar(a,43.21,16.3),.07,metal)
        rod(ar(a,43.61,17.92),ar(a,43.21,17.92),.07,metal)
        x,y,z=ar(a,46.59,15.47)
        box((x,y,z),(.46,.48,.24),metal,-a)
market_roof()
service_roofs()
