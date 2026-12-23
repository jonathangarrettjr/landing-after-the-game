"""Draw a print companion from the measured camera tracks exported by
flightcheck.py. Reads frame positions and site dimensions, no render images."""
from pathlib import Path
from math import pi,cos,sin,atan2,hypot
import math,json,numpy as np,ast
from PIL import Image,ImageFont,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'scripts'
OUT=ROOT/'gallery'
FONTS=ROOT/'assets'/'fonts'
OUT.mkdir(exist_ok=True,parents=True)
xyz=np.array(json.loads((ROOT/'work'/'camera-path.json').read_text()))
assert xyz.shape==(3072,9)
S=2;W=2600;H=1850
ink='#071a29';paper='#fff0c9';secondary='#bbd3cf';line='#335562';land='#1b3a42';road='#416066';river='#0b293f'
orange='#ffad63';mint='#78e2cf';blue='#8fbfff';rasp='#f9908c';gray='#89a8aa';bright='#ffdf82'
p=Image.new('RGB',(S*W,S*H),ink)
draw=ImageDraw.Draw(p)
def pt(a):return tuple(int(round(x*S)) for x in a)
def path(v,c,w=2):
    draw.line([pt(a) for a in v],fill=c,width=max(1,int(w*S)),joint='curve')
def poly(v,c,edge=None,w=1):
    vs=[pt(a) for a in v]
    draw.polygon(vs,fill=c)
    if edge:path(list(v)+[v[0]],edge,w)
def rect(v,c,edge=None,w=1):
    x,y,r,t=v
    draw.rectangle([pt((x,y)),pt((r,t))],fill=c,outline=edge,width=max(1,int(w*S)))
def dot(x,y,r,fill=None,edge=None,w=1):
    draw.ellipse([pt((x-r,y-r)),pt((x+r,y+r))],fill=fill,outline=edge,width=max(1,int(S*w)))
def text(x,y,word,n=28,color=paper,align='lm',face='b',bg=None,stroke=0):
    file={'b':'Lato-Bold','r':'Lato-Regular','s':'CrimsonText-Regular','h':'CrimsonText-Bold'}[face]
    f=ImageFont.truetype(str(FONTS/(file+'.ttf')),int(S*n))
    draw.text(pt((x,y)),word,font=f,fill=color,anchor=align,stroke_width=S*stroke,stroke_fill=bg or ink)
def centered(x,y,label,sz,color=paper,bg=ink,stroke=4):
    text(x,y,label,sz,color,'mm','b',bg,stroke)
def seq(a,b,n):return np.linspace(a,b,n+1)
def polar(a,r):return (r*sin(a),r*cos(a))
def door(X,Y):return (X*cos(-pi/8)+Y*sin(-pi/8),-X*sin(-pi/8)+Y*cos(-pi/8))
# Use the same river walls and streets in both drawings.
def expr(script,start):
    ln=next(l for l in (D/script).read_text(encoding='utf-8-sig').splitlines() if l.strip().startswith(start))
    return ast.literal_eval(ln[ln.index('['):ln.rindex(']')+1])
delta=expr('streets.py','indep=Alignment')
north=expr('shoreline.py','northpoints=')
south=expr('shoreline.py','southpoints=')
def bank(pts,l,r):
    return [(x,float(np.interp(x,*zip(*pts)))) for x in seq(l,r,192)]
def qbridge(dx,d):
    return 163.16+dx*cos(.1367)-d*sin(.1367),-141.05+dx*sin(.1367)+d*cos(.1367)
def points(a,b):return xyz[(xyz[:,1]>=a)&(xyz[:,1]<=b),2:5]
def distance(a,b):return np.linalg.norm(np.diff(points(a,b),axis=0),axis=1).sum()
def ticket(x,y,id,color,sz=20):
    dot(x,y,sz+3,ink);dot(x,y,sz,color)
    text(x,y,str(id),sz*1.18,ink,'mm','b')
