"""Generate 3D apparel texture panels. All artwork is drawn locally.
Linear RGB = wear, height and thread. One leg at a time from waist down.
"""
from pathlib import Path
import cv2
import numpy as np,math
out=Path(__file__).resolve().parents[1]/'assets'/'cloth'
out.mkdir(exist_ok=True)
def stitch(img,pts,value,w,d=0):
    for p,q in zip(pts,pts[1:]):
        p,q=np.array(p,float),np.array(q,float)
        n=max(1,int(np.linalg.norm(q-p)/d)) if d else 1
        for i in range(n):
            a=p+(q-p)*(i/n)
            b=p+(q-p)*((i+(.61 if d else 1.))/n)
            cv2.line(img,tuple(np.rint(a).astype('i')),tuple(np.rint(b).astype('i')),value,w,cv2.LINE_AA)
def selvedge(k):
    # In this coordinate system the outer seam is on both boundaries,
    # positive y is down, rear pocket at u=.25, front at u=.75.
    H,W=1344,896
    x=np.arange(W,dtype=np.float32)[None,:]
    y=np.arange(H,dtype=np.float32)[:,None]
    u=x/W;v=y/H
    turn=(u+.25)*math.tau
    rr=np.random.default_rng(4034+k)
    shorts=k in [2,3]
    def g(q):return np.exp(-(q*q))
    def noise(m,n):return cv2.resize(rr.normal(0,1,(m,n)).astype('f'),(W,H),interpolation=cv2.INTER_LINEAR)
    warp=noise(H,6)*.027+noise(10,W)*.041+noise(H,W)*.0526+noise(70,54)*.023
    bias=.035*np.sin(2.329*x+1.83*y)+.024*np.cos(1.871*x-2.471*y)
    # The very fine warp is almost vertical. The more pronounced floats
    # run on a bias across it and appear strongest on the raised knees.
    slub=noise(174,265)*.022+noise(18,330)*.018
    lay=2.137*x+1.392*y+1.312*noise(30,20)
    scrim=warp*.838+bias*.794+slub+np.sin(lay)*.022
    worn=(.058*noise(22,18)+.039*noise(49,38)+.021*noise(66,66))*g((u-.769)/.15)
    shade=.475+scrim+worn
    depth=.487+scrim*.52
    thread=np.zeros_like(shade,np.uint8)
    # A flecked sun-fade on the fronts of the thighs and over the knee.
    if not shorts:
        shade+=.151*g((u-.755+.012*np.sin(v*14.))/.159)*g((v-.31)/.186)
        shade+=.116*g((u-.772+.014*np.sin(v*31.))/.142)*g((v-.574)/.137)
        shade+=.081*g((u-.259)/.148)*g((v-.154)/.153)
    else:
        shade+=.062*g((u-.75)/.206)
    # Fine creases fan from the fly or hem, bunch at the knees and break
    # again over the laces. The denim follows the geometric folds.
    for j in range(36 if not shorts else 20):
        if shorts:
            b=rr.uniform(.019,.54) if j<14 else rr.uniform(.83,1.037)
            xc=rr.choice([.75,.23])
            mag=rr.uniform(.063,.19)
        elif j<11:
            b=rr.uniform(.139,.281);xc=.697;mag=rr.uniform(.08,.22)
        elif j<24:
            b=rr.uniform(.424,.616);xc=rr.choice([.71,.25]);mag=rr.uniform(.09,.26)
        else:
            b=rr.uniform(.846,1.016);xc=rr.uniform(.01,1.);mag=rr.uniform(.092,.248)
        slope=rr.uniform(-.117,.117)
        width=rr.uniform(.0024,.0113)
        crest=b+np.sin(1.31*turn+rr.uniform(0,6.28))*.015+np.cos(turn)*slope
        dis=v-crest
        a=mag*g((u-xc)/.172)
        # In front the patella pulls the warp taut. Keep sharper bunches
        # behind the leg and give each end its own origin on the side seam.
        if not shorts and 11<=j<24:
            n=j-11
            outside=(n%4<2)
            sign=-1. if outside else 1.
            if n in (1,3,8,11):
                dis=v-(b+.43*slope*np.sin(turn)+.026*np.sin(2*turn+n))
                a=(.063+.43*mag)*g((u-.242)/.167)
                width=.00574+.32*width
            else:
                x0=(.927 if outside else .573)+sign*(.018+.047*math.sin(n*1.98+k))
                along=(u-x0)*sign
                s0=(.401+.0227*n+.0192*math.sin(n*1.829+2*k))
                slope0=(.173+.154*math.sin(n*.541+k))*(1 if n%2 else -1.)
                dis=v-s0-slope0*along-(.0046+.0021*math.sin(3.17*n))*np.sin(23.*along+4.3*n)
                width=.00386+.00306*(1.+math.cos(2.351*n))
                a=(.116+.037*math.sin(n*3.164+k))*g(along/(.124+.022*math.cos(n*.39)))
                a*=g((u-.75)/.22)
        if not shorts and j<11:
            # Tiny marks on each side of the fly in the direction of pull.
            x0=.599+.111*math.sin(5.78*j+.7)
            q0=.231-.043*math.cos(j*.753+k)+.0036*j
            if j%3==1:
                x0=.888+.065*math.cos(j*2.62+k)
            span=u-x0
            dis=v-q0-(.166*math.sin(j*1.247+k)-.066)*span-.0041*np.cos((j+1)*2.6*span)
            a=mag*.71*g(span/.13)
            width=.00312+.62*width
        if not shorts and j>=24:
            # The lower panels hang from the calf. Keep the abrasion light
            # and short here, descending diagonally from a seam rather than
            # forming a band of parallel highlights above each shoe.
            n=j-24
            hand=(1. if n%2 else -1.)
            xc=(.51 if n%2 else .984) if n<8 else (.01 if n%2 else .487)
            s=hand*(u-xc)
            b=(.875+.0159*n+.012*math.cos(n*2.073+k)) if n<8 else .943-.024*(n-8)
            dis=v-b-(.544*math.sin(4.17*n+k)-.178)*s-.0043*np.sin(15.28*s+2.51*n)
            width=.00344+.00287*abs(math.sin(n*3.762+k))
            a=(.051+.029*math.sin(7.378*n+.8))*g((s-.065)/.116)
            a=a*g((v-.89)/.105)
        height=(g((dis-width*1.374)/(1.21*width))*.739-g(dis/width))*a
        shade+=height
        depth+=height
    if not shorts:
        # Short worn folds where bending concentrates at the inside seam.
        # Let some lines die out on the thigh and others part just above
        # the shin. A broad polished patch sits over the extended knee.
        wear0=.03*noise(36,43)+.031*noise(66,22)+.019*noise(241,78)
        shade+=wear0*g((u-.742)/.18)*g((v-.506)/.234)
        for j,(x0,h0,length,sign) in enumerate([
                (.616,.416,.166,.41),(.883,.457,.121,.29),
                (.614,.439,.091,.09),(.873,.641,.114,.197),
                (.659,.558,.155,.187),(.638,.608,.11,-.191),
                (.859,.611,.149,.174),(.628,.631,.197,-.141)]):
            x0=x0+.021*math.sin(3.761*k+1.343*j)
            h0=h0+.0138*math.cos(3.35*k-2.241*j)+.0057*k
            t=(u-x0)/length
            near=t if x0<.75 else -t
            rise=near*.183
            height=h0+sign*rise+.0046*np.sin(t*2.043+1.23*j)+.00164*np.sin(1.29*j-t*6.134)
            w=.0031+.0037*abs(math.sin(2.169*j+.818*k))+.0027*g(near-.31)
            delta=(v-height)/w
            amp=(.163+.068*math.cos(1.487*j+2.33*k))*g(t)*g((u-.75)/.21)
            wash=amp*(.624*g((delta-1.34)/1.281)-g(delta))
            shade+=wash
            depth+=wash*.75
        # Rubbed warp on the leading diagonal, especially above the knee.
        shade+=.062*g((u-.741+.018*np.cos(v*11.37))/.121)*g((v-.476)/.218)
    # Worn edge of the inner seam, shadow under outer twin needles.
    for x0 in [0,W//2,W]:
        dis=(x-x0+2*np.sin(y*.061))
        shade-=.204*g(dis/4.)
        shade+=.122*g((dis-8)/5.)+.114*g((dis+8)/5.)
        depth-=.264*g(dis/3.)
        depth+=.191*g((dis-8)/5.)
        if x0!=W//2:
            for off in [-7,9]:
                stitch(thread,[(x0+off,0),(x0+off,H)],210,2,8.4)
    for y0 in ([H-63,H-25] if shorts else [H-23,H-11]):
        dis=y-y0+.48*np.sin(x*.13)
        depth-=.243*g(dis/2.31)
        shade+=.173*g((dis+4)/3.1)
        shade-=.279*g(dis/2.63)
        stitch(thread,[(0,y0+4),(W,y0+4)],226,2,8.7)
    # Slant pockets, contrasting watch pocket, bar tacks and a double
    # line of topstitching split at the rear point.
    for line,tone in [([(876,88),(857,127),(822,154),(794,159),(775,160)],215),
                      ([(889,97),(869,136),(839,156),(801,169),(774,169)],246),
                      ([(105,103),(348,111),(336,249),(216,284),(111,235),(105,103)],244),
                      ([(117,117),(335,125),(324,240),(217,270),(123,228),(117,117)],221),
                      ([(107,143),(344,151)],204),
                      ([(120,183),(186,201),(221,227),(264,212),(327,198)],206),
                      ([(23,119),(407,77)],149)]:
        P=[(int(a),int(b*(1.636 if shorts else 1.))) for a,b in line]
        mask=np.zeros_like(thread)
        stitch(mask,P,255,4)
        val=cv2.GaussianBlur(mask,(11,11),2.31)/255.
        depth+=val*.31
        shade-=.191*val
        shade+=.114*np.roll(val,-5,axis=0)
        stitch(thread,P,tone,2,8.3)
    if k in (1,3):
        # Narrow turn-up and a side welt. The choice of drill or denim
        # belongs to the material, so the masks can be shared.
        Z=H-(119 if shorts else 56)
        shade+=.13*np.minimum(1,np.maximum(0,(y-Z)/16))
        shade-=.314*g((y-Z)/4.)
        depth+=.191*np.minimum(1,np.maximum(0,(y-Z)/15))
        stitch(thread,[(0,Z+13),(W,Z+13)],245,2,8.2)
    if k==3:
        P=[(37,481),(155,472),(167,896),(39,909),(17,881),(16,518),(37,481)]
        mask=np.zeros_like(thread)
        cv2.fillPoly(mask,[np.asarray(P,'i')],210)
        height=cv2.GaussianBlur(mask,(19,19),6.)/255.
        shade+=.06*height
        shade-=.33*np.maximum(0,np.roll(height,14,axis=0)-height)
        depth+=.21*height
        stitch(thread,P,239,2,8)
    canvas=np.stack([thread,np.uint8(np.clip(255*depth,2,250)),np.uint8(np.clip(255*shade,7,249))],axis=2)
    return canvas
if __name__=='__main__':
    page=np.vstack([np.hstack([selvedge(i) for i in (a,a+1)]) for a in (0,2)])
    assert cv2.imwrite(str(out/'Bluejeans.png'),page,[cv2.IMWRITE_PNG_COMPRESSION,2])
