"""Join the deltoid and upper arm edges on sleeveless tops."""
from pathlib import Path
from functools import lru_cache
import numpy as np
from drape import Pattern,unit,smooth,coordinates
from joint_space import Dressing
from toast import turn
from supporting_grips import template

@lru_cache(None)
def loops():
    with np.load(Path(__file__).resolve().parents[1]/'assets/portraits/grip.npz') as f:
        quads=f['faces'].astype(int)
        upper=f['fu'].astype(float)
    e=np.sort(np.stack([quads.ravel(),np.roll(quads,1,axis=1).ravel()],axis=1),axis=1)
    links,count=np.unique(e,axis=0,return_counts=True)
    turn=np.unique(links[count==1])
    order=np.full(2021,100,int)
    for j in range(7):
        order[turn]=j
        near=np.unique(links[(order[links]==j).any(1)])
        turn=near[order[near]==100]
    return order,upper

def zipper(bm,limb,ring):
    # Turn the cap and the irregular open arm boundary into one annulus.
    v=bm.verts
    a=ring[-1]
    J=int(limb[0])
    boundary=set(np.flatnonzero(loops()[0]==0)+J)
    rimface=next(f for f in v[int(a[0])].link_faces if len(f.verts)==len(a))
    mat=rimface.material_index
    chain={}
    for j in boundary:
        for e in v[int(j)].link_edges:
            if e.is_boundary:
                L=e.link_loops[0]
                chain[L.vert.index]=L.link_loop_next.vert.index
    assert set(chain)==boundary==set(chain.values())
    b=[min(chain)]
    while chain[b[-1]]!=b[0]:b.append(chain[b[-1]])
    assert len(b)==len(boundary)
    # Triangles are added after the poses determine the clocking.
    b=np.array(b)
    assert np.array_equal(a,[z.index for z in rimface.verts])
    bm.faces.remove(rimface)
    return a,b,mat

def stitch(data):
    a,b,start,mat=data
    b=np.roll(b,-start)
    na,nb=len(a),len(b)
    i=j=0
    while i<na or j<nb:
        if (i+.5)*nb<(j+.5)*na:
            face=[a[i%na],a[(i+1)%na],b[j%nb]]
            i+=1
        else:
            face=[a[i%na],b[(j+1)%nb],b[j%nb]]
            j+=1
        yield face

@lru_cache(None)
def relax(n,b):
    edge=np.arange(n*3).reshape(3,n)
    upper=np.array(b)+n*3
    bridge=np.array(list(stitch((edge[-1],upper,0,0))))
    with np.load(Path(__file__).resolve().parents[1]/'assets/portraits/grip.npz') as f:
        quads=f['faces'].astype(int)
    quads=quads[(quads<372).all(1)]+3*n
    all_edges=np.vstack([np.column_stack([mesh.ravel(),np.roll(mesh,1,axis=1).ravel()]) for mesh in (quads,bridge,edge)]+[np.column_stack([edge[:-1].ravel(),edge[1:].ravel()])])
    ij=np.unique(np.vstack([all_edges,all_edges[:,::-1]]),axis=0)
    targets=np.r_[edge[1:].ravel(),np.flatnonzero(loops()[0]<2)+3*n]
    ii,jj=ij[np.isin(ij[:,0],targets)].T
    factor=np.zeros(3*n+372)
    factor[edge[1]]=.159
    factor[edge[2]]=.385
    factor[upper]=.454
    factor[np.flatnonzero(loops()[0]==1)+3*n]=.243
    return ii,jj,targets,np.maximum(np.bincount(ii,minlength=len(factor)),1)[:,None],factor[:,None]

def new_faces(bm,data):
    a,b,start,mat=data
    for face in stitch(data):
        f=bm.faces.new([bm.verts[int(g)] for g in face])
        f.material_index=mat;f.smooth=True
    for ix in np.r_[a,b]:
        v=bm.verts[int(ix)]
        assert v.is_manifold and all(e.is_contiguous for e in v.link_edges),ix

