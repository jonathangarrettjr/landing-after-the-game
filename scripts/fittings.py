# Handmodelled joinery, bar stock and seats. Sizes in metres.
pint=mat('Cold beer • straw','#ffbf4a',.21,.13,.18)
cafeleg=mat('Cafe furniture • bottle green','#0b3231',.33,.47)
coaster=mat('Napkins • chalk','#fff5de')
drinkmats=[mat('Bottle • olive','#365e31',.18,.28),mat('Bottle • ruby','#75261c',.19,.26),mat('Bottle • cobalt','#2464aa',.18,.21),mat('Bottle • amber','#aa5122',.17,.35)]
bottlelabel=mat('Bottle • small labels','#eee1b5',.51,0,.033)
def shortglass(x,y,z,m=None):
    rod((x,y,z),(x,y,z+.154),.042,m or pint,10,.056)
    rod((x,y,z+.145),(x,y,z+.159),.057,coaster,10)
def bottle(x,y,z,j=0):
    m=drinkmats[j%4]
    profile(x,y,z,[(0,.043),(.148,.043),(.204,.021),(.272,.018)],m,7)
    rod((x,y,z+.035),(x,y,z+.115),.0434,bottlelabel if j%3 else red,7)
    rod((x,y,z+.258),(x,y,z+.273),.021,metal,7)
def tray(x,y,z,kind=0):
    box((x,y,z+.009),(.26,.19,.018),wood)
    box((x,y,z+.084),(.126,.134,.151),metal)
    for j in range(3):box((x+.035*j-.023,y,z+.167),(.048,.104,.04),coaster)
    for j in [-1,1]:rod((x+.101*j,y,z+.014),(x+.101*j,y,z+.122),.035,metal,7)
def highchair(x,y,z,a,H=.72,mt=wood,back=True,detail=1):
    def pt(u,v,h):return (x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z+h)
    if detail>0:
        for i in [-1,1]:
            for j in [-1,1]:
                rod(pt(.212*i,.201*j,0),pt(.165*i,.154*j,H),.021,cafeleg,6)
            rod(pt(.194*i,-.187,H*.41),pt(.194*i,.187,H*.41),.016,cafeleg,6)
            rod(pt(-.194,.187*i,H*.41),pt(.194,.187*i,H*.41),.015,cafeleg,6)
    else:rod(pt(0,0,.01),pt(0,0,H),.041,cafeleg)
    box(pt(0,0,H),(.438,.408,.05),mt,a)
    if back:
        for i in [-1,1]:rod(pt(.185*i,-.165,H),pt(.188*i,-.244,H+.421),.02,cafeleg,7)
        for j in range(2):box(pt(0,-.21-j*.023,H+.244+j*.12),(.398,.035,.088),mt,a)
def cafe(x,y,z,count=3,high=False,angle=0,detail=1,colour=None,places=True):
    H=1.04 if high else .746
    rod((x,y,z),(x,y,z+.062),.287,cafeleg,9,.22)
    rod((x,y,z+.04),(x,y,z+H),.061,cafeleg,9)
    rod((x,y,z+H-.022),(x,y,z+H+.012),.49,metal,16)
    rod((x,y,z+H+.014),(x,y,z+H+.044),.469,colour or wood,16)
    for j in range(count):
        a=tau*j/count+angle
        highchair(x+cos(a)*.748,y+sin(a)*.748,z,a+pi/2,.72 if high else .458,colour or wood,not high,detail)
        if places and j<2:
            if detail:rod((x+.294*cos(a),y+.294*sin(a),z+H+.045),(x+.294*cos(a),y+.294*sin(a),z+H+.064),.11,stone,10)
            shortglass(x+.239*cos(a+.69),y+.239*sin(a+.69),z+H+.044,red if j==0 else cream)
    if detail:tray(x,y,z+H+.044)
def shade_table(x,y,z,m,R=1.56):
    rod((x,y,z),(x,y,z+2.91),.031,metal)
    for j in range(8):
        a=j*pi/4;b=a+pi/4;c=(a+b)*.5
        def p(t,h,rd=1):return (x+rd*R*cos(t),y+rd*R*sin(t),z+h)
        A=p(a,2.21);B=p(b,2.21);C=p(c,2.188,.928)
        P=(x,y,z+2.78)
        poly([P,A,C,B],m)
        poly([A,p(a,2.09),p(c,2.058,.928),p(b,2.09),B,C],m)
        rod(P,A,.017,metal,5)
        rod((x,y,z+2.06),p(a,2.502,.47),.012,metal,5)
    ball((x,y,z+2.855),.052,m)
