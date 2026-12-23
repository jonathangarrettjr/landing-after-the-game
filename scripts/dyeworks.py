"""Offline printed wardrobe. Rebuilds the two packed cloth sheets using the OFL
typefaces in assets/fonts. Output channels in linear working space
R: relief, weave & self-shadow   G: thread A   B: thread B
"""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageFont,ImageDraw
import math,json
base=Path(__file__).resolve().parents[1]/'assets'
out=base/'cloth'
out.mkdir(exist_ok=True)
COLUMNS=4;ROWS=7
W,H=992,608
NAMES='1 2 3 5 7 8 9 10 11 12 15 17 21 22 24 27 32 34 44 51 88'.split()
SANS='Lato-Bold'
BLOCK='Anton-Regular'
BOOK='CrimsonText-Bold'
def glyph(s,font=BLOCK,spacing=0):
    f=ImageFont.truetype(str(base/'fonts'/(font+'.ttf')),235)
    im=Image.new('L',(int(f.getlength(s)+abs(spacing)*max(1,len(s))+395),518))
    d=ImageDraw.Draw(im)
    x=26
    for c in s:
        d.text((x,14),c,fill=255,font=f)
        x+=f.getlength(c)+spacing
    return im.crop(im.getbbox())
def paste(mark,tag,x,y,w,h,rim=0,front=True,corner=False):
    # Centre an inscription before embroidering its edge.
    a=np.uint8(tag.resize((w,h),Image.Resampling.LANCZOS))
    i=int(x-w/2);j=int(y-h/2)
    sel=slice(j,j+h),slice(i,i+w)
    G,B=mark if front else mark[::-1]
    tmp=np.zeros((H,W),np.uint8)
    tmp[sel]=a
    if rim:
        shape=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*rim+1,2*rim+1))
        cv2.max(B,cv2.dilate(tmp,shape),dst=B)
    cv2.max(G,tmp,dst=G)
    if rim:B[sel]=np.minimum(255-a,B[sel])
