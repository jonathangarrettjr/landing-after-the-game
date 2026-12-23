"""Food and conversation under the west parasols; also set the tables by Chicago Pizza."""
def patio_people():
    scr=random.Random(718223)
    r=scr.uniform
    group('West riverwalk  |  table service')
    straw=mat('Diner • paper','#eee0c3',.57)
    ketchup=mat('Diner • condiment','#b31f1c',.282)
    mustard=mat('Diner • mustard','#e7a432',.305)
    crisps=[mat('Diner • chips '+str(j),c,.491) for j,c in enumerate(['#deb25a','#edbe61','#e7bc6f','#b35837','#c46931'])]
    chalk=mat('Diner • chalk writing','#dbd6cd',.4,0,.37)
    peach=mat('Diner • source light','#ffc481',.29,0,2.71)
    for side in (-1,1):
        for i in range(5):
            x=side*40.06-10.81+5.4*i
            y=-26.33
            if side<0:
                # Umbrella valance, panel seams and tie pockets.
                for j in range(8):
                    a=j*pi*.25;b=(j+1)*pi*.25
                    p=Vector((x,y,2.798))
                    def pt(t,h,u=1):return Vector((x+1.56*u*cos(t),y+1.56*u*sin(t),h))
                    q=pt(a,2.221)
                    rod(p,q,.0088,ketchup,6)
                    rod(q,pt(a,2.08),.0061,ketchup)
                    A=pt(a,2.097);B=pt(b,2.097)
                    rod(A,B,.0061,bottlelabel,6)
                    ball(q,.021,cafeleg,7,4)
                    rod(pt(a,2.244),pt(a,2.276,.96),.0087,red)
                rod((x,y,2.158),(x,y,2.296),.071,metal,12)
                rod((x,y,2.149),(x,y,2.177),.069,peach,12)
                light('Patio • tabletop',(x,y,2.074),'#ffcf85',53,.49,(x,y,.49),115)
                for dx in [-.12,.121]:
                    X=x+dx;Y=y-.108;z=.795
                    profile(X,Y,z,[(0,.022),(.012,.031),(.117,.031),(.138,.023),(.172,.014)],ketchup if dx>0 else mustard,10)
                    rod((X,Y,z+.169),(X,Y,z+.207),.016,straw,9,.0051)
                for j in range(13):
                    a=j*.268-2.89
                    P=(x+.31*cos(a),y+.31*sin(a),.788)
                    if j in [0,12]:rod(P,Vector(P)+up*.14,.0082,iron)
                # Drinks with lids, straws, coasters and paper-lined food baskets.
                for k in [0,1]:
                    a=tau*k/3+.1
                    def spot(t,rad,h):return (x+cos(a+t)*rad,y+sin(a+t)*rad,h)
                    rod(spot(.685,.235,.955),spot(.858,.251,1.054),.00371,red,5)
                    for u in range(10):
                        d=Vector((r(-.067,.07),r(-.055,.051),r(.013,.034)))
                        ball(Vector(spot(0,.294,.812))+d,(.029,.016,.021),scr.choice(crisps),6,4)
            if side>0 and i in (0,2):continue
            for j in ([0,2] if i%2 else [0,1,2]):
                a=tau*j/3+.1
                seed=36661+side*145+i*5+j
                tm='GA' if (j+i)%4<2 else 'FL'
                X=x+.746*cos(a);Y=y+.746*sin(a)
                sx='m' if seed%3 else 'f'
                person(X,Y,0,a+pi,'sit',tm,True,1.754 if sx=='m' else 1.697,sx,seed)
        # Patio doors are inset behind the canopy. People are further in by the bar.
        for i in range(5):
            x=side*40.06-5.9+3.016*i
            for k in range(2):
                person(x+.48*k,-20.08+.831*k,0,1.11+pi*k,'drink' if i%2 else 'chat',
                    'GA' if i+k in (1,2,4) else 'FL',False,1.68 if k else 1.802,'f' if k else 'm',74514+21*side+i*2+k)
    group('West promenade  |  menu easels')
    for x,y in [(-48.483,-26.68),(-37.412,-26.432)]:
        for d in (-1,1):
            for k in (-1,1):rod((x+d*.324,y+k*.319,0),(x,y+k*.319,1.212),.028,wood,6)
        box((x-.143,y,.71),(.047,.682,.896),cafeleg)
        for k in [-1,1]:
            box((x-.148,y+k*.34,.71),(.069,.049,.971),wood)
            box((x-.144,y,.716+.469*k),(.054,.7,.047),wood)
        for i,(line,w,h,m) in enumerate([('WINGS',.533,.981,chalk),('FRIES',.369,.798,mustard),('COLD',.317,.617,chalk),('DRINKS',.452,.475,chalk)]):
            label(line,(x-.174,y,h),w,m,-pi/2,'impact')
        rod((x-.11,y-.352,1.228),(x-.11,y+.352,1.228),.017,iron)
        box((x-.129,y,1.233),(.141,.598,.076),wood)
    # Set crew and patrons back from the walking lane.
    for x,y,a,team,sx,pose,k in [
        (-43.481,-27.012,-.395,'STAND','f','phone',872132),(-42.669,-27.339,2.766,'GA','m','chat',777222),
        (-33.16,-26.514,1.372,'FL','m','chat',11226),(-33.527,-25.492,-1.068,'FL','f','drink',8647)]:
        person(x,y,0,a,pose,team,True,1.79 if sx=='m' else 1.717,sx,k)
    for x in (-53.61,-46.964,-37.732,-30.91):
        area('Riverwalk • glass warmth',(x,-22.95,3.51),(x,-26.18,1.22),'#ffbc86',203,3.764,1.19)
    area('Riverwalk • water glow',(-42.6,-37.46,4.54),(-42.66,-29.33,1.27),'#4a93ff',409,9.176,2.055)
    # Hardware sleeves at deck posts and mooring signs on the river rail.
    for x in [-54,-42,-30]:
        y=margin(x)+1.18
        for i in (-1,1):
            for q in (0,.871):
                box((x+i*.314,y-.519,.469+q*.5),(.057,.054,.644 if not q else .085),iron)
        box((x,y-.507,.802),(.949,.123,.545),green)
        for i in (-1,1):box((x,y-.434,.802+i*.252),(.948,.036,.02),brass)
        label('R I V E R W A L K',(x,y-.429,.87),.823,cream,pi,'arialbd')
        label('J A C K S O N V I L L E',(x,y-.427,.707),.588,paint,pi,'arialbd')
    flush()
patio_people()

