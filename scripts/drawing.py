"""Render a scale comparison from surfaces exported by orthographic.py.
Run with Python, NumPy, OpenCV and Pillow. The Z-buffer is computed from
the actual triangles separately for the south elevation and roof plan.
The colors classify surfaces for print. They do not sample the film.
"""
from pathlib import Path
import cv2 as cv
import numpy as np
import sys,math,json
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parents[1]
OUT=HERE/'work'/'orthographic'
SCRIPTS=HERE/'scripts'
FONTS=HERE/'assets'/'fonts'
PARTS=json.loads((OUT/'parts.json').read_text(encoding='utf-8'))
cv.setNumThreads(2)
obj=PARTS['objects']
palette=PARTS['materials']
data=np.memmap(OUT/'mesh.bin',mode='r',dtype=np.uint8)

# The two drawings share a horizontal scale and datum. Each stored colour
# is paired with the surface depth in 1/2048 metre steps.
XMIN=-470
XMAX=214
W=3420
ROWS={'elevation':(198,-8),'plan':(216,-210)}
scale=5
def rgb(code):
    return np.array([int(code[i:i+2],16) for i in (1,3,5)],np.float32)
def mix(a,b,u):
    return np.array(a)*(1-u)+np.array(b)*u
def color(slot,group,view):
    name,c,e=slot
    low=name.lower()
    c=np.power(np.maximum(0.,c),.4545455)
    v=min(1.,float(c@[.26,.59,.15]))
    cold='#2b5367';warm='#a5c4c1'
    if group in ('16','16a','20b','18','02b'):
        u=mix(rgb('#173349'),rgb('#90b4b6'),v**1.26*.89)
        if e>.32:
            tone=rgb('#f9c484') if c[0]>c[2] else rgb('#a3d8e6')
            u=mix(u,tone,min(1.,.21+.441*e))
        if 'turf' in low or 'grass' in low or 'lawn' in low:return rgb('#437067')
        if 'street' in low and 'sodium' in low:return rgb('#f79e4f')
        return u
    if group=='15':
        return mix(rgb('#28658f'),rgb('#a4dcff'),.24+min(.76,.74*v+.1*e))
    if group in ('01','20'):
        if 'copper' in low or 'peacock' in low:return rgb('#36807c')
        if any(q in low for q in ('paver','precast','brick','oyster','concrete')):
            return rgb('#577779') if view=='plan' else rgb('#779692')
        if e>1.:return rgb('#ffdb82')
        if 'bronze' in low:return rgb('#ffc792')
        return mix(rgb('#234852'),rgb('#6e9292'),v)
    if group=='11':
        return mix(rgb('#2b4a57'),rgb('#dfe7ce'),v)
    if group in ('02','03') and any(q in low for q in ('roof','standing seam','tangerine','copper seam','orange roof')):
        if 'vent' in low or 'tar' in low or 'gravel' in low or 'air hand' in low:return rgb('#6b8287')
        if c[0]>c[2]*1.12:return mix(rgb('#ae492a'),rgb('#ffa363'),v)
    if group=='08':
        if c[0]>c[2]*1.25:return rgb('#f76c56')
        return mix(rgb('#2d4c62'),rgb('#e6d3a5'),v)
    if 'glass' in low and e<.5:return rgb('#305569')
    if e>1.4:return rgb('#ffdda0')
    if c[0]>max(c[1]*1.29,c[2]*1.23) and group!='05':
        return mix(rgb('#9b4434'),rgb('#ff9e5a'),v)
    return mix(rgb(cold),rgb(warm),v)

def geo(part):
    group,title,start,n,m,_,_=part
    vertices=np.ndarray((n,3),dtype='<f4',buffer=data,offset=start)
    tri=np.ndarray((m,3),dtype='<i4',buffer=data,offset=start+12*n)
    mats=np.ndarray((m,),dtype='<i4',buffer=data,offset=start+12*n+12*m)
    return vertices,tri,mats

