"""Additional entrance-hall dressing on the local axis. Tenant displays are inferred."""
def escalator_return():
    group('Atrium • stainless escapement and return panels')
    brush=coating(mat('Stair well • base of escalator','#728193',.43,.51),'#4a5561','#84989f',3.31,.001,.331)
    satin=mat('Stair well • access hatches','#adb4bb',.39,.49)
    soft=mat('Stair well • warm strip','#ffe2b8',.43,.32,2.16)
    ev=mat('Backlit • lift safety','#78ffab',.37,0,1.64)
    for sgn in [-1,1]:
        xc=3.52*sgn
        A=Vector((xc,33.843,-.48))
        B=Vector((xc,44.613,4.67))
        V=Vector((0,5.15,-10.77)).normalized()
        def P(u,t,d=.371):return A.lerp(B,t)+Vector((u,0,0))+V*d
        # The observer passes underneath. Satin ribs break up broad, dark metal returns.
        for j in range(10):
            lo=j*.1+.0019
            hi=(j+1)*.1-.0019
            beam(P(0,lo),P(0,hi),1.564,.056,brush)
            beam(P(0,hi,.4),P(0,hi+.003,.4),1.59,.042,satin)
            if j in [2,6,9]:
                beam(P(0,lo+.014,.404),P(0,hi-.012,.404),1.149,.012,satin)
                for m in [-1,1]:
                    for h in (lo+.019,hi-.019):
                        rod(P(m*.521,h,.407),P(m*.521,h,.414),.016,iron)
                beam(P(.024,lo+.063,.413),P(.024,lo+.07,.413),.116,.009,iron)
        for d in [-1,1]:
            beam(P(d*.781,0,.387),P(d*.781,1,.387),.081,.071,satin)
            beam(P(d*.719,0,.411),P(d*.719,.998,.411),.021,.012,soft)
            beam(P(d*.862,.0,.107),P(d*.862,1,.107),.028,.211,mill)
            beam(P(d*.884,.0,.221),P(d*.884,1,.221),.024,.022,metal)
            for j in range(1,6):
                beam(P(d*.884,j/6,.177),P(d*.884,j/6,.405),.025,.038,satin)
            # Non-slip comb, sockets, status indicator and safety sticker.
            for y,z,k in [(32.398,.0,-1),(46.029,5.15,1)]:
                X=xc+d*.734;Y=y+k*.162
                box((X,Y,z+.455),(.139,.072,.226),iron)
                box((X,Y+k*.04,z+.448),(.111,.023,.206),amberline)
                for off in [0,.039,.063,.089]:box((X,Y+k*.055,z+.381+off),(.08,.013,.014),iron)
                rod((X,Y,z+.793),(X,Y+k*.041,z+.793),.067,midblue)
                rod((X,Y+k*.041,z+.793),(X,Y+k*.048,z+.793),.044,ev if sgn*k>0 else red)
        for j in [.38,.8]:
            area('Escalator • off-axis fill',P(-sgn*1.715,j,.541),P(-sgn*.529,j,.38),'#f9c789',17,2.16,.081)
    for y in [44.78,33.409]:
        for x in [-5.69,-.952,.952,5.69]:
            if y<40:
                box((x,y,5.334),(1.801,.363,.411),mill)
                box((x,y,5.574),(1.857,.401,.063),pale)
                vines(x,y-.21,5.576,1.81)
            else:vines(x,y+.103,5.666,1.814)
    # Flush edge metal plates and transition lines on the tile
    for x in [-5.953,5.953]:
        for y in [51.329,52.25,58.578]:
            box((x,y,min(.452,max(0.,(y-51.31)/7.33*.445))+.004),(2.053,.029,.006),brass)
