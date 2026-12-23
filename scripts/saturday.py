"""Temporary event furniture. Venue release dated 24 October 2018, page 2.
Gate price, safety station near escalators and pop-up food vendors were announced.
Plans for fixtures, signs, staffing, menus and lane arrangements are estimates.
"""
def saturday_evening():
    bluegray=mat('Entrance • blue laminate','#143653',.363,.082)
    tyvek=mat('Wristband • chartreuse','#c9e847',.446,0,.132)
    orange0=mat('Sponsor-free sign • mandarin','#cf491d',.54,0,.089)
    navy0=mat('Sponsor-free sign • dark blue','#0e2542',.533)
    frost=mat('Water bottle • frosted PET','#96c6db',.21,.38)
    white0=mat('Signboard • white','#fbefdc',.47,0,.166)
    canvas=clothmat('Cloth • pine','#114d50')
    def rackwater(x,y,z,count,dir=0):
        for j in range(count):
            X=x+(j%4)*.094;Y=y+(j//4)*.109
            profile(X,Y,z,[(.0,.027),(.009,.036),(.05,.034),(.112,.034),(.141,.037),(.175,.016),(.197,.014)],frost,9)
            rod((X,Y,z+.052),(X,Y,z+.107),.0358,white0 if j%3 else azure,10)
            rod((X,Y,z+.066),(X,Y,z+.089),.0364,seafoam if j%3 else cream,10)
            rod((X,Y,z+.184),(X,Y,z+.2),.016,teal,9)
    def staffer(x,y,z,a,seed,unit='GATE',sex='m',pose='chat'):
        person(x,y,z,a,pose,unit,True,1.735 if sex=='f' else 1.825,sex,seed)
    def post1(x,y,z):
        profile(x,y,z,[(0,.171),(.038,.157),(.073,.056),(.115,.032),(.873,.031),(.894,.053),(.994,.054),(1.01,.044)],iron,12)
        rod((x,y,z+.871),(x,y,z+.889),.043,metal,12)
        rod((x,y,z+1.011),(x,y,z+1.021),.044,metal,12)
    def ribbon(x,y,x2,y2,z,material=red):
        def p(t):return x+(x2-x)*t,y+(y2-y)*t,z+.954-.105*4*t*(1-t)
        for j in range(8):beam(p(j/8),p((j+1)/8),.014,.079,material)
    # tables alongside the doors and a short approach to the central entrance.
    group('Event • paid entry')
    for d in [-1,1]:
        x=3.564*d;y=78.883;z=.445
        box((x,y,z+.494),(1.481,.687,.987),bluegray)
        box((x,y,z+1.013),(1.539,.736,.069),painted)
        box((x,y+.351,z+.521),(1.363,.027,.747),orange0 if d<0 else velvet)
        for h in [.19,.856]:box((x,y+.367,z+h),(1.252,.013,.012),cream)
        label('$10',(x,y+.38,z+.596),.529,white0,pi,'impact')
        label('E N T R Y',(x,y+.38,z+.316),.718,cream,pi,'arialbd')
        # Ticket trays, numbered wristband stock, wristband reader and steel cash drawer
        box((x-.327*d,y,z+1.092),(.547,.352,.089),iron)
        box((x-.386*d,y-.021,z+1.178),(.337,.251,.142),dark)
        box((x-.396*d,y+.045,z+1.344),(.359,.082,.227),teal)
        box((x-.396*d,y+.09,z+1.346),(.297,.016,.161),coolwall)
        label('$10.00',(x-.396*d,y+.108,z+1.344),.229,seafoam,pi,'arialbd')
        for j in range(7):
            box((x+d*.239,y-.186+j*.057,z+1.062),(.266,.047,.025),tyvek if j%2 else amberline)
        for k in [1,2]:
            box((x+d*.582,y-.18+.157*k,z+1.064),(.125,.119,.045),pale)
        for q in [-1,1]:
            X=x+.721*q
            rod((X,y-.18,z+.267),(X,y-.18,z+2.497),.023,metal)
            box((X,y-.172,z+2.31),(.056,.048,.18),iron)
        box((x,y-.178,z+2.545),(1.586,.066,.443),bluegray)
        box((x,y-.132,z+2.545),(1.476,.029,.346),white0)
        label('ADMISSION',(x,y-.106,z+2.564),1.238,navy0,pi,'impact')
        rod((x-.651,y-.135,z+2.278),(x+.651,y-.135,z+2.278),.019,ad)
        area('Tickets • shade',(x,y+.215,z+2.214),(x,y,z+1.07),'#ffe1cb',22,.82,.075)
        staffer(x+.068*d,y-.641,z,pi/2+.254*d,118782+d,'GATE','f' if d>0 else 'm')
        staffer(x-.173*d,y+1.217,.303,-pi/2-.514*d,13311+d,'GATE','m' if d>0 else 'f','watch')
        for xx in [4.443*d,.779*d]:
            for y0 in [78.286,79.615]:post1(xx,y0,.445)
            ribbon(xx,78.286,xx,79.615,.445,velvet if d>0 else navy)
        # Low portable steel barriers and retractable belt toward the street.
        for k in [0,1]:
            X=d*(3.826+.226*k);Y=81.381+k*2.274
            post1(X,Y,0)
            ribbon(X,Y,X+d*.226,Y+2.274,0,navy if d<0 else velvet)
        post1(d*4.278,85.929,0)
        X=d*4.034;Y=83.734
        for q in [-1,1]:
            box((X+.369*q,Y,.777),(.036,.056,1.464),teal)
            box((X+.369*q,Y,.033),(.068,.612,.054),iron)
        box((X,Y,1.137),(.864,.063,.862),bluegray)
        box((X,Y+.036,1.12),(.779,.017,.742),white0)
        label('G A M E   D A Y',(X,Y+.051,1.359),.604,navy0,pi)
        label('$10',(X,Y+.051,1.137),.374,red,pi,'impact')
        label('ADMISSION',(X,Y+.051,.912),.58,navy0,pi)
    # Ground-level Sideline Safety Zone. Actual layout and wording are unknown.
    group('Event • Sideline Safety Zone')
    x=-5.521;y=45.763
    box((x,y,.426),(2.381,.795,.819),navy)
    box((x,y,.88),(2.433,.821,.091),pale)
    box((x,y+.41,.477),(2.243,.043,.583),white0)
    box((x,y+.442,.682),(2.24,.019,.134),bluegray)
    label('S I D E L I N E',(x,y+.46,.681),1.022,white0,pi)
    label('SAFETY  ZONE',(x,y+.46,.431),1.875,teal,pi,'impact')
    for q in [-1,1]:
        rod((x+q*1.133,y-.271,.167),(x+q*1.133,y-.271,2.709),.017,metal)
        box((x+q*1.133,y-.254,2.362),(.056,.069,.08),dark)
    box((x,y-.258,2.514),(2.811,.081,.593),teal)
    box((x,y-.205,2.493),(2.739,.035,.491),white0)
    label('SIDELINE  SAFETY  ZONE',(x,y-.175,2.577),2.364,bluegray,pi,'impact')
    label('WATER    •    MAPS    •    FIRST AID',(x,y-.17,2.365),1.992,teal,pi,'arialbd')
    area('Safety • work light',(x,y+.177,2.287),(x,y,.57),'#fff0d1',26,2.244,.167)
    rackwater(x-.977,y-.164,.931,12)
    for j in range(8):
        box((x+.107+j*.126,y+.063,.972),(.097,.229,.093),cream if j%3 else navy,.103*(j%3-1))
        box((x+.107+j*.126,y+.063,1.022),(.094,.09,.011),[green,red,azure][j%3])
    box((x-.31,y-.037,.967),(.446,.308,.072),iron)
    box((x-.31,y+.099,1.151),(.438,.028,.313),iron)
    box((x-.31,y+.119,1.165),(.078,.014,.056),brass)
    staffer(x-.297,y-.824,0,pi/2+.287,711863,'HELP','f')
    staffer(x+.621,y-.739,0,pi/2-.074,724804,'HELP','m','watch')
    person(x-.297,y+.829,0,-pi/2+.329,'chat','FL',True,1.673,'f',246592)
    # Dark green/white station cart to the right for water service.
    x=5.539;y=45.743
    box((x,y,.505),(1.977,.788,1.004),canvas)
    box((x,y,1.015),(1.993,.817,.073),metal)
    box((x,y+.41,.524),(1.701,.028,.491),white0)
    label('WATER',(x,y+.438,.527),1.276,bluegray,pi,'impact')
    for sgn in [1,-1]:
        X=x+sgn*.659
        profile(X,y,1.051,[(.0,.202),(.048,.221),(.545,.22),(.582,.234)],orange0,24)
        rod((X,y,1.607),(X,y,1.671),.237,pale,20)
        rod((X,y+.208,1.157),(X,y+.257,1.157),.03,painted)
        rod((X,y+.243,1.137),(X,y+.243,1.197),.022,red,10)
        rod((X,y,1.282),(X,y,1.422),.222,white0,20)
    rackwater(x-.166,y-.018,1.058,12)
    staffer(x+.048,y-.764,0,pi/2-.325,4469,'HELP','f')
    pivot('Event  •  entrance axis',(0,0,0),-ent)

    # Weekend service in front of shuttered food-court units. Categories are illustrative.
    for i,title,shade in [(-10,'COFFEE',green),(-8,'GRILL',velvet),(-6,'PIZZA',teal),(1,'SNACKS',navy)]:
        t=(i+.5)*pi/24
        a=-t
        def p(u,v,w):return (u*cos(t)+v*sin(t),-u*sin(t)+v*cos(t),5.15+w)
        def B(u,v,w,U,V,W,m):box(p(u,v,w),(U,V,W),m,-t)
        group('Weekend • temporary stall '+title)
        B(.08,44.775,.436,3.778,.641,.821,shade)
        B(.08,44.779,.888,3.871,.764,.085,pale)
        B(.08,44.422,.488,3.491,.036,.446,cream)
        label('G A M E    D A Y',p(.08,44.396,.49),1.894,shade,a,'georgiab')
        for d in [-1,1]:
            rod(p(.08+1.81*d,44.984,.022),p(.08+1.81*d,44.984,2.458),.026,metal,10)
            B(.08+1.81*d,44.984,.038,.268,.288,.082,iron)
        B(.08,44.984,2.454,3.794,.052,.531,shade)
        B(.08,44.937,2.454,3.729,.058,.489,cream)
        label(title,p(.08,44.876,2.454),min(2.089,.271*len(title)),shade,a,'impact')
        for d in [-1,1]:
            for j in range(3):B(.08+d*(1.353+.064*j),44.894,2.454,.032,.024,.288,shade)
        rod(p(-1.625,45.066,2.173),p(1.784,45.066,2.173),.026,ad)
        area('Counter • LED',p(.073,44.59,2.329),p(.073,44.988,1.068),'#ffd09b',72,3.244,.141)
        # Storage tubs on the old counter, folding merchant table, coffee urns & under-glass hot tray.
        for j in range(6):
            B(-1.754+j*.699,46.245,1.267,.622,.404,.372,coolwall)
            B(-1.754+j*.699,46.245,1.46,.644,.416,.041,midblue)
        menu(*p(-1.197,44.733,1.417),a,'Tonight',{'PIZZA':['Slice','Whole pie','Soda','Water'],'GRILL':['Hot dogs','Burgers','Chips','Soda'],'COFFEE':['House blend','Decaf','Iced','Water'],'SNACKS':['Chips','Popcorn','Nuts','Lemonade']}[title],.764)
        B(1.389,44.733,1.02,.439,.367,.174,metal)
        B(1.389,44.814,1.181,.317,.063,.197,iron)
        B(1.389,44.778,1.185,.299,.018,.173,litglass[6])
        for j in range(3):
            for n in range(j+4):
                rod(p(.811+j*.119,44.709,.93+n*.016),p(.811+j*.119,44.709,1.044+n*.016),.039,white0,10,.055)
        if title=='COFFEE':
            for j in [-1,1]:
                X=j*.282
                rod(p(X,44.782,.938),p(X,44.782,1.119),.18,midblue,16)
                rod(p(X,44.782,1.112),p(X,44.782,1.461),.179,metal,16)
                rod(p(X,44.782,1.459),p(X,44.782,1.537),.187,teal,16,.048)
                rod(p(X,44.647,1.117),p(X,44.521,1.117),.016,metal)
        else:
            B(.007,44.701,1.011,1.292,.577,.146,metal)
            for k in [-1,1]:
                rod(p(.603*k,44.736,.928),p(.603*k,44.736,1.554),.021,brass)
            poly([p(u,v,z) for u,v,z in [(-.621,44.418,1.106),(.621,44.418,1.106),(.621,44.696,1.51),(-.621,44.696,1.51)]],door)
            B(0,44.764,1.532,1.343,.342,.058,chrome0)
            B(0,44.697,1.494,1.243,.132,.022,amber)
            for sign0 in [1,-1]:
                if title=='PIZZA':
                    rod(p(.313*sign0,44.738,1.091),p(.313*sign0,44.738,1.129),.214,banana,20)
                    for n in range(9):
                        u=.313*sign0+.129*cos(n*tau/9);v=44.738+.129*sin(n*tau/9)
                        rod(p(u,v,1.128),p(u,v,1.133),.029,red,8)
                else:
                    for m in range(5):ball(p(.312*sign0+(m-2)*.105,44.666,1.133),(.057,.103,.045),banana if m%3 else tangerine,7,5,a)
        staffer(*p(-.662,45.492,0),-pi*.5-t,378713+13*i,'STAND','f' if i==-8 else 'm')
        staffer(*p(.92,45.472,0),-pi*.5-t,91185-11*i,'STAND','m' if i==-8 else 'f','watch')
        if i in [-8,-6]:
            for j in [-1,1]:
                person(*p(.58*j+.285,43.961,0),pi/2-t-.3*j,'chat' if j==1 else 'drink','FL' if j==1 else 'GA',True,1.723+j*.027,'m' if j==1 else 'f',84647+j-i*171)
    # event concessions on the plaza, in the open centres of the striped bars
    for side in [-1,1]:
        x=side*16.261;y=10.037
        staffer(x-.496,y,0,1.187,7863+side,'STAND','f','watch')
        staffer(x+.538,y,0,-1.325,84183+side,'STAND','m','chat')
    flush()
chrome0=mat('Weekend • warming trays','#a6a79b',.264,.621)
saturday_evening()
