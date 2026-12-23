# Clear passage under the ring and street-level shopfronts.
loadfile('heritage.py')
def floor_slab():
    group('Ring deck • radial beams')
    # Keep a void clear for both escalators, with a bridge to the gallery on the river side.
    for i in range(-12,12):
        a=i*pi/24;b=(i+1)*pi/24
        stop=32.68 if -5<=i<-1 else 58.42
        for z,Z,m in [(4.729,5.122,stone),(5.12,5.15,tile)]:
            arc(a,b,24.87,stop,z,Z,m)
        for z,d,m in [(4.716,.111,painted),(4.99,.058,stucco),(5.103,.073,painted)]:
            beam(ar(a,24.867,z),ar(b,24.867,z),.165,d,m)
        beam(ar(a,25.47,4.541),ar(a,stop,4.541),.246,.317,stone)
        beam(ar(a,30.54,4.603),ar(b,30.54,4.603),.25,.3,plaster)
        if -5<=i<-1:
            for z,h,m in [(4.729,.394,stone),(5.121,.029,tile)]:
                arc(a,b,46.42,58.38,z,z+h,m)
                edge=6.62
                w1=32.68*cos(a-ent);w2=32.68*cos(b-ent)
                W1=46.42*cos(a-ent);W2=46.42*cos(b-ent)
                pA=32.68*sin(a-ent);pB=32.68*sin(b-ent)
                PA=46.42*sin(a-ent);PB=46.42*sin(b-ent)
                def sheet(v):solidpoly([tuple(EP(x,y,0))[:2] for x,y in v],z,h,m)
                sheet([(pA,w1),(pB,w2),(pB,33.65),(pA,33.65)])
                sheet([(PA,44.75),(PB,44.75),(PB,W2),(PA,W1)])
                if i in [-5,-2]:
                    signum=1 if i==-2 else -1
                    sheet([(edge*signum,33.65),(edge*signum,44.75),(signum*46.42*sin(pi/12),44.75),(signum*46.42*sin(pi/12),46.42*cos(pi/12)),(signum*32.68*sin(pi/12),32.68*cos(pi/12)),(signum*32.68*sin(pi/12),33.65)])
        if i not in [-12,-11,-10,9,10,11]:
            railing(ar(a,25.03,5.15),ar(b,25.03,5.15),iron,metal)
        if i in [-10,9]:
            t=-1.2198 if i<0 else 1.2198
            railing(ar(t,25.03,5.15),ar(b if i<0 else a,25.03,5.15),iron,metal)
        # Stone drums and drop heads
        for z,h in [(0,4.692),(5.15,4.538)]:
            if i==-3 and z<1:continue
            structural_column(*ar(a,25.98,z),h,rad=.181)
        if i==-3:
            beam(ar(a-pi/24,26,4.435),ar(a+pi/24,26,4.435),.41,.507,stone)
        if i==11:
            for z,h in [(0,4.692),(5.15,4.54)]:structural_column(*ar(b,25.98,z),h,rad=.181)
        for j in range(2):
            t=a+pi/24*(j+.5)/2
            for h in [4.419,9.669]:
                rod(ar(t,26.61,h),ar(t,26.61,h+.116),.157,green,10)
                ball(ar(t,26.61,h),(.122,.122,.036),bulb)
        for j in range(7):
            t=a+pi/24*j/7
            rod(ar(t,25.28,9.547),ar(t,25.28,9.692),.032,teal)
            ball(ar(t,25.28,9.509),(.044,.044,.064),bulb)
        for z in [0,5.15]:
            t=(a+b)*.5
            if abs(t-ent)<.25 and z==0:continue
            if not i%2:light('Porch • downlight',ar(t,26.69,z+4.117),'#ffd39c',141,.674)
        if i%3==1:
            lamp_bowl(*ar((a+b)*.5,29.375,10.193),8.616,.278,80)
    for i in range(-12,13):
        a=i*pi/24
        if -5<i<-1:continue
        for r in [36.52,49.8]:
            structural_column(*ar(a,r,0),4.737,rad=.261)
            structural_column(*ar(a,r,5.15),5.28,rad=.247)
    for i in range(-12,12):
        a=i*pi/24;b=(i+1)*pi/24
        if -5<=i<-1:continue
        t=(a+b)/2
        # first-floor dark back wall, continuous pedestrian loop, second ring of shops
        arc(a,b,39.9,40.06,.02,4.73,shop if i%3 else coolwall)
        arc(a,b,50.81,51.03,.02,4.73,glass if i%4 else litglass[3])
        beam(ar(a,42.16,4.56),ar(b,42.16,4.56),.18,.27,stucco)
        beam(ar(a,46.85,4.56),ar(b,46.85,4.56),.18,.29,stucco)
        lamp_bowl(*ar(t,45.57,4.68),3.65,.34,89)
        for j in range(3):
            u=a+(b-a)*j/3;v=u+(b-a)/3
            entry_panel(*ar((u+v)/2,49.77,0),2.17,4.32,-(u+v)/2,tint,green,j%3==0)
        if i%4==2:light('Arcade • inner',ar(t,45.76,3.5),'#ffde9c',346,.842)
