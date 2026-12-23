# Metres along the local quay. Curve of the Northbank west of Hogan Street.
northpoints=[(-1470,-315),(-550,-230),(-464,-188),(-392,-154),(-316,-121),(-257,-96),(-180,-69),(-120,-51),(-95,-44),(-75,-39),(-51,-34.8),(-30,-31.8),(-12,-30.34),(2,-30.25),(42,-30.56),(123,-31.1),(165,-31.2),(300,-29.3),(398,-30),(629,-35),(920,-8),(1840,-4)]
southpoints=[(-1450,-995),(-393,-959),(-130,-737),(-32,-509),(0,-478),(44,-461),(123,-443),(196,-426),(319,-424),(489,-426),(659,-393),(890,-391),(1840,-401)]
def margin(x,bank=northpoints):
    for (a,b),(A,B) in zip(bank,bank[1:]):
        if a<=x<=A:return b+(x-a)/(A-a)*(B-b)
    return bank[-1][1] if x>0 else bank[0][1]
def waterfront():
    group('Northbank • historic bulkhead')
    for a,b in zip(northpoints,northpoints[1:]):
        X,Y=a;x,y=b
        solidpoly([a,b,(x,1160),(X,1160)],-3.1,3.098,concrete if x<-120 or X>124 else tile)
        curved(a,b,.26,-1.94,1.95,concrete)
        curved(a,b,.33,.01,.068,stone)
    for a,b in zip(southpoints,southpoints[1:]):
        x,y=a;X,Y=b
        solidpoly([(x,-1400),(X,-1400),b,a],-2.45,2.432,concrete)
        curved(a,b,.52,-1.83,2.3,concrete)
    group('The St Johns • current')
    box((0,-385,-1.72),(4100,999,.24),river)
    group('Riverwalk • promenade')
    for x in range(-726,820,12):
        y=margin(x)+.42;Y=margin(x+12)+.42
        if -138<=x<=162:
            # cast concrete balustrades over floating pontoons
            for k in range(4):
                q=k/4;v=(k+1)/4
                A=Vector((x+12*q,y*(1-q)+Y*q,0))
                B=Vector((x+12*v,y*(1-v)+Y*v,0))
                if x+12*q in (-60,24):continue
                beam(A+Vector((0,0,.115)),B+Vector((0,0,.115)),.223,.24,concrete)
                beam(A+Vector((0,0,.929)),B+Vector((0,0,.929)),.212,.191,concrete)
                beam(A+Vector((0,0,1.046)),B+Vector((0,0,1.046)),.224,.044,metal)
                box(A+Vector((0,0,.465)),(.251,.22,.93),concrete)
                for j in range(1,19):
                    box(A.lerp(B,j/19)+Vector((0,0,.474)),(.024,.026,.811),iron)
                if k==1 and x%24==6:
                    box(A+Vector((0,-.134,.701)),(.956,.079,.429),stone)
                    box(A+Vector((0,-.18,.76)),(.861,.032,.061),red)
            if abs(x)<142 and not (abs(x)<12 or 90<=x<=105):
                post(x,y+.76,4.56)
                for dz in [-.23,.24]:
                    rod((x+dz,y+.78,.036),(x+dz,y+.78,.73),.169,iron,12)
                    rod((x+dz,y+.78,.706),(x+dz,y+.78,.781),.187,metal,12)
        else:
            beam((x,y,.92),(x+12,Y,.92),.12,.13,metal)
            beam((x,y,.52),(x+12,Y,.52),.08,.086,green)
            for j in range(4):box((x+3*j,y+(Y-y)*j/4,.51),(.083,.081,1.02),green)
            if x%24==6:
                rod((x,y+.46,0),(x,y+.46,4.26),.083,green)
                ball((x,y+.46,4.416),.258,bulb)
                light('Wharf • marker',(x,y+.09,4.139),'#ffc197',229,.61)
    group('Floating dock • tide guide posts')
    timber=mat('Pontoon • grey oak','#9b8d7d',.61)
    for j in range(-45,49):
        x=j*3;X=x+3;y=margin(x);Y=margin(X)
        D=Vector((0,-2.46,-.962))
        A=Vector((x,y,0))+D;B=Vector((X,Y,0))+D
        beam(A,B,3.813,.383,concrete)
        for k in range(14):
            o=Vector((0,1.711-k*.266,.214))
            beam(A+o,B+o,.252,.056,timber)
        beam(A+Vector((0,-1.878,0)),B+Vector((0,-1.878,0)),.172,.433,iron)
        if j%2==1:
            q=A+Vector((0,-1.482,0))
            box(q+Vector((0,0,.46)),(.45,.45,2.537),concrete)
            box(q+Vector((0,0,1.706)),(.495,.499,.146),painted)
            rod(q+Vector((0,0,1.777)),q+Vector((0,0,2.034)),.361,bulb,4,.004)
            light('Pilot lamp • dock',q+Vector((0,-.297,1.745)),'#ffbd76',53,.27)
        else:
            q=A+Vector((0,-1.267,0))
            rod(q+Vector((0,0,.21)),q+Vector((0,0,.461)),.079,iron)
            rod(q+Vector((-.167,0,.439)),q+Vector((.167,0,.439)),.055,metal)
            box(q+Vector((0,1.76,.66)),(.39,.35,.79),iron)
            box(q+Vector((0,1.76,1.08)),(.405,.366,.059),painted)
    for x in [-58.55,25.5]:
        y=margin(x)
        for d in [-.67,.67]:
            a=Vector((x,y-.1,-.12))+Vector((0,d,0));b=Vector((x+9.54,y-2.43,-.716))+Vector((0,d,0))
            beam(a,b,1.31,.22,metal)
            railing(a,b,painted,painted)
            for k in range(6):
                A=a.lerp(b,k/6);B=a.lerp(b,(k+1)/6);H=Vector((0,0,.85))
                rod(A,B+H,.052,painted);rod(A+H,B,.052,painted)
    # two riverfront belvederes
    for x in [-125.71,-284]:
        y=margin(x)-6
        rod((x,y,-2.31),(x,y,.064),12.7,stone,8)
        rod((x,y,.066),(x,y,.101),11.86,tile,8)
        rod((x,y,6.1),(x,y,10.95),7.38,adeck,8,.51)
        for k in range(8):
            a=k*pi/4+.394
            structural_column(x+5.51*cos(a),y+5.51*sin(a),0,6.73,rad=.31)
            ball((x+5.51*cos(a),y+5.51*sin(a),5.883),.18,bulb)
        light('Belvedere • lantern',(x,y,4.67),'#ffd6a2',860,1.7)
waterfront()

