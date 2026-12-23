"""Night skyline refinements. Buildings away from the river are massing context.
Glazing patterns, parked cars, road lighting and occupancy cues are interpretive.
"""
def high_windows():
    group('Independent Square  |  glazed skirt and lobby')
    r=random.Random(81040)
    def tone(key,col,strength,dist=.34,metal=.17):
        return mat('Evening • '+key,col,dist,metal,strength)
    trim=tone("Reflective uprights","#989385",.078,.28,.64)
    metal0=tone("Frame • anodised bronze","#2e3031",.0,.376,.73)
    limestone=tone("Fluted stone","#b1a493",.24,.48,.16)
    arch=tone('Yellow limestone','#dac09b',.436,.43,.162)
    halo=tone('Warm highlight','#ffe4aa',1.51,.32,.23)
    curtain=tone("Faint reflection","#50657b",.102,.193,.587)
    grays=[tone('Blind '+str(k),c,.048+.026*(k%3),.151,.53)
           for k,c in enumerate(['#526784','#587187','#394958','#607897','#3c5663','#405462'])]
    warms=[tone('Room '+str(k),c,g,.219,.225) for k,(c,g) in enumerate([
        ('#ffc594',.565),('#ffdfad',1.),('#eee2be',.825),('#b8c6cd',.441),('#ffcca1',.277),('#6a6259',.237)])]
    night=tone('Louver recess','#0c1420',0,.421,.12)
    x,y=63,166
    # The low shoulder carries a secondary series of amber transoms; dark panels
    # pick up cool reflections and the warm light from below the band of glass.
    for side in [0,-1,1]:
        axis=Vector((1,0,0) if not side else (0,-side,0))
        out0=Vector((0,-1,0) if not side else (side,0,0))
        def panel(u,v,delta=.379):
            width=46-22*v if not side else 46-31*v
            off=47-(32 if not side else 23)*v
            return Vector((x,y,7+27*v))+out0*(off+delta)+axis*(u*width)
        def facet(a,b,k,l,m,dep=.391):
            poly([panel(a,k,dep),panel(b,k,dep),panel(b,l,dep),panel(a,l,dep)],m)
        for i in range(30):
            u=(i-15)/15
            u1=(i-14)/15
            beam(panel(u,0,.413),panel(u,1,.413),.083,.182,trim if i%5==0 else metal0)
            for j in range(10):
                v=j*.1;v1=v+.1
                bright=(1<j<5 and -11<i-15<9 and (not side or abs(i-15)<7))
                in_room=(bright and r.random()<.67) or j in [0,6,8] and r.random()<.139
                shade=r.choice(grays)
                facet(u+.003,u1-.003,v+.002,v1-.002,shade)
                if in_room:
                    k=r.choice(warms[:4] if j<5 else warms[3:])
                    facet(u+.005,u1-.004,v+.019,v+.079,k,.397)
                    facet(u+.005,u1-.004,v+.076,v+.081,halo,.405)
                    if i%5 in (0,2):
                        facet(u+.007,u+.033,v+.014,v+.045,metal0,.407)
                else:
                    if (j*3+i*2)%7<3:
                        facet(u+.009,u+.054,v+.079,v+.086,warms[5],.397)
                    if j==0:facet(u+.004,u1-.005,v+.012,v+.015,arch,.407)
                facet(u+.029,u+.031,v,v1,metal0,.432)
        for j in range(11):
            t=j*.1
            beam(panel(-1,t,.426),panel(1,t,.426),.191,.094,metal0)
            if j in [0,9]:
                beam(panel(-1,t,.432),panel(1,t,.432),.073,.041,arch)
        for k in (-1,1):
            beam(panel(.999*k,0,.487),panel(.999*k,1,.487),.38,.26,arch)
            beam(panel(1.011*k,0,.623),panel(1.011*k,1,.623),.28,.29,halo)
        # Small openings, corridors and doors under the great skirt.
        for i in range(-14,15):
            o=Vector((x,y,0))+axis*i*3.2+out0*47.881
            def pt(dx,h,b=.0):return o+axis*dx+out0*b+Vector((0,0,h))
            if side:
                beam(pt(-1.488,3.314),pt(1.488,3.314),.31,5.851,r.choice(grays))
                for d in [-1,1]:
                    beam(pt(.08*d,3.498,.177),pt(1.41*d,3.498,.177),.064,4.832,r.choice(warms if i%4 else grays))
                beam(pt(-1.515,0,.154),pt(-1.515,6.751,.154),.37,.41,limestone)
            beam(pt(-1.49,5.84,.193),pt(1.49,5.84,.193),.075,.061,halo)
            for h in [2.926,4.453]:
                beam(pt(-1.49,h,.201),pt(1.49,h,.201),.055,.096,metal0)
    box((63,116.519,4.988),(31.281,5.662,.772),metal0)
    box((63,113.688,4.897),(31.4,.264,.267),halo)
    for dx in [-14.581,-7.474,7.474,14.581]:
        box((x+dx,114.404,2.321),(.473,.413,4.66),limestone)
        area('Independent • recessed canopy',(x+dx,115.878,4.459),(x+dx,114,0),'#ffc38b',578,4.032,1.84)
    for dx in (-43.49,-30.14,-22.91,22.91,30.14,43.49):
        box((x+dx,115.11,.303),(6.941,3.273,.601),wallstone)
        for j in range(8):
            ball((x+dx-2.9+j*.801,115.118,.792),(.691,.765,.547),r.choice(leaves),7,4)
        light('Bank • plaza',(x+dx,112.793,1.137),'#ffa668',176,.563)
    for a in (-1,1):
        # Tall glazed side walls, behind the narrow pale edge frame. Break up
        # the specular face with thin floor plates, corner spandrels and shades.
        X=x+28.124*a
        for j in range(32):
            z=34.+j*3.625
            box((X,y,z+.293),(.053,30.081,.54),metal0)
            pos=r.choice([True,False,False,False]);m=r.choice(warms)
            for i in range(18):
                Y=y+(i-8.5)*1.625
                if r.random()<.4:pos=r.random()<.265;m=r.choice(warms)
                p=r.choice(grays)
                box((X,Y,z+2.061),(.074,1.571,2.892),p)
                if pos:
                    h=r.uniform(.92,2.264)
                    box((X+.051*a,Y,z+3.068-h/2),(.041,1.475,h),m)
                    if j%3:box((X+.088*a,Y,z+2.985),(.012,1.112,.127),halo)
            for m1 in [-1,1]:box((X+.144*a,y+15.539*m1,z+1.776),(.353,1.62,3.601),limestone)
        for m1 in [-1,1]:
            box((X+.114*a,y+16.433*m1,91.8),(.372,.511,116.4),arch)
            for j in [34,57,80,103,126]:
                box((X-.517*a,y+16.982*m1,j+11.301),(.908,.448,22.602),limestone)
        for dy in [13.653,-13.653]:
            box((X-.211*a,y+dy,155.621),(.036,.034,10.585),metal0)
            ball((X-.174*a,y+dy,163.241),.261,crimsonlight,10,4)
    for k in range(-15,16):
        box((x+47.75/31*(k+.5),y-15.212,92.22),(.031,.075,115.32),trim)
    for j in range(31):
        z=34+j*3.625
        for d in [-1,1]:
            box((x+d*11.944,y-15.248,z+3.46),(23.63,.073,.041),trim)
    for j in range(19):
        box((x+(j-9)*2.882,y-16.035,156.976),(.047,.129,10.566),trim)
    group('West skyline • concrete catches and amber crowns')
    # Soft uplighting outside the stepped former SunTrust façade and below TIAA Bank.
    for cx,cy,z,ax,ay in [(-31,145,18.01,16.6,26.92),(-264,278,123.891,50.41,18.8),(-200,32,58.81,34.5,22.85),(-157,271,73.86,22.34,23.916)]:
        for d in (-1,1):
            box((cx+d*(ax+.24),cy,z-.029),(.053,ay*2,.216),arch)
            for k in range(11):
                p=(cx+ax*(k*.2-1),cy-ay-.688,z+.246)
                box(p,(.427,.414,.196),warms[1])
            for m in (1,):
                light('Sign • wall grazing',(cx+d*ax*.81,cy-ay-3.013,z+.761),'#ffdcab',1428,2.113,(cx+d*ax*.69,cy-ay,z+6.24),82)
        if ax<20:continue
        if cx not in [-200,-157]:
            for j in range(2):box((cx,cy-ay-.431,z+j*1.883),(2*ax+.111,.327,.172),arch)
    # Closer columns in the street-facing SunTrust lobby.
    for d in [-1,1]:
        for j in range(5):
            z=2.353+j*3.189
            for k in range(11):
                m=r.choice(warms[1:] if (j+k)%4 else grays)
                box((-31+d*17.154,145+(k-5)*4.809,z),(.041,4.074,1.761),m)
        for j in range(13):box((-31+d*17.166,145+(j-6)*4.46,9.363),(.753,.559,17.693),limestone)
        for k in range(5):
            box((-31+d*11.87,117.592,3.64+3.25*k),(9.1,.114,2.04),r.choice(warms[2:]))
        for k in range(4):
            box((-31+d*(8.15+k*2.78),117.471,9.25),(.472,.54,17.492),limestone)
        box((-31+d*12.38,117.181,4.986),(9.77,2.04,1.388),limestone)
        box((-31+d*12.38,116.147,4.653),(9.84,.092,.278),halo)
        area('Lobby • edge',(-31+d*11.68,113.04,11.387),(-31+d*11.44,118.61,5.887),'#fbd4a8',2823,7.64,5.52)
    # Add extended blue architectural highlights to pyramidal roof. White point beacon.
    for d in [-1,1]:
        for s0 in [-1,1]:
            rod((-32+d*19.558,282+s0*19.572,168.773),(-32,282,188.278),.172,halo,7)
        for z in [157.613,163,167.977]:
            box((-32,258.769,z),(41.835,.216,.177),warms[3])
        ball((-32+d*19.42,262.512,168.51),.418,crimsonlight,8,5)
    flush()


