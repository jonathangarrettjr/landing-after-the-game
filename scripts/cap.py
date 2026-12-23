"""Six gores, curved bill, thread and bound eyelets. Head space in mm."""
def ballcap(seed,team,high,rig,H,W,capm,main,trim,accent,white,black,hball,loft,unit,strand):
    n=60 if rig else 36 if high else 24
    # A lightly structured wool cap, with a little more crown at the front.
    crown=[(91,82.8,109.8),(96,83.204,109.96),(106,83.07,110.1),(127,80.589,107.834),
           (141,77.857,104.6),(152,73.75,99.95),(162,69.73,93.75),(172,62.24,83.926),
           (181,51.62,69.74),(187,38.65,55.01),(191.9,23.74,31.),(193.78,3.61,3.79)]
    if not rig:crown=crown[::2]+[crown[-1]]
    if not high:crown=[crown[i] for i in (0,2,3,4,6)]
    crown.insert(1,(94.161,83.02,109.964))
    panel=woven(capm) if not capm.name.startswith('Knit') else capm
    if seed==7801:panel=woven(mat('Fans • road / claret','#991027',.69))
    same=panel.diffuse_color[0]+panel.diffuse_color[1]+panel.diffuse_color[2]
    brim=panel if seed%4 else woven(trim)
    cord=shadeof(panel,'Hat piping',(.732,.716,.732),.685)
    thread=shadeof(panel,'Cotton detail',(1.37,1.339,1.31),.677)
    billcord=shadeof(brim,'Edges',(.588,.588,.592),.61)
    def hood(t,c,push=0.):
        z,x,y=c
        v=max(0.,min(1.,(z-91.)/102.78))
        w=cos(t);u=sin(t)
        pleat=-1.31*(.5+.5*cos(6*t))**17*sin(v*pi)**.73+.496*sin(9.36*t+.17*seed+v*pi)*sin(pi*v)**2
        return (w*(x+pleat+push),u*(y+pleat+push)+1.172, z+(11.31*u-1.92*w*w)*(1-v)**.853)
    # The bill replaces the lower front arc of the crown. It borrows
    # the ACTUAL vertex indices of crown rows zero and one along both
    # lips. Even the cut ends are stitched together. No coplanar layers.
    front=n//4;wing=n//6
    left=front-wing;right=front+wing
    M=2*wing
    def bill(t,along,upper):
        angle=pi/2+t*wing*tau/n
        x0,y0,z0=hood(angle,crown[0])
        x1,y1,z1=hood(angle,crown[1])
        x=x0+(x1-x0)*upper
        y=y0+(y1-y0)*upper
        z=z0+(z1-z0)*upper
        q=t*t
        xend=-73.22*t
        yend=183.64-31.71*q-22.86*q**3-20.32*q**8
        zend=94.54-17.53*q+.732*math.cos(t*2.7)+2.816*upper
        return x+along*(xend-x),y+along*(yend-y),z+along*(zend-z)-.54*math.sin(along*pi)
    V=[W(H(*hood(tau*i/n,c))) for c in crown for i in range(n)]
    faces=[];regions=[]
    def addpoly(f,reg):
        faces.append(f);regions.append(reg)
    for l in range(len(crown)-1):
        for i in range(n):
            if l==0 and left<=i<right:continue
            a=l*n+i;b=l*n+(i+1)%n
            addpoly((a,b,b+n,a+n),0)
    addpoly(tuple(reversed(range(n))),2)
    addpoly(tuple(range(len(V)-n,len(V))),0)
    bottom=list(range(left,right+1))
    upper=[i+n for i in bottom]
    levels=[.0,.039,.31,.621,.852,.976,1.] if rig else [0.,.06,.615,.98,1.] if high else [0.,.481,1.]
    records=[[bottom],[upper]]
    for sign in [0,1]:
        seq=records[sign]
        for t in levels[1:]:
            ids=list(range(len(V),len(V)+M+1))
            V.extend(W(H(*bill(2*i/M-1,t,sign))) for i in range(M+1))
            a=seq[-1];b=ids
            for i in range(M):
                f=(a[i],a[i+1],b[i+1],b[i])
                addpoly(f[::-1] if sign else f,1 if sign else 2)
            seq.append(ids)
    low,high_rows=records
    for a,b,p,q in zip(low,low[1:],high_rows,high_rows[1:]):
        addpoly((a[0],b[0],q[0],p[0]),3)
        addpoly((p[-1],q[-1],b[-1],a[-1]),3)
    a=low[-1];b=high_rows[-1]
    for i in range(M):addpoly((a[i],a[i+1],b[i+1],b[i]),3)
    if record['basis']:
        from collections import Counter
        edges=Counter((i,j) for face in faces for i,j in zip(face,face[1:]+face[:1]))
        assert all(count==1 and edges[j,i]==1 for (i,j),count in edges.items())
        assert len(V)-len(edges)//2+len(faces)==2
        record['data']['Crown seam']='Shared vertices • %d connected spans, closed shell'%M
        record['data']['Cap start']=len(vs)
        record['data']['Cap V']=len(V)
        record['data']['Cap F']=len(faces)
        record['data']['Cap base']=len(ms)
        record['data']['Crown sides']=n
    start=len(ms)
    mesh(V,faces,panel,True)
    if record['basis']:
        slots=[mats.setdefault(m,len(mats)) for m in [panel,brim,billcord,cord]]
        ms[start:]=[slots[t] for t in regions]
        sm[start:]=[t!=3 and len(f)<=4 for t,f in zip(regions,faces)]
    if high:
        hball((0,1.16,194.41),(5.74,5.413,2.73),panel,10,4)
        for k in range(6):
            theta=pi/2+k*pi/3
            strand([hood(theta,c,.73) for c in crown],.871,cord,4)
            if rig:
                strand([hood(theta+.026,c,.86) for c in crown[:-2]],.327,thread,3)
        # A fitted top seam. Its ends disappear into the corners of the bill.
        for b in ([.934,.848,.765] if rig else [.88]):
            strand([bill(2*i/M-1,b,1.057) for i in range(M+1)],.42,cord,3)
        if rig:
            for k in range(6):
                ang=pi/2+(k+.5)*pi/3
                loc=Vector(hood(ang,crown[6],-.44))
                f=Vector((cos(ang),sin(ang),.69)).normalized()
                a=Vector((-sin(ang),cos(ang),0))
                b=f.cross(a)
                strand([loc+u*f for u in (-1.5,.9)],2.38,cord,8)
                strand([loc+u*f for u in (.92,1.16)],1.48,black,8)
    # Direct embroidery. Vary the club initial and thread colour without a
    # sponsor or a patch that floats in front of the curved fabric.
    if team in ('GA','UGA','GEORGIA','G','FL'):
        georgia=team!='FL'
        ink=white if same<1.7 else main
        # Front is viewed from the positive Y side, so type runs from +X.
        paths=[[(13,10),(13,15),(9,19),(0,19),(-9,19),(-14,14),(-14,0),(-14,-14),(-9,-19),(0,-19),(8,-19),(14,-14),(14,0),(9,0),(1,0)]] if georgia else [[(-11,-18),(-11,18),(14,18)],[(-11,2),(6,2)]]
        def point(x,h,d):
            cz=136.26+h*.926
            v=(cz-91.)/102.78
            r=cz-11.32*(1.-v)*1.128
            a,b=next(((a,b) for a,b in zip(crown,crown[1:]) if a[0]<=r<=b[0]),(crown[0],crown[1]))
            f=(r-a[0])/(b[0]-a[0])
            p=[i+(j-i)*f for i,j in zip(a,b)]
            return hood(acos((-x*.861+.111*h if not georgia else -x*.913)/p[1]),p,d)
        for path in paths:
            strand([point(x,h,1.211) for x,h in path],3.166 if high else 3.32,ink,6 if high else 4)
