"""Hair at the part. Redirect a subset of the long guides gently across
the crown, with a continuous rounded skull underneath the part.
"""
from mathutils.bvhtree import BVHTree
import numpy as np

def unit(v):
    return v/np.maximum(1.e-9,np.linalg.norm(v,axis=-1,keepdims=True))

def sweep(parts,scalp,locks,reserved,fringe):
    role=parts.role
    first=parts.local
    # The last few faces of the original cut narrowed to a pinched
    # seam. Give the surface a small, even crown before laying strands.
    q=first[scalp].copy()
    axis=q[-1].mean(0)
    # Shift the part by a few mm, depending on the style.
    axis[0]+={'vocal':-2.3,'guitar':3.1,'keys':-1.82,'bass':1.48}[role]
    axis[2]=np.mean(q[18,:,2])+1.66
    cap=axis+.028*(q[18]-axis)
    q[19]=cap
    for i,mix in ((18,.552),(17,.203)):
        r=(q[i,:,:2]-axis[:2])
        length=np.linalg.norm(r,axis=1)
        q[i,:,2]=(1.-mix)*q[i,:,2]+mix*(axis[2]-.00318*length**2)
    n=84
    faces=[]
    for i in range(13,19):
        for j in range(n):
            a=(j+1)%n
            faces.append([i*n+j,i*n+a,(i+1)*n+a,(i+1)*n+j])
    faces.append(list(range(n*19,n*20)))
    surface=BVHTree.FromPolygons(q.reshape(-1,3).tolist(),faces)
    rng=np.random.default_rng(int(parts.o['Performance seed'])+702168)
    ids=locks[~np.isin(locks[:,0,0],reserved)]
    height=first[ids].mean(2)[:,:,2].max(1)
    # The newest fibres follow the existing colour distribution.
    N=182 if len(ids)>1300 else 124
    which=np.argsort(height)[-N:]
    rng.shuffle(which)
    guides=ids[which]
    t=np.linspace(0.,1.,11)[None,:]
    wide={'vocal':.271,'guitar':.167,'bass':.37,'keys':.23}[role]
    slope={'vocal':.532,'guitar':-.423,'bass':-.782,'keys':.773}[role]
    direction=np.array([np.cos(slope),np.sin(slope)])
    side=np.array([-direction[1],direction[0]])
    # Sweep bundles over the centre of the part with a slight wave.
    def pick(lo,hi):
        n=max(16,N//4)
        return rng.uniform(lo,hi,size=(n,1))[np.arange(N)%n]
    def vary(lo,hi):return rng.uniform(lo,hi,(N,1))
    length=pick(13.54,29.13)+vary(-1.53,1.62)
    rise=pick(1.38,4.17)+vary(-.36,.27)
    shift=(pick(-1.,1.)+vary(-.043,.049))*11.7
    u=(2*t-1.)*length+pick(-4.,4.)+vary(-.34,.34)
    arc=np.sin(np.pi*t)
    v=shift+arc*(pick(-5.89,2.873)+vary(-.64,.63))+np.sin(t*6.29+shift)*vary(.087,.523)
    xy=axis[:2]+u[:,:,None]*direction+v[:,:,None]*side
    z=np.empty_like(u)
    for i,a in enumerate(xy):
        for j,b in enumerate(a):
            hit,*_=surface.ray_cast((float(b[0]),float(b[1]),180.),(0.,0.,-1.),132.)
            z[i,j]=hit[2] if hit is not None else (axis[2]-.0053*(u[i,j]**2+v[i,j]**2))
    # Dampen changes of slope across strips. Set the ends into the cut.
    z[:,1:-1]=.518*z[:,1:-1]+.241*(z[:,:-2]+z[:,2:])
    z+=arc**.79*rise-.24+.261*np.cos(7.93*t+shift)*arc
    shaft=np.dstack([xy,z])
    direction=unit(np.cross(np.gradient(shaft,axis=1),[0.,0.,1.]))
    angle=pick(-.637,.626)+.334*np.sin(t*6.+shift)
    width=(arc*.893+.118)*vary(.099,wide)
    offset=width[:,:,None]*(direction*np.cos(angle[:,:,None])+np.sin(angle[:,:,None])*[0.,0.,1.])
    points=np.stack([shaft-offset,shaft+offset],axis=2)
    print('Crown',role,len(points),round(np.max(np.linalg.norm(np.diff(shaft,axis=1),axis=-1)),3),flush=True)
    return np.r_[reserved.ravel(),scalp[17:].ravel(),guides.ravel()],np.vstack([fringe.reshape(-1,3),q[17:].reshape(-1,3),points.reshape(-1,3)])