def keysign(frame,team,idx):
    G,B=frame
    home=team=='GA'
    place,teamword,nick=('ATHENS','GEORGIA','DAWGS') if home else ('GAINESVILLE','FLORIDA','GATORS')
    xl,xr=W//4,3*W//4
    def y(k):return int((1.51-k)*H/.71)
    if idx<len(NAMES):
        number=NAMES[idx]
        # Two weights of numbers, neutral athletic lettering and a woven hem label.
        for side,x in enumerate([xl,xr]):
            h=(.218 if side else .191)
            w=h*(.592 if len(number)==1 else 1.067)
            xx=glyph(number,BLOCK,21 if len(number)==2 else 4)
            paste(frame,xx,x,y(1.231 if side else 1.241),int(W*w*.937),int(H*h/.71),4)
            words=teamword if side else nick
            if idx%5==1 and side:words=nick
            text=glyph(words,SANS if side else BOOK,17 if side else 12)
            tw=198 if side else 123
            paste(frame,text,x,y(1.383 if not side else 1.391),tw,28 if side else 20,1 if side else 0)
            if not side:
                for f in (-1,1):
                    m=lambda h:f*h+x
                    cv2.line(G,(m(72),y(1.385)),(m(97),y(1.385)),248,2,cv2.LINE_AA)
                    cv2.line(B,(m(76),y(1.38)),(m(96),y(1.38)),245,2,cv2.LINE_AA)
        i=xl+116
        j=y(.902)
        cv2.rectangle(B,(i-29,j-12),(i+29,j+13),212,-1)
        cv2.rectangle(G,(i-27,j-10),(i+27,j+11),188,1)
        paste(frame,glyph('JAX  18',SANS),i,j,41,10)
        cv2.line(G,(xr-61,y(1.358)),(xr+61,y(1.358)),88,1)
    elif idx==21:
        # Broad arched collegiate tee.
        mark=glyph(teamword,BOOK,6)
        x=xl
        temp=np.zeros_like(G)
        a=mark.resize((261,54),Image.Resampling.LANCZOS)
        for j,col in enumerate(np.uint8(a).T):
            top=y(1.342)+int(18*(2*j/260-1.)**2)
            temp[top:top+54,x-130+j]=col
        G[:]=temp
        B[:]=cv2.dilate(temp,np.ones((5,5),'B'))-temp
        paste(frame,glyph(nick,BLOCK,16),x,y(1.228),119,31)
        for a in (-1,1):
            cv2.line(B,(x+a*69,y(1.228)),(x+a*112,y(1.228)),245,5,cv2.LINE_AA)
        paste(frame,glyph('FOOTBALL',SANS,39),x,y(1.171),119,14)
    elif idx==22:
        for x0,k0,r in [(xr,1.251,100),(xl+85,1.322,32)]:
            y0=y(k0)
            cv2.ellipse(B,(x0,y0),(r,int(.79*r)),0,0,360,210,max(2,int(.066*r)),cv2.LINE_AA)
            cv2.ellipse(G,(x0,y0),(int(.904*r),int(.71*r)),0,0,360,241,max(1,int(.033*r)),cv2.LINE_AA)
            paste(frame,glyph('G' if home else 'F',BOOK),x0,y0,int(.971*r),int(1.016*r),2)
        paste(frame,glyph(place+'   •   '+('GA' if home else 'FL'),SANS,18),xr,y(1.115),145,16)
    elif idx==23:
        # A local souvenir with the vertical lift bridge and a sunset on the St. Johns.
        x=xl
        yy=y(1.245)
        r=92
        cv2.circle(B,(x,yy),r,236,-1,cv2.LINE_AA)
        B[yy+7:]=0
        for h in range(-85,6,10):cv2.line(B,(x-r,yy+h),(x+r,yy+h),0,1+int((h+89)/25))
        for u in (-59,59):
            x0=x+u
            cv2.rectangle(G,(x0-10,yy-63),(x0+10,yy-61),255,-1)
            for i in [-1,1]:cv2.line(G,(x0+i*9,yy-63),(x0+i*9,yy+27),255,4)
            for p in range(-56,12,18):
                for a in (-1,1):cv2.line(G,(x0-9*a,yy+p),(x0+9*a,yy+p+18),255,2)
        cv2.line(G,(x-122,yy+4),(x+122,yy+4),255,5)
        cv2.line(G,(x-51,yy-9),(x+51,yy-9),248,3)
        for p in range(-47,48,16):
            cv2.polylines(G,[np.array([(x+p,yy+4),(x+p+8,yy-9),(x+p+16,yy+4)],np.int32)],False,236,2,cv2.LINE_AA)
        for h in range(7):
            dx=89-10*h
            cv2.line(B,(x-dx,yy+13+h*6),(x+dx,yy+13+h*6),210,2)
        paste(frame,glyph('JACKSONVILLE',SANS,14),x,yy+81,228,24,1)
        paste(frame,glyph('F L O R I D A',SANS),x,yy+109,104,13)
    elif idx==24:
        x=xl
        paste(frame,glyph(nick,BOOK,0),x,y(1.288),208,63,3)
        yy=y(1.223)
        cv2.fillConvexPoly(B,np.array([(x-110,yy),(x+108,yy-8),(x+92,yy+5),(x-100,yy+8)],'i'),245)
        paste(frame,glyph('SATURDAY   •   2018',SANS,4),x,y(1.179),142,14)
    elif idx==25:
        paste(frame,glyph(teamword[0],BOOK),xl+82,y(1.324),38,42,3)
    elif idx==26:
        paste(frame,glyph('THE  LANDING',SANS,8),xl+92,y(1.324),74,10)
        paste(frame,glyph('JACKSONVILLE',SANS,24),xl+92,y(1.305),56,5)
