leaves=[mat('Palm • '+str(i),h,.54,.05,.045) for i,h in enumerate(['#356436','#194829','#427533','#739439','#396834','#173f2a'])]
bark=mat('Palm trunk','#694736',.69)
patina=mat('Patina','#234941',.38,.4)
palm_sources={}
def palm(x,y,h,L=3,near=True,wash=True):
    code=int(abs(x*5.67+y*12.67))%(5 if near else 3)
    key=(code,near)
    if key not in palm_sources:
        group('Canary palm • crown '+str(key))
        rng=random.Random(8125+3*code);u=rng.uniform
        def P(t):
            return Vector((.341*sin(t*4.31)-.226*t,.292*t*(1-t),6.58*t))
        def R(t):
            return .199-.029*t+.093*exp(-t*23)+.042*exp(-(t-.903)**2/.018)+.011*sin(t*17)
        barks=[mat('Leaf scars • '+str(k),h0,.712) for k,h0 in enumerate(['#674a36','#634739','#75563f','#806147','#796250','#8c6142','#654838'])]
        nf=15 if near else 8
        ns=62 if near else 31
        for j in range(ns):
            t=j/ns
            A=P(t);B=P(t+1/ns)
            rr0=R(t);rr1=R(t+1/ns)
            rod(A,B,rr0,rng.choice(barks[:4]),nf,rr1)
            if near:
                for i in range(nf):
                    aa=(i+j*.493)*tau/nf
                    dr=Vector((cos(aa),sin(aa),0))
                    ort=Vector((-sin(aa),cos(aa),0))
                    w0=.051+u(0,.013)
                    drop=u(.445,.669)
                    pts=[A+rr0*dr,A.lerp(B,.452)+dr*(rr0+.009)+ort*w0,B+dr*rr1,
                         A.lerp(B,drop)+dr*(rr0+.005)-ort*w0,A.lerp(B,.654)+dr*(rr0+u(.014,.026))]
                    mesh(pts,[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],rng.choice(barks),True)
        # Retained heel and broken old leaf bases under the arching new growth.
        Z=Vector((0,0,1))
        for i in range(93 if near else 37):
            t=i/(93 if near else 37)
            aa=i*2.4+u(-.119,.119)
            dr=Vector((cos(aa),sin(aa),0))
            ort=Vector((-sin(aa),cos(aa),0))
            B=P(.847+t*.148)
            tip=B+dr*(.261+t*.201)+Z*(.13+t*.06+u(-.131,.088))
            tip2=tip+dr*u(.017,.125)+Z*u(-.34,.131)
            A=B+.125*dr-Z*.117
            poly([A+ort*.093,tip+ort*.059,tip2,tip-ort*.061,A-ort*.092],rng.choice(barks))
            rod(A,tip,.104,rng.choice(barks),5,.059)
        for k in range(33 if near else 23):
            amount=k/(33 if near else 23)
            angle=k*2.399961+u(-.192,.192)
            rad=Vector((cos(angle),sin(angle),0));side=Vector((-sin(angle),cos(angle),0))
            start=P(.956+amount*.051)
            reach=u(2.488,3.388)*(1-.677*amount**2)
            height=3.968*amount-1.817+u(-.271,.231)
            arch=u(3.48,4.573)*(1.03-.64*amount)
            bias=u(-.36,.363)
            lean=u(-.432,.432)
            def axis(t):
                return start+rad*(reach*t)+Z*(t*(height+arch*(1-t)))+side*(bias*t*t)
            mat1=leaves[rng.choice([5,2,0,3] if amount>.25 else [1,5,5,0])]
            for j in range(13 if near else 7):
                q1=j/(13 if near else 7);q2=(j+1)/(13 if near else 7)
                rod(axis(q1),axis(q2),.046*(1-q1*.921),mat1,5,.046*(1-q2*.921))
            count=56 if near else 21
            for j in range(count):
                t=.159+.827*(j+u(.06,.96))/count
                mu=sin((t-.111)/.896*pi)**.569
                for d in [-1,1]:
                    B=axis(t+u(-.007,.007))
                    ext=u(.353,.545)*mu*(1.-amount*.224)
                    A=side*(d*ext)+rad*mu*u(.136,.326)
                    drop=mu*(u(.219,.607)+.264*d*lean)*(1.16-amount*.775)
                    bow=mu*u(.129,.241)
                    tangent=(axis(t+.017)-axis(t-.017)).normalized()
                    cross0=rad.cross(side)
                    w=u(.019,.034) if near else u(.055,.095)
                    pts=[];faces=[]
                    for b,vv in enumerate([0,.343,.72,.956,1.] if near else [0,.61,1.]):
                        mid=B+A*vv+Z*(bow*sin(pi*vv)-drop*vv*vv)
                        span=w*(1-vv**2.1)
                        pts.extend([mid+tangent*span,mid-tangent*span])
                        if b:faces.append((2*b-2,2*b-1,2*b+1,2*b))
                    mesh(pts,faces,mat1 if rng.random()<.723 else rng.choice(leaves),True)
        ob=flush();palm_sources[key]=ob.data
    else:ob=obj('Canary palm',palm_sources[key],(0,0,0))
    ob.name='Palm • '+('Lantern court' if near else 'Promenade')
    ob.location=(x,y,.003)
    ob.scale=(L/3,L/3,h/6.58)
    ob.rotation_euler.z=x*1.423+y*.62
    if wash:
        light('Frond uplight',(x+.61,y+.44,.286),'#ffd180',499 if near else 339,.41,(x,y,h),47)
        rod((x+.61,y+.44,.028),(x+.61,y+.44,.188),.112,iron,10)
        rod((x+.61,y+.44,.184),(x+.61,y+.44,.208),.097,bulb,10)
