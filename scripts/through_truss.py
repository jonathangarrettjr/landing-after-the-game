"""John T. Alsop, Jr. Bridge. Stations along the deck increase toward downtown.

The 111.3 m lift has 14 panels. Each fixed truss has nine panels.
Both outermost panels terminate with a raked portal, photographed by Nathan
Holth in 2014. Curvature, steel sections and connection plate sizes are inferred.
A single set of panel points controls chords, lacing, sway frames and portals.
"""
def jacksonville_truss(blue,lit,edge,steel,alu,night,concrete,granite,stop,lamp):
    S=(-1,1)
    span=7.429
    z0=11.50
    pale=mat('Bridge • fresh steel blue','#3167ca',.313,.414,.33)
    face=mat('Bridge • rivet plates','#2353bf',.327,.433,.436)
    cover=mat('Bridge • flange shadow','#0c2462',.43,.47,.109)
    ice=mat('Bridge • edge of a flange','#4d7cd5',.372,.442,.359)
    white=mat('Bridge • enamel plaque','#feefd5',.29,.23,.669)
    amber=mat('Bridge • vertical clearance','#f7a12b',.27,.15,.795)
    black=mat('Bridge • lettering','#111620',.489)
    def crown(y):
        # A shallow, polygonal arc with slightly deeper webs over the channel.
        return 24.818-6.353*(abs(y)/120.)**1.68
    def bolt(x,y,z,s):
        rod((x,y,z),(x+s*.049,y,z),.039,pale,6)
    # Flanged, built-up sections in the long elevations.
    def built(A,B,W,H,tone=lit,longitudinal=False,portal=False):
        A=Vector(A);B=Vector(B)
        d=(B-A).normalized()
        x=1 if A.x>0 else -1
        inward=Vector((0,-d.z,d.y))
        beam(A-d*.042,B+d*.042,W*.872,H,tone)
        for sign in S:
            T=inward*sign*H*.47
            beam(A+T-d*.041,B+T+d*.041,W*1.102,.082 if portal else .071,ice if sign==1 and longitudinal else lit)
        strip=Vector((x*W*.443,0,0))
        beam(A+strip,B+strip,.043,H*.854,lit if portal else face if longitudinal else tone)
        k=max(4,round((B-A).length/(.52 if portal else 1.378)))
        for i in range(k):
            at=A.lerp(B,(i+.5)/k)+strip
            p=at+inward*.263*H
            bolt(p.x,p.y,p.z,x)
            if portal:
                p=at-inward*.263*H;bolt(p.x,p.y,p.z,x)
    def gusset(s,y,z,up,heavy=False):
        # Gussets have thickness, a return flange and two lines of fasteners.
        x=s*span
        h=.934 if heavy else .653
        w=.944 if heavy else .703
        q=[(-w,.193),(w,.193),(w*.991,-.268),(w*.611,-h*.804),(.262,-h),
           (-.262,-h),(-w*.611,-h*.804),(-w*.991,-.268)]
        sign=1 if up else -1
        for k in S:
            X=x+k*(.372 if heavy else .291)
            verts=[(X+dx,y+a,z+sign*b) for dx in (-.042,.042) for a,b in q]
            n=len(q)
            ff=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
            if sign>0:ff=[tuple(reversed(f)) for f in ff]
            mesh(verts,ff,lit if heavy else face)
            if k==s:
                for j in range(-2,3):
                    bolt(X+k*.04,y+w*j*.365,z-sign*.098,k)
                    bolt(X+k*.04,y+w*j*.251,z-sign*.46*h,k)
    def laced(A,B,w,material,count=14):
        A=Vector(A);B=Vector(B)
        d=(B-A).normalized()
        cross=Vector((0,1,0)) if abs(d.z)>.99 else Vector((0,0,1))
        cross=(cross-d*cross.dot(d)).normalized()*w*.5
        for j in S:beam(A+j*cross,B+j*cross,.093,.115,material)
        for i in range(count):
            t=(-1)**i
            beam(A.lerp(B,i/count)+t*cross,A.lerp(B,(i+1)/count)-t*cross,.069,.068,face)
    def overhead(y,top,level=False):
        # Closed transverse sway frame keeps both sides tied across the traffic lanes.
        box((0,y,top-.122),(2*span+.063,.355,.44),lit)
        z=top-(1.32 if level else 1.69)
        box((0,y,z),(2*span,.217,.267),blue)
        for s in S:
            beam((span*s,y,z-.974),(5.87*s,y,z),.283,.322,lit)
            beam((6.946*s,y,top-.2),(2.815*s,y,z),.193,.239,lit)
            beam((2.815*s,y,z),(0,y,top-.2),.155,.216,blue)
            box((span*s,y,z),(.441,.52,.557),face)
    def end_gate(s,y,t):
        # View from the north bridgehead. The low stringer and its nameplate
        # attach at their actual elevations on the same sloping end posts.
        group('Alsop  |  '+('North' if s>0 else 'South')+' entrance portal')
        top=crown(t)
        def Y(z):return y+(t-y)*(z-z0)/(top-z0)
        bottom=z0+5.265
        box((0,Y(bottom),bottom),(15.355,.673,.531),lit)
        for dh in (-.24,.24):
            box((0,Y(bottom)+s*.035,bottom+dh),(15.223,.744,.078),pale)
        laced((-span,t,top-.216),(span,t,top-.216),.384,lit,50)
        box((0,t,top),(15.467,.573,.209),lit)
        for k in S:
            beam((k*6.936,t,top-.059),(k*3.435,Y(bottom),bottom),.295,.265,lit)
            beam((k*3.435,Y(bottom),bottom),(0,t,top),.179,.245,blue)
            beam((k*span,Y(bottom-1.09),bottom-1.09),(k*6.42,Y(bottom),bottom),.317,.346,lit)
            box((k*span,t,top-.18),(.856,.94,.61),lit)
            box((k*span,y,z0+.163),(.924,1.064,.719),lit)
            box((k*span,y,z0-.408),(1.157,1.284,.442),cover)
            for g in S:
                box((k*span+g*.397,y,z0-.16),(.112,.919,.217),pale)
            # Corner marker housing, mounted on the end cleat.
            box((k*span,t,top+.344),(.227,.179,.264),steel)
            ball((k*span,t,top+.479),.094,stop,10,6)
        a=pi if s>0 else 0
        z=bottom+.734
        box((0,Y(z)+s*.24,z),(6.233,.194,.522),white)
        for d in S:
            beam((2.466*d,Y(bottom),bottom),(2.466*d,Y(z)+.197*s,z),.085,.114,blue)
            box((0,Y(z)+s*.343,z+.234*d),(6.226,.045,.041),black)
        label('JOHN  T.  ALSOP,  JR.  BRIDGE',(0,Y(z)+s*.365,z),5.92,black,a,'arialbd')
        box((-s*3.998,Y(bottom)+s*.352,bottom),(3.829,.139,.513),amber)
        label('CLEARANCE  16  FT',(-s*3.998,Y(bottom)+s*.443,bottom),3.47,black,a,'arialbd')
        for q in S:
            Y0=y+s*3.886
            x=q*7.769
            box((x,Y0,z0+.954),(.622,.632,1.631),cover)
            box((x,Y0,z0+1.634),(.751,.67,.591),steel)
            rod((x,Y0,z0+1.837),(x,Y0,z0+9.04),.085,white,8)
            for j in range(7):rod((x,Y0,z0+2.371+j*.983),(x,Y0,z0+2.825+j*.983),.087,stop,8)
    for a,b,n,side in [(-55.65,55.65,14,0),(56.35,128.,9,1),(-56.35,-123.,9,-1)]:
        name=['Lift span','North span','South span'][side]
        group('Alsop  |  '+name+'   •   Warren trusses')
        step=(b-a)/n
        stations=[a+i*step for i in range(n+1)]
        last=n-1 if side else n
        for s in S:
            x=s*span
            def top(i):
                y=stations[i];return (x,y,crown(y))
            def toe(i):return (x,stations[i],z0+.181)
            box((x,(a+b)/2,z0-.327),(.662,abs(a-b),1.051),blue)
            box((x,(a+b)/2,z0-.827),(.812,abs(a-b),.113),lit)
            for i,y in enumerate(stations):
                if i<=last:
                    if i<last:
                        built(top(i),top(i+1),.686,.733,lit,True)
                    z=crown(y)
                    if i==0 or (not side and i==last):
                        built(toe(i),top(i),.625,.595,lit)
                    else:
                        laced(toe(i),top(i),.297 if i%2 else .362,lit,max(12,round((z-z0)*1.7)))
                        box((x,y,z0+1.667),(.392,.48,2.888),blue)
                    gusset(s,y,z,True,i in (0,last))
                gusset(s,y,z0+.294,False,i in (0,n))
                if i<n:
                    # Every web terminates on the same lower or upper joint. The
                    # ninth panel has ONLY the downward diagonal to the bearing.
                    A,B=(top(i),toe(i+1)) if i%2==0 else (toe(i),top(i+1))
                    rake=bool(side and i==n-1)
                    built(A,B,.704 if rake else .46,.777 if rake else .511,lit,False,rake)
                    if rake:
                        assert abs(B[1]-b)<1.e-4 and abs(A[1]-stations[last])<1.e-4
                        assert abs(A[2]-crown(stations[last]))<.001
                box((x+s*.34,y,z0+1.108),(.331,.514,.222),cover)
                box((x+s*.386,y,z0+1.213),(.356,.455,.102),edge)
                box((s*9.15,y,z0-1.067),(.236,.364,.227),edge)
                beam((x,y,z0-1.326),(9.19*s,y,z0-.239),.239,.222,blue)
                box((s*8.351,y,z0-.323),(2.171,.332,.39),lit)
        group('Alsop  |  '+name+'   •   sway frames')
        for i,y in enumerate(stations):
            if i<=last and (not side or i!=last):overhead(y,crown(y),abs(y)>92)
            if i<last:
                q=stations[i+1]
                for s in S:
                    A=(span*s,y,crown(y)-.188);B=(-span*s,q,crown(q)-.188)
                    beam(A,B,.211,.242,lit)
                    beam((A[0],A[1],A[2]+.119),(B[0],B[1],B[2]+.119),.291,.062,pale)
                box((0,(q+y)*.5,(crown(y)+crown(q))*.5-.18),(.91,.669,.366),face)
            box((0,y,z0-1.209),(18.203,.561,1.068),blue)
            if i<n:
                for s in S:beam((span*s,y,z0-1.712),(-span*s,stations[i+1],z0-1.712),.241,.167,blue)
        if side:end_gate(side,b,stations[last])
        print('TRUSS',name,n,'panels',a,b,'last upper node',stations[last],'connections checked',flush=True)

    group('Alsop  |  Shear blocks, bearings and keeper access')
    for direction in S:
        y=56*direction
        for k in S:
            x=k*span
            # At the open arms of the towers the span ends seat separately.
            for sign in S:
                Y=y+.369*sign
                box((x,Y,z0-1.297),(1.336,.728,.841),cover)
                box((x,Y,z0-.876),(1.196,.719,.266),lit)
                box((x,Y,crown(y)-.445),(1.012,.683,1.135),face)
                beam((x,y+2.41*sign,21.84),(x,Y,crown(y)),.58,.632,lit)
                beam((x,y+2.4*sign,z0-.34),(x,Y,z0-1.525),.439,.454,lit)
            for i in range(3):
                z=14.2+3.14*i
                box((x+k*.363,y,z),(.19,4.953,.286),blue)
        # Support diagonal load paths under the deck between the tower feet.
        box((0,y,9.586),(16.84,2.842,.832),blue)
        for xx in S:
            beam((7.427*xx,y,3.321),(3.482*xx,y,9.672),.789,.736,lit)
            beam((7.427*xx,y+1.761,3.621),(2.713*xx,y+1.761,9.864),.527,.531,blue)
    for x in (-7.121,7.121):
        # Catwalk return, hung at each panel from tower to control room.
        box((x,-52.095,19.496),(.579,7.329,.187),steel)
        box((x,-5.53,19.11),(.59,.616,.893),blue)
        for k in range(7):
            Y=-55.65+k*111.3/14
            box((x,Y,19.359),(.898,.379,.241),blue)
            beam((x,Y,19.423),(x,Y,crown(Y)),.142,.157,lit)
            beam((x,Y,19.591),(x*.698,Y,crown(Y)-.133),.123,.139,blue)
        for i in range(6):box((x,-55.543+i*1.393,20.031),(.063,.063,1.018),alu)
        beam((x,-55.55,20.496),(x,-48.13,20.496),.089,.083,alu)
    # Haunched approach girders, typical of the long Southbank approach.
    group('Alsop  |  Haunched Southbank plate girders')
    stations=[-383.,-363.,-328.,-293.,-258.,-223.,-188.,-153.,-123.]
    for a,b in zip(stations,stations[1:]):
        for s in S:
            x=8.551*s
            for i in range(15):
                U=i/15.;V=(i+1)/15.
                lo=z0-1.814-1.116*(U*2-1)**2
                hi=z0-1.814-1.116*(V*2-1)**2
                y=a+(b-a)*U;Y=a+(b-a)*V
                q=[(x,y,lo),(x,Y,hi),(x,Y,z0-.38),(x,y,z0-.38)]
                poly(q if s>0 else q[::-1],blue)
                beam(q[0],q[1],.583,.152,lit)
                box((x+.056*s,y,(lo+z0-.389)*.5),(.173,.075,z0-.389-lo),face)
    # Expansion plates under the two entrance frames, seated on the end piers.
    for y in (-123.,128.):
        box((0,y,z0-1.772),(18.5,1.389,.498),blue)
        for x in (-7.43,7.43):
            box((x,y,z0-2.11),(1.87,1.583,.58),steel)
            box((x,y,z0-2.309),(2.211,1.92,.367),blue)
