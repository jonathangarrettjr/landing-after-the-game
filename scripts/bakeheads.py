from facetable import *
from PIL import Image,ImageDraw
import itertools
V=coords('caucasian-female-young')
ff=np.asarray(faces['body'])
aa=np.asarray(faces['helper-l-eyelashes-1']+faces['helper-r-eyelashes-1'])
# Find the neck loop and cheek, lip, ear and eyelid coordinates in canonical space.
U=V[ff]
keep=U[:,:,2].mean(1)>-82
keep &= (np.abs(U[:,:,0]).mean(1)<90)&(U[:,:,1].mean(1)>-130)
ff=ff[keep]
sets=[ff,aa]
def form(k):
    f=np.array(faces['helper-'+k]);q=V[f]
    print(k,len(f),q.mean((0,1)).round(2),q.min((0,1)).round(2),q.max((0,1)).round(2))
    sets.append(f)
for k in ['lower-teeth','upper-teeth']:form(k)
ALL=np.vstack(sets)
indices,con=np.unique(ALL.ravel(),return_inverse=True)
idx=con.reshape(ALL.shape)
print('head vertex,face',len(indices),len(ff),'boundary',V[indices].min(0),V[indices].max(0))
samples={}
for region in ['caucasian','african','asian']:
    for sex in ('female','male'):
        for age in ('young','old'):
            k=region+'-'+sex+'-'+age
            samples[k]=coords(k)[indices].astype('f')
    for expression in ['eye-left-closure','eye-right-closure','mouth-open','mouth-corner-puller','mouth-elevation','eyebrows-left-up','eyebrows-right-up']:
        k=region+'-'+expression
        if not (p/(k+'.target.gz')).exists():continue
        samples[k]=(delta(k)[indices][:,[0,2,1]]*[-100,100,100]).astype('f')
f=idx[:len(ff)]
P=V[indices]
C=P[f].mean(axis=1)
x,y,z=C.T
# Surface attribution is based on the unposed face, before applying any blend.
classes=np.zeros(len(idx),int)
classes[len(f):len(f)+len(aa)]=4
classes[len(f)+len(aa):]=5
# anatomical positions in the anterior plane, millimetres.
def categorize():
    global classes
    ax=np.abs(x)
    band=11.9+.33*(1-ax/24)
    lip=(ax<22.3)&(y>95.95-ax**2*.0125)&(z>band-6.7*(1-(ax/23)**2))&(z<band+4.617*(1-(ax/24)**2)+2.061*np.sin(ax*.21))
    back=(ax<27.3)&(y>41)&(y<92-ax**2*.016)&(z>4)&(z<21)&(np.linalg.norm(samples['caucasian-mouth-open'][f].mean(1),axis=1)>2.8)
    nostrils=(abs(ax-8.1)<3.15)&(y>99)&(y<109.3)&(z>34.4)&(z<38.33)
    eyelids=(abs(ax-28.8)<12.41)&(y>77)&(z>76.35-((ax-28.8)/6.13)**2)&(z<77.7-((ax-28.8)/6.13)**2)
    classes[:len(f)][back]=2
    classes[:len(f)][lip]=1
    classes[:len(f)][nostrils]=3
    classes[:len(f)][eyelids]=0
categorize()
def atlas(res=7):
    im=Image.new('RGB',(res*175,164*res),(18,20,24));d=ImageDraw.Draw(im)
    def xy(x,y,z):return ((x+87)*res,(130-z)*res)
    cols=['#ba8d62','#913332','#381924','#634434','#23212f','#f8ead7']
    for ii in np.argsort(y):
        if y[ii]<29:continue
        col=cols[classes[ii]]
        d.polygon([xy(*q) for q in P[f[ii]]],fill=col,outline=tuple([round(y[ii]*1.61)]*3))
    for k in range(-80,81,10):
        px,py=xy(k,0,0)
        for j in range(-30,130,10):
            xx,yy=xy(k,0,j)
            d.ellipse((xx-1,yy-1,xx+1,yy+1),fill='white')
            if k==0 or k==-70:d.text((xx+3,yy-4),str(j))
            if j in [120,-20]:d.text((xx,yy),str(k))
    im.save(root/'studies/facemapping.jpg',quality=94)
atlas(4)
# weights to bind eyebrows and moustaches to the deformed skin
from scipy.spatial import Delaunay
for region,curve in [('brows',[(12,89.3),(17,91.8),(23,93.96),(29,95.07),(35,95.84),(41,94.9),(47,92.83),(52,90.19)]),
                     ('whiskers',[(1,26),(6,25.9),(12,24),(15,22),(19,20),(22,17.3),(25,14.121)]),
                     ('lash',[(17.5,72.84),(19.8,75.1),(24.6,76.32),(29.3,76.814),(34.2,76.3),(38.45,75.5),(41,74.64)])]:
    I=np.where((P[:,1]>50)&(abs(P[:,0])<64)&(P[:,2]>1))[0]
    tri=Delaunay(P[I][:,(0,2)])
    Q=np.asarray([(a*d,z) for d in (-1,1) for a,z in curve])
    K=tri.find_simplex(Q)
    B=tri.transform[K]
    W=np.einsum('ijk,ik->ij',B[:,:2],Q-B[:,2])
    samples[region+'_i']=I[tri.simplices[K]].reshape(2,len(curve),3)
    samples[region+'_w']=np.c_[W,1-W.sum(1)].reshape(2,len(curve),3,1)
# Narrow and blend the neckline where it meets the collar.
samples['stubble'] = np.flatnonzero((y>21)&(z<3+np.maximum(0,abs(x)-24)*.96)&(z>-54)&(abs(x)<72)&(y<122))
np.savez_compressed(root/'assets'/'Heads.npz',faces=idx.astype('i'),regions=classes,vertices=indices,**samples)
