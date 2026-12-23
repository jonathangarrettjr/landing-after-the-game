"""Offline finger skinning. Localise every vertex against each of the
15 finger bones and palm of the CC0 upper extremity. Store its compact
barycentric frames independent of the instrument choreography."""
from pathlib import Path
import numpy as np,gzip
import os
os.chdir(Path(__file__).resolve().parents[1])
exec(Path('scripts/sleeveblocks.py').read_text(encoding='utf-8-sig').split('dest=Path')[0])
indices=np.unique(faces)
ord0=np.argsort(Q[indices,2],kind='stable')
indices=indices[ord0]
key='f'
def specs(key):
 sex='male' if key=='m' else 'female'
 source=.53*morph('caucasian-'+sex+'-young')+.25*morph('african-'+sex+'-young')+.22*morph('asian-'+sex+'-young')
 E,S,W,A,T=section(source)
 normal=normalized(np.cross(A,T))
 R=np.stack([np.cross(normal,T),normal,T],axis=1)
 scale=(.249 if key=='m' else .238)/np.linalg.norm(W-E)
 j=np.array([[joint(source,'finger-%d-%d'%(k,m)) for m in range(1,5)] for k in range(1,6)])
 return (source[indices]-W)@R*scale,(j-W)@R*scale
def smooth(x):
    x=np.clip(x,0.,1.);return x*x*(3.-2*x)
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1)[...,None],1.e-12)
def bases(bones):
    z=unit(np.diff(bones,axis=1))
    L=np.zeros_like(z)
    L[:,:,0]=1.
    L[0]=[0,1,-.58]
    y=unit(np.cross(z,L))
    x=unit(np.cross(y,z))
    return x,y,z
def section_weights(k,points,bones):
    # The base hand is an open half fist. Thumb is an independent branch
    # with additional weighting of the thenar eminence on the palm.
    x,y,z=bases(bones)
    V=(points[:,None,None,:]-bones[None,:,:-1,:])
    lengths=np.linalg.norm(np.diff(bones,axis=1),axis=2)
    u=np.sum(V*x,axis=3)
    v=np.sum(V*y,axis=3)
    t=np.sum(V*z,axis=3)
    lateral=u*u+v*v
    ax=t-np.clip(t,0.,lengths)
    dist=np.sqrt(lateral+ax*ax)
    finger=np.min(dist,axis=2)
    r=np.array([.014,.010,.010,.0098,.0087])
    # Overlap goes to the closest digit. Fade into the palm in the
    # proximal phalanges, keeping the webbing between fingers intact.
    closeness=np.exp(-(finger/(r*.96))**2*2.414)
    bias=np.exp(-(dist/.018)**2*2.86)
    palm=points[:,2]
    d0=np.clip((palm[:,None]-(bones[None,:,0,2]-.024))/.04,0.,1.)
    d0[:,0]=smooth((points[:,0]-.024)/.031)*smooth((points[:,1]+points[:,0]-.041)/.036)
    w=smooth(d0)*smooth((.041-finger)/.019)
    w[:,:]*=closeness/np.maximum(closeness.sum(axis=1,keepdims=True),1.e-8)
    # Share classification among one-ring neighbours at the knuckles only.
    adj=np.zeros((len(indices),12),int)
    neighbours=[set() for _ in indices]
    for f in np.load('assets/portraits/grip.npz')['faces'].tolist():
        for a,b in zip(f,f[1:]+f[:1]):neighbours[a].add(b);neighbours[b].add(a)
    for i,the in enumerate(neighbours):adj[i]=list(the)+[i]*(12-len(the))
    # Keep the tips completely independent. No averaging between adjacent fingers.
    for i in range(4):w=w*.439+w[adj].mean(axis=1)*.561
    wh=(1.-np.sum(w,axis=1))
    wp=w[:,:,None]*bias/np.maximum(np.sum(bias,axis=2,keepdims=True),1.e-13)
    coords=np.stack([u,v,1.-t/lengths,t/lengths],axis=3)
    a=np.hstack(((wp[:,:,:,None]*coords).reshape(len(V),-1),wh[:,None]*points))
    # A nail bed is already a face group on each continuous fingertip.
    # Detect distal, dorsal polygons in their own local frame.
    tipvol=np.zeros((len(points),5))
    for j in range(1,5):
        yes=(abs(u[:,j,2])<.00525)&(v[:,j,2]<-.0025)&(t[:,j,2]>.0085)&(t[:,j,2]<lengths[j,2]-.002)&(w[:,j]>.81)
        tipvol[:,j]=yes
    head=np.load('assets/portraits/grip.npz')['faces']
    paint=np.where(np.max(np.sum(tipvol[head],axis=1),axis=1)>=3)[0]
    print('nails',len(paint),'shape',a.shape,'weighted',np.sum(w,axis=0).round(2))
    recon=a@np.vstack([np.stack((x,y,bones[:,:-1],bones[:,1:]),axis=2).reshape(-1,3),np.eye(3)])
    print('max err in mm',np.max(abs(recon-points))*1000)
    assert np.max(abs(recon-points))<2.e-5
    return a,paint
D={}
for tag in ['m','f']:
    v,j=specs(tag)
    a,p=section_weights(tag,v,j)
    cut=int(np.load('assets/portraits/grip.npz')['cut'])
    print(cut,v[cut,2],v[cut-1,2])
    D[tag+'bind']=a[cut:].astype('f')
    D[tag+'joints']=j.astype('f')
    D[tag+'nails']=p
    D[tag+'rest']=v.astype('f')
np.savez_compressed('assets/portraits/knuckles.npz',**D)
