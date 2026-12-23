"""Fit the lead vocalist's right hand to the tapered microphone.

Work in local millimetres around the shaft. Carry the fitted contour
through the original hand rotation in each key. Keep the wrist still.
"""
import numpy as np
from pathlib import Path
from drape import coordinates
from suede import tag
root=Path(__file__).resolve().parents[1]

def smooth(t):
    u=np.clip(t,0.,1.)
    return (3.-2.*u)*u*u

def station(p,b):
    step=np.diff(b,axis=0)
    q=p[:,None]-b[:-1]
    t=np.clip((q*step).sum(2)/(step*step).sum(1),0.,1.)
    span=q-step*t[:,:,None]
    near=(span**2).sum(2).argmin(1)
    return near+t[np.arange(len(t)),near]

# Mean landmarks from the original hand, measured with the microphone
# as the reference on the first beat. Five tips and four proximal bands.
MARKS=np.array([[12.58224,-20.71811,34.55845],[-22.86624,-8.53792,29.90328],
    [-23.74074,-6.89588,10.3429],[-23.04255,-8.30953,-11.34105],
    [-23.97492,-8.41077,-31.90692],[-12.95555,25.30733,28.81297],
    [-12.039,23.79291,10.93794],[-13.03058,24.37579,-10.28029],
    [-14.94492,24.95891,-31.25804]])

def align(points,sets):
    obs=np.stack([points[sel].mean(0) for sel in sets])
    a=obs.mean(0);b=MARKS.mean(0)
    u,m,v=np.linalg.svd((obs-a).T@(MARKS-b))
    Q=u@v
    assert np.linalg.det(Q)>.9999
    d=b-a@Q
    assert np.max(abs(obs@Q+d-MARKS))<.002
    return Q,d

def shape(p,w,span,edges):
    a=np.arctan2(p[:,1],p[:,0])
    r=np.maximum(np.linalg.norm(p[:,:2],axis=1),.001)
    z=p[:,2]
    goal=p.copy()
    for k in range(5):
        digit=w[:,k]
        t=span[:,k]
        u=smooth((t-.26)/1.93)*smooth((digit-.005)/.93)
        if k==0:
            # Round the distal pad. Pull from the base to oppose the
            # index rather than extending just the very end of the tip.
            dist=np.clip((23.0-p[:,0])*.039+(p[:,2]-38)*-.007,0.,1.)
            v=smooth((t-1.6)/.84)*smooth((digit-.02)/.78)
            u=smooth((digit-.02)/.9)*(.65*smooth((t-.34)/1.21)+.35*smooth((t-.86)/1.54))
            turn=-u*.394
            radius=r-u*.74-v*(1.92*dist**2-.26)
            mid=29.3+np.clip(.523*p[:,0],.0,11.)
            newz=z+v*((z-mid)*.367+1.42*dist)
        else:
            turn=u*(0.,.234,.204,.164,.136)[k]
            radius=r-u*(0.,1.16,1.05,1.47,1.98)[k]
            newz=z+u*(.0,.51,-.032,-.34,-1.)[k]
        goal[:,0]+=np.cos(a+turn)*radius-p[:,0]
        goal[:,1]+=np.sin(a+turn)*radius-p[:,1]
        goal[:,2]+=newz-z
    q=fair(p,goal,edges)

    # Eliminate the pinched folds in the web at the bases of the index
    # and middle fingers, including the surface next to the stem.
    y,z=q[:,1],q[:,2]
    palm=smooth((y-8.)/12.)*smooth((40.-y)/7.)*smooth((z+7.)/12.)*smooth((33.-z)/8.)*smooth((14.-q[:,0])/13.)
    ii,jj=np.vstack([edges,edges[:,::-1]]).T
    count=np.maximum(1,np.bincount(ii,minlength=len(q)))[:,None]
    for _ in range(11):
        q+=.535*palm[:,None]*(np.stack([np.bincount(ii,c,minlength=len(q)) for c in q[jj].T],axis=1)/count-q)
    pad=smooth((q[:,1]-3.)/8.)*smooth((41.-q[:,1])/8.)*smooth((11.-q[:,0])/10.)
    q[:,2]+=1.62*pad*(w[:,1]-.89*w[:,2])*smooth((17.-abs(q[:,2]-20.1))/9.)
    return q


