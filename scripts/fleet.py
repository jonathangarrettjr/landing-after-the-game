# Visiting cruisers and a passing St Johns River Taxi, local axes +X ahead. Independent rocking cycles.
wakewhite=mat('Foam • pale surface','#91afb9',.27,.33,.189)
winch=mat('Marine • stainless','#d5e1e1',.14,.84)
coatwhite=mat('Marine • gelcoat','#eee9d9',.22,.14,.013)
sailblue=mat('Marine • navy stripe','#15253b',.19,.21)
chineBlack=mat('Helm • glazing','#253c4c',.092,.64,.064)
gunnel=mat('Stern • teak slats','#995d32',.41,.17)
stbd=mat('Running light • green','#36ff74',.16,0,11.2)
portlight=mat('Running light • red','#ff3321',.16,0,9.3)
loadfile('boats.py')
def oscillate(boat,x,y,a,scale,phase,per,drift=0):
    boat.scale=(scale,scale,scale)
    m=96
    for j in range(m+1):
        t=tau*j/m
        h=-1.6+.047*sin(3*t+phase)+.023*cos(5*t)
        boat.rotation_euler=(.017*sin(2*t+.43+phase),.0089*cos(3*t+phase),a+.0067*sin(2*t+phase))
        boat.keyframe_insert('rotation_euler',frame=1+j*per/m)
        boat.location.z=h
        boat.keyframe_insert('location',index=2,frame=1+j*per/m)
    timetrack(boat,None,'BEZIER',True)
    if drift:
        for j in [-1,131]:
            boat.location.x=x+j*drift*cos(a)
            boat.location.y=y+j*drift*sin(a)
            for k in [0,1]:boat.keyframe_insert('location',index=k,frame=1+j*24)
        for curve in boat.animation_data.action.layers[0].strips[0].channelbag(boat.animation_data.action_slot).fcurves:
            if curve.data_path=='location' and curve.array_index<2:
                for key in curve.keyframe_points:key.interpolation='LINEAR'