def shop_ring():
    rd=random.Random(47719)
    for i in range(-12,12):
        a=i*pi/24;b=(i+1)*pi/24;t=(a+b)/2
        group('Colonnade • storefront %02d'%(i+13))
        for z in (0,5.15):
            if z==0 and -5<=i<-1:continue
            if z>0 and i in (-9,-8,-4,-3,-2,2,3,7,8):continue
            front=31.48
            for j in [0,1]:
                v=a+(b-a)*(j+.5)*.5
                entry_panel(*ar(v,front,z),2.06,4.473,-v,door if i%4==0 else clear,teal,j==0 and i%3==0)
            beam(ar(a,31.27,z+.146),ar(b,31.27,z+.146),.178,.283,base)
            beam(ar(a,31.26,z+3.635),ar(b,31.26,z+3.635),.22,.743,green)
            beam(ar(a,31.152,z+3.413),ar(b,31.152,z+3.413),.057,.051,brass)
            if i%3 and z<2:
                mm=[banana,red,seablue,navy,tangerine,navy][(i//3)%6]
                strip_awning(*ar(t,31.22,z+3.83),3.963,1.282,mm,-t,.747)
                for j in range(5):ball(ar(a+(b-a)*(j+.5)/5,29.932,z+2.796),.039,bulb)
            if z>1:
                if i%2==0:
                    for j in range(4):
                        x,y,_=ar(a+(b-a)*j/4,35.98,z)
                        civic_panels(i,j,x,y,z,t)
                cafe(*ar(t,33.4,z),2,False,-t,0)
            elif i%3==0:
                cafe(*ar(t,33.63,z),3,False,-t,0)
                cafe(*ar(t,36.1,z),3,False,-t,0)
                box(ar(t,38.77,z+.54),(4.71,.671,1.08),wood,-t)
                for j in range(6):
                    bottle(*ar(a+(b-a)*(j+.47)/6,38.74,1.106),j)
            else:
                for rr in [34.6,37.83]:
                    box(ar(t,rr,z+1.15),(3.79,.427,2.27),wood if i%3==1 else coolwall,-t)
                    for k in range(4):
                        h=.432+k*.468
                        box(ar(t,rr-.226,z+h),(3.78,.276,.06),painted,-t)
                        for j in range(5):
                            v=a+(b-a)*(j+.5)/5
                            box(ar(v,rr-.298,z+h+.157),(.516,.17,.29),rd.choice([red,teal,navy,base,cream,azure]),-t)
                box(ar(t,32.98,z+.48),(2.692,.67,.954),green,-t)
                box(ar(t,32.98,z+.97),(2.816,.756,.066),wood,-t)
                box(ar(t,33.009,z+1.167),(.62,.096,.34),dark,-t)
            lamp_bowl(*ar(t,32.752,z+(4.616 if z==0 else 5.64)),z+3.356,.25,72)
            if z==0:
                for r in [31.83,39.41]:
                    rod(ar(a,r,0),ar(a,r,4.68),.106,teal)
            area('Shop • pool',ar(t,34.54,z+3.963),ar(t,32.72,z+.8),rd.choice(['#ffd496','#ffa86c','#ffcfa9','#a1dbff']),rd.uniform(199,374),2.8,1.705)
    for k in [-1,1]:
        # two end walls at ground floor, with framed passages
        for j in range(6):entry_panel(k*(32.33+j*2.704),.16,.035,2.699,4.367,0,tint,teal,j==5)
        for r in [31.19,40.489,49.69,54.3]:
            structural_column(k*r,.39,0,4.6,rad=.281)
        for j in range(10):entry_panel(k*(31.98+j*2.71),.297,5.152,2.704,4.439,0,tint,teal,j==0)
        # west and east side exit portals
        for j in range(3):
            box((k*(31.82+j*7.16),-.17,3.71),(6.954,.21,.67),teal)
    for t in [-1.08,-.841,.312,.92,1.226]:
        cafe(*ar(t,28,0),2,True,-t)
        cafe(*ar(t,27.859,5.15),2,True,-t)
        for off in [.073,-.073]:
            planter(*ar(t+off,27.97,0),.66)
floor_slab()
shop_ring()