def pixels(buffer,a,b,c,ink):
    # Estimate triangle bounds in screen units. Work in small batches,
    # including clipped strips of the largest ground faces.
    H,WX=buffer.shape
    low=np.ceil(np.maximum(np.minimum(a[:,:2],np.minimum(b[:,:2],c[:,:2])),0)).astype(np.int32)
    top=np.floor(np.minimum(np.maximum(a[:,:2],np.maximum(b[:,:2],c[:,:2])),[WX-1,H-1])).astype(np.int32)
    u=b-a
    v=c-a
    det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    ok=np.flatnonzero((np.abs(det)>.0001)&(top>=low).all(1))
    if not len(ok):return
    l=low[ok]
    size=top[ok]+1-l
    length=np.prod(size,1,dtype=np.int64)
    end=np.cumsum(length)
    offset=end-length
    flat=buffer.reshape(-1)
    for idx in range(0,int(end[-1]),350000):
        k=np.arange(idx,min(end[-1],idx+350000),dtype=np.int64)
        part=np.searchsorted(end,k,side='right')
        m=ok[part]
        yy,xx=np.divmod(k-offset[part],size[part,0])
        xx+=l[part,0]
        yy+=l[part,1]
        rx=xx.astype(np.float32)-a[m,0]
        ry=yy.astype(np.float32)-a[m,1]
        left=(rx*v[m,1]-ry*v[m,0])/det[m]
        right=(ry*u[m,0]-rx*u[m,1])/det[m]
        keep=(left>=-.00001)&(right>=-.00001)&(left+right<=1.00001)
        mm=m[keep]
        depth=a[mm,2]+left[keep]*u[mm,2]+right[keep]*v[mm,2]
        key=(np.maximum(1.,(depth+1600.)*2048.).astype(np.uint64)<<32)|ink[mm]
        np.maximum.at(flat,yy[keep]*WX+xx[keep],key)

def project(view,S):
    high,low=ROWS[view]
    H=int((high-low)*scale)
    F=scale*S
    B=np.zeros((int(S*H),int(S*W)),np.uint64)
    tags=sorted({o[0] for o in obj})
    tables={t:np.array([color(m,t,view) for m in palette],np.float32) for t in tags}
    for j,item in enumerate(obj):
        group,title,off,n,m,lo,hi=item
        if lo[0]>XMAX or hi[0]<XMIN:continue
        if view=='plan' and (lo[1]>high or hi[1]<low):continue
        if view=='elevation' and (hi[1]<-213 or lo[1]>322):continue
        # The water surface is separate from the actual wall and pier edges.
        if title.startswith(('The St Johns','World','Northbank  |  night','West   |   disappearing')):continue
        p,t,slot=geo(item)
        q=p.copy()
        q[:,0]=(p[:,0]-XMIN)*F-.5
        q[:,1]=(high-p[:,1 if view=='plan' else 2])*F-.5
        if view=='elevation':q[:,2]=-p[:,1]
        for begin in range(0,len(t),100000):
            tri=t[begin:begin+100000]
            x,y,z=tri.T
            if view=='elevation':
                # Don't let approaches beyond the drawing cut the river face.
                centre=(p[x,1]+p[y,1]+p[z,1])/3
                use=(centre>=-213)&(centre<=322)
            else:use=np.ones(len(tri),bool)
            x=x[use];y=y[use];z=z[use]
            if not len(x):continue
            normal=np.cross(p[y]-p[x],p[z]-p[x])
            normal/=np.maximum(1e-7,np.linalg.norm(normal,axis=1,keepdims=True))
            if view=='elevation':
                lit=.79+.19*np.abs(normal[:,1])-.17*normal[:,0]*np.sign(-normal[:,1])
                lit*=1.-.29*np.clip((centre[use]-26)/280.,0.,1.)
            else:
                lit=.773+.193*np.abs(normal[:,2])-.227*normal[:,0]*np.sign(normal[:,2])
                lit+=.13*normal[:,1]*np.sign(normal[:,2])
            tones=tables[group][slot[begin:begin+len(tri)][use]]*lit[:,None]
            r,g,b=np.clip(np.rint(tones),0,255).astype(np.uint64).T
            packed=(r<<16)|(g<<8)|b|np.uint64((1+tags.index(group))<<24)
            pixels(B,q[x],q[y],q[z],packed)
        if not j%400:print(view,j,len(obj),flush=True)
    return B,tags