def arrow(x,y,a,c,r=13):
    f=np.array([cos(a),sin(a)]);n=np.array([-sin(a),cos(a)])
    o=np.array([x,y])
    poly([o+f*r*1.25,o-f*r+n*r*.93,o-f*r*.53,o-f*r-n*r*.93],c,ink,1.6)
def ring(a,b,r1,r2):return [polar(t,r1) for t in seq(a,b,80)]+[polar(t,r2) for t in seq(b,a,80)]
def inset(b,k,cx,cy):
    x1,y1,x2,y2=b
    return lambda x,y:(cx+x*k,cy-y*k)
def stage_labels(x,y):
    text(x,y,'THE LANDING AFTER THE GAME',23,orange)
def route(m,a,b,color,arrows=(.65,),width=8):
    pts=points(a,b)
    v=[m(u,w) for u,w,z in pts]
    path(v,ink,width+6);path(v,color,width)
    for t in arrows:
        i=int(len(v)*t);x,y=v[i];X,Y=v[min(len(v)-1,i+4)]
        arrow(x,y,atan2(Y-y,X-x),color,width*1.48)
    return v
def drawing(b,m,k,detail=False):
    x1,y1,x2,y2=b
    cx,cy=m(0,0)
    left=(x1-cx)/k;right=(x2-cx)/k
    def M(v):return [m(x,y) for x,y in v]
    def stroke(v,c,w):path(M(v),c,w)
    def shape(v,c,edge=None,w=1):poly(M(v),c,edge,w)
    def box(x,y,r,s,c,edge=None,w=1):shape([(x,y),(r,y),(r,s),(x,s)],c,edge,w)
    rect(b,river)
    for y in range(-512,0,4 if detail else 12):
        yy=m(0,y)[1]
        if yy>=y2:continue
        path([(x1,yy),(x2,yy)],'#10334a',1.18)
    poly([(x1,y1)]+M(bank(north,left,right))+[(x2,y1)],land)
    if not detail:
        poly([(x1,y2)]+M(bank(south,left,right))+[(x2,y2)],land)
        stroke(bank(south,left,right),gray,2.21)
    stroke(bank(north,left,right),'#668484',4.92 if detail else 2.51)
    stroke(bank(north,left,right),'#92a9a4',1.1)
    # Civil datum and modest block outlines, all in local site metres.
    stroke(delta,road,k*13.8)
    stroke(delta,'#27454f',k*11.67)
    stroke(delta,'#657778',1.2)
    for X,Y in [(0,99),(-123.46,-31),(253,39)]:
        if left<X<right:stroke([(X,Y),(X,160)],road,k*10.)
    if not detail:
        stroke([qbridge(0,d) for d in (-320,292)],'#4176af',k*17.)
        stroke([qbridge(0,d) for d in (-320,292)],'#244e76',k*14.)
        for d in [-175,-119,-56,56,119,175]:
            stroke([qbridge(x,d) for x in (-10,10)],'#629ad2',5)
        for dx in [-7.33,7.33]:
            stroke([qbridge(dx,d) for d in (-164,164)],blue,2.6)
        for d in [-56,56]:
            for dx in [-7.33,7.33]:
                x,y=m(*qbridge(dx,d));rect((x-5,y-7,x+5,y+7),blue)
    for a in (-1,1):
        box(a*53,-24.48,a*(94 if a==1 else 102),1,'#4b4b45','#897361')
        for d in [57,63,69,76,82,88,93]:
            stroke([(a*d,-24.48),(a*d,1)],'#746255',1.74)
        box(a*25.3,-25.3,a*54.8,0,'#9f5341','#d67a50',1.7)
        for d in [32.7,40.06,47.42]:
            stroke([(d*a,-24.43),(d*a,0)],'#e99260',2.8)
    for a,b0,ca in [(-pi/2,pi/2,'#804a41'),(-.788,-.06,'#914c3c')]:
        r1,r2=(25.,59.86) if b0>0 else (56.,79.8)
        shape(ring(a,b0,r1,r2),ca,'#f29964',1.9)
        for t in seq(a,b0,48 if b0>0 else 18):stroke([polar(t,r1),polar(t,r2)],'#ad6449',1.19 if detail else .78)
    if detail:
        for radius in [26.8,41.68,47.6,58.6]:
            stroke([polar(t,radius) for t in seq(-pi*.5,pi*.5,128)],'#e09d70',2.69)
        for radius in [23.8,24.7,27.97]:
            stroke([polar(t,radius) for t in seq(-pi*.5,pi*.5,128)],'#dfb57b',1.64)
        shape([door(x,y) for x,y in [(-8.8,22),(-9,77),(9,77),(8.8,22)]],'#424749','#e0a06b',1.9)
        for side in [-1,1]:
            for i in range(3):
                stroke([door(1.18*side+i*2.04*side,y) for y in (33.84,44.65)],'#b29174',2.36)
            for j in seq(33.84,44.65,14):
                stroke([door(q*side,j) for q in (1.18,5.264)],'#967452',1.56)
            # Switchbacks either side of the concert.
            for y in [-16.,12.]:
                box(14.72*side,y,23.6*side,y+4.66,'#3c5957','#aa9b7c')
                for xx in seq(15.6,23.,11):
                    stroke([(xx*side,y),(xx*side,y+4.66)],'#82927d',1)
        for j in [0,1,2]:stroke([polar(t,79.8+.39*j) for t in seq(-.762,-.059,47)],'#edb97e',1.4)
    dot(cx,cy,4.31*k,'#226b7e','#8dbdc2',2.11)
    for r in [1.86,3.47]:dot(cx,cy,r*k,None,'#83b7be',1.13)
    box(-7.85,-23.76,7.85,-16.76,'#8a3947',rasp,2.1)
    if detail:
        for x in seq(-6.2,6.2,4):dot(*m(x,-23.91),4,bright)
        for xy in [(-2.66,-18.82),(0,-18.19),(2.53,-18.94),(-.63,-22.1),(4.84,-21.92)]:dot(*m(*xy),4,paper)
        for x in (-54.,-45.,-30.,-16.,0.,15.,31.,47.,62.):
            y=float(np.interp(x,*zip(*north)))
            stroke([(x-6,y-1.3),(x+6,y-1.3)],'#69868b',3.)
            stroke([(x+6,y-.2),(x+6,y-4)],'#69868b',2.9)
    else:
        for x in (-92.,-58.,-29.,-11.,24.,49.,89.):
            y=float(np.interp(x,*zip(*north)))
            stroke([(x-6.,y-.9),(x+6.,y-.9)],'#bfa784',3.6)
    # Paths stop at the edge of each drawing.
