# Reusable vehicle bodies. Distances from Alignment and wheel centre height in metres.
tread=mat('Utility • tyre','#0e1116',.46,.09)
visor=mat('Utility • smoked windows','#112335',.118,.751)
bumper=mat('Utility • brightwork','#afa998',.204,.73)
taillens=mat('Utility • red lens','#a70d14',.271,.43,.053)
ledglow=mat('Utility • side indicator','#ffc746',.272,.175,4.7)
body_colors=[mat('Coachwork • '+str(i),h,.234,.57) for i,h in enumerate(['#15243a','#bcc3c1','#e5e5dc','#ac1621','#0e1118','#ac8758','#494953','#164562','#e9ebea','#ad9d83','#19334d','#370f24'])]
car_rng=random.Random(2833)
car_models={}
def coachwork(code,drive=True):
    if (code,drive) in car_models:return car_models[(code,drive)]
    group(('In motion' if drive else 'Parked')+'  |  '+str(code))
    suv=code%3==0
    estate=code%3==1
    m=body_colors[code]
    h=.25 if suv else .073 if estate else 0
    W=.988 if suv else .914
    def skin(defs,material,capped=False):
        # X forward, positive Y is driver's left.
        vals=[];faces=[]
        for i,(z,front,tail,r,b) in enumerate(defs):
            w=W*r
            vals.extend([(front,-w*(1-b),z),(front,w*(1-b),z),(front-.068,w*(1-b*.32),z),
                         (front-b,w,z),(tail+b,w,z),(tail+.052,w*(1-b*.23),z),
                         (tail,w*(1-b),z),(tail,-w*(1-b),z),(tail+.052,-w*(1-b*.23),z),
                         (tail+b,-w,z),(front-b,-w,z),(front-.068,-w*(1-b*.32),z)])
            if i>0:
                k=(i-1)*12
                for j in range(12):
                    f=k+(j+1)%12
                    faces.append((k+j,f,f+12,k+j+12))
        if capped:faces.extend([tuple(range(11,-1,-1)),tuple(range(len(vals)-12,len(vals)))])
        mesh(vals,faces,material,True)
    tail=-2.303 if suv else -2.17
    base=.23 if suv else .159
    skin([(base,2.165,tail+.136,.923,.237),(base+.11,2.323,tail,.979,.264),
          (.544+h*.54,2.292,tail-.044,1.,.245),(.74+h*.677,2.254,tail,.982,.222),
          (.844+h*.84,1.972,tail+.05,.95,.24),(.933+h*.866,1.207,tail+.119,.941,.211)],m,True)
    front=.346
    back=tail+.309 if suv or estate else tail+1.019
    H=1.394+h
    skin([(.922+h*.866,1.19,tail+.18 if estate or suv else tail+.34,.942,.217),
        (H-.046,front+.086,back-.049,.817,.238),(H,front,back,.787,.28)],visor,True)
    skin([(H-.029,front+.074,back-.091,.831,.233),(H+.026,front,back,.791,.24),
          (H+.079,front-.124,back+.124,.715,.266)],m,True)
    for d in (-1,1):
        for j in range(3):
            X=[1.079,-.439,tail+.246 if suv or estate else tail+.458][j]
            Y=[front-.019,-.491,back+.073][j]
            beam((X,d*W*.918,.912+h*.866),(Y,d*W*.803,H-.006),.085,.074,tread if j==1 else m)
        beam((1.055,d*W*.94,.932+h*.862),(-2,d*W*.94,.946+h*.862),.037,.037,bumper)
        if estate or suv:beam((front-.218,d*.524,H+.091),(back+.21,d*.524,H+.091),.051,.056,bumper)
        for x in [-1.418,1.445]:
            rod((x,d*.678,.343),(x,d*(W+.006),.343),.343,tread,16)
            rod((x,d*W,.343),(x,d*(W+.021),.343),.218,bumper,12)
            rod((x,d*(W+.018),.343),(x,d*(W+.031),.343),.148,iron,10)
            rod((x,d*(W+.032),.343),(x,d*(W+.05),.343),.063,bumper,10)
        for x in [.018,-.898]:
            box((x,d*.979*W,.842+h*.738),(.181,.077,.041),bumper)
        ball((.866,d*(W+.063),.987+h*.8),(.129,.151,.088),m)
        box((2.265,d*.562,.668+h*.671),(.095,.419,.155),highway if drive else bumper,d*-.102)
        box((2.23,d*.773,.673+h*.671),(.069,.085,.135),ledglow if drive else taillens)
        box((tail-.03,d*.599,.678+h*.732),(.118,.431,.2),crimsonlight if drive else taillens,d*.119)
        box((tail-.053,d*.689,.65+h*.732),(.113,.241,.027),bumper)
    box((2.311,0,.564+h*.58),(.088,.788,.314),tread)
    for j in range(3):box((2.362,0,.469+h*.572+.071*j),(.017,.733,.022),bumper)
    for X in (tail-.075,2.386):
        box((X,0,.45+h*.42),(.051,.328,.154),painted)
        box((X*1.002,0,.461+h*.42),(.053,.202,.043),green)
    ob=flush()
    data=ob.data
    car_models[(code,drive)]=data
    # The first instance is placed via the same path as subsequent users of this mesh.
    bpy.data.objects.remove(ob,do_unlink=True)
    return data