# Wash light along the sharp edge of the roof and separate the street
# facades. The line weights are in the units of the finished page.
def shade(view,buf,tags,S):
    h,w=buf.shape
    high,_=ROWS[view]
    W=w//S
    H=h//S
    graph=np.zeros((H,W,3),dtype=np.uint8)
    def tag(n):return (tags.index(n)+1 if n in tags else -1)
    K=cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*S+1,2*S+1))
    def read(y0,y1,dx,dy):
        val=buf[max(0,y0+dy):min(h,y1+dy)]
        d=np.zeros((y1-y0,w),np.float32)-1650
        offset=max(0,-y0-dy)
        d[offset:offset+len(val),max(0,-dx):min(w,w-dx)]=(val[:,max(0,dx):min(w,w+dx)]>>32).astype('f')*(1/2048.)-1600
        return d
    # Work on strips to keep the high resolution run within reach of
    # a laptop. Include a border for the depth and ink transforms.
    for row in range(0,H,46):
        pad=4
        ti=max(0,row-pad)
        bo=min(row+46+pad,H)
        a=ti*S;b=bo*S
        val=buf[a:b]
        key=((val>>24)&255).astype('i')
        z=(val>>32).astype('f')/2048.-1600
        col=np.stack([((val>>angle)&255).astype('f') for angle in (16,8,0)],axis=2)
        filled=key>0
        loc_x=(np.arange(w,dtype=np.float32)[None,:]+.5)/S
        loc_y=(np.arange(a,b,dtype=np.float32)[:,None]+.5)/S
        def grid(d,n,t=.63):
            return np.clip(t+.5/S-np.abs((d+n/2)%n-n/2),0,1/S)*S
        gx=loc_x+XMIN*scale
        gy=high*scale-loc_y
        if view=='plan':
            base=rgb('#0c293e')
            gridline=.56*np.maximum(grid(gx,100),grid(gy,100))+.6*np.maximum(grid(gx,500,.89),grid(gy,500,.89))
            backdrop=base+gridline[...,None]*rgb('#0c1114')
            backdrop+=np.exp(-np.abs(gy+330)/270)[...,None]*rgb('#050e0e')
            # A small amount of depth offset lets parallel roofs read
            # against flatter paving and lower canopies.
            under=np.maximum(z,-2.)
            sh=np.zeros_like(under)
            for dx,dy,ht,value in [(-2,2,1.5,.28),(-5,4,4,.27),(-8,6,8,.16),(-15,12,17,.16),(-23,18,33,.13)]:
                sh+=((read(a,b,dx*S,dy*S)-under)>ht).astype('f')*value
            shade=cv.GaussianBlur(sh,(0,0),.68*S)
            col*=1.-.33*shade[...,None]
            backdrop*=1.-.18*shade[...,None]
            highkey=(key==tag('02'))|(key==tag('03'))
            col[highkey]*=np.array([1.15,1.05,.99],'f')
            df=2.
        else:
            yline=.53*grid(gy,100)+.43*grid(gy,500,.94)
            vertical=.48*grid(gx,500)
            dim=np.exp(-np.maximum(0,gy)/460)
            backdrop=rgb('#0c2233')+(vertical+yline)[...,None]*rgb('#101821')+dim[:,:,None]*rgb('#0b1c23')
            backdrop[gy.ravel()<0]=rgb('#0f2d42')
            df=5.
        ledge=np.clip((z-cv.erode(z,K)-.41)/df,0,1)*filled
        outline=np.clip((cv.dilate(z,K)-z-.41)/df,0,1)
        result=np.where(filled[:,:,None],col,backdrop)
        result+=(rgb('#e3efdd')-result)*(.22*ledge)[...,None]
        result+=(rgb('#051722')-result)*(.56*outline)[...,None]
        area=cv.resize(np.clip(result,0,255).astype(np.uint8),(W,bo-ti),interpolation=cv.INTER_AREA)
        graph[row:row+46]=area[row-ti:row-ti+46]
    plate=Image.fromarray(graph)
    plate.save(OUT/(view+'.png'))
    return plate

def make(view,S):
    print('Preparing',view,S,flush=True)
    B,tags=project(view,S)
    print('Depth data',round(100*(B>0).mean(),2),'percent coverage',flush=True)
    return shade(view,B,tags,S)


