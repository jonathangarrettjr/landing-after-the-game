# Branching evergreen live oaks and clustered waterfront planting.
grove_rng=random.Random(8832)
woods=[mat('Oak bark • '+str(i),v,.77) for i,v in enumerate(['#45332a','#6d5441','#554537','#816651'])]
greens=[mat('Live oak • '+str(i),v,.681,.02,.031) for i,v in enumerate(['#34502c','#40652d','#5d782f','#264523','#334e39','#1e392e','#608137','#7e8f37'])]
trees={}
def oak_pattern(j,close):
    rng=random.Random(58173+j)
    u=rng.uniform;pick=rng.choice
    group('Southern live oak • '+str(j))
    N=8 if close else 6
    def span(start,end,root,tip):
        rod(start,end,root,pick(woods[:3]),8,tip)
    def twig(A,t,length):
        D=Vector((cos(t),sin(t),u(.042,.636)))
        B=A+D*length
        C=B+D*.398+up*u(.19,.493)
        span(A,B,.039,.021)
        span(B,C,.022,.005)
        for i in range(2):
            dot=B if i==0 else C
            # Internal penumbra and foreground blades.
            if i==1:ball(dot-up*.151,(.931,.919,.695),pick(greens[3:6]),7 if close else 5,5 if close else 3)
            n=44 if close else 21
            for k in range(n):
                ph=u(0,tau);cz=u(-1.,1.);q=sqrt(1-cz*cz)
                r=Vector((q*cos(ph),q*sin(ph),cz*.786))
                g=Vector((1,0,0)) if abs(r.z)>.763 else Vector((-r.y,r.x,0)).normalized()
                lightish=cz>.13 or rng.random()<.22
                base=dot+r*u(.687,1.272)
                hue=pick(greens if lightish else greens[3:6])
                if close:
                    T=r.cross(g).normalized()
                    phase=u(-.477,.477)
                    for d in [-1,0,1]:
                        axis=g*(.66*d)+T*phase+r*.81
                        across=(T*.83+g*(.529-.168*d))*u(.06,.171)
                        tip=axis*u(.234,.411)
                        poly([base,base+.45*tip-across,base+tip-.095*up,base+.55*tip+across],hue)
                else:
                    m=base+r*u(.18,.39)+up*.17
                    poly([base-.286*g,m-.143*g,m+.269*g,base+.204*g],hue)
    foot=Vector((0,0,-.086));knob=Vector((.31,-.123,2.817))
    span(foot,knob,.442,.264)
    for k in range(N):
        t=k*tau/N
        span(foot+Vector((cos(t),sin(t),.012)),foot+up*.637,.085,.266)
        a=knob+up*u(-.726,.39)
        start=Vector((cos(t),sin(t),u(.452,.871)))
        q=a+start*u(.89,1.67)
        span(a,q,.199,.132)
        end=q+start*u(.57,1.437)+up*u(.22,.84)
        span(q,end,.132,.077)
        for j in range(3):
            phi=t+u(-1.592,1.539)
            end0=q.lerp(end,u(.475,1.))
            end1=end0+Vector((cos(phi),sin(phi),u(.244,.814)))*u(.865,1.79)
            span(end0,end1,.072,.047)
            for i in range(3):
                twig(end1,phi+u(-1.701,1.639),u(.61,1.327))
    for j in range(11):
        t=j*2.4
        A=knob+Vector((cos(t),sin(t),u(2.673,3.239)))
        span(knob,A,.123,.041)
        twig(A,t,u(.295,1.832))
    return flush()
def oak(x,y,h,close=False,illuminate=False):
    key=(grove_rng.randrange(4 if close else 3),close)
    if key in trees:ob=obj('Standing oak',trees[key],(0,0,0))
    else:
        ob=oak_pattern(*key)
        trees[key]=ob.data
    ob.name='Oak • '+str(round(x))+' / '+str(round(y))
    ob.rotation_euler.z=grove_rng.random()*tau
    s0=h/8.382
    ob.location=(x,y,0)
    ob.scale=(s0*grove_rng.uniform(.88,1.08),s0,s0*grove_rng.uniform(.88,1.109))
    if illuminate:light('Grazing • oak',(x+1.63,y-1.18,.45),'#ffd277',486,.66,(x,y,h*.6),86)
def gardens():
    for x,y in [(-104,-23),(-102,-9),(-109,6),(-93,11),(-89,31),(-103,42),(-82,46),(-76,58),
                (-70,69),(-72,77),(-65,81),(104,-13),(107,-6),(114,-17),(122,-7),(104,50),(81,81),(107,76),(118,66)]:
        oak(x,y,grove_rng.uniform(7.35,11.298),True,True)
    for i in [-154,-142,-134]:
        for y in range(-44,52,13):
            oak(i+grove_rng.uniform(-2,2),y+grove_rng.uniform(-1.9,1.9),grove_rng.uniform(8.31,13.487),False,i==-134 and y%2==0)
    for x in [-511,-467,-441,-369,-281,-252,-233,-211,-191,-168,179,196,224,261,304,312,328,338,364,415,498,515,533,551,595,645,667]:
        y=margin(x)+8.3
        oak(x,y,grove_rng.uniform(6.71,11.99))
    for y in [115,205,247,311,392]:
        for x in [-389,-317,-308,-289,-242,-214,-183,-134,-108,-57,-9,12,22,43,65,92,122,160,219,275,314,381,414,513]:
            if 17<x<120 and y==115:continue
            if grove_rng.random()<.82:oak(x,y,grove_rng.uniform(6.9,11.03))
    for x in [-322,-235,-167,-121,-78,-42,-10,8,22,57,78,96,149,161,172,179,250,261,294,332,355,385,408,463,537,565,653,775]:
        y=margin(x,southpoints)-15
        if not 259<x<342:oak(x,y,grove_rng.uniform(6.11,12.412))
    # Palm colonnade around the atrium and on the Plaza.
    for x,y in [(-63.1,80.9),(-56.2,85.3),(-53.6,84.12),(-21.71,88.1),(-13.79,85),(12.1,82.1),(22.76,83.2),
                (104.7,-24.28),(125.04,-23.6),(131.1,-22.93),
                (-108,-29.72),(-103.3,-31.4),(-112.71,-34.25)]:
        palm(x,y,grove_rng.uniform(6.113,9.448),grove_rng.uniform(2.237,3.641),False,True)
    for x in range(14,113,7):
        palm(x,109.68,7.81+.84*sin(x),3.483,False,x%2==0)
    for x in range(-655,775,19):
        if not -131<=x<=151:palm(x,margin(x)+4.81,grove_rng.uniform(5.9,8.347),3.1,False,False)
        if not 178<=x<=225:palm(x,margin(x,southpoints)-4.64,grove_rng.uniform(6.21,9.41),3.26,False,False)
    for x in [-256,-184,-146,129,173,263,285,357]:
        for y in range(60,186,19):palm(x,y,8.31,3.02,False,False)
gardens()
