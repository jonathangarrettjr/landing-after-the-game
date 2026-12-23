"""Leather crossbody case, zip and a single stitched strap with two anchors.
Inputs are at the original figure's tailoring scale. +Y faces the audience."""
def satchel(seed,width,body,fabric,W,stick,loft,bead,stud,M,material,shadeof,rig,points,polys):
    if not record['basis'] and 'case' not in record:return
    record['case']=True
    d=1 if seed%2==0 else -1
    base=M('291E1D') if seed%3==0 else M('131420')
    bodymat=material('Bags / oxblood','#50261E',.403) if seed%3==0 else material('Bags / ink','#211F2B',.391)
    thread=material('Bags / wax stitch','#897160',.528)
    cable=shadeof(bodymat,'Fold',(.57,.57,.57),.489)
    buckle=material('Bags / aged brass','#C29B63',.297,.813)
    # A rounded trapezoid case, set around the hip on the outward-facing plane.
    ang=-d*.493
    C,S=cos(ang),sin(ang)
    def bag(x,y,z):
        return Vector(body(.131*d*width+C*x-S*y,.143+S*x+C*y,.946+z))
    n=32 if rig else 16
    def contour(rx,ry,z):
        def fn(v):return math.copysign(abs(v)**.514,v)
        return [bag(rx*fn(cos(i*tau/n)),ry*fn(sin(i*tau/n)),z) for i in range(n)]
    rows=[(.072,.025,-.068),(.083,.036,-.065),(.089,.041,-.057),(.094,.043,.025),(.095,.04,.049),(.09,.033,.061),(.086,.032,.062)]
    loft([contour(*a) for a in rows],bodymat)
    def pipe(points,r,mat,sides=4):
        for p,q in zip(points,points[1:]):stick(p,q,r,mat,sides)
    for k in (1,-2):
        x,y,z=rows[k];row=contour(x,y,z)
        pipe(row+row[:1],.00163,cable,5)
    # Raised teeth, slider and pull. No independent decal in world space.
    line=[bag(i*.01,.0011,.06226+.0005*cos(i*.89)) for i in range(-8,9)]
    pipe(line,.00221,base)
    pipe([bag(i*.01,0,.064) for i in range(-8,9)],.00088,buckle)
    bead(bag(.052*d,.001,.065),(.0068,.0043,.0025),stud,8,4,ang)
    pipe([bag(d*u,v,w) for u,v,w in [(.052,.001,.066),(.068,.008,.073),(.082,.031,.063),(.089,.032,.044)]],.0022,buckle,6)
    if rig:
        for top in (-.051,.029):
            pipe([bag(i*.00908,.043-.011*(i/9)**6,top) for i in range(-9,10)],.00079,thread)
        for k in range(49):
            x=-.077+k*.00315
            stick(bag(x,-.002,.06426),bag(x,.002,.06426),.00052,stud,4)
        for k in (-1,1):
            bead(bag(k*.074,.036,.04),(.0037,.0031,.0038),buckle,8,4,ang)
        # Small raised leather label with a metal lozenge.
        loft([[bag(x,y,z) for x,y in [(-.023,.0412),(.023,.0412),(.023,.0446),(-.023,.0446)]] for z in (-.019,.005)],cable)
        bead(bag(0,.045,-.006),(.012,.002,.0061),buckle,10,4,ang)
    front=bag(-d*.078,-.013,.039)
    back=bag(d*.085,-.004,.039)
    axis=Vector([C,S,0])
    # Sweep continuously from front tab around the shoulder and across the back.
    # Explicit lateral axes prevent high curvature at the neck from flipping.
    samples=[]
    def push(point,across):
        samples.append((Vector(point),Vector(across).normalized()))
    push(front,axis);push(bag(-d*.076,-.014,.063),axis)
    push(bag(-d*.074,-.013,.076),axis)
    # Fit against the final relaxed jersey, both webbing edges as well as
    # the central line. Roll the strap over the sloping, posed shoulder.
    from mathutils.bvhtree import BVHTree
    from mathutils import Matrix
    origin=Vector(W((0.,0.,0.)))
    inv=Matrix([Vector(W(axis))-origin for axis in [(1,0,0),(0,1,0),(0,0,1)]]).transposed().inverted()
    tree=BVHTree.FromPolygons([inv@(Vector(p)-origin) for p in points],polys)
    for k in [1.042,1.072,1.101,1.14,1.18,1.212,1.244,1.278,1.301,1.326]:
        x=(.047-(k-1.042)*.439)*d
        def edge(j):return Vector(fabric(x+j,k+.414*d*j,1,.0046))
        push(edge(0),edge(.012)-edge(-.012))
    for i in range(29):
        t=i/28
        a=t*pi
        x=((- .086 - .026*sin(a)) if t<=.5 else (-.054-.058*sin(a)))*d
        def row(j):
            P=Vector(body(x+j,0,1.344))
            v=(Vector(body(x+j,.21*cos(a),1.344+.21*sin(a)))-P).normalized()
            loc,normal,idx,z=tree.ray_cast(P,v,.281)
            if loc is None:loc=P+v*.108
            return loc+v*.00218
        l,mid,r=row(-.012),row(0),row(.012)
        push(mid*.68+(l+r)*.16,r-l)
    for k in [1.316,1.301,1.273,1.244,1.216,1.185,1.154,1.125,1.096,1.07,1.047,1.028]:
        x=(-.127+.695*(1.439-k))*d
        def edge(j):return Vector(fabric(x+j,k+.64*d*j,-1,.0054))
        push(edge(0),edge(.011)-edge(-.011))
    for i,(x,y,z) in enumerate([(.175,-.075,1.022),(.187,-.057,1.018),(.202,-.031,1.012),(.207,.002,1.007),(.208,.026,1.004),(.211,.051,1.002)]):
        push(body(d*x*width,y,z),(.39-.135*i,.007,d))
    push(bag(d*.086,-.027,.05),(-.735,.34*d,.663*d))
    push(back,-axis)
    # Tangent-constrained cross sections, rounded edges and two lines of topstitch.
    for _ in range(2):
        smoothed=list(samples)
        for i in range(10,45):
            p1,a1=samples[i-1];p2,a2=samples[i];p3,a3=samples[i+1]
            smoothed[i]=(p2*.752+(p1+p3)*.124,(a2*.6+(a1+a3)*.2).normalized())
        samples=smoothed
    loops=[];stitch=[[],[]]
    for i,(p,a) in enumerate(samples):
        u=(samples[min(len(samples)-1,i+1)][0]-samples[max(i-1,0)][0]).normalized()
        across=(a-u*a.dot(u)).normalized()
        normal=u.cross(across).normalized()
        section=[(-.012,-.0011),(-.0108,-.0017),(.0108,-.0017),(.012,-.0011),(.012,.0011),(.0108,.0017),(-.0108,.0017),(-.012,.0011)]
        loops.append([p+across*x+normal*y for x,y in section])
        for j in range(2):stitch[j].append(p+across*(j*2-1)*.0091+normal*.00166)
    loft(loops,base)
    for line in stitch:pipe(line,.00042,thread,3)
    for j in (10,11):
        a,b=stitch[0][j],stitch[1][j]
        pipe([a.lerp(b,-.253),a.lerp(b,1.253)],.00221,buckle,7)
    for j in (-.253,1.253):
        stick(stitch[0][10].lerp(stitch[1][10],j),stitch[0][11].lerp(stitch[1][11],j),.00242,buckle,7)
    for k in (front,back):
        bead(k,(.007,.007,.006),buckle,9,4)
