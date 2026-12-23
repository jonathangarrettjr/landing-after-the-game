"""Final stage hardware for the editable scene and the wide performance cameras.
Keep the miniature positions in millimetres until the final Blender transformation.
The two boards share one detailed mesh. None of the actor rigs or camera moves change.
"""

def seat_lighting(scene):
    """Finish the mounting surfaces for inspection from any angle in the editable edition.
    Work in local stage coordinates, before the offset toward the river. No new objects,
    mesh links or topology changes. The camera master stays untouched on disk.
    """
    import numpy as np
    def close(a,b):return np.abs(a-b)<.00002

    def mesh(prefix,n):
        ob,=[o for o in scene.objects if o.name.startswith(prefix)]
        me=ob.data
        assert ob.type=='MESH' and me.users==1 and not me.shape_keys
        assert len(me.vertices)==n and len(ob.modifiers)==0
        p=np.empty((n,3),'f')
        me.vertices.foreach_get('co',p.ravel())
        return ob,p

    def commit(ob,p,n,note):
        me=ob.data
        prev=np.empty_like(p)
        me.vertices.foreach_get('co',prev.ravel())
        assert np.any(p!=prev,axis=1).sum()==n
        me.vertices.foreach_set('co',p.ravel())
        me.update()
        ob['Lighting mounts']=note

    # The two pairs of floor cans were 14 mm clear of the deck.
    # Make the fixed side of the amber can shallow where the drum riser
    # meets it. Keep the outside radius and the visible edge of the lens.
    ob,p=mesh('Backline  |  Riser textile',4304)
    x,y,z=p.T
    for u in (-1.982,-3.786,1.982,3.786):
        mask=(abs(x-u)<.102)&(abs(y+15.883)<.102)&(z>=1.163)&(z<1.312)
        foot=mask&close(z,1.164)
        assert mask.sum()==52 and foot.sum()==12
        z[foot]=1.14975
        if u==-1.982:
            flat=mask&(x>u)
            assert flat.sum()==26
            x[flat]=u+(x[flat]-u)*.224
            assert np.all(x[mask]<-1.959)
    commit(ob,p,68,'Four wash lights seated on the deck. Shallow back on the amber light at the drum riser.')

    ob,p=mesh('Sleiman  /  04   Pars',3248)
    x,y,z=p.T
    # Black stems run through the lower part of each angled can.
    post=(abs(abs(x)-4.4)<.03)&(abs(y+16.23)<.03)
    lo=post&close(z,1.39)
    hi=post&close(z,1.615)
    assert lo.sum()==hi.sum()==16
    z[lo]=1.14975
    z[hi]=1.423
    # The six housings on the rear bar pass just over the lower chord.
    rear=close(y,-16.89)&(close(z,5.61)|close(z,5.77))
    assert rear.sum()==24
    y[rear]=-17.025
    commit(ob,p,56,'Two angled uplights on posts. Six moving head bases engage the underside of the rear truss.')

    # Move the edge of the dark apron rail up to the backs of the strips.
    # No change to the front faces of the lights, their aim or their controls.
    ob,p=mesh('Sleiman  /  01   Rolling deck',6392)
    x,y,z=p.T
    edge=close(abs(x),7.5)&close(y,-10.4725)&(close(z,.935)|close(z,1.145))
    assert edge.sum()==4
    y[edge]=-10.4655
    commit(ob,p,4,'Apron rail meets the backs of all eighty light panels.')



def board_frame(role):
    import numpy as np, math
    a,x,y={'guitar':(-.19,-2660.,-12560.),'bass':(.21,2530.,-12680.)}[role]
    c=math.cos(a);s=math.sin(a)
    return np.array([x,y,1150.]),np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]]),a