def planter(x,y,z=0,r=.9):
    rng=random.Random(int(719*x+414*y+6381*z));f=rng.uniform
    radius=r*.84
    profile(x,y,z,[(0,r*.41),(.08,r*.428),(.22,r*.622),(.439,r*.805),(.527,r*.831),(.622,r*.841)],cafeleg if 'cafeleg' in globals() else patina,22)
    rod((x,y,z+.494),(x,y,z+.526),r*.845,brass,22)
    rod((x,y,z+.556),(x,y,z+.613),r*.859,green,22)
    rod((x,y,z+.608),(x,y,z+.625),r*.814,base,24)
    for k in range(83):
        a=k*2.39996;l=radius*f(.58,1.4)
        u=.14 if k>63 else .87
        D=Vector((cos(a),sin(a),0));V=Vector((-sin(a),cos(a),0));Z=Vector((0,0,1))
        A=Vector((x,y,z+.602))+D*radius*f(.1,.53)
        h=f(.16,.78)+(1-u)*radius*f(.12,.87);drp=u*f(.45,.96)
        def mid(t):return A+D*(l*u*t)+Z*(t*(h-drp*t+.298))
        m=rng.choice(leaves)
        w=radius*f(.051,.142)
        spine=[mid(j/5) for j in range(6)]
        for d in [-1,1]:
            edge=[p+(V*d-Z*.33)*sin(i*pi/5)**.82*w for i,p in enumerate(spine)]
            for j in range(5):
                q=[spine[j]]+([edge[j]] if j else [])+([edge[j+1]] if j<4 else [])+[spine[j+1]]
                poly(q if d>0 else q[::-1],m)
        if k%5==0:
            # The scape springs from below the soil line. Five cupped petals
            # and their calyx turn together at the end of the green stem.
            E=mid(.68)+Z*.042
            S=A-Z*.012
            ctrl=mid(.36)+Z*.096
            seq=[S*(1-t)**2+ctrl*(2.*t*(1-t))+E*t*t for t in [0.,.29,.56,.83,1.]]
            for j,(q1,q2) in enumerate(zip(seq,seq[1:])):
                rod(q1.lerp(q2,-.024),q1.lerp(q2,1.025),.0056-.00046*j,m,5,.0052-.00046*j)
            N=(Z+D*(.22+.346*cos(k*2.75))+V*.236*sin(k*1.75)).normalized()
            U=N.orthogonal().normalized()
            Y=N.cross(U).normalized()
            B=E+N*.025
            rod(E-N*.004,B,.0072,m,7,.019)
            for j in range(5):
                a=k*.719+j*tau/5
                along=cos(a)*U+sin(a)*Y
                across=N.cross(along)
                side=.86+.126*sin(j*16.+k)
                vv=[]
                for d,r,z1 in ((.006,.005,-.003),(.033,.021,.008),(.049,.024,.018),(.061,.013,.022),(.064,.0035,.023)):
                    for sign in (-1,0,1):
                        vv.append(B+along*d*side+across*r*sign+N*(z1+.188*abs(sign)*r+.004*sin(a*2)))
                mesh(vv,[(i,i+3,i+4,i+1) for i in [0,1,3,4,6,7,9,10]],red if k%3 else cream,True)
            ball(B+N*.006,.016,banana if 'banana' in globals() else warm,7,4)
def festoon(A,B,sag=.58,space=.51):
    A=Vector(A);B=Vector(B)
    def spot(t):return A.lerp(B,t)-Vector((0,0,4*sag*t*(1-t)))
    n=int((B-A).length/space)
    for j in range(n):
        p=spot(j/n);rod(p,spot((j+1)/n),.018,dark,5)
        rod(p,p-Vector((0,0,.09)),.029,dark,6)
        ball(p-Vector((0,0,.115)),(.05,.05,.073),bulb)
