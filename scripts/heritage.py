"""Graphic panels and luminaires in the upper food hall.
Illustrative screen prints, designed for this scene. Coordinates in metres."""
def civic_panels(i,j,x,y,z,t):
    cas=mat("Gallery • mahogany case","#53342a",.32)
    ink=mat("Postcard • litho","#102d42",.67,0,.054)
    ocean=mat("Postcard • blue ink","#14688a",.58,0,.157)
    brickink=mat("Postcard • oxide","#b53921",.63,0,.124)
    sea=mat("Postcard • turquoise ink","#489994",.52,0,.195)
    saffron=mat("Postcard • gold ink","#f1ab41",.59,0,.235)
    orange=mat("Postcard • orange ink","#ee5e25",.57,0,.139)
    chalk=mat("Postcard • linen","#f8e2b5",.68,0,.244)
    # View from the food stalls across the hall. The four panels run along the glazing.
    def P(u,w,dep=.102):
        return (x-u*cos(t)+dep*sin(t),y+u*sin(t)+dep*cos(t),z+w)
    def R(u,w,L,H,m,dep=.106):
        box(P(u,w,dep),(L,.0015,H),m,pi-t)
    def T(pts,m,dep=.11):
        poly([P(a,b,dep) for a,b in pts],m)
    def disk(u,v,r,m,dep):T([(u+r*cos(k*tau/40),v+r*sin(k*tau/40)) for k in range(40)],m,dep)
    def L(a,b,w,m,dep=.112):
        a,b=Vector(a),Vector(b)
        d=b-a;d.normalize()
        d=Vector((-d[1],d[0]))*w*.5
        T([a+d,b+d,b-d,a-d],m,dep)
    box(P(0,1.386,0),(.956,.143,2.593),cas,-t)
    for d in [1,-1]:
        box(P(d*.442,1.389,.016),(.029,.221,2.604),brass,-t)
        box(P(0,1.393+d*1.28,.016),(.927,.221,.036),brass,-t)
        box(P(d*.326,.093,0),(.122,.576,.155),green,-t)
    if i not in [-6,-10,0]:
        # dark cabinetry on the opposite side of the room
        for u in [-.246,.242]:
            box(P(u,1.417,.068),(.396,.047,2.382),coolwall,-t)
            box(P(u*.339,1.148,.133),(.021,.083,.35),brass,-t)
        return
    # A series of invented local prints. Reflected light from a shielded picture lamp.
    R(0,1.373,.861,2.436,chalk,.096)
    R(0,1.551,.767,1.865,ink,.0975)
    box(P(0,2.615,.161),(.839,.212,.083),brass,-t)
    box(P(0,2.569,.161),(.79,.116,.016),ad,-t)
    color=[ocean,sea,orange,ink][j]
    sky=[sea,orange,saffron,ocean][j]
    R(0,1.563,.714,1.734,sky,.0991)
    R(0,1.397,.713,.335,color,.101)
    disk(-.142 if j in [1,3] else .129,2.061,.173,chalk if j!=2 else orange,.104)
    R(0,1.465,.716,.119,saffron,.107)
    R(0,1.356,.716,.134,brickink,.108)
    R(0,1.033,.717,.698,ink,.109)
    for k in range(17):
        v=.716+k*.028
        R(.157*cos(k*6.688),v,.149+.132*sin(k*.794),.0115,sea if k%4 else chalk,.10998)
    if j==3: # Blue lift span, in silhouette
        for d in (-1,1):
            for k in [-1,1]:
                R(.221*d+.044*k,1.681,.018,.775,ink,.111)
                R(.221*d+.043*k,2.104,.008,.033,ink,.111)
            R(.221*d,1.985,.102,.192,ink,.112)
            for j1 in range(6):
                R(.221*d+.014*(j1-2.5),1.979,.006,.104,sea,.114)
            for j1 in range(4):
                for k in [-1,1]:
                    L((.221*d+.039*k,1.496+.096*j1),(.221*d-.039*k,1.59+.096*j1),.011,ink,.111)
        for w in [1.503,1.639]:R(0,w,.703,.016,ink,.116)
        for k in range(11):
            a=-.349+k*.063
            L((a,1.503+.136*(k%2)),(a+.063,1.639-.136*(k%2)),.014,ink,.116)
    if j==2: # downtown
        for k,h in enumerate([.31,.21,.48,.421,.729,.53,.226,.188,.563,.438]):
            u=-.319+k*.07
            R(u,1.324+h/2,.074,h,ink if k%3 else color,.112+k*.001)
            if k==2:T([(u-.044,1.8),(u+.044,1.8),(u,1.886)],ink,.124)
            for q in range(1,int(h/.052)):R(u,1.334+q*.046,.047,.006,orange if k%2 else chalk,.124)
    if j==1: # river boats
        T([(-.314,1.209),(.296,1.209),(.236,1.102),(-.224,1.102)],chalk,.119)
        T([(-.214,1.251),(-.041,1.251),(-.041,1.964)],chalk,.121)
        T([(-.022,1.257),(.274,1.257),(-.019,1.821)],saffron,.121)
        L((-.033,1.205),(-.033,1.986),.011,ink,.124)
    if j==0: # the Landing
        for v in [1.371,1.617]:
            R(0,v-.059,.682,.166,ink,.116)
            for j1 in range(11):
                R(-.322+j1*.064,v-.059,.011,.169,chalk,.121)
            T([(-.352,v),(.352,v),(.294,v+.112),(-.301,v+.112)],orange,.122)
        T([(-.147,1.715),(.152,1.715),(0,1.89)],ink,.123)
        for k in [-1,1]:L((0,1.9),(.201*k,1.702),.023,brickink,.125)
    for w in [.598,2.504]:R(0,w,.754,.008,ink,.129)
    for str0,hei,wid,font in [(('THE  LANDING','ST.  JOHNS','DOWNTOWN','MAIN  STREET')[j],.446,.69,'impact'),('J A C K S O N V I L L E',.296,.571,'arialbd')]:
        ob=label(str0,P(0,hei,.135),wid,ink,pi-t,font)
        ob.data.bevel_depth=.0002
    if i==-6:area('Artwork • strip',P(0,2.438,.403),P(0,1.578,.1),'#ffcb9e',6,.726,.105)
def disc_art(x,y,z,side):
    for sgn in [-1,1]:
        yy=y+sgn*.061
        rod((x,yy,z),(x,yy+.0015*sgn,z),.333,tangerine if side<0 else teal,32)
        hoop((x,yy+.004*sgn,z),.317,.317,.006,stone)
        # kettle and rising steam on one medallion, another with a slice of citrus
        if side<0:
            rod((x,yy+.004*sgn,z),(x,yy+.006*sgn,z),.226,cream,30)
            rod((x,yy+.006*sgn,z),(x,yy+.008*sgn,z),.205,banana,30)
            for k in range(8):
                a=k*pi/4
                rod((x,yy+.01*sgn,z),(x+.211*cos(a),yy+.01*sgn,z+.211*sin(a)),.008,cream,6)
        else:
            Y=yy+.005*sgn
            poly([(x+u,Y,z+v) for u,v in [(-.182,.039),(.137,.039),(.102,-.132),(-.136,-.132)]],cream)
            box((x,Y,z-.161),(.389,.003,.026),cream)
            hoop((x+.141,Y,z-.023),.063,.054,.017,cream)
            for u in [-.096,-.024,.067]:
                for k in range(7):
                    def pt(q):return (x+u+.019*sin(q*.8),Y,z+.072+.018*q)
                    rod(pt(k),pt(k+1),.0094,cream,6)