def tap_bar(x,y,z,L,side=-1,a=0,shelf=True):
    # Standard north-facing back wall, seen from south. Optional rotated placement.
    ca,sa=cos(a),sin(a)
    def P(u,v,h):return (x+ca*u-sa*v,y+sa*u+ca*v,z+h)
    def B(u,v,h,w,d,H,m):box(P(u,v,h),(w,d,H),m,a)
    B(0,0,.53,L,.71,1.06,wood)
    B(0,-.01,1.077,L+.12,.894,.117,base)
    B(0,-.47,1.075,L+.12,.041,.056,brass)
    B(0,-.39,.139,L,.123,.18,teal)
    rod(P(-L/2,-.539,.23),P(L/2,-.539,.23),.025,brass)
    for i in range(int(L/.74)+1):
        u=(i-int(L/.74)/2)*.73
        B(u,-.372,.562,.033,.054,.772,brass)
        if i%3==1:
            shortglass(*P(u-.184,-.116,1.14),red)
            bottle(*P(u+.04,.088,1.14),i)
            rod(P(u,-.51,.23),P(u,-.392,.14),.019,brass)
        if i%5==0:
            rod(P(u,.139,1.136),P(u,.139,1.59),.034,metal)
            rod(P(u-.16,.139,1.535),P(u+.16,.139,1.535),.034,metal)
            for k in (-1,1):rod(P(u+k*.101,.14,1.535),P(u+k*.101,.09,1.72),.026,paint if k<0 else red)
        highchair(*P(u,-.94,0),a,.754,wood,False)
    if not shelf:return
    B(0,1.68,1.31,L,.283,2.56,teal)
    for k in range(3):
        h=1.08+k*.447
        B(0,1.39,h,L,.425,.068,wood)
        B(0,1.305,h-.036,L,.06,.032,amber)
        for i in range(round(L/.176)):
            if i%6==0:continue
            bottle(*P(-L*.474+i*.168,1.33,h+.042),i//3+k)
    area('Back bar • amber strip',P(0,1.14,2.47),P(0,1.4,1.39),'#ffab52',95,L-.33,.28)
def menu(x,y,z,a,heading,lines,width=1.36):
    def p(x0,y0,z0):return (x+x0*cos(a)-y0*sin(a),y+x0*sin(a)+y0*cos(a),z+z0)
    box(p(0,0,.0),(width,.061,width*1.21),wood,a);box(p(0,-.036,0),(width*.927,.026,width*1.14),cafeleg,a)
    label(heading,p(0,-.058,.393*width),width*.77,cream,a,'georgiab')
    for j,line in enumerate(lines):
        q=label(line,p(0,-.055,(.196-.142*j)*width),min(width*.69,len(line)*width*.047),stone,a,'arial')
        q.data.bevel_depth=.0006
    for h in [-.469,.302]:box(p(0,-.055,h*width),(width*.78,.012,.01),paint,a)
def strip_awning(x,y,z,w,reach,m,a=0,pitch=.68):
    def p(u,v,h):return (x+u*cos(a)-v*sin(a),y+v*cos(a)+u*sin(a),z+h)
    A,B,C,D=p(-w/2,0,.02),p(w/2,0,.02),p(w/2,-reach,-pitch),p(-w/2,-reach,-pitch)
    poly([A,B,C,D],m)
    poly([C,D,p(-w/2,-reach,-pitch-.19),p(w/2,-reach,-pitch-.19)],m)
    for u in [-w/2,w/2]:
        poly([p(u,0,.02),p(u,-reach,-pitch),p(u,0,-pitch)],m)
        rod(p(u,0,-pitch-.26),p(u,-reach,-pitch),.017,iron)
    rod(D,C,.02,metal)
def entry_panel(x,y,z,w=2.1,H=3.34,a=0,mt=clear,fr=green,k=0):
    def p(u,v,h):return (x+u*cos(a)-v*sin(a),y+v*cos(a)+u*sin(a),z+h)
    poly([p(-w/2,.044,.09),p(w/2,.044,.09),p(w/2,.044,H),p(-w/2,.044,H)],mt)
    for u in [-w/2,w/2]:box(p(u,0,H/2),(.067,.118,H),fr,a)
    for h in [.128,H-.04,2.55]:
        box(p(0,-.025,h),(w,.14,.068),fr,a)
    if k==1:
        box(p(0,-.045,1.29),(.081,.125,2.54),fr,a)
        for q in [-1,1]:
            box(p(.11*q,-.189,1.19),(.041,.051,.46),metal,a)
            for h in [.97,1.41]:box(p(.11*q,-.139,h),(.041,.087,.036),metal,a)
            box(p(.249*w*q,-.085,1.099),(w*.46,.064,.044),metal,a)
            box(p(.24*w*q,-.074,.14),(w*.47,.07,.144),metal,a)