def shoulder(arm,cap,band):
    outer,design=loops()
    ref,fit,*_=template('f')
    B=fit@arm[ref]
    n=unit(B[2])
    x=unit(B[0]-n*(B[0]@n))
    y=unit(np.cross(n,x))
    axes=np.stack([x,y,n])
    a,b,spin,mat=band
    # A pair of shared cross sections between the proximal arm and the
    # shoulder cap. The two ends can turn independently in a raised pose.
    size=np.clip(.0005*(np.linalg.norm(B[0])+np.linalg.norm(B[1])),.98,1.145)
    origin=B[3]
    def place(t):
        return origin+(t-1.)*B[2]
    exposed=np.where(outer<4)[0]
    layer=outer[exposed]
    u=design[exposed]
    length=1.+u[:,2]
    at=np.array([.425,.503,.571,.646])[layer]
    scale=np.array([.097,.165,.366,.725])[layer]
    at=at+(length-at)*scale
    radius=np.array([44.84,44.37,43.7,43.24])[layer]*size
    polar=unit(u[:,:2])
    if B[1]@y<0:polar[:,1]*=-1.
    delta=np.array([1.,.936])[None,:]*polar*radius[:,None]
    target=place(at[:,None])+delta@axes[:2]
    bias=np.array([1.,.974,.83,.333])[layer]
    arm[exposed]+=bias[:,None]*(target-arm[exposed])
    # Clock the upper end of the seam against the shape in the first key.
    k=cap[3]-cap[3].mean(0)
    normal=unit(np.cross(k[0],k[len(k)//4]))
    assert normal@n>0.
    p=unit((k@turn(normal,n).T)@axes[:2].T)
    q=unit((arm[b-int(a[-1])-1]-origin)@axes[:2].T)
    if spin is None:
        spin=int(np.argmax(q@p[0]))
        band[2]=spin
    q=np.roll(q,-spin,axis=0)
    alpha=np.arctan2(p[0,1],p[0,0])
    angle=np.arctan2(q[:,1],q[:,0])
    offset=np.arange(len(q))*(np.pi*2./len(q))
    phi=np.unwrap(angle-angle[0])
    assert phi[-1]>5.,(phi,B)
    beta=np.angle(np.exp(1j*(angle[0]-alpha)))
    theta=alpha+beta+.72*offset+.28*phi
    idx=np.roll(b,-spin)-int(a[-1])-1
    front=at[np.searchsorted(exposed,idx),None].copy()
    arm[idx]=place(front)+size*44.84*(np.column_stack([np.cos(theta),np.sin(theta)])*[1.,.936])@axes[:2]
    old=cap.copy()
    for j,t,r,f in [(3,.242,48.61,.184),(4,.331,46.4,.571)]:
        ang=alpha+np.arange(len(p))*np.pi*2./len(p)+f*beta
        polar=np.column_stack([np.cos(ang),np.sin(ang)])
        d=place(t)+(polar*[1.,.936])@axes[:2]*(r*size)
        if j==3:d+=.104*(old[j].mean(0)-d.mean(0))
        cap[j]=d
    cap[2]+=.088*(cap[3]-old[3])
    cap[2]=.79*cap[2]+.21*(.46*cap[1]+.54*cap[3])
    radial=cap[2]-cap[2].mean(0)
    cap[2]+=radial*.088
    cap[3]=.8*cap[3]+.20*(cap[2]*.47+cap[4]*.53)
    cap[3]+=unit(cap[3]-cap[3].mean(0))*1.05
    # Smooth across the new connections. Preserve the volume normal to
    # the upper arm, including at the two unevenly spaced corner loops.
    m=len(a)
    ii,jj,ids,degree,factor=relax(m,tuple(idx.tolist()))
    p=np.vstack([cap[2:].reshape(-1,3),arm])
    old=p[ids]-origin
    radius=np.linalg.norm(old-np.outer(old@n,n),axis=1)
    for k in range(5):
        mid=np.column_stack([np.bincount(ii,weights=v[jj],minlength=len(p)) for v in p.T])/degree
        p+=factor*(mid-p)
        radial=p[ids]-origin
        z=radial@n
        f=radial-np.outer(z,n)
        p[ids]+=.578*unit(f)*(radius*1.011-np.linalg.norm(f,axis=1))[:,None]
    cap[2:]=p[:3*m].reshape(3,m,3)
    arm=p[3*m:]
    return arm,cap

def fit(o):
    if o.get('Armhole') or not o.name.startswith('Fan '):return 0
    from sidefit import section,regions
    z=regions(o)
    _,sl=section(o.data,z=='Coat')
    if sl.shape[1]!=2:return 0
    pairs=[]
    for side in 'RL':
        arm=np.flatnonzero(z=='Arm.'+side)
        fingers=np.flatnonzero(z=='Fingers.'+side)
        if len(fingers)!=1649:continue
        start=fingers[0]-372
        lower=np.arange(start,start+372)
        cap=np.arange(arm[0],start).reshape(5,-1)
        assert sl.shape[2]==cap.shape[1]
        pairs.append((lower,cap))
    if not pairs:return 0
    import bmesh
    me=o.data
    bm=bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bands=[]
    for arm,cap in pairs:
        a,b,m=zipper(bm,arm,cap)
        bands.append([a,b,None,m])
    bm.free()
    s=float(o['Height m'])/1780.
    control=Dressing(o,np.concatenate([np.r_[arm,cap.ravel()] for arm,cap in pairs]+[sl[:,-1].ravel()]))
    def pose(pts,f,J):
        for (arm,cap),band in zip(pairs,bands,strict=True):
            aa,cc=shoulder(pts[arm]/s,pts[cap]/s,band)
            if control.posed:
                # Leave room for the jersey during the arm swing of the
                # visitor climbing the steps in the fitted sleeveless top.
                k=int(arm[0]==pairs[1][0][0])
                outward=unit(pts[sl[k,-1]].mean(0)-pts[sl[1-k,-1]].mean(0))
                cc+=np.array([0.,0.,1.7,8.4,10.7])[:,None,None]*outward
                weights=np.array([10.4,8.97,6.44,4.4,2.,.64,0.])
                w=weights[loops()[0][:372].clip(0,6)]
                aa+=outward*w[:,None]
            pts[arm],pts[cap]=aa*s,cc*s
        return {}
    control.retarget(pose,())
    keys=me.shape_keys.key_blocks
    lock=[coordinates(b.data) for b in keys]
    bm=bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    for (arm,cap),band in zip(pairs,bands,strict=True):
        zipper(bm,arm,cap)
        new_faces(bm,band)
    bm.to_mesh(me)
    bm.free()
    me.update()
    assert len(lock)==len(keys)
    assert all(np.array_equal(coordinates(b.data),before) for b,before in zip(keys,lock))
    o['Armhole']='Continuous deltoid and biceps surface'
    return len(pairs)

def finish(scene,whole=True):
    count=0;people=0
    for o in scene.objects:
        if o.get('Anatomical reach') and o.name.startswith('Fan '):
            n=fit(o)
            if n:
                people+=1
                count+=n
    print('Upper arms',count,'people',people,flush=True)
    if whole:assert (people,count)==(47,62),(people,count)
