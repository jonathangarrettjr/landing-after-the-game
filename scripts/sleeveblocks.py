"""Offline crop of a continuous upper arm, forearm and hand.
Coordinates in the source are decimetres. A single skinned topology is fitted
to both arms. No whole-body texture is stored or embedded."""
from pathlib import Path
import os,json,sys,cv2
from zipfile import ZipFile
os.chdir(Path(__file__).resolve().parents[1])
from pathlib import Path
import numpy as np,gzip
b=Path("assets/people")
data=(b/'base.obj').read_text().splitlines()
V=np.array([l[2:].split() for l in data if l.startswith("v ")],float)
UV=np.array([[float(p) for p in l.split()[1:3]] for l in data if l.startswith('vt ')])
groups={};uvs=[]
for l in data:
 if l.startswith('g '):
  g=l.split()[1];groups[g]=[]
 if l.startswith('f '):
  groups[g].append([int(v.split('/')[0])-1 for v in l.split()[1:]])
  if g=='body':uvs.append([int(v.split('/')[1])-1 for v in l.split()[1:]])
body=np.array(groups['body'])
uvs=np.array(uvs)
def morph(tag):
 t=V.copy()
 Q=np.loadtxt(gzip.open(b/(tag+'.target.gz'),'rt'),ndmin=2)
 t[Q[:,0].astype('i')]+=Q[:,1:]
 return t
def joint(V,tag):return V[np.unique(groups['joint-l-'+tag])].mean(0)
def normalized(a):return a/np.linalg.norm(a)
def wristplace(P):
 W=joint(P,'hand')
 T=normalized(W-joint(P,'elbow'))
 N=normalized(np.cross(T,joint(P,'finger-2-1')-joint(P,'finger-5-1')))
 S=np.cross(N,T)
 R=np.array([S,N,T]).T
 Q=(P-W)@R
 return Q,R
P=morph('caucasian-male-young')
Q,R=wristplace(P)
def section(P):
 S=joint(P,'shoulder'); E=joint(P,'elbow'); W=joint(P,'hand')
 A=normalized(E-S);T=normalized(W-E)
 return E,S,W,A,T
E,S,W,A,T=section(P)
Y=(P-E)@A
Z=(P-E)@T
N=normalized(np.cross(A,T))
X=(P-E)@N

ok=((Y>-1.836)&(np.linalg.norm(P-E-Y[:,None]*A,axis=1)<.827)&(Y<.92))|((Q[:,2]>-2.94)&(np.linalg.norm(Q[:,:2],axis=1)<1.27))
use=ok[body].all(1)
faces=body[use];handuv=UV[uvs[use]]

dest=Path('assets/portraits')
# Per-corner coordinates preserve the actual UV seams at the wrist and palm.
mask=np.zeros((2048,2048),'B')
for q in np.rint(handuv*2048).astype('i'):cv2.fillConvexPoly(mask,q,1)
n,l,sts,ct=cv2.connectedComponentsWithStats(cv2.dilate(mask,np.ones((7,7),'B')))
assert n==3
fidx=l[tuple(np.rint(handuv[:,0]*2048).astype('i').T[::-1])]
uv1=handuv*2048
for i,offset in [(1,0),(2,394)]:
    uv1[fidx==i]+=np.array((0,offset))-sts[i,:2]
uv1/=[416.,704.]
assert uv1.min()>=0 and uv1.max()<1
pack=ZipFile(sys.argv[1] if len(sys.argv)>1 else 'work/input/MH-CC0.zip')
refs=json.loads((dest/'colors.json').read_text())
table={}
for key in ['f1','m1','f2','m2']:
    z=cv2.imdecode(np.frombuffer(pack.read(refs[key]['source']),np.uint8),cv2.IMREAD_COLOR)[::-1]
    canvas=np.full((704,416,3),np.uint8(refs[key]['neck'][::-1]),np.uint8)
    for i,offset in [(1,0),(2,394)]:
        y,x=np.where(l==i)
        canvas[offset+y-sts[i,1],x-sts[i,0]]=z[y,x]
        if i==2:table[key]=np.median(z[y,x,::-1],axis=0).round().tolist()
    assert cv2.imwrite(str(dest/('arm-'+key+'.jpg')),canvas[::-1],[cv2.IMWRITE_JPEG_QUALITY,99])
# Encode a straight-arm basis with a smooth blend through the elbow.
indices=np.unique(faces)
ord0=np.argsort(Q[indices,2],kind='stable')
indices=indices[ord0]
ix=np.zeros(len(P),int);ix[indices]=np.arange(len(indices))
arrays=dict(faces=ix[faces],uv=uv1.astype(np.float32),cut=np.searchsorted(Q[indices,2],-.251))
def smooth(q):
    t=np.clip(q,0,1)
    return t*t*(3-2*t)
for key in ['m','f']:
    sex='male' if key=='m' else 'female'
    source=.53*morph('caucasian-'+sex+'-young')+.25*morph('african-'+sex+'-young')+.22*morph('asian-'+sex+'-young')
    E,S,W,A,T=section(source)
    normal=normalized(np.cross(A,T))
    elbow=np.linalg.norm(E-S)
    fore=np.linalg.norm(W-E)
    p=source[indices]-E
    lo=p@np.stack([np.cross(normal,A),normal,A],axis=1)
    hi=p@np.stack([np.cross(normal,T),normal,T],axis=1)
    q,_=wristplace(source)
    frame=q[indices]
    jweight=smooth((p@normalized(A+T)+.43)/.88)
    # Roll tapers to zero at the elbow. Finger bases are relative to wrist.
    twist=smooth((hi[:,2]/fore-.181)*1.37)
    hand=smooth((hi[:,2]/fore-.898)/.135)
    digits=smooth((frame[:,2]-.805)/.787)
    scale=(.249 if key=='m' else .238)/fore
    # Normalise the limb length only up to the wrist. Preserve finger length.
    upper=np.c_[lo[:,:2]*scale,lo[:,2]/elbow]
    lower=np.c_[hi[:,:2]*scale,np.minimum(1.,hi[:,2]/fore),np.maximum(0.,hi[:,2]-fore)*scale]
    arrays[key+'u']=upper.astype('f')
    arrays[key+'l']=lower.astype('f')
    arrays[key+'weights']=np.c_[jweight,twist,hand,digits].astype('f')
    print(sex,'aperture',upper[:,2].min(),'hand length',lower[:,3].max(), 'wrist split',arrays['cut'])
np.savez_compressed(dest/'grip.npz',**arrays)
(dest/'arms.json').write_text(json.dumps(table,indent=2))