def ground_kit(o,role):
    """Extend the leads into the side patch rails. Seat the six tripod tips
    and the board bottoms. Keep the played instrument and its fingers intact.
    """
    import numpy as np
    origin,axes,angle=board_frame(role)
    n,box,wire={'guitar':(10634,4528,10532),'bass':(10390,4284,10288)}[role]
    assert o.type=='MESH' and len(o.data.vertices)==n and o.data.users==1
    assert not o.data.shape_keys and not o.modifiers
    prior=np.empty((n,3),'f')
    o.data.vertices.foreach_get('co',prior.ravel())
    xyz=(prior.astype(float)*1000.-origin)@axes.T
    touched=np.zeros(n,bool)
    def check(a,b):assert np.max(np.abs(a-b))<.01,(a,b)
    def write(ix,new):
        assert np.isfinite(new).all() and not np.any(touched[ix])
        touched[ix]=True
        xyz[ix]=new
    cover=np.arange(box,box+8)
    check(xyz[cover].min(0),[-295,363,1.5])
    check(xyz[cover].max(0),[295,607,74.5])
    # Perimeter and inset pad under the case.
    slab=xyz[cover].copy()
    slab[slab[:,2]<5,2]=0.
    write(cover,slab)

    # Reuse the lathe rings. The chrome switch becomes a plunger and
    # the large pilot globe a lens in the centre of a nickel bezel.
    def lathe(start,x,y,z,scale,levels):
        v=np.arange(start,start+34)
        r=xyz[v].copy()
        check(r.mean(0),[x,y,z])
        check(np.array([r[:,2].min(),r[:,2].max()]),[z-scale[2],z+scale[2]])
        d=r[:,:2]-[x,y];rad=np.linalg.norm(d,axis=1)
        level=np.rint(np.arccos(np.clip((z-r[:,2])/scale[2],-1.,1.))*5/np.pi).astype(int)
        assert np.array_equal(np.bincount(level),[1,8,8,8,8,1]),np.bincount(level)
        widths,heights=np.asarray(levels)[level].T
        r[:,:2]=[x,y]+d*(widths/np.maximum(.001,rad))[:,None]
        r[:,2]=heights
        write(v,r)
    for j in range(4):
        base=box+8+76*j
        x=-190+127*j
        ids=np.arange(base,base+8)
        check(xyz[ids].mean(0),[x,470,92])
        p=xyz[ids].copy()
        p[:,:2]=[x,470]+(p[:,:2]-[x,470])*[.947,.966]
        p[:,2]=np.where(p[:,2]>92,122.1,75.2)
        write(ids,p)
        lathe(base+8,x,425,128,[14]*3,[(0,122),(5,122.2),(5,135.2),(10.5,136),(10.5,141.1),(0,142.2)])
        lathe(base+42,x,520,129,[9]*3,[(0,122),(3.8,124),(4.2,126),(4.,128.8),(2.7,130.8),(0,131.4)])
    # The mic stand's rubber ferrules used to end at z = 9 mm.
    y0=531 if role=='guitar'else 483
    for j in range(3):
        w=j*2*np.pi/3
        x=-972+265*np.cos(w)
        y=y0+265*np.sin(w)
        lathe(box+344+50*j,x,y,25,[25,25,16],
               [(0,0),(15.,0),(24.1,18),(23.,29.7),(15.,37.5),(0,41.)])

    # Preserve all topology including the conductor coming down from the instrument.
    def route(start,radius,stations):
        ids=np.arange(start,start+70).reshape(5,2,7)
        v=xyz[ids[0,0]].mean(0)
        stations=np.asarray(stations,float)
        check(v,stations[0])
        d=np.diff(stations,axis=0)
        d=d/np.linalg.norm(d,axis=1)[:,None]
        tangent=np.vstack((d[0],d[:-1]+d[1:],d[-1]))
        tangent/=np.linalg.norm(tangent,axis=1)[:,None]
        X=np.cross(tangent,[0.,0.,1.])
        X/=np.linalg.norm(X,axis=1)[:,None]
        Y=np.cross(tangent,X)
        a=2*np.pi*np.arange(7)/7.
        ring=stations[:,None,:]+radius*(X[:,None,:]*np.cos(a)[None,:,None]+Y[:,None,:]*np.sin(a)[None,:,None])
        ring[0]=xyz[ids[0,0]]
        write(ids[:,0],ring[:-1]);write(ids[:,1],ring[1:])
    route(box-70,6.,[[345,30,280],[347,48,159],[352,69,77],[360,97,29],[368,127,10],[374,160,6.2]])
    route(wire,4.,[[-947,y0+27,134],[-925,y0+75,65],[-890,y0+120,23],
                   [-859,662-(531-y0)*.48,10],[-824,680-(531-y0)*.113,4.6],[-793,684,4.12]])
    out=prior.copy()
    out[touched]=.001*(xyz[touched]@axes+origin)
    assert touched.sum()==554 and not np.any(out[~touched]!=prior[~touched])
    o.data.vertices.foreach_set('co',out.ravel())
    o.data.update()
    o['Audio fittings']='Mic and instrument to floor box. Tripod feet and pedalboard seated.'
    o['Floor vertices']=int(np.any(out!=prior,axis=1).sum())
    print('Rig fitted',role,o['Floor vertices'],flush=True)

