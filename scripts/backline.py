"""Extra kit, rigging and audio patching for the close shots, all illustrative."""
def road_show():
    midnight=mat('Stage | Midnight paint','#171721')
    rubber=mat('Stage | Cables and grille','#0b0c0f')
    deck=mat('Stage | Phenolic deck','#212531')
    curtain=mat('Stage | Deep blue canvas','#162040')
    silver=mat('Stage | Aluminium','#adb5c8')
    chrome=mat('Stage | Chromed steel','#acb4c5')
    gold=mat('Stage | Brass','#ad6642')
    ivory=mat('Stage | Ivory','#f1eada')
    blueLed=mat('Driver • blue status light','#1687ff',.29,0,3.8)
    db=mat('Driver • signal','#81fa62',.25,.13,1.16)
    gaffer=mat('Cloth tape • black','#121217',.75)
    brushed=mat('Weathered black lacquer','#2d313d',.39,.31)
    meshDark=mat('Perforated steel grille','#303039',.37,.57)
    gray=mat('Grille cloth • grey blue','#484457',.71,.15)
    labelTape=mat('Marking • tape','#e3d6c1',.57)
    ink=mat('Recess • interior','#070709',.62)
    hot=mat('Cue light • amber','#fb5812',.26,.069,3.5)
    coil=mat('Snake • patch cables','#141417',.4,.03)
    coating(deck,'#14171d','#3f4650',3.147,.0022,.448)
    coating(midnight,'#090918','#1a1c26',41,.0015,.45)
    coating(curtain,'#04122a','#152f63',1.41,.0023,.73)
    coating(mat('Stage | Crimson lacquer','#aa2533'),'#951321','#bd202f',42,0,.209)
    coating(mat('Stage | Red canvas','#b1242e'),'#a22029','#ce2d3c',1.41,.003,.62)
    deckZ=1.15
    def tube(pts,r=.0063,m=coil,N=7):
        for p,q in zip(pts,pts[1:]):rod(p,q,r,m,N)
    def curve(p,q,r,s,th=.0068,m=coil,n=18):
        def pt(t):
            d=1-t
            return tuple(d**3*a+3*d*d*t*b+3*d*t*t*c+t**3*e for a,b,c,e in zip(p,q,r,s))
        tube([pt(i/n) for i in range(n+1)],th,m)
    def loop(x,y,z,a,b,count,r=.006,material=coil):
        tube([(x+a*sin(.19634954*k)+k*.00056,y+b*cos(.19634954*k),z+.005*sin(.19634954*k)+k*.000239) for k in range(32*count+1)],r,material)
    def dot(x,y,z,r,m=chrome):
        rod((x,y,z),(x,y+.0045,z),r,m)
    def device(x,y,z,width,body=brushed,diodes=4):
        box((x,y,z),(width,.014,.064),body)
        for d in (-1,1):
            for dy in [-.019,.019]:
                dot(x+d*(width/2-.01),y+.009,z+dy,.0039)
        for i in range(3):
            xx=x-.365*width+.047*i
            rod((xx,y+.007,z),(xx,y+.025,z),.016,ink,12,.014)
            rod((xx,y+.025,z),(xx,y+.026,z),.013,silver,12)
            box((xx+.004,y+.027,z+.008),(.0027,.002,.008),ivory)
        box((x+.05,y+.009,z),(.121,.011,.037),ink)
        box((x+.05,y+.0165,z),(.107,.004,.027),blueLed)
        for i in range(4):
            box((x+.026+.016*i,y+.019,z),(.013,.001,.012),gray)
        for i in range(diodes):dot(x+.224*width+i*.011,y+.008,z,.0037,db if i<diodes-1 else hot)
        dot(x+.422*width,y+.009,z,.008,hot)
    group('Stage dressing  |  Pipe, drape and exposed webbing')
    # Velour hangs in tight gathered folds, tapering towards the fly bar.
    def pleat(x,z):
        k=(z-1.15)/2.462
        phase=x*22+.32*cos(4*x+k)+.32*k*sin(2.2*x)
        return (x,-16.833+.049*cos(phase)+.017*cos(phase*2+.41*k)+.016*cos(2*x-.61*k),z)
    n=546
    mesh([pleat(-4.252+8.504*i/n,1.15+j*2.469/10) for j in range(11) for i in range(n+1)],
        [(q,q+n+1,q+n+2,q+1) for j in range(10) for q in range(j*(n+1),j*(n+1)+n)],curtain,True)
    rod((-4.319,-16.826,3.614),(4.319,-16.826,3.614),.023,midnight,12)
    for i in range(25):
        x=-4.222+i*.352
        for h in (3.663,4.915):
            dot(x,-16.919,h,.016,chrome);dot(x,-16.914,h,.008,ink)
        rod((x,-16.93,3.67),(x,-16.831,3.593),.004,gaffer)
    for i in range(9):
        x=-4.218+i*1.0545
        rod((x,-16.965,4.915),(x,-17.018,5.786),.008,rubber)
        box((x,-16.982,5.668),(.038,.073,.126),brushed)
    # Show power fed across the back of the truss, with light safety cables and rigging.
    for d in (-1,1):
        for j in range(3):
            for i in range(3):
                x=d*(.284+i*1.768)
                cable((x,-16.81-.05*j,5.747),(x+d*1.768,-16.81-.05*j,5.742),.128+.068*j,.011,coil)
                cable((x,-11.1-.05*j,5.72),(x+d*1.768,-11.1-.05*j,5.729),.146+.043*j,.008,coil)
            for z in [5.168,4.649,3.02,1.524]:
                box((d*7.054,-10.986,z),(.143,.162,.038),gaffer)
            rod((d*(7.002+.04*j),-10.991,1.211),(d*(7.002+.04*j),-10.948,5.812),.016,coil)
        for j in range(7):
            x=d*(.48+.82*j)
            cable((x,-11.02,5.805),(x+.128,-11.037,5.614),.183,.0094,coil)
            rod((x-.124,-11.02,5.501),(x-.124,-11.02,5.761),.014,silver)
            box((x,-11.02,5.746),(.26,.063,.027),midnight)
    group('Stage dressing  |  Amp cabinets · jack panels · power')
    for x in [-3.08,2.98]:
        for i in [0,1]:
            h=1.56+.81*i
            # Recessed drivers, painted hot-rolled steel and trim.
            for d in [-1,1]:
                for j in (-1,1):
                    X=x+.236*j;H=h+.174*d
                    rod((X,-15.136,H),(X,-15.129,H),.133,ink,28,.089)
                    rod((X,-15.128,H),(X,-15.117,H),.072,midnight,24,.051)
                    hoop((X,-15.132,H),.144,.144,.0061,brushed)
                    box((x+.486*d,-15.137,h+.389*j),(.042,.044,.04),silver)
                    dot(x+.483*d,-15.112,h+.388*j,.005,midnight)
                box((x+.473*d,-15.131,h),(.013,.025,.748),silver)
                box((x,-15.13,h+.375*d),(.963,.023,.011),silver)
                for j in (-1,1): 
                    rod((x+.507*d,-15.467,h+.091*j),(x+.507*d,-15.292,h+.091*j),.0121,silver)
            for j in range(72):
                box((x,-15.123,h-.35+j*.00985),(.926,.006,.0046),meshDark)
            for j in range(47):
                box((x-.458+j*.01986,-15.121,h),(.0019,.005,.728),gray)
            box((x,-15.109,h),(.192,.011,.056),ink)
            for j in range(13):
                box((x-.064+j*.0106,-15.101,h),(.005,.004,.009+.023*abs(sin(j*2.73))),ivory)
        # Illuminated valve vents and markings over the amp heads.
        for a in range(19):
            box((x-.362+.04*a,-15.189,2.983),(.022,.008,.036),ink)
        for a in range(8):
            dot(x-.32+.08*a,-15.151,2.88,.012,brushed)
            box((x-.32+.08*a,-15.145,2.89),(.0024,.004,.012),ivory)
        rod((x-.113,-15.39,3.08),(x+.113,-15.39,3.08),.019,midnight)
        for d in [-1,1]:
            rod((x+.113*d,-15.39,3.081),(x+.159*d,-15.39,3.014),.014,brushed)
        curve((x+.411,-15.175,2.871),(x+.812,-14.854,2.231),(x+.364,-15.178,1.395),(x+.72,-15.008,1.163))
        for j in [0,1]:
            curve((x+.712,-15.016+j*.04,1.161),(x+1.733,-14.546,1.16),(x-2.23,-13.38,1.166),(x+.21,-12.064+j*.059,1.161),.009)
        loop(x+.69,-14.613,1.16,.237,.209,3)

    # Road cases for in-ear returns and stage power. Add stepped detail beside amplifiers.
    for d in [-1,1]:
        for j in [0,1]:
            x=5.62*d+j*.16
            z=1.55+j*.81
            box((x,-16.228,z),(.518,.055,.632),midnight)
            for i in range(8):device(x,-16.185,z-.25+i*.071,.474,brushed if i%3 else meshDark,3+i%3)
            for a in [-1,1]:
                box((x+a*.506,-16.253,z),(.188,.062,.152),silver)
                box((x+a*.506,-16.217,z),(.148,.018,.13),ink)
                rod((x+a*.506-.065,-16.196,z),(x+a*.506+.065,-16.196,z),.0149,chrome)
                for z0 in (+.354,-.354):
                    box((x+a*.736,-16.233,z+z0),(.073,.078,.052),silver)
                for z0 in (.289,-.289):
                    box((x+a*.468,-16.243,z+z0),(.089,.042,.13),chrome)
                    box((x+a*.468,-16.216,z+z0),(.051,.021,.069),meshDark)
        x=4.523*d
        y=-14.981
        box((x,y,1.482),(.702,.624,.525),midnight)
        for side in [-1,1]:
            for j in [-1,1]:
                rod((x+side*.249,y+j*.226,1.152),(x+side*.249,y+j*.226,1.23),.043,ink)
                box((x+side*.327,y+j*.303,1.48),(.041,.043,.543),silver)
        for h in [1.224,1.63,1.744]:
            box((x,y,h),(.729,.637,.023),silver)
        for i in range(5):device(x,y+.312,1.276+i*.072,.584)
        loop(x,y,1.765,.244,.163,5,.012)
    group('Stage dressing  |  Wedge lines and input loom')
    for i,x in enumerate((-4.4,-2.65,-.90,.90,2.65,4.4)):
        for q in [-1,1]:
            box((x+.328*q,-11.071,1.307),(.011,.161,.067),ink)
            rod((x+.331*q,-11.116,1.305),(x+.331*q,-11.026,1.305),.0087,silver)
            for z in [1.244,1.375]:
                dot(x+q*.25,-10.833,z,.006,chrome)
        for j in range(20):
            box((x,-10.825,1.231+.0086*j),(.522,.004,.0031),meshDark)
        box((x-.158,-10.819,1.287),(.127,.004,.038),ink)
        for j in range(4):dot(x-.178+.021*j,-10.815,1.287,.0046,db if j<3 else hot)
        box((x,-11.274,1.164),(.019,.083,.011),labelTape)
        for dx in [-.248,.251]:
            box((x+dx,-10.929,1.167),(.073,.089,.035),rubber)
        curve((x-.245,-10.827,1.261),(x-.382,-10.71,1.145),(x-.453,-10.742,1.17),(x-.442,-11.32,1.163))
        loop(x-.5,-11.551,1.169,.157,.137,2)
        curve((x-.452,-11.349,1.167),(x-.412,-11.813,1.168),(x-.727,-11.399,1.163),(-5.47,-11.329+i*.015,1.172+i*.003),.009)
    for d in [-1,1]:
        for j in range(4):
            x=d*5.54
            curve((x+j*.023,-11.337,1.19),(x+.603*d,-11.748,1.167),(x-.391*d,-13.212,1.169),(x+d*.396,-15.984,1.164),.009)
        for j in [0,1]:
            box((d*(2.146+j*2.914),-11.394,1.178),(.051,.339,.013),gaffer,.114)
        # Water bottles by the pedal boards. Dark blue translucent-looking, ridged PET.
        for i in [0,1]:
            x=d*(3.413+.115*i);y=-12.041+.097*i
            blue=mat('Tinted PET','#576f83',.186,.29)
            profile(x,y,deckZ,[(0,.033),(.008,.036),(.068,.033),(.128,.034),(.157,.038),(.174,.034),(.199,.016),(.219,.016)],blue)
            rod((x,y,1.211),(x,y,1.278),.0347,gray,16)
            rod((x,y,1.221),(x,y,1.245),.035,labelTape,16)
            rod((x,y,1.362),(x,y,1.379),.0174,midnight,16)
            for z in [1.177,1.191,1.203,1.289,1.301]:
                rod((x,y,z),(x,y,z+.003),.036,blue,16)
    # Stage panels, latches, screws, gaffer's sightlines.
    group('Stage dressing  |  Scuffed deck and wing marks')
    for i in range(10):
        for j in range(4):
            for u in [-.704,.704]:
                for v in [-.831,.831]:
                    x=-6.75+1.5*i+u;y=-16.625+1.75*j+v
                    rod((x,y,1.149),(x,y,1.152),.0095,brushed)
    for x,y in [(0,-11.738),(-2.66,-12.332),(2.53,-12.456),(4.364,-13.847)]:
        for xx in [-.18,.18]:
            box((x+xx,y,1.152),(.121,.017,.002),labelTape)
            box((x+xx*.69,y-.031,1.152),(.017,.079,.002),labelTape)
    # Riser, channel mics and overheads.
    group('Backline  |  Riser textile · kick mic · overheads')
    x,y,h=-.625,-16.047,1.433
    def D(u,v,w):return Vector((x+u,y+v,h+w))
    rug=coating(mat('Drum rug • burgundy','#661b26',.75),'#1f1019','#6a2725',31,.002,.72)
    border=mat('Drum rug • straw','#987054',.81)
    box(D(0,.47,.001),(2.423,1.952,.004),rug)
    for d in [-1,1]:
        for i in range(3):
            m=border if i%2==0 else ink
            box(D(d*(1.18-i*.027),.47,.004),( .011,1.911,.003),m)
            box(D(0,.47+d*(.937-i*.027),.004),(2.375,.011,.003),m)
        for i in range(-12,13):
            for q in [-1,1]:
                box(D(.081*i+.019*q,.47+d*.826,.004),(.014,.044,.003),border,q*pi*.25)
    for w in [-.253,-.044]:
        box(D(0,1.602,w),(2.669,.032,.021),silver)
        for i in range(9):dot(x-.003+.314*(i-4),y+1.62,h+w,.0067,ink)
    for d in [-1,1]:
        box(D(1.307*d,1.601,-.142),(.067,.061,.277),chrome)
        box(D(.922*d,1.601,-.144),(.216,.023,.091),silver)
        box(D(.922*d,1.619,-.144),(.177,.023,.068),ink)
        for j in [-1,1]:dot(x+.922*d+.098*j,y+1.627,h-.144,.0065,midnight)
    for j in [-1,1]:
        if j==1:
            hoop(D(0,1.155,.319),.267,.267,.0028,gray)
            for a in range(7):box(D((a-3)*.012,1.155,.472),(.007,.002,.012+.035*abs(cos(a*1.72))),midnight)
        # Tall three point overhead boom stand.
        foot=D(1.063*j,.237,.035)
        for k in range(3):
            p=foot+Vector((.212*cos(tau*k/3),.212*sin(tau*k/3),-.021))
            rod(foot+Vector((0,0,.172)),p,.012,chrome);ball(p,.021,rubber)
        rod(foot,D(1.063*j,.237,1.482),.013,chrome)
        for w in [.132,.716,.883,1.437]:
            rod(D(1.063*j,.237,w),D(1.063*j,.237,w+.06),.019,brushed)
        rod(D(1.196*j,.18,1.46),D(.673*j,.556,1.602),.009,brushed)
        rod(D(.673*j,.556,1.603),D(.612*j,.567,1.478),.016,midnight)
        rod(D(.612*j,.567,1.478),D(.601*j,.568,1.458),.018,silver)
        cable(D(.673*j,.556,1.607),D(1.063*j,.237,1.488),.079,.0048,coil)
        curve(D(1.063*j,.237,1.488),D(1.21*j,.166,1.321),D(.962*j,.125,.039),D(1.177*j,.119,.019),.005)
        # clipped miniature mics on the toms
        rod(D(.278*j,.944,.821),D(.315*j,.916,.933),.0083,midnight)
        rod(D(.315*j,.916,.933),D(.207*j,.868,.959),.017,rubber)
        rod(D(.207*j,.868,.959),D(.187*j,.866,.963),.0187,meshDark)
        curve(D(.315*j,.916,.932),D(.395*j,1.006,.735),D(.301*j,.866,.271),D(.498*j,.527,.009),.0033)
    for j in range(3):
        rod(D(.305,1.311,.099),D(.305+.148*cos(j*tau/3),1.311+.153*sin(j*tau/3),.016),.01,brushed)
    rod(D(.305,1.311,.088),D(.305,1.311,.217),.012,brushed)
    rod(D(.368,1.339,.218),D(.214,1.225,.22),.011,silver)
    rod(D(.215,1.224,.219),D(.117,1.139,.229),.033,rubber,16)
    rod(D(.188,1.197,.222),D(.172,1.181,.225),.033,chrome,16)
    curve(D(.215,1.224,.219),D(.464,1.21,.012),D(.712,1.916,-.014),D(1.236,1.271,.017))
    # Tighter accents on each performer. Use cyan side light against the warm footlights.
    area('Edge light  •  silk',(.047,-13.918,3.971),(.087,-11.943,2.64),'#ffa471',67,1.121,.153)
    area('Drums  •  bounce',(-.128,-14.636,3.659),(-.696,-16.057,2.328),'#ffcb8c',27,.591,.378)
    for d in (-1,1):
        light('Concert  •  floor wash',(d*1.982,-15.846,1.310),'#5969fb' if d>0 else '#e33767',63,.132,(d*1.639,-16.953,2.97),57)
        for x0 in [1.982,3.786]:
            rod((x0*d,-15.883,1.164),(x0*d,-15.883,1.307),.101,rubber,12)
            rod((x0*d,-15.883,1.305),(x0*d,-15.883,1.311),.085,blueLed if d>0 else hot,14)
    flush()
road_show()