def place_auto(pos,heading,active=False):
    code=car_rng.choice([0,1,2,2,3,4,4,5,6,6,7,8,8,9,10,11])
    ob=obj('Through traffic' if active else 'On the lot',coachwork(code,active),pos)
    ob.rotation_euler.z=heading
    c=car_rng.uniform(.926,1.024)
    ob.scale=(c,c,c)
    return ob
def baylot(center,az,rows,cols,p=.764,kerb=True,lamps=True):
    group('Paved parking • '+str(center))
    W=8.3*rows+4.6;D=cols*2.79+1.02
    def local(x,y,z):return (center[0]+x*cos(az)-y*sin(az),center[1]+x*sin(az)+y*cos(az),z)
    box(local(0,0,.026),(W,D,.081),roaddeck,az)
    park=[]
    for i in range(rows):
        x=(i-(rows-1)*.5)*8.3
        if i%2:x-=1.31
        else:x+=1.31
        for k in range(cols):
            y=2.79*(k-cols*.5)
            box(local(x,y,.076),(4.65,.096,.014),thermo,az)
            if car_rng.random()<p:park.append((local(x,y+1.351,.076),az+car_rng.choice([0,pi])+car_rng.uniform(-.045,.045)))
        box(local(x+(-1 if i%2 else 1)*2.44,0,.075),(.081,D-.612,.012),thermo,az)
    if kerb:
        for side in (-1,1):
            box(local(0,(D*.5+.127)*side,.132),(W+.5,.258,.226),concrete,az)
    if lamps:
        for i in range(1,rows,4):
            x=(i-rows*.5)*8.3
            for y in range(-int(D*.5)+4,int(D*.5)-2,25):
                p=Vector(local(x,y,.122));T=p+up*8.91
                rod(p,T,.11,iron,9,.078)
                rod(p,p+up,.347,wallstone)
                box(T,(2.43,.41,.216),metal,az)
                box(T-.131*up,(2.264,.408,.058),flood,az)
                light('Lot • flood',T-.273*up,'#ffe5bc',1399,1.62,p,121)
    flush()
    for pp,aa in park:place_auto(pp,aa)
baylot((110.31,24.21),0,2,10,.731)
baylot((195.6,17.69),.38,6,9,.806)
baylot((225.4,69.1),.18,4,7,.527)
baylot((197.9,148.44),0,3,17,.765)
baylot((-296,4.01),0,8,25,.614)
baylot((-398,-20),0,6,36,.683)
baylot((-287,148),0,7,21,.669)
baylot((-73.9,231.3),0,4,4,.71)
baylot((352,-474),0,3,19,.854)
baylot((13,-509),.12,4,11,.812)
baylot((204,-529),-.13,4,17,.786)
baylot((-44,-646),.42,5,17,.604)
for j in range(11):place_auto((102.57,-10.352+2.698*j,.028),pi)


def stream(name,lane,interval,speed,side=1,beams=False):
    # One keyed run, then periodic off-site recirculation.
    path=roads[name]
    count=max(1,round(path.length/interval))
    gap=path.length/count
    bias=car_rng.random()
    for i in range(count):
        ob=place_auto((0,0,0),0,True)
        ob.name=name+' • '+('outbound' if side>0 else 'inbound')
        if beams and i%2==0:
            light0=light('Low beam',(2.38,0,.712),'#d8e8ff',188,.44,(8.362,0,0),39)
            light0.parent=ob
            light0.data.use_custom_distance=True;light0.data.cutoff_distance=14.76
        start=1-((i+bias)*gap+car_rng.uniform(-.27,.27)*gap)/speed*24
        length=path.length/speed*24
        n=ceil(length/19)
        old_angle=None
        for j in range(n+1):
            amount=j/n
            t=path.length*(amount if side>0 else 1-amount)
            p,v=path.point(t,lane,.023,True)
            v*=side
            if name=='Independent':
                k=max(0,1-(abs(p.x-.82)/29)**2)**2
                p.y+=(-1 if lane>0 else 1)*(11.49-abs(lane))*k
                p.z+=.241*min(1,k*3.56)
                v.y-=(-1 if lane>0 else 1)*(11.49-abs(lane))*max(0,1-((p.x-.82)/29)**2)*4*(p.x-.82)*v.x/29**2
            angle=atan2(v.y,v.x)
            if old_angle is not None:angle+=tau*round((old_angle-angle)/tau)
            old_angle=angle
            ob.location=p
            ob.rotation_euler=(0,-atan2(v.z,hypot(v.y,v.x)),angle)
            for prop in ['rotation_euler','location']:
                ob.keyframe_insert(prop,frame=start+length*amount)
        timetrack(ob,None,'LINEAR',True)
for d in (1,-1):
    stream('Main Street through',d*1.807,76.9-d*7.32,13.75-.23*d,d,True)
    stream('Main Street through',d*5.144,98.7,11.748-.64*d,d)
    stream('Acosta',d*13.312,107.3+d*6.27,20.81-.66*d,d)
    stream('Bay',d*4.621,83.3,8.15+d*.56,d)
    stream('Independent',d*3.145,71.5,6.11-d*.23,d,True)
    stream('Prudential',d*4.806,85.3,10.22+d*.34,d)
flush()