def effects_mesh(first):
    """Four compact stompboxes on each rail. Build one mesh in local floor space.
    Use the actual lacquer, aluminium, grille and nickel of the backline.
    """
    import bpy, numpy as np
    import math
    from math import cos,sin,tau,pi
    mats=list(first.data.materials)
    def slot(k):
        ix,=[i for i,m in enumerate(mats)if m.name.endswith(k)]
        return ix
    nickel,rail,matte,black,white,brass=[slot(k) for k in
        ('Chromed steel','Aluminium','Cables and grille','Midnight paint','Ivory','Brass')]
    colors=[brass,slot('Surf lacquer'),slot('Crimson lacquer'),rail]
    verts=[];faces=[];sides=[];rounds=[];parts={}
    def face(ix,m,s=False):
        faces.append(tuple(ix));sides.append(m);rounds.append(s)
    def skin(rings,m,soft=False):
        n=len(rings[0])
        f=len(verts)
        for i,ring in enumerate(rings):
            assert len(ring)==n
            a=len(verts);verts.extend(ring)
            if i==0:face(range(a+n-1,a-1,-1),m)
            else:
                for j in range(n):
                    q=a+(j+1)%n
                    face([a-n+j,q-n,q,a+j],m,soft)
        face(range(a,a+n),m)
    def drum(point,levels,mat,n=16,axis='z',angle=0.,soft=True):
        x,y,z=point
        def circle(h,r):
            pts=[]
            for i in range(n):
                a=angle+i*tau/n
                u,v=r*cos(a),r*sin(a)
                if axis=='z':pts.append((x+u,y+v,z+h))
                elif axis=='x':pts.append((x+h,y+u,z+v))
                elif axis=='y':pts.append((x+v,y+h,z+u))
                else:raise ValueError(axis)
            return pts
        skin([circle(h,r)for h,r in levels],mat,soft)
    def panel(x,y,z,w,d,h,r,m,bevel=.0,n=3,a=0.):
        def ring(height,shrink):
            v=[]
            rr=max(.05,r-shrink)
            for j in range(4):
                px=(w*.5-r)*(1 if j in(0,3)else -1)
                py=(d*.5-r)*(1 if j<2 else -1)
                for k in range(n+1):
                    t=(j+k/n)*pi*.5
                    u,vv=px+rr*cos(t),py+rr*sin(t)
                    v.append((x+u*cos(a)-vv*sin(a),y+u*sin(a)+vv*cos(a),height))
            return v
        rings=[ring(z,0.)]
        if bevel:rings.append(ring(z+h-bevel,0.))
        rings.append(ring(z+h,bevel))
        skin(rings,m)
    def line(a,b,w,z,h,m):
        x,y=a
        u,v=b
        panel((x+u)/2,(y+v)/2,z,math.hypot(u-x,v-y)+.1,w,h,w*.35,m,n=1,a=math.atan2(v-y,u-x))
    def patch(path,rad):
        v=np.asarray(path)
        rings=[]
        for j,p in enumerate(v):
            tangent=v[min(j+1,len(v)-1)]-v[max(j-1,0)]
            tangent/=np.linalg.norm(tangent)
            u=np.cross(tangent,[0.,1.,0.]);u/=np.linalg.norm(u)
            w=np.cross(tangent,u)
            rings.append([p+rad*(u*cos(k*tau/9)+w*sin(k*tau/9)) for k in range(9)])
        skin(rings,matte,True)
    def nut(x,y,z,r):
        drum((x,y,z),[(0,r),(.74,r),(.98,r*.88)],rail,8,soft=False)
        line((x-.5*r,y-.3*r),(x+.5*r,y+.3*r),.65,z+.9,.24,matte)
    # Rubber bumpers, corner protectors and a narrow extruded channel.
    a0=len(verts)
    for y in [368,602]:
        panel(0,y,8,594,15,5,1.5,rail,.45)
        panel(0,y,63.5,594,15,6,1.5,rail,.6)
        panel(0,y,72,584,11,6,2,black,1.)
        for x in [-267,-130,0,130,267]:nut(x,y,77.8,2.93)
        for x in [-281,281]:
            panel(x,y,1,34,16,72,3,black,1.3)
            panel(x,y,52,36,18,10,3,rail,.7)
    # The side plates are the on-stage signal breakouts. The smaller
    # connectors carry the mic and jack leads. The returns are heavier.
    for side in [-1,1]:
        panel(side*292,485,2,14,227,75,2,black,1.)
        def side_body(y,steps,m,n=14):
            position=[(x*side,r)for x,r in steps]
            drum((0,y,36.2),position[::side],m,n,axis='x',soft=n>8)
        for y in [394,444,524.5,570]:
            side_body(y,[(297,14),(300,14),(301.5,12)],rail,8)
            side_body(y,[(301,11.82),(303,11.82)],matte)
            # Strain relief on the fitted jack and the microphone lead.
            if (side,y) in [(1,394),(-1,570)]:
                side_body(y,[(302,10.4),(305,10.4),(306.3,9.1),(315.2,9.1),(316,8.6)],nickel)
                side_body(y,[(315.7,8.5),(319,8.5),(332,7.5 if side>0 else 6.4)],matte)
                for k in range(3):
                    side_body(y,[(319+3*k,8.55-.28*k),(320.25+3*k,8.55-.28*k)],matte)
            else:
                side_body(y,[(302.8,12),(307,12),(308,11)],black)
        for y in [402,574]:nut(side*292,y,76.8,2.74)
    for x in [-264,264]:
        panel(x,484,74.2,16,192,2,3,matte,.8)
        for y in range(405,562,19):panel(x,y,76.07,12,7,.45,.9,black)
    parts['Case, jacks and strain relief']=(a0,len(verts))

    # A knurled wheel, a contrasting line on top and an arc of index marks.
    def knob(x,y,z,a,k):
        drum((x,y,z),[(0,10.6),(1.17,10.6)],rail,18)
        drum((x,y,z),[(.55,8.66),(2.6,9.5),(13.3,9.5),(14.3,8.25)],matte,20)
        for j in range(12):
            u=j*tau/12.
            panel(x+9.3*cos(u),y+9.3*sin(u),3.,1.2,1.3,9.2,.3,black,n=1,a=u)
        top=rail if k in (1,3) else black
        drum((x,y,z),[(14.16,7.9),(14.85,7.9),(15.2,7.3)],top)
        line((x+1.5*cos(a),y+1.5*sin(a)),(x+7.28*cos(a),y+7.28*sin(a)),1.34,z+15.11,.49,matte if top==rail else white)
        for j in range(7):
            u=pi*.5+(-3+j)*.75
            xx=x+12.48*cos(u);yy=y+12.48*sin(u)
            w=1.29 if j==3 else .78
            drum((xx,yy,z),[(-.16,w),(.35,w)],white if k!=3 else matte,6,soft=False)

    for j,col in enumerate(colors):
        start=len(verts)
        x=-190+j*127
        # Rounded metal enclosure. The original core, switch and LED
        # keep their original materials and remain separately selectable.
        panel(x,470,73.98,100,146,6,4,matte,1.)
        panel(x,470,79.64,99,145,5,4,col,.84)
        panel(x,470,84.51,99,145,1.39,4,matte,.27)
        panel(x,470,85.52,99,145,37.94,4,col,1.9)
        panel(x,470,123,96.2,142.2,1.48,3.7,col,.72)
        # Switch, sealing washer, nut and illuminated lens.
        drum((x,425,124),[(0,14.6),(1.6,14.6),(2.,13.8)],matte,20)
        drum((x,425,125),[(.8,12.2),(4,12.2),(4.6,11.7)],nickel,6,angle=.094,soft=False)
        drum((x,425,129),[(0,8.1),(2.5,8.1),(3.5,6.6)],black)
        drum((x,520,124),[(.2,7.63),(2.4,7.63),(3.7,6.25)],nickel,20)
        for t in [-1,1]:
            for yy in [407,532]:nut(x+40*t,yy,124.3,2.93)
        m=white if j in [1,2] else black
        line((x-36,451),(x+36,451),1.6,124.13,.89,m)
        for k in range(4):
            yy=428+(k-1.5)*4
            for side in [-1,1]:
                line((x+side*22,yy),(x+side*(29+2*(3-abs(k-1))),yy),1.28,124.22,.76,m)
        panel(x,482,124.27,90,44,.8,4,black if j!=3 else rail,.32)
        angles=[(2.6,1.23,.36),(1.79,2.42),(.52,1.81,2.34),(2.18,.81)][j]
        for dx,a in zip(np.linspace(-29,29,3) if len(angles)==3 else [-21,21],angles):
            knob(x+dx,483,124.99,a,j)
        # Short enamel stripe at either side of the pilot light.
        for si in (-1,1):
            line((x+si*12,520),(x+si*33,520),1.19,124.2,.76,m)
        # Cable exits along the sides into the next enclosure
        for t in [-1,1]:
            drum((x+t*51,491,102),[(-3.7,7.5),(3.7,7.5)],rail,6,'x',.16,False)
            drum((x+t*55,491,102),[(-2.7,6.3),(2.7,6.3)],matte,10,'x')
        parts[['Drive','Delay','Compressor','Tuner'][j]]=(start,len(verts))
    start=len(verts)
    for j in range(3):
        cx=-190+j*127+63.5
        patch([(cx-8*cos(t),491.+5.6*sin(t),102.+4.9*sin(t)) for t in np.linspace(0.,pi,10)],3.62)
    for x0,x1 in [(-190-55,-277),(191+55,277)]:
        d=x1-x0
        patch([(x0+d*t,491+47*t**2,102.-27.96*t**2) for t in np.linspace(0,1,10)],3.61)
        drum((x1,538,74.3),[(-1,8),(2.4,8),(4.3,6.85)],matte,12)
    parts['Short patch leads']=(start,len(verts))
    # Continue from the hanging portions. These two leads follow the same
    # run to ground on the guitar and the bass. They end inside the flexible
    # boots of the two plugs. Keep the cable round through each bend.
    start=len(verts)
    def sweep(rows,radius):
        samples=[]
        for row in rows:
            a,b,c,d=np.array(row,float)
            for t in np.arange(21)/21.:
                samples.append(a*(1-t)**3+3*b*t*(1-t)**2+3*c*t*t*(1-t)+d*t**3)
        samples.append(d)
        rings=[]
        for j,p in enumerate(samples):
            t=samples[min(j+1,len(samples)-1)]-samples[max(0,j-1)]
            t/=np.linalg.norm(t)
            u=np.cross(t,[0.,0.,1.]);u/=np.linalg.norm(u)
            v=np.cross(t,u)
            rings.append([p+radius*(u*cos(k*tau/12)+v*sin(k*tau/12))for k in range(12)])
        skin(rings,matte,True)
    sweep([[(373.5,157.6,6.23),(380,194,6.21),(393,242,6.22),(393,291,6.26)],
           [(393,291,6.26),(393,344,6.28),(391,394,36.2),(345,394,36.2)],
           [(345,394,36.2),(337,394,36.2),(331,394,36.2),(322,394,36.2)]],6.)
    sweep([[(-795.1,683.7,4.23),(-740,691.,4.1),(-665,654,4.08),(-552,623,4.15)],
           [(-552,623,4.15),(-445,593.7,4.23),(-424,570,36.2),(-354,570,36.2)],
           [(-354,570,36.2),(-344,570,36.2),(-337,570,36.2),(-322,570,36.2)]],4.)
    parts['Leads to the patch rail']=(start,len(verts))
    m=bpy.data.meshes.new('Backline   /   Effects and signal rail')
    m.from_pydata([tuple(.001*np.array(v))for v in verts],[],faces)
    for mat in mats:m.materials.append(mat)
    m.polygons.foreach_set('material_index',np.asarray(sides,'i'))
    m.polygons.foreach_set('use_smooth',np.asarray(rounds,'?'))
    assert not m.validate(verbose=False)
    m.update()
    m['Nominal width mm']=590
    m['Unit count']=4
    print('Effects rail',len(m.vertices),'points',len(m.polygons),'faces',flush=True)
    return m,parts


