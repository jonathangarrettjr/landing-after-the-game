"""Optional offline recovery of portrait UVs & dermal detail from the CC0 atlas.
The shipping asset pack contains only the remapped head islands used by the cast.
See Sources.md for credits. Requires the official system assets CC0 pack.
"""
from pathlib import Path
from zipfile import ZipFile
import os,sys,json,hashlib
import cv2
import numpy as np
base=Path(__file__).resolve().parents[1]
os.chdir(base)
dest=Path('assets/portraits')
dest.mkdir(exist_ok=True)
bundle=Path(sys.argv[1]) if len(sys.argv)>1 else Path('work/input/MH-CC0.zip')
assert hashlib.sha256(bundle.read_bytes()).hexdigest()=='b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107'
z=ZipFile(bundle)
data=Path('assets/people/base.obj').read_text().splitlines()
uv=np.array([[float(v) for v in row.split()[1:3]] for row in data if row.startswith('vt ')])
byface={tuple(int(v.split('/')[0])-1 for v in row.split()[1:]):[int(v.split('/')[1])-1 for v in row.split()[1:]] for row in data if row.startswith('f ')}
q=np.load('assets/Heads.npz')
fs=q['faces'][q['regions']<4]
F=q['vertices'][fs]
A=uv[[byface[tuple(x)] for x in F]]*2048
# Map only vertices up to the base of the neck. Reserve three pixels around each edge.
mask=np.zeros((2048,2048),np.uint8)
for f in np.rint(A).astype('i'):cv2.fillConvexPoly(mask,f,1)
n,l,sts,_=cv2.connectedComponentsWithStats(cv2.dilate(mask,np.ones((7,7),'B')))
assert n==6
labels=l[tuple(np.rint(A).astype('i').T[::-1])].T
assert (labels>0).all() and (labels-labels[:,0,None]==0).all()
origins={1:(735,0),2:(0,0),3:(735,267),4:(885,267),5:(735,456)}
B=np.zeros_like(A)
for i,origin in origins.items():
    keep=labels[:,0]==i
    pos=A[keep]-sts[i,:2]
    if i==5:pos=pos[:,:,::-1]
    B[keep]=pos+origin
dims=(1088,1408)
assert B.min()>0 and (B<dims).all()
np.savez_compressed(dest/'dermis.npz',uv=(B/dims).astype(np.float32))
P=q['caucasian-female-young'][fs].mean(axis=1)
x,y,h=P.T
cheek=(np.abs(x)>25)&(np.abs(x)<52)&(y>70)&(h>28)&(h<56)
forehead=(np.abs(x)<47)&(y>73)&(h>95)&(h<128)
neck=(h<-35)&(np.abs(x)<46)&(y>21)
U,V=np.floor(A.mean(axis=1)).astype('i').T
names=('young_caucasian','young_african','young_asian','middleage_caucasian','middleage_african','young_caucasian')
references={}
for gender in ['male','female']:
 for k,tag in enumerate(names):
    label=tag+'_'+gender+('2' if k==5 else '')
    filename=next(path for path in z.namelist() if path.startswith('skins/'+label+'/') and path.endswith('.png'))
    src=cv2.imdecode(np.frombuffer(z.read(filename),np.uint8),cv2.IMREAD_COLOR)[::-1]
    def get(zone):
        return np.rint(np.median(src[V[zone],U[zone],::-1],axis=0)).astype('i').tolist()
    color=np.uint8(get(cheek))
    canvas=np.full((*dims[::-1],3),color[::-1],dtype=np.uint8)
    for i,(u,v) in origins.items():
        x0,y0,w,d=sts[i,:4]
        ys,xs=np.where(l==i)
        target=(v+ys-y0,u+xs-x0) if i!=5 else (v+xs-x0,u+ys-y0)
        canvas[target]=src[ys,xs]
    label2=gender[0]+str(k+1)
    assert cv2.imwrite(str(dest/(label2+'.jpg')),canvas[::-1],[cv2.IMWRITE_JPEG_QUALITY,98,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    references[label2]=dict(source=filename,cheek=color.tolist(),forehead=get(forehead),neck=get(neck))
    print(label2, references[label2])
(dest/'colors.json').write_text(json.dumps(references,indent=2)+'\n')