def wayfinding(x,y,d):
    a=-pi/2*d
    def panel(u,h,w,H,col,t=.274):box((x-d*t,y-d*u,h),(.023,w,H),col)
    def name(text,u,h,w,m=teal,face='arialbd'):label(text,(x-d*.303,y-d*u,h),w,m,a,face)
    panel(0,1.656,1.518,1.716,cream,.253)
    for k,txt in enumerate(['INDEPENDENT DRIVE','MERCHANTS','FOOD COURT','COURTYARD','RIVERWALK']):
        hg=1.267-k*.091
        panel(-.67,hg,.048,.048,[red,teal,tangerine,green,azure][k])
        name(txt,-.41,hg,len(txt)*.0241)
        name(['NORTH ENTRY','GALLERY','LEVEL TWO','LIVE MUSIC','ST. JOHNS'][k],.419,hg,.339,green,'arial')
    panel(0,.816,1.319,.013,teal)
    for i in range(14):
        ang=pi*(i+.5)/14
        for j in range(2):
            u=(.438+.119*j)*cos(ang)
            v=1.663+(.438+.119*j)*sin(ang)
            box((x-d*.276,y-d*u,v),(.021,.099,.105),[teal,tangerine,red,green,azure,red][(i//3+j)%6])
    for u in [-.733,.733]:
        panel(u,1.835,.014,1.889,brass)
    rod((x-d*.27,y,1.821),(x-d*.279,y,1.821),.111,azure,18)
    rod((x-d*.279,y,1.821),(x-d*.282,y,1.821),.063,pale,18)
    for j in [0,1]:
        for k in [-1,1]:panel(k*.36,1.59+.274*j,.109,.239,green if j else teal)
    panel(0,1.41,1.324,.049,azure)
    name('THE LANDING',0,2.442,.861,teal,'georgiab')
    name('YOU ARE HERE',0,1.568,.352,teal)
    panel(0,2.582,1.337,.021,teal)
    panel(0,2.828,1.337,.016,teal)
midblue=mat('Transit • enamel','#233344',.215,.316)


def collegiate_display(X,y,z,j,i):
    group('Shop window • shirts on hangers')
    a=-pi/2*i
    def P(u,v,h):return (X+i*v,y-u*i,z+h)
    def B(u,v,h,w,d,H,m):box(P(u,v,h),(w,d,H),m,a)
    woolred=clothmat('Display • red','#ad192e')
    woolblue=clothmat('Display • blue','#124492')
    code=(j+int(i>0))%3
    if j in (4,5,6):
        colors=[woolred,cream,midblue,woolblue,tangerine,teal] if i>0 else [woolblue,tangerine,teal,woolred,cream,midblue]
        B(0,.94,.61,4.1,.604,1.211,wood)
        B(0,.837,1.239,4.15,.673,.065,brass)
        B(0,1.086,2.916,4.144,.064,.085,ad)
        rod(P(-1.951,.631,2.717),P(1.951,.631,2.717),.024,metal)
        for u in [-1.91,1.91]:rod(P(u,.631,1.196),P(u,.631,2.719),.014,metal)
        for n in range(5):
            u=(n-2)*.724
            # Display tees, cutting through to a contrasting rack behind.
            for a1 in [-1,1]:
                rod(P(u,.615,2.611),P(u+.285*a1,.603,2.467),.019,wood)
            rod(P(u,.623,2.586),P(u,.628,2.742),.007,brass)
            m=colors[(n+code)%6]
            p=cream if m!=cream else woolred
            shape=[(-.243,1.731),(-.239,2.287),(-.344,2.189),(-.357,2.41),(-.132,2.542),(-.091,2.558),
                   (-.048,2.499),(.038,2.502),(.091,2.561),(.123,2.547),(.348,2.43),(.348,2.217),(.224,2.301),(.232,1.734)]
            poly([P(u+dx,.567,h) for dx,h in shape],m)
            B(u,.631,2.026,.451,.087,.572,m)
            for k in [1.786,1.812]:B(u,.559,k,.461,.014,.016,p)
            for d in [-1,1]:rod(P(u+.32*d,.549,2.31),P(u+.265*d,.549,2.385),.017,p,6)
            label(['1','15','22','7','10','34'][(n+j+1)%6],P(u,.544,2.223),.121 if n==1 else .182,p,a,'impact')
            for q in range(4):
                B(u+.014*cos(.845*q+n),.749,1.318+q*.048,.378,.39,.043,colors[(5+n+q//2)%6])
                B(u-.071,.554,1.322+q*.048,.079,.016,.022,cream)
            m2=colors[(n+3)%6]
            ball(P(u,.709,1.562),(.111,.121,.091),m2,14,7,a)
            ball(P(u,.597,1.525),(.11,.13,.012),m2,14,4,a)
            ball(P(u,.704,1.658),.011,rim)
            rod(P(u,.593,1.591),P(u,.578,1.591),.028,p,12)
        B(0,.422,1.177,4.16,.122,.073,painted)
        B(0,.387,.824,4.16,.139,.046,iron)
    else:return
    # Frosted hanging copy below the awning, independent panels for changing occupancy.
    B(0,-.115,2.798-z,2.56,.117,.372,green)
    B(0,-.183,2.798-z,2.424,.024,.301,pale)
    for a1 in [-1,1]:rod(P(a1*.979,-.113,2.959-z),P(a1*.979,-.113,3.719-z),.009,brass)
    label(['S P O R T S   W E A R','G A M E   D A Y','S O U V E N I R S'][code],P(0,-.209,2.795-z),1.916,teal,a,'arialbd')
    area('Shop window • rail',P(0,.313,2.996),P(0,.69,1.413),'#ffd19e',61,3.561,.234)
def arcade_side():
    group('Atrium • shopfront arcade')
    amber0=mat('Wall sconce • frosted amber','#ffd29a',.287,0,2.16)
    for d in [-1,1]:
        for k in range(8):
            y=30.924+k*4.266
            if k in [3,4]:continue
            z=max(0,min(.444,.444*(y-51)/7.67))
            X=8.034*d
            structural_column(X,y,z,4.534-z,rad=.173)
            x=(8.034-.426)*d
            rod((X,y,3.611),(x,y,3.611),.028,metal)
            rod((x,y,3.614),(x,y,3.336),.021,metal)
            profile(x,y,3.114,[(-.149,.039),(-.039,.124),(.116,.151),(.187,.114),(.214,.068)],amber0)
            for hei in [3.021,3.262,3.325]:rod((x,y,hei),(x,y,hei+.023),.133,brass,12)
            rod((x,y,3.32),(x,y,3.426),.182,green,16,.037)
        for k in [0,1,2]:
            y=33.05+k*4.266
            x=d*7.912
            a=-pi/2*d
            for q in range(28):
                box((x,y-2.011+q*.148,3.871),(.052,.126,.591),soffit)
            for z in [3.524,4.212]:
                box((x,y,z),(.121,4.043,.048),brass)
            box((x,y,3.844),(.126,2.533,.412),teal)
            label(['C A F É','T A P   R O O M','R I V E R   B A R'][(k+int(d>0))%3],(x-d*.072,y,3.842),[1.45,1.82,2.01][k],ad,a,'georgiab')
            # Fixed menus, bottle rails and spill from the case lighting
            menu(x-d*.119,y-d*1.317,1.871,a,'Specials',['Draft','Lager','Iced tea','Lemonade'],.743)
            for u in [-1,1]:
                for h in [1.616,2.141]:
                    box((10.589*d,y+u*1.026,h),(.214,1.548,.064),wood)
                    box((10.479*d,y+u*1.026,h),(.032,1.548,.016),ad)
                    for n in range(8):bottle(10.523*d,y+u*1.021+(n-3.5)*.158,h+.032,k+u+n)
            for q in range(-3,4):
                box((10.826*d,y+q*.569,3.138),(.074,.449,.627),litglass[2+(q+3)%5])
            area('Cafe • high shelf',(10.151*d,y,3.472),(10.69*d,y,1.891),'#ffb161',62,3.014,.217)
    # Local tourist postcard rack, one on each side of the concourse.
    for d in [-1,1]:
        x=5.853*d;y=49.12+d*.52
        profile(x,y,0,[(.0,.299),(.07,.273),(.09,.034),(1.811,.034)],green)
        for k in range(4):
            a=k*pi/2+.118
            def p(u,v,z):return (x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z)
            box(p(0,-.148,1.091),(.299,.016,1.257),green,a)
            for n in range(7):
                hh=.584+n*.171
                box(p(0,-.191,hh),(.242,.047,.156),pale,a)
                box(p(0,-.219,hh),(.222,.009,.126),[navy,seablue,tangerine,azure,rim,velvet][(n+2*k)%6],a)
                box(p(0,-.223,hh+.026),(.164,.009,.008),cream,a)
                rod(p(-.153,-.225,hh-.05),p(.153,-.225,hh-.05),.006,metal)
            box(p(0,-.145,1.813),(.303,.039,.121),cream,a)
            label('JAX',p(0,-.171,1.808),.171,teal,a,'georgiab')