# Main sheet. Routes are index ranges in the inspected Blender file.
a=(80,282,1080,1498);b=(1146,282,2520,1498)
l=1.82;r=7.76
M=inset(a,l,519,549);N=inset(b,r,1844,1108)
# Limit each vector diagram to its own panel.
def plot(bounds,project,scale,detail=False):
    global p,draw
    sheet=p
    p=Image.new('RGB',(S*W,S*H),ink)
    draw=ImageDraw.Draw(p)
    drawing(bounds,project,scale,detail)
    box=pt(bounds)
    sheet.paste(p.crop(box),box)
    p=sheet
    draw=ImageDraw.Draw(p)
plot(a,M,l)
plot(b,N,r,True)
# Map labels and directional symbols.
for current,k,X,Y,scale in [(M,l,160,868,100),(N,r,1228,460,20)]:
    dot(X,Y,39,ink,gray,1.5)
    v=-pi/2-.20944
    arrow(X-2,Y-9,v,paper,17)
    centered(X,Y+18,'N',18,secondary)
    px,py=X-27,Y+85
    path([(px,py),(px+k*scale,py)],paper,4)
    for xx in (px,px+k*scale/2,px+k*scale):path([(xx,py-7),(xx,py+6)],paper,2)
    text(px,py+25,str(scale)+' m',20,secondary)
