"""Rasterize an original short beard along hm08 jaw and philtrum.
All strokes live in head UV space. They follow the speech and expression keys.
"""
from pathlib import Path
import cv2
import numpy as np
root=Path(__file__).resolve().parents[1]/'assets'
dest=root/'portraits'
mesh=np.load(root/'Heads.npz')
F=mesh['faces'][mesh['regions']<4]
H=mesh['caucasian-female-young'][F]
U=np.load(dest/'dermis.npz')['uv']*[1088.,1408.]
# Barycentric rest positions and the local downward direction. Rasterize each
# triangle in isolation so the map does not bleed across UV islands.
world=np.full((1408,1088,3),-300.,np.float32)
directions=np.zeros((1408,1088,2),np.float32)
for s,t in zip(U,H):
    if t[:,2].min()>90. or t[:,1].max()<15:continue
    for tri in ([0,1,2],[2,3,0]):
        a=s[tri];V=t[tri]
        x,y=np.int32(a.min(0))
        x1,y1=np.ceil(a.max(0)).astype('i')
        if abs(np.linalg.det(a[1:]-a[0]))<1e-5:continue
        Y,X=np.mgrid[y:y1,x:x1]
        W=(np.stack((X,Y),axis=2)+.5-a[0])@np.linalg.inv(a[1:]-a[0])
        test=(W.min(axis=2)>-.02)&(W.sum(axis=2)<1.02)
        Y,X=Y[test],X[test]
        world[Y,X]=W[test]@(V[1:]-V[0])+V[0]
        dp=(V[1:]-V[0])
        d=np.array([np.sign(V[:,0].mean())*.23,-.13,-1.])@np.linalg.pinv(dp)@(a[1:]-a[0])
        directions[Y,X]=d/(np.linalg.norm(d)+1.e-6)
x,y,z=world.transpose((2,0,1))
X=np.abs(x)
def smoothstep(p,w):
    t=np.clip(.5+p/w,0,1)
    return t*t*(3-2*t)
def bell(xx,zz,r,v):
    return np.exp(-((X-xx)/r)**2-((z-zz)/v)**2)
# A trimmed heel behind the ear, short strokes on the lip, tapered cheek.
v=2.32+np.maximum(0,X-19.)*.503+.0056*np.maximum(0,X-15)**2
mask=smoothstep(v-z,19.)*smoothstep(z+30.,10.)*smoothstep(69.-X,19.)
mask*=smoothstep(y-30.,23.)
mask*=1.-.84*bell(9.,5.,14.,8.)
mask*=1.-.47*bell(0.,-4.,6.,4.)
mask=np.maximum(mask,.83*bell(62,37,8.,44.)*smoothstep(y-24.,15.))
mask=np.maximum(mask,.97*smoothstep(23.-X,9.)*np.exp(-((z-22.3+.012*X**2)/6.35)**2)*smoothstep(y-81,6.))
mask=np.maximum(mask,bell(19.,16.,7.3,7.7)*smoothstep(y-77,5.))
mask*=1.-.975*bell(0.,12.,18.,7.4)
mask*=smoothstep(57.-z,19.)*smoothstep(z+32.,16)
rng=np.random.default_rng(31087)
mask*=1.-.224*bell(23.,-7.,14.,17.)
mask=np.clip(mask*(.983+rng.normal(.0,.063,mask.shape)),0,1)
# Draw a slightly varied grain into a 3x working tile and area-sample it.
tile=np.full((1408*3,1088*3),255,np.uint8)
Y,D=np.where(mask>.01)
dirs=directions[Y,D]
for u,v,l,d,a,b in zip(D,Y,rng.uniform(1.4,4.18,len(Y)),dirs,rng.uniform(-.98,.97,len(Y)),rng.random(len(Y))):
    if b>.72*mask[v,u]:continue
    k=int(np.floor(255-243*mask[v,u]**.88))
    x1=int(round(u*3+rng.random()*2.866))
    y1=int(round(v*3+rng.random()*2.866))
    x2=x1+int(round(l*1.658*d[0]+a*1.27))
    y2=y1+int(round(l*1.658*d[1]+a*1.27))
    cv2.line(tile,(x1,y1),(x2,y2),k,1 if a>.118 else 2,cv2.LINE_AA)
grain=cv2.resize(tile,(1088,1408),interpolation=cv2.INTER_AREA).astype(np.float32)/255.
for tag in ('m1','m2','m3','m4','m5','m6'):
    im=cv2.imread(str(dest/(tag+'.jpg')))[::-1].astype(np.float32)
    coverage=cv2.GaussianBlur(mask,(9,9),1.21)
    t=1.-coverage[:,:,None]*np.array([.127,.136,.154])[None,None,:]
    p=t*(.442+.558*grain[:,:,None])
    img=np.uint8(np.clip(im*(.038+.962*p),0,255))
    cv2.imwrite(str(dest/(tag+'b.jpg')),img[::-1],[cv2.IMWRITE_JPEG_QUALITY,98,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