def garage():
    group('Hogan Street  |  parking structure')
    r=random.Random(136769)
    ename='Garage • '
    cement=mat(ename+'dressed concrete','#a59785',.71,.09,.072)
    deckpaint=mat(ename+'white arrows','#ead5b9',.47,.19,.236)
    g_iron=mat(ename+'steel cable','#495264',.299,.64)
    g_shadow=mat(ename+'wall inside','#463d3c',.735,0,.17)
    g_strip=mat(ename+'overhead lamps','#ffdb96',.331,.16,3.7)
    zinc=mat(ename+'flashing','#6e7f95',.261,.625,.084)
    flare=[mat(ename+'bay '+str(i),c,.49,.115,h) for i,(c,h) in enumerate([
        ('#e09752',.468),('#eca462',.749),('#ffe2a5',.908),('#fbc57c',.611),('#ffcb98',.757),('#cfc9ae',.41),('#6d6766',.092)])]
    # Front and side openings, parked silhouettes behind the cabled parapet.
    for side in [0,1,-1]:
        a=0 if side==0 else pi*.5*side
        dx=Vector((cos(a),sin(a),0));dy=Vector((sin(a),-cos(a),0))
        width=48 if side==0 else 87
        origin=Vector((-80,162,.141))+dy*((43.5 if side==0 else 24)+.137)
        def pos(x,v,z):return origin+x*dx+v*dy+z*up
        def slab(x,v,z,w,d,h,m):box(pos(x,v,z),(w,d,h),m,a)
        count=7 if not side else 13
        pitch=width/count
        for j in range(7):
            z=.192+3.5*j
            slab(0,.016,z+1.802,width,.084,2.23,g_shadow)
            for k in range(count):
                x=pitch*(k+.5-count/2)
                m=r.choice(flare)
                slab(x,.055,z+2.164,pitch-.113,.044,1.476,m)
                slab(x,.21,z+1.804,.11,.34,2.81,g_iron)
                if r.random()>.21:slab(x-1.344,.135,z+2.688,1.933,.076,.119,g_strip)
                for hand in [-1,1]:
                    if r.random()<.69:
                        slab(x+hand*pitch*.266,.129,z+1.299,2.716,.091,.589,g_shadow)
                        slab(x+hand*pitch*.266,.136,z+1.6,1.429,.129,.34,g_shadow)
                        slab(x+hand*pitch*.266,.155,z+1.804,1.481,.097,.12,g_iron)
            for v in [1.628,1.936]:slab(0,.318,z+v,width,.026,.027,g_iron)
            slab(0,.31,z+.801,width,.44,1.357,cement)
            slab(0,.556,z+1.416,width,.11,.078,zinc)
        for i in range(count+1):
            slab((i-count*.5)*pitch,.413,12.44,.751,.617,24.8,cement)
        slab(0,.231,25.456,width+.36,.399,.963,cement)
        slab(0,.188,25.998,width+.51,.624,.125,zinc)
    top=25.11
    box((-80,162,top-.062),(47.45,86.41,.124),roaddeck)
    box((-80,205,top+.51),(47.492,.68,1.06),cement)
    parked=[]
    for j,x in enumerate([-100.614,-91.6,-86.213,-73.991,-68.598,-59.505]):
        for i in range(27):
            y=123.87+i*2.834
            if i>=23 and j in [0,1,2] or (i<=2 and j==5) or j in [3,4] and i<12:continue
            box((x,y,top+.014),(5.1,.109,.027),deckpaint)
            if r.random()<.71:
                parked.append(((x+r.uniform(-.172,.172),y+1.401,top+.026),r.choice([0,pi])+r.uniform(-.045,.045)))
    # Long opening between the ramps.
    for i in [0,1]:
        x=-74.01+i*5.42
        box((x,139.91,top+.009),(5.238,33.69,.018),g_shadow)
        for d in [-1,1]:
            if d<0 or i==1:
                box((x+d*2.72,139.91,top+.696),(.201,34.385,1.293),cement)
                box((x+d*2.72,139.91,top+1.355),(.22,34.477,.112),zinc)
        box((x,122.721,top+.541),(5.372,.373,1.169),cement)
        for k in range(6):
            box((x,125.012+k*5.26,top+.021),(2.91,.136,.019),g_iron)
    for x,y,z,w,d,h in [(-97.687,195.68,27.6,10.38,12.41,4.977),(-60.755,123.555,27.198,7.986,8.461,4.376)]:
        box((x,y,z),(w,d,h),cement)
        box((x,y,z+h/2),(w+.21,d+.22,.33),zinc)
        box((x,y,z+h/2+.211),(w-.38,d-.41,.11),roaddeck)
        for i in range(3):
            box((x+(i-1)*2.045,y-d/2-.117,z-.334),(1.642,.032,2.109),flare[2])
    for x,y in [(-88.856,128.681),(-88.82,167.68),(-71.342,186.173),(-71.234,152.777)]:
        p=Vector((x,y,top))
        rod(p,p+up*7.325,.137,g_iron,9,.068)
        box(p+up*7.301,(2.467,.362,.182),g_iron)
        box(p+up*7.223,(2.338,.32,.064),g_strip)
        light('Hogan • roof light',p+up*6.981,'#ffca89',2243,1.761,p,135)
    flush()
    for pt,aa in parked:place_auto(pt,aa)

