"""The rear elevation in the descent from Laura Street. Position of service doors,
rolled seams, grilles, walk pads and pipework is inferred within the surveyed outline."""
def upkeep():
    rng=random.Random(7415)
    group('Hogan   |   service elevations')
    drip=mat('Hogan • varnished trim','#955336',.435,.344)
    ochre=mat('Hogan • worn joints','#4f433f',.716)
    lid=mat('Hogan • lead coping','#837d78',.468,.534)
    mull=mat('Hogan • shadowed glass','#233345',.194,.508,.211)
    daub=mat('Hogan • cream blind','#bca583',.437,.142,.299)
    grille=mat('Hogan • service grille','#455053',.54,.362)
    matpad=mat('Roof • walk pads','#6d6964',.645)
    patch=mat('Roof • asphalt patch','#4b4747',.69)
    for side in [-1,1]:
        a,b,rr,n,h=((-1.5,-.92,82.8,12,8.05) if side<0 else (-.049,.56,77.5,14,8.37))
        def worldp(t,dy,z):return Vector(ar(t,rr+dy,z))
        for j in range(n):
            x=a+(b-a)*j/n
            y=a+(b-a)*(j+1)/n
            u=worldp(x,0,0);v=worldp(y,0,0)
            xx=(v-u).normalized();zz=up
            normal0=zz.cross(xx)
            L=(v-u).length
            def P(l,d,z):return u+(l+.5)*(v-u)+d*normal0+z*up
            def segment(l,d,z,w,D,H,m):
                aa=w/(2*L)
                beam(P(l-aa,d,z),P(l+aa,d,z),D,H,m)
            segment(0,.047,.264,L,.121,.528,stone)
            segment(0,.071,.566,L-.019,.144,.077,drip)
            segment(0,.021,h-.891,L-.016,.064,.051,ochre)
            segment(0,.076,h-.523,L-.006,.174,.194,painted)
            segment(0,.07,h-.35,L,.151,.152,green)
            segment(0,.142,h-.217,L,.138,.063,metal)
            for k in [1,2,3,4]:
                segment(0,.044,k*1.436+.281,L,.022,.019,ochre)
            if j%3==0:
                pipe=P(-.477,.188,0)
                rod(pipe+up*.067,pipe+up*(h-.481),.066,lid,9)
                for z in [.313,1.737,3.44,5.642,6.841]:
                    rod(pipe+up*z,pipe+up*(z+.04),.08,metal,9)
                rod(pipe+up*(h-.463),P(-.477,.098,h-.174),.076,lid,9)
            else:segment(-.482,.071,3.591,.102,.184,7.169,stucco)
            if j in ([3,4,8,9] if side<0 else [1,5,6,9,10]):
                segment(0,.113,1.853,L*.75,.206,3.184,green)
                for d in [-1,1]:
                    segment(.176*d,.225,1.719,L*.329,.066,2.622,mull if j!=5 else daub)
                    segment(.176*d,.226,3.25,L*.328,.073,.268,daub if j%2==1 else mull)
                    segment(.176*d,.241,.555,L*.313,.133,.344,lid)
                    segment(.176*d,.259,1.54,L*.333,.081,.061,green)
                segment(0,.498,3.507,L*.879,1.109,.147,stucco)
                segment(0,1.04,3.522,L*.89,.079,.164,green)
                segment(0,.76,3.422,L*.56,.141,.036,sign)
                light('Hogan • doorway',P(0,.797,3.211),'#ffc58e',49,.444,P(0,1.64,.139),115)
            elif (j+1)%3==0:
                segment(0,.075,4.775,2.261,.196,1.441,stone)
                segment(0,.167,4.775,2.084,.139,1.337,iron)
                for i in range(11):segment(0,.26,4.211+.114*i,2.058,.107,.062,grille)
            if j%2 or n==12 and j==10:
                segment(.249,.217,5.922,.52,.338,.293,iron)
                segment(.249,.344,5.808,.41,.173,.097,bulb)
                light('Hogan • wall pack',P(.249,.593,5.656),'#ffb773',209,.312,P(.25,.856,.086),85)
            if side==-1 and j in [1,5,8]:
                # patched roof drain and a restrained fall line in each bay
                q=P(0,-1.551,h+.074)
                rod(q,q+up*.051,.484,patch,10)
                rod(q+up*.056,q+up*.137,.241,iron,10,.173)
                for dd in [-.1,0,.1]:
                    rod(q+xx*dd-normal0*.151+up*.152,q+xx*dd+normal0*.151+up*.152,.019,lid,5)
            if j%2==0:
                for i in [-.366,.366]:
                    p=P(i,-.309,h+.064)
                    v1=Vector(ar(x+(i+.5)*(y-x),59.25,h+.064))
                    beam(p,v1,.038,.012,patch)
        # Roof pads above the maintenance aisle
        for i in range(25 if side<0 else 26):
            q=-.964-.019*i if side<0 else .023+i*.0187
            p=Vector(ar(q,64.166,h+.075))
            box(p,(1.191,.89,.034),matpad if i%7 else patch,-q)
        for dy in [0.,.17]:
            for i in range(30):
                t=(-.954-i*.0168 if side<0 else .013+i*.0169)
                w=t+.0168*side
                A=Vector(ar(t,65.099+dy,h+.257));B=Vector(ar(w,65.099+dy,h+.257))
                rod(A,B,.054 if not dy else .032,lid if not dy else metal,6)
                if not dy and i%3==1:
                    box(A+Vector(ar(t,.08,-.092)),(.164,.538,.141),iron,-t)
        for t in ([-1.179,-1.434] if side<0 else [.215,.498]):
            x,y,z=ar(t,70.66,h+.084)
            box((x,y,z+.074),(1.633,2.672,.147),patch,-t)
            box((x,y,z+.291),(1.517,2.498,.411),concrete,-t)
            box((x,y,z+.529),(1.633,2.687,.118),lid,-t)
            box((x,y,z+.597),(1.41,2.433,.093),matpad,-t)
    # Outer window band. A few rooms still lit behind drawn blinds.
    group('Rear gallery   |   clerestory trim')
    for i in range(-12,12):
        if -6<=i<0:continue
        for j in range(5):
            u=i*pi/24+j*pi/120;v=u+pi/120
            for z0 in [8.717,10.81,11.239]:
                beam(ar(u,58.528,z0),ar(v,58.528,z0),.096,.108,painted if z0>11 else green)
            X=ar(u,58.51,10.061)
            box(X,(.083,.132,2.577),lid,-u)
            if (j+3*i)%7<3:
                m=rng.choice([daub,mull,shop,coolwall,warm]) if i%4 else daub
                arc(u+.001,v-.001,58.46,58.511,8.794,10.782,m)
                arc(u+.002,v-.002,58.492,58.527,10.404,10.486,painted if (i+j)%4 else warm)
                if i%3:beam(ar(u+.011,58.567,8.74),ar(u+.011,58.567,10.858),.054,.061,green)
    # Narrow parapet access vents on the flat part of the pub roofs
    for d in (-1,1):
        for j in range(6):
            x=d*(55.85+j*3.438)
            box((x,-20.067,8.989),(2.59,.587,.079),patch)
            for k in range(2):
                rod((x-1.731,-20.172+.188*k,9.183),(x+1.715,-20.172+.188*k,9.183),.058,metal,6)
            box((x,-20.092,9.099),(.188,.574,.189),lid)
        for k in range(4):
            x=(55.88+k*5.36)*d
            rod((x,-19.995,9.19),(x,-12.3,9.194),.049,lid,7)
            rod((x,-12.23,9.172),(x,-12.23,9.841),.09,metal)
    flush()
upkeep()