def build(rebuild=True):
    X=np.arange(W,dtype=np.float32)[None,:]
    Z=1.51-.71*np.arange(H,dtype=np.float32)[:,None]/H
    U=(X%(W/2))/(W/2)-.50
    phi=2*np.pi*X/W
    F=np.cos(phi)
    side=np.abs(F)
    def bell(x):return np.exp(-x*x)
    def soft(v):
        v=np.clip(v,0,1)
        return v*v*(3.-2*v)
    for team in ['GA','FL']:
        sheet=np.zeros((H*ROWS,W*COLUMNS,3),np.uint8)
        for idx in range(28):
            r=np.random.default_rng(idx+12278+int(team=='GA')*7345)
            jersey=idx<len(NAMES)
            G=np.zeros((H,W),np.uint8);B=np.zeros_like(G)
            keysign((G,B),team,idx)
            # Knit and batting, a drop shoulder seam, vented mesh, a sewn yoke.
            cloth=np.zeros_like(G,np.float32)+.684
            cloth+=r.normal(0,.019 if jersey else .031,G.shape)
            cloth+=.017*np.sin(X*2.19+Z*605)*np.cos(Z*1547)
            cloth+=.018*np.sin(Z*1621.+.57*np.sin(X*.131))
            if jersey:
                holes=np.cos(X*1.534+np.sin(Z*534.)*1.56)*np.cos(Z*1154.)
                cloth-=.089*soft((holes-.529)*2.27)*soft((1.363-Z)*200.)
                seam=1.416-.107*side**3.17
                d=Z-seam
                cloth-=.19*bell(d/.00191)
                cloth+=.066*bell((d+.0036)/.0021)
                cloth-=.107*bell((d-.0041)/.00119)*(.69+.31*np.sin(X*1.58))
                # The side panels wrap behind the arm.
                a=side-.858+.068*soft((1.3-Z)*6.7)
                cloth-=.181*bell(a/.0083)
                cloth+=.058*bell((a+.0164)/.0114)
                cloth-=.076*bell((a-.0142)/.0081)*(.62+.38*np.sin(Z*1318.))
                cloth-=.068*soft(a*131.)
            for j in range(10):
                sigma=r.uniform(.0021,.0073)
                intercept=r.uniform(.919,1.106) if j<7 else r.uniform(1.186,1.36)
                slope=r.uniform(-.121,.122)
                amp=r.uniform(.045,.124)
                start=intercept+F*slope+.029*np.sin(r.uniform(0,6.28)+phi*2.49)
                w=Z-start
                shape=(.278+.722*side**2) if j<7 else side**3
                shadow=bell(w/sigma)
                light=bell((w-.98*sigma)/(sigma*1.37))
                cloth+=amp*(light*.611-shadow)*shape
            for j in range(4):
                line=r.uniform(0,6.28)+Z*r.uniform(-2.22,2.28)
                fold=(np.sin(phi*5.7+line)*.51+np.cos(phi*7.1+Z*4.791+j*2.69)*.227)
                cloth+=.041*fold*soft((1.412-Z)*6.)
            cloth-=.026*soft((Z-1.41)*15.)+.089*soft((Z-1.19)*8.)*side**7
            # Thread edge relief, abrasion at the ink surface.
            art=np.maximum(B,G)
            seam=cv2.dilate(art,np.ones((3,3),np.uint8))-art
            cloth-=.073*seam/255.
            cloth+=.045*G/255.
            if not jersey:
                wear=np.clip(.931+r.normal(0,.11,G.shape),.46,1.)
                G[:]=G*wear;B[:]=B*wear
            R=np.uint8(np.clip(cloth*255,24,251))
            y=(idx//COLUMNS)*H;x=(idx%COLUMNS)*W
            sheet[y:y+H,x:x+W]=np.stack([B,G,R],axis=2)
        assert cv2.imwrite(str(out/(team+'.png')),sheet,[cv2.IMWRITE_PNG_COMPRESSION,4])
        print('Baked',team,flush=True)
    (out/'index.json').write_text(json.dumps(dict(columns=COLUMNS,rows=ROWS,width=W,height=H,style=NAMES),indent=2))
if __name__=='__main__':build()
