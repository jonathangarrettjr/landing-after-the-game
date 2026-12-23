"""Measure the opening in the encoded 4K film. The first eight seconds are continuous.

Run the studio audit first for camera-path.json and letterbox.json.
The sign test uses the gap between the bright lines of text at their common centre.
The bridge test follows the near sloping end post from the upper chord to the deck.
Both tests depend on lighting and can fail where the image is intentionally faded.
"""
from pathlib import Path
from math import sin,cos
import numpy as np, json,cv2,sys

root=Path(__file__).resolve().parents[1]
work=root/'work'
src=Path(sys.argv[1]) if len(sys.argv)>1 else work/'conform/Take_01.mp4'
def load(stem):
    return json.loads((work/(stem+'.json')).read_text(encoding='utf-8-sig'))
boxes=load('letterbox')
views={int(r[0]):r for r in load('camera-path') if r[1]==1}
assert list(views)==list(range(1,193))
def sight(cam):
    f,cut,*p=cam
    eye=np.array(p[:3])
    d=np.array(p[3:6])-eye
    d=d/np.linalg.norm(d)
    right=np.cross(d,[0,0,1])
    right/=np.linalg.norm(right)
    up=np.cross(right,d)
    # Same two joints as the ninth panel in through_truss.py.
    x=-7.429
    y=128.-(128.-56.35)/9
    def project(y,z):
        v=np.array([163.16+x*cos(.1367)-y*sin(.1367), -141.05+y*cos(.1367)+x*sin(.1367),z])-eye
        return np.array([1920.,1080.])+np.array([v@right,-(v@up)])*(p[6]*3840/36)/(v@d)
    return np.stack([project(y,24.818-6.353*(y/120.)**1.68),project(128.,11.681)])

def steel(im,cam):
    A,B=sight(cam)
    xy=np.linspace(A,B,61)
    x,y=np.rint(xy.T).astype(int)
    steps=np.arange(-2,3)
    data=im[y[:,None,None]+steps[None,:,None],x[:,None,None]+steps[None,None,:]].astype(float)
    b,g,r=np.moveaxis(data,-1,0)
    blue=np.max(b-np.maximum(g,r),axis=(1,2))
    mask=(blue<28.)
    longest=now=0
    for bit in mask.tolist():
        now=now+1 if bit else 0
        longest=max(now,longest)
    return [round(float(blue.min()),2),int(sum(mask)),longest,round(float(np.linalg.norm(A-B)),2)]

def lettering(im,boxes,first,second):
    x,y,r,b=boxes[second]
    span=boxes[first][1]
    h=y-span
    ymin=int(span)-2
    ymax=round(b)+3
    mid=im[ymin:ymax,round(x):round(r)]
    ys=np.arange(ymin,ymax)+.5
    line=mid.mean(axis=1)@np.array([.0722,.7152,.2126])
    v=lambda a,b:(ys>=a)&(ys<b)
    hi=line[v(span+.16*h,span+.66*h)].max()
    lo=line[v(y+.08*(b-y),b-.01*(b-y))].max()
    gap=line[v(span+.62*h,y+.25)].min()
    return [round(float(x),2) for x in [hi,lo,gap,min(hi,lo)-gap]]
def read():
    cap=cv2.VideoCapture(str(src),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,2])
    assert cap.isOpened() and cap.get(cv2.CAP_PROP_FRAME_COUNT)>=192
    rows=[]
    try:
        for n,v in views.items():
            ok,img=cap.read()
            assert ok and img.shape==(2160,3840,3)
            bb=boxes[str(n)]
            rows.append({'frame':n,'east':lettering(img,bb,'sushi','koja'),
                'west':lettering(img,bb,'american','grill'),'bridge':steel(img,v)})
    finally:cap.release()
    return rows
if __name__=='__main__':
    rows=read()
    # Ignore fade-in. Include every frame in which the architectural view is at normal brightness.
    scores=rows[20:]
    for name,idx in [('east',3),('west',3),('bridge',0),('bridge',2)]:
        a=[r[name][idx] for r in scores]
        print(name,idx,np.round(np.percentile(a,[0,5,50,95,100]),1).tolist(),'extrema',scores[np.argmin(a)]['frame'],scores[np.argmax(a)]['frame'])
    print('Examples',rows[20],rows[81],rows[-1])
    out=work/'screening'
    out.mkdir(exist_ok=True)
    (out/'opening.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
    # These thresholds are only useful for this framing and color treatment.
    # The 5x5 probe follows each of 61 locations on the same sloping post.
    # It can detect an interruption in the image, not certify a structural joint.
    assert all(x['bridge'][2] == 0 for x in scores), 'Inspect the blue end post'
    assert all(min(x['east'][3],x['west'][3])>36 for x in scores), 'Inspect the gable lettering'
    print('Passed',len(scores),'frames after the fade-in')