def annotate():
    H=3972
    board=Image.new('RGB',(3600,H),'#071a29')
    pen=ImageDraw.Draw(board)
    paper='#fff0c9';mist='#bbd3cf';line='#355a67';river='#0b293f'
    orange='#ffad63';mint='#78e2cf';blue='#90c9ff';ink='#071a29';cool='#84a8b7'
    def text(x,y,word,n=28,color=paper,anchor='lm',face='b',key=None,stroke=0):
        file={'b':'Lato-Bold','r':'Lato-Regular','s':'CrimsonText-Regular','h':'CrimsonText-Bold'}[face]
        font=ImageFont.truetype(str(FONTS/(file+'.ttf')),n)
        pen.text((int(x),int(y)),word,font=font,fill=color,anchor=anchor,stroke_width=stroke,stroke_fill=key or ink)
    def bar(points,c,w=2):
        pen.line(points,fill=c,width=w,joint='curve')
    def dot(x,y,r,fill,outline=None,weight=2):
        pen.ellipse([x-r,y-r,x+r,y+r],fill=fill,outline=outline,width=weight)
    def flag(x,y,k,c=paper,size=27):
        dot(x,y,size+5,ink)
        dot(x,y,size,c)
        text(x,y,str(k).rjust(2,'0'),round(size*1.12),ink,'mm')
    def call(x,y,ox,oy,tag,k,c=mist,rev=False):
        direction=-1 if rev else 1
        path=[(x,y),(ox,oy)]
        bar(path,ink,8);bar(path,c,3);dot(x,y,8,c,ink,3)
        flag(ox,oy,k,c)
        text(ox+direction*45,oy,tag,32,paper,'rm' if rev else 'lm','b',ink,5)
    def grid(x0,y0,q=4):
        for i in range(q):
            pen.rectangle((x0+125*i,y0,x0+125*(i+1),y0+12),fill=(paper,ink)[i%2],outline=paper,width=2)
        for n in range(0,q+1,2):
            text(x0+125*n,y0+39,str(n*25)+(' m' if n==q else ''),26,mist,'mm')
    tx=lambda x:90+(x-XMIN)*scale
    elev=lambda x,z:(tx(x),290+(ROWS['elevation'][0]-z)*scale)
    plan=lambda x,y:(tx(x),1430+(ROWS['plan'][0]-y)*scale)
    text(90,51,'THE LANDING AFTER THE GAME',32,orange)
    text(3510,51,'JACKSONVILLE     /     OCTOBER 27, 2018',32,mist,'rm')
    text(84,135,'The Northbank in 2018',95,paper,'lm','h')
    text(3508,137,'From the CSX building to the lift bridge',48,paper,'rm','s')
    bar([(90,207),(3510,207)],line,3)
    for y,i,a,b,key,name in [(290,'01','RIVER ELEVATION','Looking inland from the St. Johns',orange,'elevation'),
                             (1430,'02','ROOF PLAN','Same horizontal scale   /   20 m grid',mint,'plan')]:
        text(90,y-42,i+'    /    '+a,31,key)
        text(3510,y-42,b,30,mist,'rm','r')
        img=Image.open(OUT/(name+'.png'))
        board.paste(img,(90,y))
        pen.rectangle((90,y,90+img.width,y+img.height),outline=line,width=3)
    # Positions are model metres relative to the centre of the fountain.
    sites=[
        (1,'CSX headquarters',-389,-109,66.2,255,555,mist),
        (2,'Omni',-241.66,113.53,63.,911,837,mist),
        (3,'One Enterprise Center',-178.1,105.49,90.5,1322,592,mist),
        (4,'Times-Union Center',-261,-19,27.,817,1068,mist),
        (5,'The Landing',-32,21,15.,2070,1008,orange),
        (6,'Wells Fargo Center',63,166,163.3,2706,364,mist),
        (7,'Main Street Bridge',155.5,-85.9,61.51,3031,771,blue),
    ]
    for i,label,x,y,h,u,v,c in sites:
        call(*elev(x,h+.55),tx(x),v,label,i,c,i in (4,5,7))
        flag(*plan(x,y),i,c)
    for v in (0,40,80,120,160):
        u,y=elev(-470,v)
        bar([(u,y),(u+18,y)],cool,3)
        text(u+33,y,str(v)+(' m' if v==160 else ''),24,mist,'lm','b',ink,3)
    # Place the bridge dimension line in the direction of the span.
    def bx(d,offset=0):
        return plan(163.16+offset*math.cos(.1367)-d*math.sin(.1367),
                    -141.05+offset*math.sin(.1367)+d*math.cos(.1367))
    for d in (-55.65,55.65):
        bar([bx(d,-15),bx(d,-41)],blue,2)
        x,y=bx(d,-36)
        dot(x,y,6,blue,ink)
    bar([bx(-55.65,-36),bx(55.65,-36)],blue,3)
    x,y=bx(0,-36)
    text(x-40,y-19,'111.3 m',36,blue,'rm')
    text(x-40,y+23,'Lift span',31,mist,'rm','r')
    grid(1921,3409)
    x,y=plan(-98,-147)
    text(x,y,'S T .   J O H N S   R I V E R',46,'#89bacc','mm')
    # North, per the site transform used for the source aerial.
    x,y=plan(-290,-177)
    dot(x,y,79,ink,cool,2)
    text(x,y+43,'N',29,mist,'mm')
    r=math.radians(-12.75)
    def rose(u,v):return x+u*math.cos(r)-v*math.sin(r),y-9+v*math.cos(r)+u*math.sin(r)
    pen.polygon([rose(0,-49),rose(32,29),rose(0,13),rose(-32,29)],fill=paper)
    pen.polygon([rose(0,-49),rose(0,13),rose(-32,29)],fill=mint)

    # Move each leader away from the centreline before it reaches the shore.
    for chain,word,tone,reverse in [([(0,0),(-10,0),(-12,-2),(-12,-39),(-36,-60)],'Fountain',mint,True),
                                   ([(2,-20),(10,-20),(12,-22),(12,-42),(30,-60)],'Sleiman Riverfront Stage',orange,False)]:
        path=[plan(*k) for k in chain]
        bar(path,ink,9);bar(path,tone,3)
        dot(*path[0],8,tone,ink,3)
        u,v=path[-1]
        text(u-17 if reverse else u+17,v,word,32,tone,'rm' if reverse else 'lm','b',ink,5)
    # Set the road names on their corresponding centre lines.
    for xx,yy,word in [(-236,58.68,'W A T E R    S T R E E T'),(65,98.8,'I N D E P E N D E N T    D R I V E')]:
        text(*plan(xx,yy),word,28,'#c6d8ce','mm','b','#142e42',4)
    for xx,yy,word in [(-123.46,142,'H O G A N    S T R E E T'),(0,157,'L A U R A    S T R E E T')]:
        tile=Image.new('RGBA',(430,64))
        face=ImageFont.truetype(str(FONTS/'Lato-Bold.ttf'),26)
        ImageDraw.Draw(tile).text((215,32),word,font=face,fill=mist,anchor='mm',stroke_width=4,stroke_fill='#132d40')
        tile=tile.transpose(Image.Transpose.ROTATE_90)
        pt=plan(xx,yy)
        board.paste(tile,(int(pt[0]-32),int(pt[1]-215)),tile)
    def note(x,title,a,b):
        text(x,3643,title,48,paper,'lm','h')
        text(x,3711,a,31,mist,'lm','r')
        text(x,3758,b,31,mist,'lm','r')
    note(90,'From the aerial','The 2017 Duval County aerial guided the building','footprints, shoreline and bridge alignment.')
    note(1272,'From the photographs','Roof profiles, railings and storefronts draw on views','from 1987 to 2018. The bridge inventory gives the span.')
    note(2440,'From the model','The fountain sets the origin. Heights, setbacks and','stage details are estimates. Crowds and trees are omitted.')
    bar([(90,3848),(3510,3848)],line,3)
    text(90,3904,'Orthographic views from the Blender scene    /    Sources and limits in Sources.md',30,mist,'lm','r')
    text(3510,3904,'SITE     /     01',30,orange,'rm')
    dest=HERE/'gallery'
    dest.mkdir(exist_ok=True)
    board.save(dest/'Northbank.png',dpi=(300,300))
    print('Saved',board.size,len(obj),'parts',sum(q[4] for q in obj),'triangles',flush=True)


if __name__=='__main__':
    options=sys.argv[1:]
    if 'letter' not in options:
        factor=int(next((t for t in options if t.isdigit()),'2'))
        assert 1<=factor<=4
        both=not any(t in ROWS for t in options)
        for name in ROWS:
            if both or name in options:make(name,factor)
    if 'draft' not in options:
        annotate()
