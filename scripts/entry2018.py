# Local radii along the entrance fan, rotated at the parent level to face Independent Drive.
def main_doors():
    rd=random.Random(101819)
    group('Main doors • three bullnosed steps')
    for j in range(3):
        r=80.66-.42*j
        sector(-.382,.336,58.4,r,.003,.148*(j+1),tile,48)
        for k in range(47):
            a=-.386+.721*k/47;b=a+.721/47
            beam(ar(a,r,.148*j+.069),ar(b,r,.148*j+.069),.081,.139,stucco)
            beam(ar(a,r,.148*(j+1)),ar(b,r,.148*(j+1)),.119,.025,stone)
    for j in range(14):
        a=-.369+j*.05;b=a+.05;t=(a+b)/2
        group('Entrance bay • %02d'%(j+1))
        for r,z in [(79.846,7.862),(76.705,7.48),(73,8.01),(69,8.527),(64.25,9.07)]:
            beam(ar(a,r,z),ar(b,r,z),.178,.195,teal if r<78 else painted)
            beam(ar(a,r,z-.58),ar(b,r,z-.58),.125,.136,teal)
            for k in range(5):
                u=a+(b-a)*(k/5);v=u+.01
                beam(ar(u,r,z),ar(v,r,z-.58),.044,.058,teal)
                beam(ar(u,r,z-.58),ar(v,r,z),.044,.058,teal)
        if abs(a)>.04:
            structural_column(*ar(a,77.33,.447),6.633,rad=.302)
            beam(ar(a,77.31,6.58),ar(a,77.31,8.046),.181,.183,iron)
            for r in [75,79.56]:beam(ar(a,77.315,6.744),ar(a,r,7.49),.073,.081,teal)
        for r in [65,69,73,77]:
            beam(ar(a,r,8.339-.123*(r-69)),ar(a,r+3.98,8.361-.123*(r-65)),.132,.179,teal)
            beam(ar(a,r,8.361-.123*(r-65)),ar(a,r+3.98,8.339-.123*(r-69)),.089,.109,green)
        # lanterns and fascia
        festoon(ar(a,79.67,7.796),ar(b,79.67,7.796),.273,.295)
        lamp_bowl(*ar(t,78.58,7.39),6.833,.301,136,'#ffdeab',teal)
        beam(ar(a,79.774,7.82),ar(b,79.774,7.82),.125,.114,painted)
        if j%2==0:light('Main doors • cornice',ar(t,75.48,6.292),'#ffdfad',117,.512)
        for k in range(3):
            u=a+.05*k/3;v=u+.05/3
            A=ar(u,73.97,.444);B=ar(v,73.97,.444)
            if abs((u+v)/2)>.047:
                poly([A,B,ar(v,73.97,3.322),ar(u,73.97,3.322)],door)
                beam(A,ar(u,73.97,3.345),.108,.138,teal)
                for h in [.55,1.542,3.24]:
                    beam(ar(u,73.99,h),ar(v,73.99,h),.141,.085,teal)
                if abs((u+v)/2)<.101 or j==12:
                    for h in [1.467,.6]:beam(ar(u,74.07,h),ar(v,74.07,h),.053,.064,metal)
                    U=u+.003 if k%2==0 else v-.003
                    rod(ar(U,74.193,1.239),ar(U,74.193,1.824),.026,metal)
                    for h in [1.267,1.796]:rod(ar(U,74.037,h),ar(U,74.193,h),.026,metal)
            # transom
            poly([ar(u,73.97,3.32),ar(v,73.97,3.32),ar(v,73.97,8.88),ar(u,73.97,8.88)],door)
            beam(ar(u,73.97,3.214),ar(u,73.97,8.79),.109,.137,teal)
            for z in [3.27,4.342,6.431,8.37]:
                beam(ar(u,73.97,z),ar(v,73.97,z),.13,.093,teal)
        if abs(t)>.074:
            lamp_bowl(*ar(t,71.675,8.102),5.971,.36,99)
            lamp_bowl(*ar(t,66.938,8.58),6.373,.286,67)
        if abs(t)>.129:
            structural_column(*ar(t,66.45,.442),8.777,rad=.277)
            for k in range(2):
                v=a+.025*(k+.5)
                entry_panel(*ar(v,63.47,.441),1.61,4.06,pi-v,clear,teal,k==1)
                box(ar(v,62.69,2.441),(1.614,.221,3.796),rd.choice([glass,litglass[3],litglass[6],litglass[5]]),-v)
            strip_awning(*ar(t,63.64,4.321),3.11,1.424,red if j<6 else navy,pi-t)
            rod(ar(a,65,3.434),ar(b,65,3.434),.027,bulb)
            rod(ar(t,65.012,3.43),ar(t,65.012,3.52),.096,metal)
            cafe(*ar(t,69.16,.443),2,False,-t,0)
            light('Store • reflected',ar(t,64.624,3.234),'#ffb555',82,.444)
    # Door leaves braced open at the centre. Width leaves a 4.5 metre clear aisle.
    for d in [-1,1]:
        x=d*3.58
        entry_panel(x,74.632,.453,1.42,2.806,pi*.5*d,door,teal,1)
        box((x,73.907,1.894),(.156,.23,2.931),teal)
        box((x,74.641,.535),(.097,1.482,.126),metal)
        box((x-d*.19,75.071,1.511),(.041,.048,.532),metal)
        for z in [1.259,1.757]:box((x-d*.115,75.076,z),(.176,.049,.047),metal)
        planter(x+d*.72,76.206,.444,.892)
    box((0,73.95,3.256),(7.33,.247,.233),green)
    box((0,73.98,.451),(7.24,.381,.025),metal)
    for j in range(7):box((0,73.817+.048*j,.469),(7.12,.014,.012),iron)
    for y in [70.4,76.4]:
        box((0,y,.45),(5.476,1.807,.023),iron)
        for j in range(15):box((0,y-.793+j*.107,.464),(5.429,.023,.011),dark)
    group('Entry • skyline welcome sign')
    Y=74.769
    for x in [-2.77,2.77]:rod((x,Y,4.843),(x,Y,7.741),.038,iron)
    box((0,Y,4.273),(7.019,.163,1.876),dark)
    box((0,Y+.094,4.273),(6.88,.053,1.731),pale)
    box((0,Y+.131,4.711),(6.88,.034,.89),tangerine)
    for j in range(48):
        H=rd.uniform(.034,.257) if j not in (13,15,16,26,29,30,31,33,34,38) else rd.uniform(.313,.709)
        box((3.363-j*.143,Y+.156,4.27+H/2),(.144,.024,H),pale)
    # Lift tower and twin downtown spires on the printed welcome board.
    for i,h,w in [(-1.718,.556,.161),(-.189,.763,.23),(.115,.611,.17),(.827,.803,.173),(1.172,.521,.224)]:
        box((i,Y+.175,4.269+h/2),(w,.018,h),pale)
        if i in (-.189,.827):poly([(i-w*.55,Y+.187,4.269+h),(i,Y+.187,4.354+h),(i+w*.55,Y+.187,4.269+h)],pale)
    label('W E L C O M E   T O   T H E',(0,Y+.198,4.087),2.245,dark,pi)
    label('JACKSONVILLE LANDING',(0,Y+.197,3.679),6.42,dark,pi,'arialbd')
    box((0,Y-.086,4.29),(6.864,.024,1.678),green)
    label('T H A N K   Y O U',(0,Y-.117,4.273),4.218,cream,0,'georgiab')
    for x in [-2.59,-.86,.86,2.59]:
        rod((x,Y,5.307),(x,Y+.693,5.33),.023,metal)
        box((x,Y+.72,5.33),(.337,.129,.09),iron)
        box((x,Y+.72,5.266),(.29,.112,.046),bulb)
    area('Welcome • sign',(0,Y+1.15,5.171),(0,Y,4.08),'#fff0cb',60,5.58,.33)
    for d in [-1,1]:
        # Rivalry banners hang to either side of the sign
        group('Rivalry banners • '+str(d))
        x=8.174 if d>0 else -7.239;y=77.521;mt,mt2=(red,iron) if d>0 else (azure,tangerine)
        for X in [x-.988,x+.988]:rod((X,y,6.92),(X,y,7.727),.019,iron)
        box((x,y,4.936),(2.863,.067,4.093),mt)
        for z in [3.077,6.732]:
            box((x,y+.039,z),(2.899,.052,.28),mt2)
            for h in [-.139,.139]:box((x,y+.082,z+h),(2.863,.026,.046),pale)
        for z in [4.01,5.99]:box((x,y+.047,z),(2.059,.035,.026),pale)
        label('GEORGIA' if d==1 else 'FLORIDA',(x,y+.074,5.32),2.483,pale,pi,'impact')
        label('2 0 1 8',(x,y+.079,4.513),1.379,pale,pi,'georgiab')
        area('College colours',(x,y+2.076,6.47),(x,y,5.312),'#fff0ce',61,2.42,1.373)
        for i in range(4):
            x=d*(5.202+i*4.383);y=sqrt(81.554**2-x**2)
            planter(x,y,.001,1.112)
        for i in range(2):
            x=d*(9.974+i*6.348);y=sqrt(84.43**2-x**2)
            post(x,y,4.99,True)
            area('Arcade • front wash',(x*.608,85.676,8.342),(x,74.94,4.31),'#ffbf83',638,4.27,3.617)
        for i in range(7):
            x=d*(5.982+1.795*i);y=sqrt(89.33**2-x*x)
            profile(x,y,0,[(0,.161),(.089,.132),(.744,.099),(.882,.13),(.978,.041)],green)
            rod((x,y,.783),(x,y,.822),.117,brass)
        area('Upper facade • fill',(d*5.3,91,6.22),(d*6.76,82,1),'#8eabff',434,5.22,4.74)
    group('Garden • Independent sign')
    X=-10.67;Y=86.146
    box((X,Y,.23),(12.4,2.16,.46),stone,.099)
    def Hpt(u,v,z):return (X+cos(.099)*u-sin(.099)*v,Y+cos(.099)*v+sin(.099)*u,z)
    # Bedding and foliage around the landmark letters. A low grass verge
    # faces the kerb and the clipped hedge sits against the black frame.
    soil=mat('Planter  |  mulch','#2a211d',.865)
    shades=[mat('Hedge  |  leaf %d'%j,h,.426,.04,.058) for j,h in enumerate(['#527534','#445524','#325230','#50813d','#607d29','#97a943','#1a3d30'])]
    flower=[mat('Pots  |  blossom %d'%j,h,.516,.03,.084) for j,h in enumerate(['#a52b38','#c94728','#f2dba4','#ad282e'])]
    sills=mat('Sign  |  aged limestone','#a59c89',.612,.18)
    box(Hpt(0,.771,.24),(12.42,1.389,.419),soil,.099)
    box(Hpt(0,1.42,.213),(12.5,.092,.46),sills,.099)
    for side in (-1,1):box(Hpt(side*6.183,.149,.207),(.14,2.682,.432),sills,.099)
    for j in range(6):
        x=-5.254+2.121*j
        box(Hpt(x,1.43,.319),(2.078,.098,.264),stone,.099)
        box(Hpt(x,1.455,.449),(2.083,.127,.048),sills,.099)
    for j in range(126):
        xx=rd.uniform(-5.961,5.955)
        yy=rd.uniform(-.672,.326)
        p=Vector(Hpt(xx,yy,rd.uniform(.518,.634)))
        ball(p,(rd.uniform(.245,.393),.454,rd.uniform(.259,.442)),rd.choice(shades[:3]))
    # Small folded leaves. The darkest core and lighter outer leaves catch
    # different amounts of light as the camera passes the sign.
    for j in range(5291):
        x=rd.uniform(-6.031,6.03);y=rd.uniform(-.968,.709)
        z=1.036+.046*sin(3*x)+rd.uniform(-.063,.072)
        if j%3:y=rd.uniform(.568,.713);z=rd.uniform(.511,1.074)
        a=rd.uniform(-pi,pi)
        v=Vector((cos(a),sin(a),rd.uniform(-.49,.91)))*rd.uniform(.033,.073)
        w=Vector((-v.y,v.x,.013))*.654
        q=Vector(Hpt(x,y,z))
        m=rd.choice(shades)
        poly([q-v,q+w,q+v,q+up*.012],m)
        poly([q-v,q+up*.012,q+v,q-w],m)
    for j in range(5174):
        x=rd.uniform(-6.084,6.087);y=rd.uniform(.673,1.396)
        p=Vector(Hpt(x,y,.434))
        a=rd.uniform(-pi,pi)
        u=Vector((sin(a),cos(a),0))
        w=Vector((cos(a),-sin(a),0))*rd.uniform(.006,.02)
        h=rd.uniform(.087,.176)
        c=rd.choice(shades[1:])
        d=u*rd.uniform(.015,.12)
        P=p+up*(h*.691)+d*.428
        poly([p+w,p-w,P-w*.6,P+w*.6],c)
        poly([P+w*.6,P-w*.6,p+up*h+d],c)
    for j in range(58):
        m=flower[j%4]
        x=rd.uniform(-6,6);y=rd.uniform(.67,.973)
        for k in range(3):
            p=Vector(Hpt(x+rd.uniform(-.116,.113),y+rd.uniform(-.05,.05),rd.uniform(.572,.684)))
            rod(p-up*.157,p,.0041,shades[0],4)
            for i in range(5):
                a=tau*i/5
                u=Vector((cos(a),sin(a),.77))
                v=Vector((sin(a),-cos(a),.18))
                poly([p,p+.021*u+.016*v,p+.042*u,p+.021*u-.016*v],m)
            ball(p,(.0121,.0119,.011),paint,5,3)
    for z in [1.158,1.718]:box(Hpt(0,0,z),(11.826,.055,.053),dark,.099)
    for i in range(10):box(Hpt(5.82-i*1.29,0,1.12),(.054,.068,1.27),green,.099)
    label('THE  JACKSONVILLE  LANDING',Hpt(0,.084,1.434),11.747,sign,pi+.099,'timesbd')
    for i in range(6):
        p=Hpt(-5+2*i,1.019,.625)
        light('Independent • hedge',p,'#ffcb96',24,.225,Hpt(-5+2*i,.176,1.198),103)
        box(Hpt(-5+2*i,1.036,.561),(.261,.132,.116),green,.099)
        box(Hpt(-5+2*i,.992,.621),(.228,.093,.024),bulb,.099)
    for i in [-1,1]:
        t=-.365 if i<0 else .327
        for r in [66,70,75]:
            structural_column(*ar(t,r,.442),7.84,rad=.245)
    pivot('Independent • doors and kerb',(0,0,0),-ent)
main_doors()