def fair(p,goal,edges):
    """Relax the fitted pad over its neighbours, protecting local edges."""
    ind=np.flatnonzero(np.linalg.norm(p-goal,axis=1)>.0001)
    m=np.zeros(len(p),bool);m[ind]=True
    for j in range(2):m[edges[m[edges].any(1)].ravel()]=True
    active=np.flatnonzero(m)
    ix,iy=edges[np.any(m[edges],axis=1)].T
    i=np.r_[ix,iy];j=np.r_[iy,ix]
    keep=m[i];i=i[keep];j=j[keep]
    ii=np.searchsorted(active,i)
    e=p[i]-p[j]
    w=np.clip(10./(np.sum(e*e,axis=1)+3.),.18,1.94)
    n=len(active);term=np.bincount(ii,w,minlength=n)[:,None]
    # Gather over the one-ring and fit proper rotations.
    def collect(y):
        return np.stack([np.bincount(ii,w*v,minlength=n) for v in y.T],axis=1)
    ref=goal[active];q=goal.copy()
    R=np.repeat(np.eye(3)[None],len(q),axis=0)
    lam=.038+1.31*smooth(np.linalg.norm(ref-p[active],axis=1)/4.)[:,None]
    for k in range(20):
        h=q[i]-q[j]
        M=collect((e[:,:,None]*h[:,None,:]).reshape(-1,9)).reshape(n,3,3)
        u,sv,v=np.linalg.svd(M)
        u[:,:,2]*=np.linalg.det(u@v)[:,None]
        R[active]=u@v
        b=collect(np.einsum('ni,nij->nj',e,.5*(R[i]+R[j])))+lam*ref
        for _ in range(6):q[active]=(b+collect(q[j]))/(term+lam)
    return q


