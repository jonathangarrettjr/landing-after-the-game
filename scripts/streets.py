# Vehicle and pedestrian network, approximate stationing off Duval 2017.
# The independent street level is our zero, the river -1.6 and the gallery +5.15.
from bisect import bisect_right
up=Vector((0,0,1))
row_rnd=random.Random(4973)
thermo=mat('Painted directional markings','#ded5b3',.491,.058,.128)
double=mat('Yellow lane paint','#ffb325',.511,0,.14)
trafficglass=mat('Traffic head • green','#45ffc6',.34,.11,6)
amberglass=mat('Traffic head • amber','#ffaa36',.22,.11,5)
sodium=mat('High pressure sodium','#ffcd88',.16,.0,9)
wallstone=coating(mat('Retaining wall • rain streaks','#827977',.56),'#5b5653','#b8a297',.137,.003,.6)
turf=coating(mat('Park • mown grass','#466139',.81),'#1a341f','#66823c',.38,.013,.68)
roaddeck=coating(mat('Street • older asphalt','#36303b',.68),'#24252d','#4a4541',.488,.008,.45)
roads={}
class Alignment:
    def __init__(self,name,points,smooth=True):
        self.name=name
        Q=[Vector(p if len(p)==3 else (*p,.032)) for p in points]
        if len(Q)>2 and smooth:
            # Cubic Hermite alignment with chord-length-scaled tangents.
            self.pts=[]
            for i in range(len(Q)-1):
                X,Y=Q[i:i+2]
                l=(Y-X).length
                a=(Y-Q[i-1]).normalized()*l if i else Y-X
                b=(Q[i+2]-X).normalized()*l if i+2<len(Q) else Y-X
                n=int(max(4,min(l/3,64)))
                for j in range(n):
                    v=j/n
                    self.pts.append(X.lerp(Y,v*v*(3-2*v))+v*((1-v)**2)*a-(v*v)*(1-v)*b)
            self.pts.append(Q[-1])
        else:self.pts=Q
        self.sta=[0]
        for X,Y in zip(self.pts,self.pts[1:]):self.sta.append(self.sta[-1]+(Y-X).length)
        self.length=self.sta[-1]
        self.slopes=[(self.pts[min(i+1,len(self.pts)-1)]-self.pts[max(0,i-1)]).normalized() for i in range(len(self.pts))]
        roads[name]=self
    def point(self,dist,shift=0,dz=0,V=False):
        i=max(0,min(len(self.pts)-2,bisect_right(self.sta,dist)-1))
        t=(dist-self.sta[i])/(self.sta[i+1]-self.sta[i])
        center=self.pts[i].lerp(self.pts[i+1],t)
        direction=self.slopes[i].lerp(self.slopes[i+1],max(0.,min(1.,t))).normalized()
        p=center+direction.cross(up).normalized()*shift+up*dz
        if V:return p,direction
        return p
    def band(self,shift,width,base,height,m,A=0,B=None,step=4.6):
        B=self.length if B is None else B
        n=max(1,ceil(abs(B-A)/step))
        v=[];f=[]
        for k in range(n+1):
            t=A+(B-A)*k/n
            p=self.point(t,shift-width/2,base);q=self.point(t,shift+width/2,base)
            v.extend((p,q,q+height*up,p+height*up))
            if k>0:
                i=(k-1)*4
                for j in range(4):
                    b=(j+1)%4
                    f.append((i+j,i+b,i+b+4,i+j+4))
        f.extend([(3,2,1,0),tuple(range(4*n,4*n+4))])
        mesh(v,f,m)
    def stripe(self,shift,w,m,A=0,B=None):
        self.band(shift,w,.002,.006,m,A,B)
    def dashes(self,shift,m=thermo,step=10,dash=3,w=.121):
        for t in range(1,int(self.length-dash),step):
            self.stripe(shift,w,m,t,t+dash)
    def bridge(self,width,depth=1.13,rail=True,support=21,style=1):
        self.band(0,width+.69,-depth,depth-.089,wallstone)
        self.band(0,width,-.1,.1,roaddeck)
        for side in [-1,1]:
            self.band((width*.5+.022)*side,.415,-.139,.276,concrete)
            if rail:
                self.band((width*.5+.08)*side,.369,.134,.54,wallstone)
                self.band((width*.5+.07)*side,.079,.928,.079,metal)
                for t in range(0,int(self.length),3):
                    box(self.point(t,(width*.5+.07)*side,.805),(.105,.105,.319),metal)
            self.stripe((width*.5-.38)*side,.138,thermo)
        for t in range(support//2,int(self.length)-1,support):
            p,v=self.point(t,0,0,True)
            if p.z<1.12:continue
            angle=atan2(v.y,v.x)
            box(p-up*(depth+.31),(2.77,width+.624,1.31),wallstone,angle)
            for d in ([-.321,.321] if width>9 else [0.]):
                pt=self.point(t,d*width)
                rod((pt.x,pt.y,-2.48),pt-(depth+.4)*up,1.117 if width>9 else .954,concrete,9,1.297)
                box((pt.x,pt.y,-.266),(4,4,1.601),wallstone,angle)
        for t in range(2,int(self.length)-10,18):
            self.band(0,width,.001,.002,iron,t,t+.076)
    def street(self,width=14,n=2,lights=0,walk=2.6,paint=True,div=True,main=False):
        self.band(0,width,-.072,.072,asphalt)
        for d in (-1,1):
            if walk:
                self.band((width*.5+walk*.5)*d,walk,-.093,.184,concrete)
                self.band((width*.5+.082)*d,.181,.086,.044,stone)
            if paint:
                self.stripe((width*.5-.476)*d,.114,thermo)
                if div:self.stripe(.122*d,.124,double)
                if n==2:self.dashes(width*.25*d)
            if lights:
                for j in range(11 if d>0 else 24,int(self.length)-8,lights):
                    p,v=self.point(j,d*(width/2+1.),0,True)
                    streetlamp(p,v,d,6.73 if main else 8.3,main)
def streetlamp(p,v,d=1,h=7,glow=True):
    D=up.cross(v)*d
    top=p+up*h
    end=top+D*2.53
    rod(p,top,.121,iron,8,.063)
    rod(p,p+up*.516,.191,green)
    rod(top-up*.813,end-up*.37,.06,metal)
    rod(top-up*.058,end,.072,iron)
    edge=atan2(D.y,D.x)
    box(end-up*.037,(1.07,.54,.185),green,edge)
    box(end-up*.154,(.857,.435,.114),sodium,edge)
    if glow:
        light('Street • sodium',end-up*.352,'#ffbc72',858 if h>7 else 670,.771,p+D*2.48,109)
def flared_mark(x,y,angle,l=3.59):
    b=Vector((x,y,.059));d=Vector((cos(angle),sin(angle),0));u=up.cross(d)
    beam(b-d*l*.459,b+d*l*.238,.222,.007,thermo)
    poly([b+d*l*.144+.525*u,b+d*l*.49,b+d*l*.144-.525*u],thermo)


def street_grid():
    group('Street datum • Independent and Bay')
    # The drive bends around the north entrance, then skirts the Laura circle.
    # Raised pavements stop short of the walk to the front doors.
    indep=Alignment('Independent',[(-476,58.66),(-180,58.66),(-119,59.8),(-104,65.42),(-83,84.71),(-70.33,93.63),(-55,98),(-19,99.1),(.5,99.28),(24,98.74),(150,98.4),(386,98.89),(630,116)])
    indep.street(13.87,2,0,0)
    for d in [-1,1]:
        indep.band(d*7.056,.254,-.024,.137,concrete)
        if d<0:indep.band(d*9.66,5.06,-.024,.127,concrete)
        else:indep.band(d*8.988,3.759,-.021,.115,stone)
    for j in range(0,int(indep.length),27):
        for d in [-1,1]:
            p,v=indep.point(j+(12 if d<0 else 0),d*8.08,0,True)
            if abs(p.x)<23 or 114<p.x<160 or (d>0 and -61<p.x<-25):continue
            streetlamp(p,v,d,7.95,abs(p.x)<237)
    # Laura, Hogan, Bay streets
    Alignment('Bay',[(-706,212.7,.049),(-104,212.7,.049),(574,212.7,.049)]).street(14.131,2,34,3.3)
    Alignment('Laura',[(0,100,.046),(0,381,.046)]).street(9.21,1,32,2.748)
    for name,x,y0,y1,wid in [('Hogan',-123.46,-34,352,13.7),('Pearl',-355.4,-74,375,11.3),('Ocean',253,41,350,12.6),('W. Coast',-426.5,-98,355,10.28),('Hogan service',-275,-88,69,7.51)]:
        Alignment(name,[(x,y0,.042),(x,y1,.042)]).street(wid,1 if wid<13 else 2,31,3.61)
    Alignment('Hogan turn',[(-124.4,54,.045),(-118.2,83,.045),(-107,98,.045),(-89,102,.045),(-45,102,.045)]).street(8.31,1,0,0)
    for j in range(3):
        Alignment('West and east • '+str(j),[(-592,325+j*104,.043),(786,325+j*104,.043)]).street(12.6,1,54,2.888)
    for i in range(-5,7):
        if i in (-1,0,1,2):continue
        Alignment('North grid • '+str(i),[(i*112,119,.067),(i*112,574,.067)]).street(11.8,1,57,2.1)
    # Restore at-grade junctions over the finished curbs.
    for x,y,q in [(0,212.7,15),(-123.46,212.7,17.63),(-123.46,59.38,19.41),(-355.4,59.,17.),(253,99,17.6),(253,212.7,17.9),(-426,59.,16)]:
        box((x,y,.078),(q,q,.198),asphalt)
        for k in range(-6,7):
            for d in [-1,1]:
                box((x+k*.863,y+(q*.5-1.94)*d,.18),(.39,2.5,.006),thermo)
                box((x+(q*.5-1.94)*d,y+k*.863,.18),(2.5,.39,.006),thermo)
        for j in range(4):
            a=j*pi/2;u=Vector((cos(a),sin(a),0));v=up.cross(u)
            p=Vector((x,y,.083))+(u+v)*(q*.5+.237)
            top=p+up*6.583
            rod(p,top,.148,iron,9,.097)
            rod(p,p+up*.714,.21,iron)
            rod(top,top-u*10,.111,iron,10)
            for h in [5.44,8.87]:
                X=top-u*h
                box(X-up*.675,(.464,.399,1.37),green,a)
                for k in range(3):
                    ball(X+v*.208-up*(.248+.396*k),(.139,.089,.139),trafficglass if k==2 and j%2 else crimsonlight if k==0 and not j%2 else iron,7,5,a)
    group('Laura Street • brick apron and central garden')
    X,Y=.82,99.06
    for z0,z1,r,m in [(-.07,.22,15.348,concrete),(.219,.238,14.88,asphalt),(.238,.296,9.35,stone),(.294,.323,9.02,tile),(.322,.523,6.54,concrete),(.52,.603,6.01,turf)]:
        rod((X,Y,z0),(X,Y,z1),r,m,72)
    # A distant dark bronze silhouette, not a portrait.
    for x1,y1,z0,z1 in [(4.622,2.792,.58,.97),(4.1,2.378,.971,2.074),(4.314,2.421,2.075,2.29)]:
        box((X,Y,(z0+z1)*.5),(x1,y1,z1-z0),wallstone,-.24)
    bronze=mat('Center island • patinated casting','#4d5847',.43,.766)
    for j in range(4):
        x=X+(-1 if j<2 else 1)*.848;y=Y+(-1 if j%2 else 1)*.369
        rod((x,y,2.287),(x+(-.089 if j%2 else .184),y,3.823),.106,bronze,8,.176)
    ball((X,Y,3.858),(1.31,.581,.61),bronze,12,8)
    rod((X+.79,Y,3.763),(X+1.383,Y,4.855),.459,bronze,8,.248)
    ball((X+1.534,Y,4.864),(.493,.258,.214),bronze,9,6)
    ball((X-.1,Y,4.801),(.425,.466,.731),bronze,10,6)
    ball((X-.072,Y,5.663),(.217,.2,.24),bronze,8,6)
    for i in range(4):
        x=X+3.31*cos(i*pi/2);y=Y+3.31*sin(i*pi/2)
        light('Laura • bronze wash',(x,y,.902),'#ffcc8b',181,.36,(X,Y,3.794),41)
    for x in [-22.37,22.9]:
        for j in range(-7,8):
            box((x,99+j*.815,.062),(2.88,.393,.022),thermo)
    for x in [44,65,87,111]:
        for d in [-1,1]:
            flared_mark(x,98.64+d*4.99,pi if d>0 else 0)
    for j in range(15):
        box((36+j*1.14,99,.076),(.261,1.869,.025),double,.52)
    # Lawns around the western service wall and the bridge.
    group('Street datum • gardens')
    for outline in [[(-111,-28),(-101,-26),(-99,2),(-83,5),(-77,28),(-64,53),(-69,77),(-88,60),(-109,43)],
                    [(-158,-41),(-134,-45),(-134,46),(-154,45)],
                    [(98,-22),(133,-22),(125,4),(111,10),(98,13)],
                    [(101,38),(120,26),(121,49),(105,60)],
                    [(46,87),(98,66),(118,72),(111,88)],
                    [(22,81),(53,72),(62,61),(56,60),(44,66),(21,71)]]:
        solidpoly(outline,-.052,.171,stone)
        solidpoly(outline,.111,.104,turf)
    for x in [-474,-160,173,284,419,607]:
        y=margin(x)+10
        box((x,y,.075),(68 if x!=173 else 27,10,.151),turf)
    # Southbank Riverwalk behind the promenade.
    Alignment('Prudential',[(-210,-841,.074),(-97,-697,.074),(25,-602,.074),(173,-590,.074),(387,-554,.074),(711,-577,.074)]).street(15.62,2,37,3.69)
street_grid()


def approaches():
    group('North abutment • Main and Independent')
    def bp(dx,y,z=11.56):
        return (163.16+dx*cos(.1367)-y*sin(.1367),-141.05+y*cos(.1367)+dx*sin(.1367),z)
    # Continue the 4 lanes from the bridge object's engineering station 145
    ramps=[bp(0,145),(140.1,30.,10.723),(138.2,69,9.578),(138.04,106.,8.31),(138.04,132,6.68),(138.,177.,3.19),(138,206,.1)]
    bar=Alignment('N main approach',ramps)
    bar.bridge(17.32,1.426,True,24)
    south=[(288,-970,.039),(256,-816,1.9),(233,-675,6.2),bp(0,-419,10.8),bp(0,-383)]
    southern=Alignment('S main approach',south)
    southern.bridge(17.32,1.44,True,28)
    for k in [bar,southern]:
        for side in [-1,1]:
            k.stripe(.12*side,.113,double)
            k.dashes(3.574*side)
            k.band(7.934*side,1.424,0,.224,concrete)
            for sm in range(9 if side==1 else 21,int(k.length),28):
                p,v=k.point(sm,side*8.21,0,True)
                streetlamp(p,v,side,7.27,k==bar or sm>220)
    Alignment('Main',[(138,205,.062),(138,590,.062)]).street(17.28,2,38,3.4)
    Alignment('Main Street through',south+[bp(0,-359),bp(0,36),bp(0,130)]+ramps+[(138,590,.062)])
    rampw=Alignment('Independent • slip west',[(21,92.82,.113),(34,87.19,.87),(58,77.07,2.93),(85.54,64.88,5.07),(104,53.1,6.754),(121.7,36.22,8.803),(131.53,20.1,10.527),(137.1,4.53,11.548)])
    rampe=Alignment('Independent • slip east',[(149.9,9.477,11.48),(160.195,26.6,9.52),(181.73,47.63,6.673),(205.21,61.721,4.488),(253.72,86.877,1.73),(268.25,92.83,.146)])
    for h in [rampw,rampe]:
        h.bridge(6.2,1.092,True,19)
        for j in range(13,int(h.length)-8,24):
            p,v=h.point(j,-3.05,0,True)
            streetlamp(p,v,-1,6.19)
    alignment=Alignment('Ocean • arc',[(151.21,18.,11.3),(175.61,57.9,9.31),(211.9,96.68,8.049),(240.08,144,5.65),(251.601,201.1,.343)])
    alignment.bridge(10.046,1.22,True,21)
    alignment.dashes(0)
    for j in range(21,int(alignment.length)-8,27):
        p,v=alignment.point(j,4.87,0,True)
        streetlamp(p,v,1,7.41)
    # Faint spill under the approach. The abutment has an open service lane.
    for y in [23.,71.,120.]:
        light('North • access lane',(136.1,y,6.4),'#ecb679',458,.745)
    group('West • Acosta Bridge, rail viaduct')
    # No LED strip along the Skyway in 2018.
    western=Alignment('Acosta',[(-484,489,11.6),(-514,306,12.1),(-555,119,13.2),(-569,-32,15.9),(-540,-144,18.93),(-441,-261,22.7),(-307,-398,25.9),(-164,-539,23.61),(-35,-674,18.3),(38,-803,12.3),(79,-1010,9.4)])
    western.bridge(39.41,2.31,True,49)
    for d in [-1,1]:
        for w in (9.31,13.12):western.dashes(d*w,step=13,dash=4)
        western.band(d*5.44,.64,0,1.319,concrete)
        western.band(d*1.841,1.193,1.183,.713,metal)
        western.band(d*3.714,.213,.524,1.096,metal)
    western.band(0,8.48,0,.68,wallstone)
    for j in range(0,int(western.length),23):
        p=western.point(j)
        for side in [-1,1]:
            Q=western.point(j,side*5.4,0)
            R=western.point(j,side*8.4,9.762)
            rod(Q,Q+up*9,.084,metal)
            rod(Q+up*9,R,.069,metal)
            ball(R,(.755,.73,.282),sodium)
approaches()