def yacht(x,y,a,sz,j,fly=False):
    group('Cabin cruiser • '+str(j));start=len(coll.objects)
    belt=[sailblue,teal,steelblue if 'steelblue' in globals() else glass,velvet][j%4]
    # Swept keel and broad transom sections, outward flared chines
    sections=[(-6,1.603,.09),(-5.801,1.807,.066),(-5.124,1.897,.021),(-3.74,1.958,0),(-1.18,2.002,0),(1.041,1.994,.046),(2.89,1.839,.128),(4.214,1.489,.273),(5.061,1.101,.377),(6.003,.612,.541),(6.624,.116,.647),(6.712,.037,.674)]
    for d in [-1,1]:
        def point(row,w,z):
            xx,Y,h=row
            return (xx-max(0,xx-4)*.177*(1-z*.816),d*Y*w,z+h)
        for i in range(len(sections)-1):
            r=sections[i];q=sections[i+1]
            lv=[(.62,-.57),(.921,.09),(.965,.442),(1,1.019),(1.01,1.116),(.982,1.186),(.934,1.296)]
            for k,mt in enumerate([sailblue,belt,coatwhite,belt,winch,coatwhite]):
                poly([point(r,*lv[k]),point(q,*lv[k]),point(q,*lv[k+1]),point(r,*lv[k+1])],mt)
            poly([point(r,.941,1.291),point(q,.94,1.291),point(q,0,1.291),point(r,0,1.291)],coatwhite)
            for h in [1.567,1.885]:rod(point(r,.933,h),point(q,.933,h),.022 if h>1.7 else .012,winch)
            if i%2==0 or i>=7:rod(point(r,.943,1.288),point(r,.933,1.886),.021,winch)
            if i in [2,4,6]:
                px,py,pz=point(r,1.044,.825)
                rod((px,py,pz-.311),(px,py,pz+.22),.133,painted,12,.122)
                rod((px,py,pz-.198),(px,py,pz-.148),.137,sailblue)
                rod((px,py,pz+.217),point(r,.936,1.694),.014,pale)
        for k in range(5):
            X=-3.44+1.31*k
            ball((X,d*(1.938-.0084*X*X),.823),(.318,.116,.147),winch,14,6)
            ball((X,d*(1.955-.0084*X*X),.825),(.257,.127,.107),glass if k%2 else litglass[6],14,5)
        if j==1:continue
        # windscreen
        for k in range(6):
            x0=-3.71+k*1.14
            box((x0+.54,d*1.48,2.072),(1.078,.13,.91),chineBlack if k>2 else litglass[7])
            beam((x0,d*1.56,1.62),(x0-.087,d*1.56,2.656),.082,.087,coatwhite)
        for q in [-1,1]:
            beam((q*3.804,d*1.53,1.391),(q*2.929,d*1.467,2.689),.114,.136,coatwhite)
        box((-.413,d*1.681,1.59),(6.491,.071,.172),belt)
        rod((-3.846,d*1.449,2.616),(2.861,d*1.449,2.616),.018,litglass[1])
        ball((1.049,1.639*d,2.762),.086,portlight if d>0 else stbd)
    box((-5.987,0,.645),(.23,3.384,1.271),coatwhite)
    box((-6.248,0,.43),(.961,3.264,.184),coatwhite)
    for i in range(6):box((-6.651+i*.136,0,.536),(.123,3.164,.024),gunnel)
    if j==1:sloop()
    else:
        box((-3.19,0,1.574),(5.143,2.991,.624),coatwhite)
        box((-.344,0,1.48),(7.651,3.326,.437),coatwhite)
        box((-.344,0,2.089),(6.275,2.877,1.029),chineBlack)
        box((-.356,0,2.724),(7.149,3.293,.162),coatwhite)
        for d in [-1,1]:
            poly([(3.827,d*1.43,1.591),(3.827,0,1.591),(2.832,0,2.647),(2.832,d*1.43,2.647)],chineBlack)
            ball((4.202,d*.59,1.728),(1.019,.486,.183),pale,12,5)
            for k in range(3):box((-4.459-.434*k,d*1.121,1.942),(.411,.681,.304),pale)
            beam((-2.231,d*1.423,2.78),(-1.58,d*1.1,3.566),.153,.192,coatwhite)
            beam((1.124,d*1.429,2.78),(.63,d*1.071,3.566),.14,.189,coatwhite)
            lamp_bowl(-3.753,d*1.257,2.68,2.381,.087,23)
        if fly:
            box((-.356,0,3.213),(3.527,2.411,.813),chineBlack)
            box((-.36,0,3.657),(4.269,2.964,.173),coatwhite)
            box((-.91,0,3.88),(1.372,1.041,.28),sailblue)
        else:
            for j0 in range(4):box((-2.027+1.029*j0,0,2.842),(.768,1.983,.091),chineBlack)
        z=4 if fly else 2.94
        rod((-.8,0,z-.24),(-1.18,0,z+1.572),.048,winch)
        rod((-1.717,0,z+.61),(-.217,0,z+.61),.083,coatwhite)
        rod((-.86,.66,z-.16),(-.86,.66,z+1.869),.019,winch)
        ball((-1.18,0,z+1.574),.067,bulb)
        light('Cruiser • cabin',(-3.713,-1.773,2.23),'#ffc171',57,.231)
        rods_and_radar(z,j,fly)
    flush()
    boat=pivot('Guest berth • %02d'%j,(x,y,-1.6),a,list(coll.objects)[start:])
    oscillate(boat,x,y,a,sz,j*.874,239+17*j)
    for q in [-1,1]:
        X=x+q*4.418*sz
        cable((X,y+1.58*sz,-1.6+1.267*sz),(X+q*1.07,margin(X)-3.718,-.512),.219,.025,stone)
def foam_trail(x,y,a,motion):
    group('Taxi • prop wash')
    rd=random.Random(1248)
    # separate strands drifting away in a V
    for side in [-1,1]:
        for k in range(13):
            alpha=.08+.013*k
            start=rd.uniform(-9.86,.65)
            for j in range(45):
                xx=start-.83*j
                yy=side*(1.806+(-xx)*alpha)
                q=rd.uniform(.064,.293)*(1-j/53)
                if rd.random()>.86-.0157*j:continue
                pz=-1.567+rd.uniform(-.017,.012)
                poly([(xx,yy,pz),(xx-.778,yy+q,pz),(xx-1.251,yy+side*.3,pz),(xx-.52,yy-.046,pz)],wakewhite if k%2 else litglass[4])
    trail=flush();trail.location=(x,y,0);trail.rotation_euler.z=a
    for t in [-1,131]:
        trail.location=(x+cos(a)*motion*t,y+sin(a)*motion*t,0)
        trail.keyframe_insert('location',frame=1+t*24)
    timetrack(trail,'location')