def far_lights():
    r=random.Random(20063)
    group('Northbank  |  lights past Bay and the stadium district')
    colors=[mat('City | District '+str(k),c,.36,.18,p) for k,(c,p) in enumerate([
        ('#ffac49',8.97),('#ffb544',4.261),('#ffbd72',2.98),('#ffd89b',7.698),('#fff1c8',3.68),
        ('#ffce74',.819),('#ffce9d',1.917),('#c7e3ff',1.871),('#d7e7ff',7.14),('#f56c44',2.43)])]
    backmat=mat('Far blocks • walls','#162539',.523,.46,.11)
    # Bands of unevenly spaced points follow distant lines of development.
    # No volume or tiny light sources for Cycles to chase. The light meshes
    # remain visible in the water in camera and in the rear-view glazing.
    for bank in [-1,1]:
        group(('Northbank' if bank==1 else 'Southbank')+'  |  night streets')
        for x0 in range(-1330,1760,117):
            for j in range(12):
                x=x0+r.uniform(0,34)
                f=margin(x) if bank>0 else margin(x,southpoints)
                y=f+bank*(38+j*71+r.uniform(-25,16))
                if bank>0 and abs(x0+65)<520 and y<549:continue
                if bank<0 and abs(x0-500)<400 and y>-678:continue
                if bank<0 and -170<x<150 and y>-764:continue
                if abs(x-150)<190 and bank>0 and y<554:continue
                if r.random()<.32:continue
                a=r.uniform(-.153,.151)
                hue=r.randrange(9)
                z=r.uniform(3,11)
                width=r.uniform(44,105)
                pts=r.randrange(7,16)
                for k in range(pts):
                    if r.random()<.2:continue
                    u=width*k/pts
                    p=(x+u*cos(a),y+u*sin(a)+r.uniform(-2.44,2.44),z+r.uniform(-.39,.48))
                    h=r.uniform(.177,.573)*(1+.000391*min(1100,abs(p[0])))
                    m=colors[hue] if r.random()>.3 else r.choice(colors)
                    box(p,(h*1.9,h*1.45,h),m)
                if r.random()>.35:continue
                h=r.uniform(5.9,18.56)
                w=r.uniform(28,53)
                box((x+w*.5,y+bank*21,h*.5),(w,31,h),backmat)
                y0=y+bank*5.311
                for i in range(int(h/3.66)):
                    for k in range(10):
                        if r.random()<.48:continue
                        p=(x+(k+.58)*w*.1,y0,2.36+i*3.66)
                        box(p,(w*.072,.11,.873),r.choice(colors[4:8]))
                if r.random()<.19:box((x,y+bank*21,h+.519),(.453,.343,.491),crimsonlight)
        # A sporadic row along the far bank. Keep clear of the near quays.
        for x in range(-1241,1517,14):
            if bank==1 and -401<x<407 or bank==-1 and -80<x<405 or r.random()<.278:continue
            y=(margin(x) if bank>0 else margin(x,southpoints))+bank*10.906
            z=8.47+r.random()*.85
            rod((x,y,.01),(x,y,z),.109,metal,5)
            box((x,y,z),(.921,.91,.65),r.choice(colors[:4]))
    group('Bay Street  |  signs of life')
    for ax,ay,bx,by,step in [(-550,201,627,201,28),(-599,315,749,315,34),(-599,417,749,417,33),(-118,122,-118,411,27),(8,117,8,414,29),(248,89,248,386,31),(-905,-274,-496,-166,24)]:
        L=sqrt((bx-ax)**2+(by-ay)**2)
        for k in range(1,int(L/step)):
            w=k*step/L
            x=ax+(bx-ax)*w;y=ay+(by-ay)*w
            h=8.712
            rod((x,y,.021),(x,y,h),.116,metal,6,.07)
            box((x,y,h),(.643,.656,.476),r.choice(colors[:5]))
            if abs(x)<328 and y<249 and k%2:
                light('Street grid • sodium',(x,y,8.44),'#ffbb64',1594,1.221,(x,y,0),128)
    flush()
high_windows()
garage()
far_lights()