# Geographic context.
centered(607,337,'N O R T H B A N K',25,secondary,land,2)
centered(902,1453,'S O U T H B A N K',22,secondary,land,2)
centered(469,1113,'S T .   J O H N S   R I V E R',31,'#8fbbc9',river,4)
text(884,650,'Main Street',24,blue,'lm','b',river,3)
text(884,681,'Bridge',24,blue,'lm','b',river,3)
path([(866,668),M(152,-80)],blue,1.22)
text(123,483,'Jacksonville',25,paper,'lm','b',land,2)
text(123,515,'Landing',25,paper,'lm','b',land,2)
path([(272,511),M(-56,19)],paper,1.57)
for i,c0 in [(1,blue),(2,blue),(3,blue),(4,orange),(5,orange),(6,orange)]:
    v=route(M,i,i,c0,(.73,) if i!=5 else (),7.38)
    x,y=v[0]
    if i==1:
        ticket(x,y,'01',c0,22)
        text(x-43,y,'0:00   Across the river',24,paper,'rm','b',river,4)
    elif i==2:
        ticket(x,y,'02',c0,22)
        text(x-8,y+50,'0:08   Lift span',23,paper,'mm','b',river,4)
    elif i==3:
        ticket(x,y,'03',c0,22)
        text(526,969,'0:14   Above the roof',24,paper,'mm','b',river,4)
    elif i==4:
        ticket(x,y,'04',c0,22)
        text(589,724,'0:23   Along the docks',24,paper,'mm','b',river,4)
    elif i==5:
        path([(x,y),(x-34,y+53),(x-88,y+53)],orange,2)
        ticket(x-109,y+53,'05',c0,22)
        text(x-109,y+104,'0:35   West promenade',24,paper,'mm','b',river,4)
    else:
        ticket(x,y,'06',c0,22)
        text(x-47,y-5,'0:39   Approach',23,paper,'rm','b',land,3)
# Position labels on the architectural drawing.
centered(2139,341,'I N D E P E N D E N T    D R I V E',22,paper,'#27454f',3)
centered(2169,1007,'Fountain',28,secondary,land,3)
path([(2103,1018),(2054,1049),(1881,1100)],secondary,1.5)
centered(2131,1234,'East pavilion',24,paper,'#844332',4)
centered(1533,1234,'West pavilion',24,paper,'#844332',4)
centered(1830,1431,'R I V E R W A L K',24,'#a9ced5',river,3)
centered(2217,1383,'Sleiman Riverfront Stage',25,paper,river,4)
path([(2094,1363),(1968,1322),N(7.85,-20.4)],rasp,2.34)
text(2089,562,'UPPER LEVEL',21,'#97b4b4')
text(2089,605,'At the rail',46,paper,'lm','h')
text(2089,648,'1:11    /    Balcony',25,mint)
path([(2087,679),(2016,679),N(-12.9,19.6)],mint,1.54)
route(N,7,9,orange,(.103,.484,.785),10.7)
for i in [7,8,9]:
    x,y=N(*points(i,i)[0,:2])
    ticket(x,y,str(i).zfill(2),orange)
    if i==7:text(x+52,y-8,'0:45   Arrival',24,paper,'lm','b',land,3)
    elif i==8:
        path([(x+22,y),(x+220,y)],orange,1.5)
        text(x+236,y-1,'0:52   Entrance',24,paper,'lm','b',land,3)
    else:text(x-40,y-21,'1:00   Escalators',23,paper,'rm','b',ink,3)
