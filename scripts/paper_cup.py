from pathlib import Path
import numpy as np
from math import cos,sin
import math
base=Path(__file__).resolve().parents[1]
with np.load(base/'assets/portraits/knuckles.npz') as file:
    knuckle={k:file[k] for k in file.files}
with np.load(base/'assets/portraits/grip.npz') as file:
    qs=file['faces'].astype(int)
    sides=np.unique(np.sort(np.stack([qs.ravel(),np.roll(qs,1,axis=1).ravel()],axis=1),axis=1),axis=0)
    ii,jj=np.column_stack([sides,sides[:,::-1]]).reshape(-1,2).T
    count=np.bincount(ii,minlength=2021)
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-8)
def smooth(v):
    a=np.clip(v,0.,1.)
    return a*a*(3.-2.*a)
def hp_unit(arr):
    return arr/np.maximum(np.linalg.norm(arr,axis=-1)[...,None],1.e-11)
def bend_fingers(key,bones,scale):
    m=knuckle[key+'bind']
    z=hp_unit(np.diff(bones,axis=1))
    left=np.zeros_like(z)
    left[:,:,0]=1.
    left[0]=[0,1.,-.58]
    y=hp_unit(np.cross(z,left))
    x=np.cross(y,z)
    a=np.stack([x*scale,y*scale,bones[:,:-1],bones[:,1:]],axis=2)
    return m@np.vstack([a.reshape(-1,3),np.eye(3)*scale])

def fresh(key='f', thumb=(42.,-51.,27.,-50.,5.,-54.,-18.,-47.), rad=51.45, phal=(.205,.742,1.18,1.596), adjust=(0.,0.,0.,0.), spacing=21.86):
    # Cylindrical coordinates R (outward), U (wrap) and A (up).
    T=np.zeros((5,4,3))
    points=np.array(thumb).reshape(4,2)
    T[0,:,:2]=points
    T[0,:,2]=[32.,36.,37.,30.]
    for i in range(4):
        a,b,c,d=phal
        curve=np.array([a+(.025,-.049,-.042,.017)[i],
                        b+.011*cos(i),c+.013*i,d-.046*i-.056*int(i==3)])+adjust[i]
        r=rad-1.057*i+np.array([8.1,1.5,.3,-.33])
        T[i+1]=np.stack([r*np.cos(curve),r*np.sin(curve),spacing*(1.5-i)+np.array([-1.0*i,-.6,0.,-.85])],axis=1)
    Q=np.array([[0.,0.,1.],[-1.,0.,0.],[0.,1.,0.]])
    root=np.array([58.,-83.,0.])
    r=knuckle[key+'rest']*1000.
    p=root+r@Q
    g=(T-root)@Q.T
    q=bend_fingers(key,g*.001,1.014 if key=='f' else 1.031)@Q*1000.+root
    p[372:]+=smooth((r[372:,2:3]-3.)/30.)*(q-p[372:])
    return p.astype(float)

def press(p,repeat=5,soft=1.68,pad=.13):
    # Carry contact pressure around the edge of a finger, avoiding a flat
    # cut across the pad. Use the diameter at the height of each point.
    p=p.copy()
    t=p[:,2]
    rib=np.interp(t,[-51.,-43.,-41.,10.,17.,64.,81.],[36.,36.,37.,42.,41.,47.,48.])
    r=np.linalg.norm(p[:,:2],axis=1)
    signed=r-rib
    shift=soft*np.logaddexp(0.,(-signed-pad)/soft)
    for i in range(repeat):
        step=np.bincount(ii,weights=shift[jj],minlength=len(shift))/np.maximum(count,1)
        shift=np.maximum(shift,.971*step)
    p[:,:2]+=unit(p[:,:2])*shift[:,None]
    return p

def shaped(key='f',passes=5,step=.577,**k):
    p=press(fresh(key,**k),repeat=8,soft=1.11,pad=.29)
    thick=knuckle[key+'rest'][:,2]*1000.
    mask=step*smooth((thick-12.)/26.)*(1.-smooth((thick-111.)/28.))
    for i in range(passes):
        diff=np.stack([np.bincount(ii,weights=v[jj],minlength=len(v))/np.maximum(1,count) for v in p.T],axis=1)-p
        p+=diff*mask[:,None]
    return press(p,repeat=2,soft=.22,pad=.21)
