"""Set the drop of the folded hood and keep the cuffs closer to the wrist.
The hood, ribbing, pockets and ties remain in the animated garment mesh.
"""
import numpy as np
from drape import Pattern,unit,smooth,coordinates
from headroom import local

def seam(cut):
    # Nine points on the rear half of the lower edge of the collar rib,
    # in order from the left shoulder seam across the nape to the right.
    ix=np.arange(8,17)%16
    pins=np.rint(np.linspace(cut.n//2+1,cut.n-1,9)).astype(int)
    return ix,cut.torso[-2*cut.n:-cut.n][pins]

def hood(p,cut):
    center,axes=local(p,cut)
    length=.001*cut.s
    def take(v):return (p[v]-center)@axes.T/length
    def put(v,q):p[v]=center+(q@axes)*length
    ids=cut.extras[2*cut.n:2*cut.n+128].reshape(8,16)
    old=take(ids)
    phi=np.arange(16)*np.pi/8.
    x,y=np.cos(phi),np.sin(phi)
    out=old.copy()
    a=cut.phase
    tongue=np.maximum(-y,0.)
    # Taper the lower section so the fabric can fold against the spine.
    broad=.945+.037*np.cos(a)
    # Drop the centre of the opening, gathering the two sides toward the
    # back of the collar. The seams and centre fold vary by wearer.
    wave=np.sin(a)
    ridge=x+.12*wave
    crest=np.exp(-((ridge+.01)/.184)**2)
    groove=np.exp(-((ridge-.434)/.205)**2)+np.exp(-((ridge+.351)/.182)**2)
    diagonal=-x*wave
    wrinkle=np.array([1.,5.,11.2,10.4,7.,3.1])
    for k,(rx,ry,base,up) in enumerate([(37,14,-138,-174),(76,21,-149,-146),(100,33,-129,-96),(112,41,-105,-60),(102,53,-66,-19),(88,42,-42,-3)]):
        v=k/5.
        f=1.-v
        edge=1.47*np.sin(3.*phi+a)+1.64*np.cos(4.*phi+a+k*1.46)
        ang=phi+.131*np.sin(1.63*k+a)*tongue+.069*wave
        middle=2.74*np.cos(5.*ang+f-a)+3.1*np.sin(4.*ang+.55*k+a)
        centre=base+ry*y+middle*tongue
        centre+=wrinkle[k]*tongue*(groove-.81*crest)*.94
        out[k,:,0]=(rx*broad+edge)*np.cos(ang)+f*11.8*np.sin(a+.83*f)+4.*diagonal
        out[k,:,1]=centre+6.49*x**2*f
        out[k,:,2]=up+(8.*f+2.)*x*x+(1.+1.72*f)*np.cos(4.*phi+a+f)+edge
        out[k,:,2]-=np.array([3.,10.,25.,27.,39.,22.])[k]*tongue**2
        out[k,:,2]+=diagonal*(4.+4.*np.sin(v*3.1))-26.*np.maximum(0.,y)**2*v
    out[4,:,1]-=21.5*tongue
    out[4,:,0]+=(7.3+5.3*wave)*x*tongue
    out[5,:,1]-=22.*tongue
    out[4:6,:,2]-=4.17*np.sin(phi*2.06+.34*a)
    out[4:6,:,:2]=.132*old[4:6,:,:2]+.868*out[4:6,:,:2]
    # Lower the facing into the back of the collar, gathering the rim
    # and turning the upper fold in toward the inside of the garment.
    side=np.cos(phi)
    fore=np.maximum(y,0.)
    out[0,:,1]+=2.44
    out[0,:,2]+=8.5+3.7*np.cos(phi)
    out[1:4,:,1]+=np.array([2.8,5.2,4.3])[:,None]*(.92-x*x)
    out[1:4,:,2]+=np.array([2.31,4.6,3.8])[:,None]*np.cos(phi*3.92+a)
    out[4,:,0]=(.88+.05*tongue)*out[4,:,0]+1.61*wave
    out[4,:,2]+=6.78-4.4*np.cos(phi*2.)-4.7*wave*x
    out[4,:,1]+=(1.31+5.4*np.sin(phi*2.+a))*tongue
    out[5,:,0]=(71.3+1.27*np.cos(phi*2.-a))*x
    out[5,:,1]=39.4*y-30.-7.13*tongue**2
    out[5,:,2]=-8.17-25.38*tongue**3-17.*fore**2+2.76*x*wave
    # Roll the short corners down beside the collar and leave a
    # central valley between the two folds at the small of the hood.
    out[4,:,1]+=5.3*x**4
    out[4,:,2]-=10.7*x**4+3.6*fore
    out[4,:,2]-=5.73*tongue**4
    out[5,:,2]-=3.67*x**2
    out[1:4,:,1]+=np.array([2.1,6.37,8.31])[:,None]*tongue*(crest-.62*groove)
    # Carry the top of the folded hood to the base of the crew collar.
    # Keep the enclosed return behind the upper back, below the rib.
    ix,neck=seam(cut)
    root=take(neck)
    out[5,ix]=root
    out[5,1:8,0]=.964*out[5,ix[-2:0:-1],0]
    out[5,1:8,1]=np.linspace(root[-1,1],root[0,1],9)[1:-1]+6.*y[1:8]
    out[5,1:8,2]=np.minimum(-20.,np.linspace(root[-1,2],root[0,2],9)[1:-1])-7.8*y[1:8]
    out[4,:,2]=np.minimum(out[4,:,2],out[5,:,2]-9.4)
    out[4,ix,0]=.694*out[4,ix,0]+.306*root[:,0]
    out[4,ix,1]=.742*out[4,ix,1]+.258*(root[:,1]-38.-24.*tongue[ix])
    off=tongue[ix]
    out[4,ix,0]=.64*out[4,ix,0]+.36*x[ix]*105.
    out[4,ix,1]=.57*out[4,ix,1]+.43*(-78.-72.*off)
    out[4,ix,2]=root[:,2]-4.67-22.*off**3+1.85*np.sin(phi[ix]*3.+cut.phase)
    out[4,ix,0]+=(2.3+3.57*wave)*x[ix]*off**2
    out[3,ix,1]-=5.4+3.94*off
    out[3,ix,2]+=8.74+6.7*off
    # Let the fabric fall in soft, asymmetric gathers beneath the rolled edge.
    out[3,ix,1]+=.61*off*(6.53*crest[ix]-8.8*groove[ix])+3.19*x[ix]*off
    out[2,ix,1]+=.58*off*(5.76*crest[ix]-7.9*groove[ix])-2.71*x[ix]*off
    out[4,ix,2]-=6.8*off**2+2.58*off*np.sin(3.*phi[ix]+cut.phase)
    out[4,ix,1]+=5.68*off**4+3.68*off*np.sin(3.*phi[ix]+1.6*cut.phase)
    out[4,ix,0]+=.148*(root[:,0]-out[4,ix,0])
    out[3,ix,0]-=4.45*x[ix]
    out[6]=.925*out[4]+.075*out[5]
    out[7]=.78*out[4]+.22*out[5]
    out[6:,:,:2]+=np.stack([x,y],axis=1)*.59
    out[6:,:,2]+=.97
    put(ids,out)
    p[ids[5,ix]]=p[neck]
    # The pull cords follow four segments from the eyelet. Project each
    # knot to the actual chest instead of the idealised fabric profile.
    from mathutils.bvhtree import BVHTree
    t=cut.torso
    torso=take(t)
    front=BVHTree.FromPolygons(torso.tolist(),cut.surface,all_triangles=True)
    extras=cut.extras[2*cut.n+128:2*cut.n+248].reshape(2,60)
    for ids,sign in zip(extras,(-1,1),strict=True):
        cord=ids[:32].reshape(4,2,4)
        grommet=ids[32:52]
        welt=ids[52:].reshape(4,2)
        ref=take(grommet)
        seat=ref.mean(0)
        knots=[]
        psi=.831*sign+a
        anchor=seat[2]-1.
        for j in range(5):
            u=j/4.
            x0=seat[0]*(1.-.178*u)+2.42*np.sin(5.43*u+psi)
            z0=anchor-u*(159.+7.61*np.sin(psi))
            hit=front.ray_cast((float(x0),420.,float(z0)),(0.,-1.,0.))[0]
            assert hit is not None,(cut.object.name,x0,z0)
            g=np.array(hit)
            if j==0:
                # Half-set metal eyelet, with the cord just proud of it.
                put(grommet,g+[0.,1.23,0.]+(ref-seat)*.728)
            g[1]+=5.45+2.2*np.sin(np.pi*u)+1.4*np.sin(6.031*u+psi)
            knots.append(g)
        knots=np.array(knots)
        rails=unit(np.gradient(knots,axis=0))
        side=unit(np.cross(rails,[0.,1.,0.]))
        along=np.cross(rails,side)
        row=knots[:,None,:]+np.stack([side,along,-side,-along],axis=1)*2.68
        # Low to high. Adjacent cylinders meet on one common cross section.
        seg=np.stack([row[:-1],row[1:]],axis=1)[::-1]
        put(cord,seg)
        # Two angled welt openings follow the knit. The previous broad
        # flaps were flat and passed through the lower part of the garment.
        n=cut.n
        x0=sign*np.array([.139,.129,.103,.085])
        j=(.25-x0)*n
        level=np.rint(np.array([.134,.245,.406,.568])*(len(cut.rows)-1)).astype(int)
        q=take(cut.rows[level])
        samples=[]
        for k,j0 in enumerate(j):
            pair=[]
            for step in (1.,-1.):
                b=j0+step*.00548*n
                j1=int(np.floor(b));z=b-j1
                v=q[k,j1]*(1.-z)+q[k,j1+1]*z
                v[1]+=[.41,3.48,3.25,.53][k]
                pair.append(v)
            samples.append(pair)
        put(welt,np.array(samples))
    for side,name in enumerate(['Arm.R','Arm.L']):
        rings=cut.sleeves[side]
        sleeve=take(rings)
        c=sleeve.mean(1,keepdims=True)
        h=np.arange(len(c))
        # Slim the upper arm and forearm, leaving room to bend at the elbow.
        depth=np.interp(h,[0,2,4,7,9,11,13,16,17,18,19,20,21],[1.,.954,.927,.943,.987,1.,.971,.95,.942,.922,.893,.848,.808])
        f=sleeve-c
        new=c+f*depth[:,None,None]
        natural=np.count_nonzero(cut.z==('Fingers.R' if side==0 else 'Fingers.L'))>1000
        # Narrow the cuff over the long wrist. The lower-detail hands
        # end in a broader section and need the larger opening.
        mouth=.804 if natural else .988
        if cut.rig and side==0:mouth=.753
        along=unit(c[-1]-c[-5])
        new[-1]=c[-1]+f[-1]*(mouth-.048)-6.2*along
        new[-2]=c[-1]+f[-1]*mouth+4.31*along
        new[-3]=c[-1]+f[-1]*(mouth+.041)+2.13*along
        new[-4]=c[-3]+f[-3]*(mouth+.077)
        new[-5]=c[-4]+f[-4]*(mouth+.108)
        put(rings,new)
        first=np.flatnonzero(cut.z==name)[0]
        band=np.arange(first,first+2*rings.shape[1]).reshape(2,-1)
        # Let the rib meet the piping at both ends without a separate lip.
        sewn=np.array([new[-5],new[-3]])
        sewn+=unit(sewn-sewn.mean(1,keepdims=True))*.285
        put(band,sewn)
def finish(scene,whole=True):
    n=0
    for o in scene.objects:
        if not o.get('Hood binding') or o.get('Folded hood'):continue
        cut=Pattern(o)
        assert cut.hood and len(cut.extras) in (472,600)
        t=np.empty((len(o.data.loop_triangles),3),'i')
        o.data.loop_triangles.foreach_get('vertices',t.ravel())
        lookup=np.full(len(o.data.vertices),-1)
        lookup[cut.torso]=np.arange(len(cut.torso))
        surf=lookup[t]
        cut.surface=surf[(surf>=0).all(1)].tolist()
        for b in [o.data.vertices]+[k.data for k in o.data.shape_keys.key_blocks]:
            p=coordinates(b)
            hood(p,cut)
            b.foreach_set('co',p.ravel())
        o.data.update()
        o['Folded hood']='Soft fold at nape and ribbed openings'
        o['Hood seam']='Rear collar rib at nine points on every key'
        n+=1
    if whole:assert n==34
    print('Fleece',n,flush=True)
