"""Derive anatomical head surfaces and expression deltas from the CC0 hm08 base and public shape data. No add-on install."""
from pathlib import Path
import numpy as np, gzip
from collections import defaultdict
root=Path(__file__).resolve().parents[1]
p=root/'assets'/'people'
v=[];faces=defaultdict(list);group=''
for line in open(p/'base.obj',encoding='utf8'):
    if line.startswith('v '):v.append(list(map(float,line.split()[1:])))
    if line.startswith('g '):group=line.split()[1]
    if line.startswith('f '):faces[group].append([int(i.split('/')[0])-1 for i in line.split()[1:]])
v=np.array(v)
def delta(name):
    d=np.zeros_like(v)
    arr=np.loadtxt(p/(name+'.target.gz'))
    d[arr[:,0].astype(int)]=arr[:,1:]
    return d
def get(k):return np.unique(np.array(faces[k]).ravel())
def coords(name):
    V=(v+delta(name))[:,[0,2,1]]*[-100,100,100]
    ctr=V[get('joint-l-eye')].mean(0)
    ctr[0]=0
    return V-ctr+[0,74,73]
if __name__=='__main__':
    print([(k,len(i)) for k,i in faces.items() if not k.startswith('joint')])
    for nm in ['caucasian-female-young','african-female-young','asian-male-young','caucasian-male-young']:
        V=coords(nm)
        print(nm)
        for k in ['joint-l-eye','joint-head','joint-jaw','joint-neck','helper-l-eye','helper-eyebrow','helper-eyelashes']:
            if k not in faces: continue
            a=V[get(k)]
            print(k,len(a),np.round(a.min(0),2),np.round(a.max(0),2))
        a=V[get('body')]
        print('extents',np.round(a[np.argmax(a[:,2])],2), np.round(a[(a[:,2]>-34)&(a[:,1]>0)].max(0),2),np.round(a[a[:,2]>0].min(0),2))
        for z in [-90,-60,-35,-20,0,10,20,30,40,50,60,70,80,90,100,110]:
            aa=a[(np.abs(a[:,2]-z)<6)&(abs(a[:,0])<95)]
            if len(aa):print(z, int(aa[:,1].max()),int(aa[:,0].max()),int(aa[:,1].min()))