route(N,10,10,mint,(.647,),8.41)
x,y=N(*points(10,10)[0,:2]);ticket(x,y,10,mint)
text(x-52,y-18,'1:06   Gallery',23,paper,'rm','b',ink,3)
route(N,11,11,mint,(.683,),8.47)
x,y=N(*points(11,11)[0,:2]);ticket(x,y,11,mint)
route(N,12,12,mint,(),6.91)
x,y=N(*points(12,12)[0,:2]);path([(x,y),(x-47,y-54),(x-81,y-54)],mint,2.)
ticket(x-100,y-54,12,mint,19)
text(x-133,y-53,'1:19   Front row',22,paper,'rm','b',land,3)
v=route(N,13,15,bright,(.159,.44,.773),11.28)
x,y=v[0];ticket(x,y,13,bright)
path([(x+21,y-1),(x+131,y-1)],bright,1.5)
text(x+140,y-2,'1:25   Follow the music',25,paper,'lm','b','#804a41',3)
x,y=N(*points(14,14)[0,:2]);ticket(x,y,14,bright,18)
x,y=N(*points(15,15)[0,:2]);ticket(x,y,15,bright,18)
route(N,19,19,rasp,(.56,),7.54)
x,y=N(*points(19,19)[-1,:2]);path([(x,y),(x+91,y-34),(x+134,y-34)],rasp,1.48)
ticket(x+154,y-34,19,rasp,18)
text(x+194,y-33,'2:02   Finale',24,paper,'lm','b',ink,3)
# The stage inserts sit just metres apart. Keep the inset legible.
for i in (16,17,18):
    # Rig 17 changes sides on the snare. Keep the two positions separate
    # so the map does not show a camera passing through the musicians.
    data=points(i,i)
    spans=np.split(data,np.flatnonzero(np.linalg.norm(np.diff(data,axis=0),axis=1)>.5)+1)
    for segment in spans:
        v=[N(x,y) for x,y,z in segment]
        path(v,ink,11.65)
        path(v,paper,5.65)
        dot(*v[0],5.21,paper)
path([(1860,1242),(1918,1228),(1918,1187)],paper,1.54)
text(1918,1168,'16–18',19,paper,'mm','b',land,2)
# Frame, title and notes. Keep margins clear of geometry outside the crop.
for x,y,w,h in [(0,0,W,282),(0,1498,W,H),(0,0,80,H),(1080,0,1146,H),(2520,0,W,H)]:
    rect((x,y,w,h),ink)
for v in [a,b]:rect(v,None,line,2.0)
stage_labels(82,62)
text(80,144,'From the Southbank to the stage',86,paper,'lm','h')
text(2516,74,'JACKSONVILLE     /     OCTOBER 27, 2018',23,secondary,'rm')
text(2518,145,'19 cameras    ·    3,072 frames    ·    2:08',36,paper,'rm','s')
path([(80,203),(2520,203)],line,1.7)
text(82,244,'01—06       RIVER & SKYLINE',23,blue)
text(1147,244,'07—19       INSIDE THE LANDING',23,orange)
text(2520,244,'Overhead projections of the camera paths',23,secondary,'rm','r')
def footer(x,title,subtitle,key,a,b,col):
    path([(x,1554),(x+58,1554)],col,7.)
    text(x+77,1554,key,23,col)
    text(x,1612,title,43,paper,'lm','h')
    text(x,1662,subtitle,26,secondary,'lm','r')
    t=len(points(a,b))/24.
    text(x,1706,'%d seconds    /    %.1f m of travel'%(t,distance(a,b)),25,col,'lm','b')
footer(80,'Through the doors','Continue up the escalators to the gallery.','0:45    /    07–09',7,9,orange)
footer(919,'Past the fountain','Walk with the two fans toward the band.','1:25    /    13–15',13,15,bright)
text(1754,1554,'1:52    /    16–18',23,paper)
text(1679,1612,'At the microphone',43,paper,'lm','h')
text(1679,1662,'Guitar, bass, drums and the singer in four shots.',26,secondary,'lm','r')
text(1679,1706,'10 seconds    /    24 fps',25,paper)
path([(1679,1554),(1737,1554)],paper,7.)
path([(80,1762),(2520,1762)],line,1.55)
text(82,1801,'Camera positions come from the Blender timeline. Distances include changes in height. The building outlines and street alignments are approximate.',23,secondary,'lm','r')
text(2518,1801,'01   /   01',23,orange,'rm')
p=p.resize((W,H),Image.Resampling.LANCZOS)
p.save(OUT/'Route.png',compress_level=8)
print(OUT/'Route.png',distance(7,9),distance(13,15))
