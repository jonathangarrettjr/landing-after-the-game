"""Fit a moving leather strap to a coat and two stationary guitar buttons."""
def shoulder_harness(points,polys,bass,W,body,fabric,stick,loft,stud,bead):
    from mathutils.bvhtree import BVHTree
    from mathutils import Matrix,Vector
    origin=Vector(W((0,0,0)))
    rot=Matrix([Vector(W(axis))-origin for axis in [(1,0,0),(0,1,0),(0,0,1)]]).transposed()
    inv=rot.inverted()
    local=[tuple(inv@(Vector(p)-origin)) for p in points]
    tree=BVHTree.FromPolygons(local,polys)
    leather=mat('Guitar / tanned harness','#43231b' if not bass else '#624032',.428)
    edge=mat('Guitar / burnished leather','#241618',.425)
    thread=mat('Guitar / saddle stitch','#c1966a',.526)
    theta=.39 if bass else .28
    def peg(u,v):
        base=-.025 if bass else .035
        return Vector((.095-u*cos(theta)+v*sin(theta),.192,1.008+base+u*sin(theta)+v*cos(theta)))
    A=peg(.253,.122);B=peg(-.185,.038)
    panels=[]
    for j in range(31):
        a=-.228+j*(pi+.39)/30
        row=[]
        for k in (-1,0,1):
            x=(-.129 if not bass else -.117)+k*.0246
            P=Vector(body(x,0,1.339))
            v=(Vector(body(x,.27*cos(a),1.339+.27*sin(a)))-P).normalized()
            p,n,_,distance=tree.ray_cast(P,v,.289)
            if p is None:p=P+.114*v
            row.append(p+.00172*v)
        panels.append(row)
    rows=[(A,Vector((.015,0,0)))]
    for j in range(1,5):
        t=j/5
        mid=panels[0][1]
        p=A.lerp(mid,t)+Vector((-.008,.003,.003))*sin(t*pi)
        rows.append((p,Vector((.015+.009*t,0,0))))
    for p,q,r in panels:
        mid=q*.65+(p+r)*.175
        rows.append((mid,(r-p).normalized()*.0246))
    for a,b in [(-.078,1.271),(-.045,1.231),(.003,1.184),(.071,1.146),(.114,1.116)]:
        xy=Vector(fabric(a,b,-1,.0053))
        rows.append((xy,Vector((.0163,0,.018))))
    for x,y,z,xx in [(.155,-.095,1.102,.014),(.186,-.059,1.084,.009),(.204,-.015,1.077,.005),
                 (.219,.038,1.063,.002),(.239,.098,1.061,.0)]:
        rows.append((Vector(body(x,y,z)),Vector((xx,0,.022))))
    rows.append((B,Vector((0.,0.,.0147))))
    rows=[(p.copy(),d.copy()) for p,d in rows]
    for _ in range(2):
        rows=[rows[0]]+[(p*.57+(rows[i-1][0]+rows[i+1][0])*.215,
                         e*.623+(rows[i-1][1]+rows[i+1][1])*.1885) for i,(p,e) in enumerate(rows[1:-1],1)]+[rows[-1]]
    data=[]
    for i,(p,e) in enumerate(rows):
        direction=rows[min(len(rows)-1,i+1)][0]-rows[max(0,i-1)][0]
        normal=direction.cross(e).normalized()
        data.append([p-e-normal*.00257,p+e-normal*.00257,p+e+normal*.00257,p-e+normal*.00257])
    loft(data,leather,True,False)
    for i,(q,r) in enumerate(zip(data,data[1:])):
        for k in (0,1):
            stick(q[k],r[k],.001111,edge,5)
            stick(q[k+2].lerp(q[3-k],.099),r[k+2].lerp(r[3-k],.099),.00068,thread,4)
    clasp=[]
    for i in (4,7):
        p,q=data[i][2:4]
        a=p.lerp(q,-.105);b=q.lerp(p,-.105)
        clasp.append((a,b));stick(a,b,.00333,stud,8)
    for a,b in zip(*clasp):stick(a,b,.0031,stud,8)
    if record['basis']:
        record['data']['Guitar webbing']='Shoulder draped, both ends fixed to instrument'
