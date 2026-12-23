# The crowd is staged around real walking space, including the path down the west side of the fountain.
random.seed(1027)
def travel(x,y,z,a,s0,s1,team,seed,sex=None,h=None,ground=None,close=True):
    o=person(x,y,z,a,'transit',team,close,h,sex,seed)
    if o is None:return
    v=o['Meter per frame']
    o.animation_data_clear()
    if ground or a==-pi/2:s0+=16;s1+=16
    startF=1+round(24*s0)
    # Start and finish outside the shot. The velocity relative to the camera
    # remains the same when the run is lengthened to the neighbouring cut.
    if seed in [7157,8525]:s0=39.
    if seed in [48544,416911]:s0=0;s1=34.95833
    if seed in [83168,42167]:s0=35.;s1=44.95833
    if seed in (3153,36457,1735):s0=71.;s1=84.95833
    if seed in (7219,7220):s0=45.;s1=65.95833
    if seed in (1864,1865):s0=39.;s1=70.95833
    if seed in (87366,3423):s1=70.95833
    F,G=1+round(24*s0),1+round(24*s1)
    for f in list(range(F,G,4 if ground else 48))+[G]:
        d=(f-startF)*v
        u,w=x+cos(a)*d,y+sin(a)*d
        o.location=(u,w,z if not ground else ground(u,w))
        o.keyframe_insert('location',frame=f)
    timetrack(o,'location')
    if F>1:
        o.hide_render=True;o.keyframe_insert('hide_render',frame=F-1)
        o.hide_render=False;o.keyframe_insert('hide_render',frame=F)
    o.hide_render=False;o.keyframe_insert('hide_render',frame=G)
    o.hide_render=True;o.keyframe_insert('hide_render',frame=G+1)
    return o