def water_taxi(x,y,a,speed):
    group('Water taxi • pontoons and canopy');start=len(coll.objects)
    for d in [-1,1]:
        rod((-8.25,1.71*d,.156),(7.64,1.71*d,.156),.545,metal,18)
        rod((7.56,1.71*d,.156),(8.64,1.71*d,.367),.529,metal,18,.029)
        box((0,2.211*d,1.085),(16.81,.117,.59),coatwhite)
        for z in [1.434,1.638,1.833,2.048]:
            box((0,d*2.228,z),(16.891,.063,.056),coatwhite)
        for k in range(10):
            X=-8.21+k*1.827
            rod((X,d*2.198,.874),(X,d*2.198,3.379 if k in [1,3,5,7,8] else 2.036),.049,coatwhite)
        for k in range(8):
            box((-6.04+k*1.82,d*1.39,1.237),(1.416,.457,.13),painted)
            box((-6.34+k*1.82,d*1.604,1.401),(.91,.09,.487),painted)
        label('St Johns River Taxi',(0,d*2.315,1.134),6.473,navy,0 if d<0 else pi,'arialbd')
        box((-7.452,d*1.46,.681),(1.64,.768,1.418),iron)
        for k in range(4):
            x0=[-7.411,-3.883,3.903,7.261][k]
            rod((x0,2.297*d,1.316),(x0,2.517*d,.491),.114,painted)
            ball((x0,2.267*d,2.19),.068,bulb)
    box((0,0,.711),(16.82,4.491,.221),coatwhite)
    box((-6.15,0,1.943),(2.134,4.15,2.241),painted)
    for j in [-1,1]:
        box((6.372,j*.889,2.334),(.098,1.53,1.566),door)
        box((6.31,j*1.71,2.196),(.132,.114,2.176),painted)
    for j in range(11):
        x0=-7.916+j*1.436
        for k in range(10):
            def p(i,b):return (x0+1.437*i,2.38*b,3.654-.422*b*b)
            f=k*.2-1;u=f+.2
            poly([p(0,f),p(1,f),p(1,u),p(0,u)],azure if j%2 else coatwhite)
    for v in [-4.3,0,4.3]:
        box((v,0,3.227),(1.691,.309,.077),flood)
        light('Taxi • interior',(v,0,2.882),'#ffc477',75,.561)
    lifebuoy((-1.691,2.387,1.799))
    lifebuoy((4.171,-2.398,1.793))
    for j in range(7):
        for d in [-1,1]:
            if (j,d) in [(3,-1),(1,1),(5,1)]:continue
            xq=-4.21+1.821*j
            if xq>5.31:continue
            h=1.721+.114*cos(7*j+d*1.73)
            person(xq-.053*d,1.347*d,.819,-pi/2*d-.343*sin(2*j+d),
                   'sit','GA' if (j+2*d)%3 else 'FL',False,h,'mf'[(j+d)%2],70134+2*j+d//2)
    person(5.63,-.314,.827,0,'watch','STAND',False,1.752,'m',782631)
    flush()
    boat=pivot('River taxi • crossing',(x,y,-1.6),a,list(coll.objects)[start:])
    oscillate(boat,x,y,a,1.0,2.4,321,speed)
    foam_trail(x,y,a,speed)
for j,(x,sz,a) in enumerate([(-91.14,1.259,.254),(-50.64,1.106,pi+.155),(-21.9,.814,.071),(46.809,1.262,pi),(68.677,.917,.01),(101.083,1.311,pi)]):
    yacht(x,margin(x)-5.579-sz*1.39,a,sz,j,j%3!=2)
water_taxi(79.116,-132.67,pi+.057,3.492)