def returns_to_deck(scene):
    """A paired floor run from each cabinet to two jacks. Keep the 18 spans per cable,
    fan out just after the strain relief, and skirt the coils behind the performers.
    """
    import numpy as np
    ob,=[o for o in scene.objects if o.name.startswith('Stage dressing  |  Amp cabinets')]
    m=ob.data
    assert len(m.vertices)==39640 and m.users==1 and not ob.modifiers and not m.shape_keys
    xyz=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('co',xyz.ravel())
    changed=np.zeros(len(xyz),bool)
    source=xyz.copy()
    for j,(role,amp) in enumerate([('guitar',-3080.),('bass',2980.)]):
        centre,axes,angle=board_frame(role)
        ids=np.arange(3*18*14).reshape(3,18,2,7)+7320+j*9420
        def here(coords):return (coords-centre)@axes.T
        start=here(1000.*xyz[ids].astype(float)).mean(3)
        last=start[0,-1,1]
        assert np.linalg.norm(start[0,0,0]-here([amp+411.,-15175.,2871.]))<.01
        # Continue the amp cable to the panel. A larger last ring receives two feeds.
        # Housing entrance and the junction stay outside the two speaker cabinets.
        z=np.vstack([start[0,0,0],start[0,:,1]])
        z[0]=here([amp+411.,-15201.,2871.])
        # Leave the head in a shallow loop above the metal speaker corners.
        z[1:6]=here(np.array([[amp+434.,-15104.,2820.],[amp+477.,-15068.,2727.],
            [amp+525.,-15052.,2601.],[amp+564.,-15041.,2461.],[amp+583.,-15032.,2322.]]))
        z[-1,2]=14.
        # A 9 mm heptagonal jacket has its lowest vertex 8.774 mm below centre.
        h=8.78
        if not j:
            pairs=np.array([
            [[740,-2337],[740,-2354]],[[643,-2261],[626,-2304]],
            [[337,-2223],[328,-2269]],[[-41,-2112],[-67,-2154]],
            [[-423,-1910],[-462,-1944]],[[-721,-1647],[-767,-1666]],
            [[-900,-1290],[-956,-1306]],[[-964,-914],[-1020,-917]],
            [[-944,-585],[-1001,-575]],[[-865,-291],[-929,-271]],
            [[-790,-70],[-856,-37]],[[-712,100],[-784,146]],
            [[-633,228],[-705,292]],[[-555,319],[-618,396]],
            [[-487,377],[-535,465]],[[-434,406],[-464,503]],
            [[-385,428],[-404,520]],[[-341,443],[-346,524.5]],
            [[-292,444],[-292,524.5]]],float)
        else:
            pairs=np.array([
            [[645,-2513],[653,-2495]],[[452,-2474],[486,-2437]],
            [[313,-2350],[370,-2322]],[[252,-2122],[312,-2117]],
            [[260,-1820],[318,-1826]],[[316,-1490],[371,-1491]],
            [[365,-1179],[422,-1177]],[[388,-876],[446,-877]],
            [[388,-580],[445,-587]],[[388,-304],[446,-311]],
            [[398,-77],[458,-80]],[[435,100],[493,88]],
            [[473,231],[550,242]],[[477,314],[546,364]],
            [[457,374],[505,448]],[[428,411],[453,498]],
            [[388,435],[401,519]],[[342,444],[346,524.5]],
            [[292,444],[292,524.5]]],float)
        # Both ends meet the moulded junction behind the player.
        spread=np.array([4.2,8.1]) if not j else np.array([-2.5,-8.8])
        pairs[0]=[last[:2]+spread,last[:2]-spread]
        zfloor=np.array([14.,10.4]+[h]*12+[9.6,12.,21.,34.,36.2])
        def bent(rows,width,which):
            assert rows.shape==(19,3)
            v=np.diff(rows,axis=0)
            v/=np.linalg.norm(v,axis=1)[:,None]
            t=np.vstack((v[0],v[:-1]+v[1:],v[-1]))
            t/=np.linalg.norm(t,axis=1)[:,None]
            x=np.cross(t,[0.,0.,1.])
            x/=np.linalg.norm(x,axis=1)[:,None]
            y=np.cross(t,x)
            a=np.arange(7)*np.pi*2/7.
            rings=rows[:,None,:]+np.asarray(width)[:,None,None]*(x[:,None,:]*np.cos(a)[None,:,None]+y[:,None,:]*np.sin(a)[None,:,None])
            rings=.001*(rings@axes+centre)
            xyz[ids[which,:,0]]=rings[:-1]
            xyz[ids[which,:,1]]=rings[1:]
        bent(z,[9.1]+[6.8]*16+[8.,14.],0)
        for side in range(2):
            bent(np.column_stack([pairs[:,side],zfloor]),[9.]*17+[9.8,9.8],1+side)
        changed[ids]=True
    assert np.any(source!=xyz,axis=1).sum()==1512
    m.vertices.foreach_set('co',xyz.ravel())
    # Smooth the jacket, leaving the ends and cabinet hardware unchanged.
    faces=0
    for f in m.polygons:
        if f.loop_total==4 and changed[f.vertices[0]]:
            assert m.materials[f.material_index].name.startswith('Snake')
            f.use_smooth=True
            faces+=1
    assert faces==756,faces
    m.update()
    ob['Cabinet leads']='Two paired floor runs enter the side patch rails.'