def lacquer(m,p,w,span,side):
    """Anchor curved polish to the nail beds, so both hands can articulate."""
    attr='Concert / nail beds'
    outline=np.zeros_like(p)
    outline[:,2]=-9.
    phi=np.arctan2(p[:,1],p[:,0])
    length=np.hypot(p[:,0],p[:,1])
    # Centre azimuth, station, radius, cant, distal width and depth.
    guides=((260.2,31.77,32.,.225,7.08,5.82,24.3),
            (216.2,30.35,28.,-.09,6.46,5.1,21.7),
            (214.,10.08,28.,-.08,6.34,5.,21.6),
            (212.,-11.5,28.,-.064,6.28,4.88,21.4),
            (207.,-32.17,27.,-.082,5.49,4.43,20.5))
    for i,(bearing,z,R,k,L,D,gate) in enumerate(guides):
        finger=(w[:,i]>.4)&(span[:,i]>1.4)
        u=R*np.angle(np.exp(1j*(phi[finger]-np.radians(bearing))))
        v=p[finger,2]-z
        outline[finger,0]=(u+k*v)/L
        outline[finger,1]=(v-k*u)/D
        outline[finger,2]=length[finger]-gate
    plates=np.zeros((len(side),3),'f')
    plates[side<-.5]=plates[side>.5]=outline
    m.attributes.new(name=attr,type='FLOAT_VECTOR',domain='POINT').data.foreach_set('vector',plates.ravel())
    shell=m.materials[13];paint=m.materials[14]
    assert 'Arm •' in shell.name and 'wine lacquer' in paint.name
    ids=np.empty(len(m.polygons),'i')
    m.polygons.foreach_get('material_index',ids)
    ids[ids==14]=13
    m.polygons.foreach_set('material_index',ids)
    tree=shell.node_tree
    out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
    skin=out.inputs['Surface'].links[0].from_socket
    ox=skin.node.location.x-920;oy=min(n.location.y for n in tree.nodes)-730
    def add(kind,x,y,name):
        node=tree.nodes.new('ShaderNode'+kind);node.label=name
        node.location=(ox+x*190,oy+y*176)
        return node
    def wire(u,v):
        if isinstance(u,(float,int)):v.default_value=u
        else:tree.links.new(u,v)
    def op(kind,u,v,x,y,name='',clamp=False):
        node=add('Math',x,y,name);node.operation=kind;node.use_clamp=clamp
        wire(u,node.inputs[0])
        if v is not None:wire(v,node.inputs[1])
        return node.outputs[0]
    a=add('Attribute',0,0,'Nail beds');a.attribute_name=attr
    xyz=add('SeparateXYZ',1,0,'Local millimetres');wire(a.outputs['Vector'],xyz.inputs[0])
    x,y,z=xyz.outputs
    u=op('POWER',op('ABSOLUTE',x,None,2,1),2.86,3,1)
    v=op('POWER',op('ABSOLUTE',y,None,2,-.34),2.68,3,-.34)
    depth=op('MULTIPLY',z,.9,4,-1.2,'Dorsal side',True)
    h=op('ADD',u,v,4,.38,'Curved outline')
    h=op('SUBTRACT',1.075,h,5,.38,'Nail relief',True)
    h=op('MULTIPLY',h,depth,6,-.16)
    weight=op('MULTIPLY',h,7.1,7,-.16,'Soft edge',True)
    bump=add('Bump',7,-1.6,'Cuticle')
    bump.inputs['Distance'].default_value=.00045;bump.inputs['Strength'].default_value=.56
    wire(h,bump.inputs['Height'])
    tint=add('BsdfPrincipled',8.25,-.89,'Garnet')
    tint.inputs['Base Color'].default_value=(.149,.005,.018,1.)
    tint.inputs['Roughness'].default_value=.303
    tint.inputs['Coat Weight'].default_value=.157
    wire(bump.outputs[0],tint.inputs['Normal'])
    mix=add('MixShader',10,1.3,'Stage polish')
    for i,val in enumerate((weight,skin,tint.outputs[0])):wire(val,mix.inputs[i])
    out.location.x=mix.location.x+258
    wire(mix.outputs[0],out.inputs['Surface'])

def fit(o):
    if o.get('Opposition'):return
    m=o.data
    side=tag(m)
    ids=np.flatnonzero(side<-.5)
    with np.load(root/'assets/portraits/knuckles.npz') as k:
        rest=k['frest']*1000.;joints=k['fjoints']*1000.
        w=np.zeros((len(rest),5))
        w[372:]=k['fbind'][:,:60].reshape(-1,5,3,4)[:,:,:,2:].sum((2,3))
    assert len(ids)==len(w)
    span=np.stack([station(rest,b) for b in joints],1)
    sets=[(w[:,i]>.91)&(span[:,i]>2.15) for i in range(5)]
    sets+=[(w[:,i]>.72)&(span[:,i]<1.6) for i in range(1,5)]
    idx=np.full(len(side),-1,'i');idx[ids]=np.arange(len(ids))
    edges=np.empty((len(m.edges),2),'i')
    m.edges.foreach_get('vertices',edges.ravel())
    edges=idx[edges];edges=edges[edges.min(1)>=0]
    delta=None
    for key in [b.data for b in m.shape_keys.key_blocks]+[m.vertices]:
        p=coordinates(key)
        hand=p[ids].astype(float)*1000.
        Q,d=align(hand,sets)
        if delta is None:
            raw=hand@Q+d
            new=shape(raw,w,span,edges)
            delta=new-raw
        p[ids]+=(delta@Q.T)*.001
        key.foreach_set('co',p.ravel())
    lacquer(m,new,w,span,side)
    m.update()
    o['Opposition']='Thumb and fingers fitted around the wireless handle'
def finish(s):
    fit(s.objects['Live • Vocal'])