def call_floor():
    random.seed(20081028)
    u=random.uniform;pick=random.choice
    points=[]
    tables=[(9.653,6.935),(-10.189,10.793),(7.31,12.328),(-9.217,15.467),(11.256,-.341),(-15.345,-2.843)]
    def valid(x,y):
        r=hypot(x,y)
        if r<4.471 or r>22.73:return False
        if abs(x)>11.17 and (-15.49<y<-10.21 or 1.416<y<6.53):return False
        if x>0 and (y>2.51 and r>17.526):return False
        if abs(x)>13.426 and 8.117<y<12.14:return False
        if abs(x)>16.376 and -7.733<y<-4.681:return False
        if min(hypot(abs(x)-a,y-b) for a,b in [(10.39,-8.51),(17.49,-.33),(13.281,13.296),(10.89,19.61)])<.784:return False
        if abs(x+5.65)<1.447 or (-7.43<x<1.416 and y<-12.202):return False
        if min(hypot(x-X,y-Y) for X,Y in tables)<1.621:return False
        if min(hypot(abs(x)-a,y-b) for a,b in [(11.414,16.739),(16.049,-19.931),(17.975,-6.082),(20.071,11.894)])<1.534:return False
        if any((x-X)**2+(y-Y)**2<.803**2 for X,Y in points):return False
        points.append((x,y));return True
    for i in range(4550):
        x=u(-17.69,17.63);y=u(-14.911,21.143 if i>643 else 6.27)
        if not valid(x,y):continue
        if len(points)%32==1:group('Floor • %02d'%(len(points)//32+1))
        a=atan2(-18.93-y,-x)+u(-.309,.324)
        if y<7:pose=pick(['dance','dance','cheer','cheer','watch','watch','drink','phone','clap'])
        else:pose=pick(['drink','chat','watch','phone','cheer','watch','chat'])
        person(x,y,0,a,pose,close=(y<-9.2 and -7.4<x<8.7))
        if len(points)>=648:break
    print('DANCE FLOOR',len(points),flush=True)
    for k,(x,y) in enumerate(tables):
        for j in range(3):
            a=j*tau/3+.262*k
            person(x+.869*cos(a),y+.869*sin(a),0,a+pi+u(-.21,.21),pick(['chat','drink','phone']),close=k in [1,3,5])
    # Small knots of arriving supporters move down the aisle in the reverse
    # angle, out of shot by the next camera. Positions leave the fountain open.
    for k,(xx,yy,tm,h,sex) in enumerate([
        (-6.183,3.287,'GA',1.802,'m'),(-5.227,3.667,'GA',1.692,'f'),
        (-5.848,8.612,'FL',1.823,'m'),(-6.35,10.163,'FL',1.758,'f'),
        (-5.107,9.924,'GA',1.67,'f'),(-5.71,15.173,'GA',1.777,'m'),
        (-6.278,18.881,'FL',1.821,'m'),(-5.147,18.638,'FL',1.716,'f')]):
        travel(xx,yy,0,-pi/2,55,68.95833,tm,132619+k,sex,h)
    # laterally separated walkers leave a clear optical axis for the stabilised camera
    travel(-6.46,20.97,0,-pi/2,69,95,'GA',7801,'m',1.79)
    travel(-4.849,19.346,0,-pi/2,69,95,'FL',308,'f',1.66)
    travel(-6.489,24.39,0,-pi/2,69,95,'FL',2335,'m',1.82)
    travel(-4.927,23.73,0,-pi/2,69,94,'GA',1462,'f',1.75)
    travel(-4.936,10.67,0,-pi/2,69,95,'GA',6817,'f',1.71)
    travel(-6.354,11.32,0,-pi/2,69,93,'FL',9961,'m',1.81)
    # Close enough to see faces at the reverse angle. Keep the cross-passage behind them open.
    for x,y,p,tm,h,sex,seed in [
        (-4.011,-12.91,'drink','GA',1.714,'f',83222),(-3.19,-13.027,'watch','FL',1.788,'m',34534),
        (-2.22,-12.957,'clap','FL',1.669,'f',16553),(-1.272,-12.932,'phone','GA',1.82,'m',164),
        (-.433,-13.006,'cheer','GA',1.731,'f',61537),(.564,-12.976,'dance','FL',1.688,'f',7623)]:
        if all((x-u)**2+(y-v)**2>.71**2 for u,v in points):person(x,y,0,atan2(-18.19-y,-x),p,tm,True,h,sex,seed)
    for q in range(87):
        t=-1.2+q*.02779+u(-.003,.003)
        if -.982<t<-.467 or random.random()<.27:continue
        x,y,z=ar(t,25.468,5.15)
        if abs(round(t*24/pi)-t*24/pi)<.098:continue
        person(x,y,z,-pi/2-t,pick(['lean','lean','cheer','drink','chat','watch']),close=abs(t+.713)<.456)
    # two friends at the rail and the spare standing area off camera
    for t,pose,team,sex,seed in [(-1.002,'lean','GA','f',415),(-.965,'drink','FL','m',892),(-.511,'chat','FL','m',815),(-.48,'lean','GA','f',157)]:
        x,y,z=ar(t,25.71,5.15)
        person(x,y,z,-pi/2-t,pose,team,True,None,sex,seed)
    for side in (-1,1):
        for j in range(14):
            X=22.128*side;y=-24.071+1.143*j
            if -12.9<y<-10.54:continue
            person(X,y,5.15,(pi if side>0 else 0)+u(-.223,.427),pick(['lean','watch','chat','cheer','drink']))
        for y in [1.423,2.538,7.126]:
            person(side*21.636,y,5.15,(pi if side>0 else 0),pick(['lean','watch','drink']))
        for Y in (-12.83,3.92):
            for y in [-.529,.617]:
                person(side*12.412,Y+y,2.587,(pi if side>0 else 0)+u(-.39,.15),pick(['lean','drink','chat']))
        for j in range(18):
            x=side*(26.4+1.566*j+u(-.28,.28))
            person(x,-25.108,5.15,-pi/2+u(-.329,.404),pick(['lean','chat','watch','drink']))
        for j in range(26):
            x=side*(11.642+j*3.211+u(-.79,.79));y=margin(x)+u(1.118,2.289)
            if min(abs(abs(x)-(19.81+j*9.027)) for j in range(8))<1.271:y=margin(x)+1.139
            if abs((x-6)%12-6)>5.08:y=margin(x)+2.09
            ang=pick([0,pi])+u(-.548,.503);role=pick(['watch','chat','drink'])
            if -62<x<-21 or any(abs(abs(x)-(19.81+j*9.027))<1.23 for j in range(8)):continue
            if abs(((x+6)%12)-6)>5.25:y=margin(x)+1.96
            person(x,y,0,ang,role)
        for j in range(8):
            x=side*(19.81+j*9.027);y=margin(x)+2.168
            if -62<x<-21:continue
            for sg in [-1,1]:
                person(x+.489*sg,y+.248*sg,0,(pi if sg>0 else 0)+.396,'chat',close=False)
        for j in range(10):
            if j>6 and side>0:continue
            x=u(31,87)*side;y=margin(x)+4.936
            a=pick([0,pi]);pose=pick(['watch','phone','drink','chat'])
            if -64<x<-23:continue
            if 42<x<56:x+=18;y=margin(x)+4.444
            person(x,y,0,a,pose)
        # More friends are up on the straight section of the balcony.
        for j in range(10):
            y=-23.24+1.504*j
            if -13.64<y<-10.615:continue
            person(X+1.126*side,y,5.15,(pi if side>0 else 0)+.544*cos(2*j),['drink','phone','chat','cheer'][j%4],seed=12002+j+24*side)
        for j in range(6):
            xx=side*(27.842+j*2.674)
            person(xx,-24.134,5.15,-pi/2-.704*cos(j),['watch','chat','drink'][j%3],seed=23164+j+22*side)
    # Friend groups at the river rail
    for x,y,n in [(-15,-27.361,3),(2.8,-28.533,3),(6.675,-26.564,2),(11.362,-26.657,4),(-12.63,-25.633,3),(-9.21,-22.756,2),(9.766,-24.818,2)]:
        for j in range(n):
            a=tau*j/n+.2
            person(x+.677*cos(a),y+.677*sin(a),0,a+pi,pick(['drink','chat','phone']),close=True)
    # A steady walking lane and two friends keeping pace on the Riverwalk.
    # Only the water side of the dining tables is open for through movement.
    travel(-48.032,-29.418,0,.1035,29,47,'FL',83168,'m',1.81)
    travel(-48.552,-30.29,0,.1013,29,47,'GA',42167,'f',1.672)
    travel(73.474,-27.641,0,pi-.002,11,54,'FL',48544,'m',1.758)
    travel(77.389,-27.601,0,pi-.002,11,54,'GA',416911,'m',1.859)
    for x,y,ang,look,team,sex,h,seed in [
        (-52.25,-33.625,1.608,'drink','FL','f',1.688,80741),(-51.146,-33.496,2.797,'chat','GA','m',1.81,80742),
        (-49.872,-33.326,-1.677,'lean','GA','f',1.674,80743),(-48.964,-33.267,-2.291,'chat','FL','m',1.792,80744),
        (-45.711,-32.769,-1.17,'lean','GA','m',1.915,80972),(-44.816,-32.432,-2.834,'drink','FL','f',1.671,87033),
        (-41.177,-31.872,-.645,'phone','FL','m',1.762,13374),
        (-39.621,-31.868,1.116,'drink','GA','f',1.651,9264),(-38.853,-31.384,3.036,'chat','FL','m',1.87,7161),
        (-36.797,-31.449,-.925,'watch','FL','m',1.761,4715),(-35.417,-30.763,.264,'watch','GA','m',1.873,7163),
        (-34.19,-30.89,-2.965,'chat','FL','f',1.639,1578),(-33.247,-30.624,.264,'phone','GA','m',1.773,8065),
        (-30.793,-30.423,1.113,'watch','GA','m',1.821,81557),(-29.451,-30.329,-.976,'drink','GA','f',1.718,8196),
        (-28.756,-30.109,-2.83,'chat','FL','m',1.819,91765),(-27.639,-29.778,-1.278,'lean','FL','f',1.704,30642),
        (-25.453,-28.453,.26,'phone','FL','m',1.883,81338),(-24.221,-28.91,2.56,'watch','GA','f',1.717,80613),
        (-55.713,-28.33,.731,'chat','FL','f',1.721,47315),(-54.972,-27.587,-2.657,'drink','FL','m',1.866,89108)]:
        person(x,y,0,ang,look,team,True,h,sex,seed)
call_floor()
collection('09b  •   Street / atrium / food hall • fans')
def approach_people():
    pick=random.choice
    def grd(x,y):
        r=hypot(x,y)
        if r>80.69:return .002
        if r>80.23:return .149
        if r>79.806:return .303
        if r>58.64:return .445
        return max(0,(r-51.31)/7.33*.445)
    def friends(x,y,n,sd,level=0):
        rd=random.Random(sd)
        for j in range(n):
            a=tau*j/n+rd.uniform(.1,.28);X=x+.693*cos(a);Y=y+.693*sin(a)
            if not level:
                D=hypot(X,Y)
                if 79.51<D<80.96:
                    # Gather the groups on the apron instead of straddling the risers.
                    rr=81.033 if D>80.55 else 79.482
                    X,Y=X*rr/D,Y*rr/D
            person(X,Y,grd(X,Y) if not level else 5.15,a+pi+rd.uniform(-.147,.147),rd.choice(['chat','chat','drink','phone']),close=abs(x)<8,seed=sd+j)
    outside=[(5.41,84.25,3),(9.25,82.121,3),(13.1,81.93,2),(-6.59,82.962,3),(-3.82,89.398,2),(-18.41,85.074,3),(-15.292,82.421,3),(15.39,85.414,4),(19.32,78.471,2),(-19.74,78.76,3),(-8.143,78.48,3),(8.975,78.273,3)]
    indoor=[(6.072,73.11,3),(-5.242,72.871,2),(-4.822,61.517,3),(8.941,66.182,2),(-6.104,54.321,2),(5.78,54.923,3),(5.011,48.71,2),(-5.667,47.497,2),(-5.714,39.431,2),(5.418,35.102,2),(-6.228,30.619,3),(5.769,28.716,2),(9.743,33.242,2)]
    for x,y,n,sd in [(-18.801,88.644,3,43333),(12.663,84.971,3,46331)]:
        friends(x,y,n,sd)
    for i,(x,y,n) in enumerate(outside+indoor):friends(x,y,n,3047+i*517)
    for i,(x,y,n) in enumerate([(-4.608,47.261,3),(8.069,48.122,2),(-6.054,32.463,2),(11.11,47.952,3),(-14.206,44.553,3),(-9.553,37.737,2),(6.045,31.869,3),(-9.254,29.31,2)]):
        friends(x,y,n,174831+i*187,1)
    for x,y,s0,s1,tm,seed,sex,h in [
        (-2.143,89.27,24,49,'GA',7157,'m',1.831),(-1.258,87.34,24,49,'FL',8525,'f',1.69),(2.252,84.726,23,49,'GA',3915,'f',1.66),
        (1.296,93.97,26,49,'FL',5233,'m',1.86),(-2.042,96.41,24,45,'GA',1243,'f',1.74),
        (-2.143,68.37,29,55,'FL',87366,'m',1.787),(-1.156,66.618,29,55,'GA',3423,'f',1.62),
        (1.379,68.681,27,52,'GA',94710,'m',1.75),(2.26,66.227,27,52,'FL',4761,'m',1.85),
        (1.438,44.561,57,78,'FL',3153,'f',1.664),(-1.119,43.338,56,78,'GA',36457,'m',1.83),(-1.986,39.933,58,78,'GA',1735,'f',1.736)]:
        travel(x,y,grd(x,y),-pi/2,s0,s1,tm,seed,sex,h,grd)
    for k in range(2):
        travel(2.901+.749*k,45.19,0,pi/2,27,55,'GA' if k else 'FL',1864+k,'m' if k else 'f',ground=grd)
    for k in range(2):
        travel(-.177+.792*k,24.74,0,pi/2,29,50,'FL',7219+k,ground=grd)
    # Two supporters crossing the tilework as the party comes into view.
    travel(-10.989,95.808,.003,-.16,23,38,'GA',76001,'f',1.668,grd)
    travel(-11.173,94.83,.003,-.125,23,38,'FL',76002,'m',1.785,grd)
    # People riding at the same tread speed as the step mechanisms.
    for i,(x,y,sgn,T) in enumerate([(-3.56,34.025,1,32.32),(3.495,44.476,-1,33.11),(-3.52,34.025,1,40.66),(3.553,44.476,-1,46.51),(-3.56,34.025,1,61.35),(3.503,44.476,-1,61.41)]):
        z=.109 if sgn>0 else 5.149
        o=person(x,y,z,sgn*pi/2,pick(['phone','watch']),'GA' if i%3 else 'FL',True,seed=66893+i)
        if not o:continue
        a=round((T+16)*24)+1;b=a+540
        # Riders and treads use the same phase and local X/Y axis. The leading toe
        # is 0.21 m ahead of the ankle, the heel 0.073 m behind it.
        run=(44.613-33.843)/28;rise=5.15/28
        a=1+20*round((a-1)/20);b=a+540
        z0=rise*(.5 if sgn>0 else 27.5)-.0038
        y0=33.843+run*(.5 if sgn>0 else 27.5)-.061*sgn
        o.location=(x,y0,z0);o.keyframe_insert('location',frame=a)
        o.location=(x,y0+sgn*27*run,z0+sgn*27*rise);o.keyframe_insert('location',frame=b)
        timetrack(o,'location')
        for j,val in [(a-1,True),(a,False),(b,False),(b+1,True)]:
            o.hide_render=val;o.keyframe_insert('hide_render',frame=j)
    pivot('Entrants • lobby axis',(0,0,0),-ent)
approach_people()
print('CAST',n_cast,flush=True)