def finish_stage(scene):
    """Fit once in an isolated print, a render of the film, or the published file."""
    import bpy
    boards=[('guitar','Electric guitar'),('bass','Bass')]
    main=[scene.objects.get('Band  /  '+label+', strap and patch cable')for _,label in boards]
    if not any(main):return
    assert all(main)
    if all(o.get('Audio fittings')for o in main):
        assert sum(1 for v in scene.objects if v.get('Board copy'))==2
        return
    assert not any(o.get('Audio fittings')for o in main)
    seat_lighting(scene)
    returns_to_deck(scene)
    mesh,parts=effects_mesh(main[0])
    for (role,title),ob in zip(boards,main):
        ground_kit(ob,role)
        p,ax,a=board_frame(role)
        child=bpy.data.objects.new('Backline   /   '+title+'  •  controls and patch bay',mesh)
        ob.users_collection[0].objects.link(child)
        child.parent=ob
        child.location=tuple(p*.001)
        child.rotation_euler.z=a
        child['Board copy']=role
        if role=='guitar':
            for name,(start,end)in parts.items():
                grp=child.vertex_groups.new(name=name)
                grp.add(list(range(start,end)),1.,'REPLACE')
        assert [g.name for g in child.vertex_groups]==list(parts)
    assert mesh.users==2
    bpy.context.view_layer.update()
