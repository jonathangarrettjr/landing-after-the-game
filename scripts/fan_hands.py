"""Detailed finger motion for the two lighter crowd rigs. The palm follows
the existing motion keys. A shared skinned surface supplies the anatomy.
"""
from pathlib import Path
from functools import lru_cache
import numpy as np
from math import tau
from paper_cup import knuckle, bend_fingers, unit, smooth

ROOT=Path(__file__).resolve().parents[1]
@lru_cache(None)
def topology():
    with np.load(ROOT/'assets/portraits/grip.npz') as q:
        f=q['faces'].astype(int)
        a=(f>=372).all(1)
        data=f[a]-372
        nails=np.isin(np.where(a)[0],knuckle['mnails'])
        uv=q['uv'][a]
    return data,nails,uv

@lru_cache(None)
def network():
    f=topology()[0]
    pairs=np.stack([f.ravel(),np.roll(f,-1,1).ravel()],axis=1)
    a=[set() for i in range(1649)]
    for j,k in pairs:
        a[j].add(k);a[k].add(j)
    return np.array([sorted(q)+[j]*(8-len(q)) for j,q in enumerate(a)])

def pose(kind,t):
    a0,a1,a2=1.197,2.631,3.774
    tu,tv,tw=(56.,69.6,63.5) if kind=='fist' else (55.,70.,61.)
    # Bones in millimetres, ordered from thumb to little finger.
    rest=knuckle['mjoints'].astype(float)*1000.
    b=rest.copy()
    s=t-.5
    closed=kind in ('point','fist')
    soft=kind=='loose'
    wave=kind in ('wave','reach')
    for j in range(1,5):
        lens=np.linalg.norm(np.diff(rest[j],axis=0),axis=-1)
        if closed and not (kind=='point' and j==1):
            angles=np.array([a0,a1,a2])+.026*(j-1)+s*.067+(-.089 if j==4 else .0)
            spread=(2.43-j)*.019
            b[j,0,0]=[0.,35.,10.,-12.,-33.][j]
            b[j,0,1]+=.8
            if j==2 and kind=='point':b[j,0,0]-=1.68
        elif kind=='point':
            b[j,0,0]+=3.2
            angles=np.array([.016,.093,.174])+.075*s
            spread=.105
        else:
            flex={'loose':.817,'rest':.451,'relax':.327,'wave':.075,'reach':.175}[kind]
            flex+=(j-2.35)*(.066 if not wave else .039)+(.107+.032*np.cos(2.*j))*s
            angles=flex*np.array([.588,1.43,2.])+np.array([-.045,.031,.055])+.025*np.sin(3.14*j+1.6)
            spread=(2.35-j)*(.129 if wave else .046 if not soft else .027)
        delta=unit(np.column_stack([np.full(3,spread),np.sin(angles),np.cos(angles)]))
        b[j,1:]=b[j,:1]+np.cumsum(delta*lens[:,None],axis=0)
    if closed:
        b[0,1:]=[[46.,31.,43.],[43.,tu,tv],[(12. if kind=='point' else 16.)-s*2.,tw,tv+14.]]
    elif soft:b[0,1:]=[[46.,26.,45.],[52.,49.,70.],[45.+s*3.,64.,94.]]
    elif wave:b[0,1:]=[[47.,18.,48.],[62.,28.,78.],[75.+s*4.,36.,102.]]
    else:b[0,1:]=[[46.,23.,46.],[55.,42.,74.],[56.+s*3.,57.,99.]]
    return b

@lru_cache(None)
def detail(kind,t):
    q=bend_fingers('m',pose(kind,t)*.001,1.).astype(float)
    P=knuckle['mrest'][372:]*1000
    links=network()
    z=P[:,2]
    # Relax compressed folds at the web without blunting the fingertips.
    w=smooth((z-60.)/28.)*smooth((149.-z)/23.)
    w*=smooth((np.abs(P[:,0])+.6*z-54.)/15.)
    for j in range(10):
        q+=.367*w[:,None]*(q[links].mean(1)-q)
    thumb=smooth((P[:,0]-13.)/14.)*smooth((87.-z)/21.)*smooth((z-19.)/14.)
    for j in range(17):
        q+=.555*thumb[:,None]*(q[links].mean(1)-q)
    # Compensate for the loss of soft tissue as the thumb bends across the
    # palm and fair the thenar pad into the proximal joint.
    F=topology()[0]
    V=q[F]
    nor=unit(np.cross(V[:,2]-V[:,0],V[:,3]-V[:,1]))
    grad=np.zeros_like(q)
    for k in range(4):np.add.at(grad,F[:,k],nor)
    for i in range(3):grad=grad[links].mean(1)
    u=unit(grad)
    w=knuckle['mbind'][:,:12].reshape(-1,3,4)[:,:,2:].sum(2)
    thickness=w@np.array([.00226,.00267,.00091])
    thenar=smooth((P[:,0]-.4)/39.)*smooth((P[:,1]+4.)/18.)*smooth((P[:,2]-9.)/16.)*smooth((81.-P[:,2])/21.)
    thickness+=.00132*thenar
    for i in range(8):thickness=thickness[links].mean(1)
    q+=thickness[:,None]*u*(1. if kind in ('fist','point') else .797)
    for j in range(3):
        q+=.524*thumb[:,None]*(q[links].mean(1)-q)
    return q

from drape import coordinates
from sidefit import regions
def length(q):return np.linalg.norm(q,axis=-1)
def cm(q):return q.mean(-2)
import bpy
def forearm(a,b,f,n):
    # The end of the anatomical model is an irregular 20-vertex boundary.
    # Join it to a 12- or 16-point cuff. The last course is reserved for
    # a live weld with the posed arm. All dimensions here are in metres.
    pairs=np.stack([f.ravel(),np.roll(f,-1,1).ravel()],1)
    _,idx,c=np.unique(np.sort(pairs,1),axis=0,return_index=True,return_counts=True)
    ring=pairs[idx[c==1],0]
    assert len(ring)==20
    for q in (a,b):
        z=q[:,2:3]
        w=smooth((.041-z)/.052)
        q[:,:2]=q[:,:2]*(1.+w*np.array([.176,.167]))-w*np.array([.0002,.0017])
        q[:,2]+=w[:,0]*.008
    phi=np.arctan2(a[ring,1],a[ring,0])
    theta=np.arange(n)*tau/n
    # Join a sparse and dense loop in their common angular order.
    phase=-.077
    phi=(phi-phase)%tau+phase
    ring=ring[np.argsort(phi)]
    phi=np.sort(phi)
    def layer(x,y,z):
        return np.column_stack([np.cos(theta)*x,np.sin(theta)*y-.001,np.full(n,z)])
    inner=layer(.0301,.0236,-.0224)
    final=layer(.0327,.0268,-.0533)
    back=len(a)+np.arange(n)
    end=back+n
    new=[]
    def azimuth(arr,k):return arr[k%len(arr)]+tau*(k//len(arr))
    i=j=0
    while i<len(ring) or j<n:
        i0=ring[i%len(ring)];j0=back[j%n]
        h1=azimuth(phi,i+1) if i<len(ring) else 1.e3
        h2=azimuth(theta,j+1) if j<n else 1.e3
        if abs(h1-h2)<.132:
            i+=1;j+=1;new.append([j0,back[j%n],ring[i%len(ring)],i0])
        elif h1<h2:
            i+=1;new.append([j0,ring[i%len(ring)],i0])
        else:
            j+=1;new.append([j0,back[j%n],i0])
    for j in range(n):
        k=(j+1)%n
        new.append([end[j],end[k],back[k],back[j]])
    return np.vstack([a,inner,final]),np.vstack([b,inner,final]),f.tolist()+new,end

def collar(d):
    if d['cut']=='long':return None,None
    v=d['length'];n=12 if v==140 else 16
    # Exclude watch, bracelet and wristband regions.
    sizes={140:{2:10,12:6,10:7},316:{2:16,15:12,10:13}}
    count=sizes[v][len(d['cap'])]
    links=d['arm'][:n*count].reshape(-1,n)
    h=2 if v==140 else 3
    return links[-h],links[1-h:].ravel()

def hand_piece(kind,scene,side,mode):
    name='Palm  |  '+kind.title()+'  '+side+' '+str(mode)
    obj=bpy.data.objects.get(name)
    if obj:return obj
    f,paint,uv=topology()
    a,b=(detail(kind,i).copy() for i in [0.,1.])
    if side=='R':
        a[:,0]*=-1;b[:,0]*=-1
        f=f[:,::-1];uv=uv[:,::-1]
    n=12 if mode==140 else 16
    a,b,faces,end=forearm(a,b,f,n)
    D=bpy.data.meshes.new(name)
    D.from_pydata(a.tolist(),[],faces)
    attr=D.attributes.new('Flex','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',(b-a).astype('f').ravel())
    paint=np.r_[paint,np.zeros(len(faces)-len(paint),bool)]
    n=D.attributes.new('Nail','BOOLEAN','FACE')
    n.data.foreach_set('value',np.ascontiguousarray(paint,dtype=bool))
    # Keep the new surface addressable through the evaluated mesh.
    attr=D.attributes.new('Palm reference','INT','POINT')
    attr.data.foreach_set('value',np.arange(1,len(a)+1,dtype='i'))
    attr=D.attributes.new('Dock','INT','POINT')
    dock=np.zeros(len(a),dtype='i')
    dock[end]=np.arange(1,len(end)+1)
    attr.data.foreach_set('value',dock)
    # For separately adjustable surface detail.
    rgba=np.zeros((len(a),4),'f');rgba[:1649]=beds('m')
    bind_beds(D,rgba)
    u=D.uv_layers.new(name=ATLAS)
    u.uv.foreach_set('vector',np.r_[np.ascontiguousarray(uv,dtype='f').ravel(),np.zeros(2*len(D.loops)-uv.size,'f')])
    for poly in D.polygons:poly.use_smooth=True
    D.update()
    temp=bpy.data.objects.new(name,D)
    temp.hide_render=True
    temp.hide_select=True
    temp['Gesture']=kind
    return temp
def factory(side,mode,long):
    name='Palm motion  |  '+side+'  •  '+('terrace' if mode==140 else 'portraits')+('  •  coat' if long else '')
    tree=bpy.data.node_groups.get(name)
    if tree:return tree
    T=bpy.data.node_groups.new(name,'GeometryNodeTree')
    T.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    T.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    for k,ty in [('Gesture','Object'),('Skin','Material'),('Nails','Material'),('Reach','Float'),('Turn','Float'),('Shift','Float'),('Tempo','Float'),('Phase','Float')]:
        T.interface.new_socket(name=k,in_out='INPUT',socket_type='NodeSocket'+ty)
    def make(id,x,y,label=''):
        n=T.nodes.new(id)
        n.location=(x,y)
        if label:n.label=label
        return n
    def setv(n,i,v):
        if type(v) in (int,float,bool,str):n.inputs[i].default_value=v
        else:T.links.new(v,n.inputs[i])
    def vec(op,A,B=None,x=-400,y=0):
        n=make('ShaderNodeVectorMath',x,y);n.operation=op
        setv(n,0,A)
        if B is not None:setv(n,'Scale' if op=='SCALE' else 1,B)
        return n.outputs[0]
    def scalar(op,A,B=None,x=-400,y=0):
        n=make('ShaderNodeMath',x,y);n.operation=op;setv(n,0,A)
        if B is not None:setv(n,1,B)
        return n.outputs[0]
    def field(key,kind,x,y):
        t=make('GeometryNodeInputNamedAttribute',x,y)
        t.data_type=kind;setv(t,'Name',key)
        return t.outputs['Attribute']
    group=make('NodeGroupInput',-2840,810).outputs
    out=make('NodeGroupOutput',1810,860)
    cut=make('GeometryNodeSeparateGeometry',-2500,800,'Read the palm controls')
    cut.domain='POINT'
    setv(cut,'Geometry',group['Geometry'])
    setv(cut,'Selection',field('Select | Fingers.'+side,'FLOAT',-2780,460))
    position=make('GeometryNodeInputPosition',-2470,147).outputs[0]
    slots=[0]
    def sample(id):
        i=slots[0];slots[0]+=1
        s=make('GeometryNodeSampleIndex',-2220,435-i*219)
        s.data_type='FLOAT_VECTOR';s.domain='POINT'
        setv(s,'Geometry',cut.outputs['Selection']);setv(s,'Value',position)
        setv(s,'Index',id)
        return s.outputs['Value']
    def norm(a,x,y):return vec('NORMALIZE',a,None,x,y)
    def mean(ids,y):
        q=sample(ids[0])
        for i,j in enumerate(ids[1:]):q=vec('ADD',q,sample(j),-2010+i*185,y)
        return vec('SCALE',q,1./len(ids),-1630,y)
    if mode==140:
        c0=sample(16);c1=sample(20)
        c2=sample(18);c3=sample(22)
        offset=vec('SCALE',vec('ADD',c0,c1,-1990,554),.5,-1780,554)
        X=norm(vec('SUBTRACT',c0,c1,-1950,220),-1640,220)
        A=norm(vec('SUBTRACT',c2,c3,-1950,-80),-1640,-80)
        Z=norm(vec('CROSS_PRODUCT',X,A,-1410,-110),-1180,-125)
        Y=vec('CROSS_PRODUCT',Z,X,-948,162)
    else:
        a=mean([113,116],383);b=mean([239,242],23)
        offset=mean([0,3,6],-513);v=mean([18,21,24],-1020)
        X0=vec('SUBTRACT',b,a,-1410,152)
        Z=norm(vec('SUBTRACT',v,offset,-1420,-517),-1210,-530)
        Y=norm(vec('CROSS_PRODUCT',Z,X0,-995,-72),-775,-62)
        X=vec('CROSS_PRODUCT',Y,Z,-552,167)
    read=make('NodeGroupInput',-1520,-1710).outputs
    ref=make('GeometryNodeObjectInfo',-1260,-1253,'Anatomical surface')
    ref.transform_space='ORIGINAL';setv(ref,'Object',read['Gesture'])
    tm=make('GeometryNodeInputSceneTime',-1270,-1647)
    a=scalar('MULTIPLY',tm.outputs['Frame'],read['Tempo'],-1055,-1664)
    b=scalar('ADD',a,read['Phase'],-875,-1640)
    a=scalar('SINE',b,None,-687,-1660)
    b=scalar('ADD',a,1.,-492,-1660)
    t=scalar('MULTIPLY',b,.5,-295,-1660)
    delta=field('Flex','FLOAT_VECTOR',-529,-1404)
    d=vec('SCALE',delta,t,-92,-1332)
    p=make('GeometryNodeInputPosition',-310,-1084)
    q=vec('ADD',p.outputs[0],d,135,-1190)
    controls=make('NodeGroupInput',-70,-637).outputs
    S=vec('SCALE',q,controls['Reach'],355,-1100)
    R=make('ShaderNodeVectorRotate',563,-1035,'Wrist rotation')
    R.rotation_type='Z_AXIS'
    setv(R,'Vector',S);setv(R,'Angle',controls['Turn'])
    xyz=make('ShaderNodeSeparateXYZ',790,-839)
    setv(xyz,0,R.outputs[0])
    x=vec('SCALE',X,xyz.outputs[0],950,199)
    y=vec('SCALE',Y,xyz.outputs[1],950,-31)
    z=vec('SCALE',Z,scalar('ADD',xyz.outputs[2],controls['Shift'],929,-606),1113,-304)
    pos=vec('ADD',vec('ADD',x,y,1150,92),z,1362,85)
    K=vec('ADD',pos,offset,1567,195)
    P=make('GeometryNodeSetPosition',1807,260,'Follow the forearm')
    setv(P,'Geometry',ref.outputs['Geometry']);setv(P,'Position',K)
    A=make('GeometryNodeSetMaterial',2020,266)
    setv(A,'Geometry',P.outputs['Geometry']);setv(A,'Material',controls['Skin'])
    B=make('GeometryNodeSetMaterial',2250,267)
    setv(B,'Geometry',A.outputs['Geometry']);setv(B,'Material',controls['Nails'])
    setv(B,'Selection',field('Nail','BOOLEAN',2022,-3))
    if not long:
        # Pick the nearest starting vertex in the posed arm. Using the
        # diameter cancels sideways motion of the wrist centre. Cyclic
        # indexing keeps exactly one mate per point on the boundary.
        count=12 if mode==140 else 16
        sock=field('Cuff seam.'+side,'FLOAT',-2720,1450)
        select=scalar('GREATER_THAN',sock,.75,-2512,1483)
        socket=make('GeometryNodeSeparateGeometry',-2300,1518,'Sleeve-side boundary')
        socket.domain='POINT'
        setv(socket,'Geometry',cut.outputs['Inverted']);setv(socket,'Selection',select)
        strip=make('GeometryNodeDeleteGeometry',-1698,1118,'Remove the proxy wrist')
        strip.domain='POINT'
        drop=scalar('MULTIPLY',scalar('LESS_THAN',sock,.75,-2110,1036),
                    scalar('GREATER_THAN',sock,.25,-2103,810),-1884,1102)
        setv(strip,'Geometry',cut.outputs['Inverted']);setv(strip,'Selection',drop)
        def endpoint(i,x,y):
            n=make('GeometryNodeSampleIndex',x,y)
            n.domain='POINT';n.data_type='FLOAT_VECTOR'
            setv(n,'Geometry',socket.outputs['Selection']);setv(n,'Value',position);setv(n,'Index',i)
            return n.outputs['Value']
        centre=vec('SCALE',vec('ADD',endpoint(0,-2098,1847),endpoint(count//2,-2098,1513),-1871,1691),.5,-1646,1710)
        card0=scalar('COSINE',group['Turn'],None,-846,825)
        card1=scalar('SINE',group['Turn'],None,-846,553)
        card=vec('ADD',vec('SCALE',X,card0,-296,1142),vec('SCALE',Y,card1,-296,830),-63,1141)
        target=vec('ADD',centre,vec('SCALE',card,.034,157,1169),340,1599)
        first=make('GeometryNodeSampleNearest',577,1622,'Wrist rotation')
        first.domain='POINT'
        setv(first,'Geometry',socket.outputs['Selection']);setv(first,'Sample Position',target)
        id0=field('Dock','INT',511,1327)
        advance=scalar('ADD',first.outputs['Index'],id0,792,1522)
        turn=scalar('SUBTRACT',advance,1.,996,1512)
        index=scalar('MODULO',turn,float(count),1196,1513)
        live=endpoint(index,1398,1577)
        plug=make('GeometryNodeSetPosition',2490,269,'Match the two edges')
        setv(plug,'Geometry',B.outputs['Geometry']);setv(plug,'Position',live)
        setv(plug,'Selection',id0)
        join=make('GeometryNodeJoinGeometry',2718,762)
        setv(join,0,plug.outputs['Geometry']);setv(join,0,strip.outputs['Geometry'])
        merge=make('GeometryNodeMergeByDistance',2961,780,'Sew wrist after posing')
        setv(merge,'Geometry',join.outputs[0]);setv(merge,'Distance',.000012)
        setv(merge,'Selection',scalar('ADD',id0,select,2746,444))
        out.location=(3194,800)
        setv(out,0,merge.outputs[0])
    else:
        join=make('GeometryNodeJoinGeometry',2510,800)
        out.location=(2740,790)
        setv(join,0,B.outputs['Geometry']);setv(join,0,cut.outputs['Inverted'])
        setv(out,0,join.outputs[0])
    return T

def handframe(p,d):
 f=d['f'];k=p[:,f];P=len(p)
 if len(f)==140:
    b=k[:,:40].reshape(P,5,8,3)
    base=cm(b[:,3])
    across=unit(b[:,3,0]-b[:,3,4])
    z=unit(cm(b[:,4])-cm(b[:,2]))
    y=unit(np.cross(z,across))
    x=unit(np.cross(y,z))
    finger=cm(k[:,40:].reshape(P,5,4,5,3))
    width=length(b[:,3,0]-b[:,3,4])
    side=np.sign(((finger[:,4,0]-base)*x).sum(-1))
    x*=side[:,None]
    origin=base-z*.093
    scale=width/.082
 else:
    b=cm(k[:,:27].reshape(P,3,9,3))
    base=k[:,27:113].mean(1)
    z=unit(b[:,2]-b[:,0])
    q=cm(k[:,113:281].reshape(P,4,7,6,3))
    thumb=cm(k[:,281:].reshape(P,5,7,3))
    a=unit(q[:,3,0]-q[:,0,0])
    y=unit(np.cross(z,a));x=unit(np.cross(y,z))
    x*=np.sign(((thumb[:,0]-base)*x).sum(1))[:,None]
    y*=np.sign(((thumb[:,2]-base)*y).sum(1))[:,None]
    origin=base-z*.085
    scale=length(q[:,3,0]-q[:,0,0])/.054
    finger=np.concatenate([q[:,:,[0,2,4,6]],thumb[:,None,[0,1,3,4]]],1)
 xyz=np.stack([x,y,z],axis=1)
 local=((finger-origin[:,None,None])@np.swapaxes(xyz[:,None],2,3))
 return xyz,origin,scale,local*1e3
def ref_pts(p,d):
 f=p[:,d['f']]
 if d['length']==140:
    return f[:,[16,20,18,24]]
 A=f[:,[113,116]].mean(1)
 B=f[:,[239,242]].mean(1)
 C=f[:,[0,3,6]].mean(1)
 D=f[:,[18,21,24]].mean(1)
 return np.stack([A,B,C,D],1)
def wrist(p,d):
 f=p[:,d['f']]
 if d['length']==140:
    B=f[:,:40].reshape(len(p),5,8,3)
    x=unit(B[:,2,0]-B[:,2,4])
    y=unit(B[:,2,2]-B[:,2,6])
    z=unit(np.cross(x,y))
    return np.stack([x,y,z],1),B[:,2].mean(1)
 a,b,c,v=ref_pts(p,d).transpose(1,0,2)
 z=unit(v-c)
 y=unit(np.cross(z,b-a))
 x=unit(np.cross(y,z))
 return np.stack([x,y,z],1),c
def gesture(d,p):
 m,O,S,H=handframe(p,d)
 q=H[:,:,-1]-H[:,:,0]
 close=q[:,:4,1]/np.maximum(length(q[:,:4]),4)
 if d['length']==140:
    close=np.clip(H[:,:4,-1,1]/54.,0.,1.)
 return close
def configuration(d,p):
    tag=d['tag'];mode=d['length'];sg=-1 if tag=='R' else 1
    up=d['role'] in ('dance','cheer')
    far=mode==140
    f=d['f'];q=p[None].astype(float)/d['scale']
    T,O,S,H=handframe(q,d)
    B,C=wrist(q,d)
    c=gesture(d,q)[0]
    n=d['n']
    code=(n*727+215*sg)%393
    if up:
        if far:
            pointing=c[:3].mean()>.46 and c[3]<.40
            low=c[:3].mean()
        else:
            pointing=abs(c[0]-c[3])>.41
            low=c.mean()
        kind='point' if pointing else 'fist' if low>.68 else 'loose' if low>.41 else ('wave' if code%5<3 else 'reach')
    else:
        kind='rest' if d['role']=='sit' or code%5<2 else 'relax'
    if far:
        # A separate reference angle for free arms and cheering gestures.
        angle=0. if up else np.pi/2+sg*.349
        scale=float(np.clip(S[0]*.948,.87,1.02))
        shift=-.059*scale
    else:
        # Recover the axial turn of the hand on this side from its thumb.
        t=T[0,1]
        angle=np.arctan2(-np.dot(t,B[0,0]),np.dot(t,B[0,1]))
        scale=float(np.clip(.943*S[0],.88,1.025))
        shift=.003*scale
    return kind,float(angle),float(scale)*d['scale'],float(shift)*d['scale']
def proximal(key):
    b=knuckle[key+'joints'].astype(float)*1000
    p=knuckle[key+'rest'][372:].astype(float)*1000
    w=knuckle[key+'bind'][:,:60].reshape(-1,5,3,4)[:,:,:,2:].sum((2,3))
    for i in range(5):
        distal,tip=b[i,-2:]
        z=unit(tip-distal)
        y=unit(np.cross(z,[0.,1.,-.58] if i==0 else [1.,0.,0.]))
        x=np.cross(y,z)
        basis=np.stack([x,-y,z])
        idx=np.flatnonzero(w[:,i]>.65)
        yield i,idx,(p[idx]-tip)@basis.T,basis
PLATE='Hand / cuticle'
ATLAS='Hand / skin'
@lru_cache(None)
def beds(key):
    # Local coordinates of the curved nail plates. R and G are centred
    # at .5. B separates the back from the pad, A blends the wrist.
    color=np.zeros((1649,4),'f')
    rest=knuckle[key+'rest'][372:]*1000.
    color[:,3]=smooth((rest[:,2]+11.)/47.)
    k=1. if key=='m' else .954
    for j,ix,p,axis in proximal(key):
        u,v,h=p.T/k
        wide=(6.36,5.04,5.09,4.86,4.11)[j]
        deep=(7.17,6.44,6.53,6.31,5.56)[j]
        centre=(7.4,7.63,7.9,7.22,6.17)[j]
        tilt=(-.142,-.061,.012,.049,.076)[j]
        x=(-.914,-.58,.209,.38,.26)[j]
        color[ix,0]=.5+.213*(u-x+tilt*(h+centre))/wide
        color[ix,1]=.5+.213*(h+centre-tilt*(u-x))/deep
        color[ix,2]=np.clip((v+.483)/2.392,0.,1.)
    return np.ascontiguousarray(np.clip(color,0,1))

def bind_beds(m,rgba):
    a=m.attributes.new(PLATE,'BYTE_COLOR','POINT')
    a.data.foreach_set('color',np.ascontiguousarray(rgba,'f').ravel())

def texture(mat,grain=None,rose=False):
    if mat.get('Cuticle'):return
    mat['Cuticle']='Five local nail beds per hand'
    tr=mat.node_tree
    out=next(n for n in tr.nodes if n.type=='OUTPUT_MATERIAL')
    surface=out.inputs['Surface'].links[0].from_socket
    base=surface.node
    ox=base.location.x-1162;oy=min(n.location.y for n in tr.nodes)-782
    def add(op,x,y,label=''):
        nd=tr.nodes.new('ShaderNode'+op)
        nd.location=(ox+x*190,oy+y*182)
        if label:nd.label=label
        return nd
    def wire(a,b):
        if isinstance(a,(float,int)):b.default_value=a
        else:tr.links.new(a,b)
    def ar(kind,a,b,x,y,name='',sat=False):
        n=add('Math',x,y,name);n.operation=kind;n.use_clamp=sat
        wire(a,n.inputs[0])
        if b is not None:wire(b,n.inputs[1])
        return n.outputs[0]
    attr=add('VertexColor',0.,0.,'Five finger plates')
    attr.layer_name=PLATE
    sep=add('SeparateXYZ',1.25,0.)
    wire(attr.outputs['Color'],sep.inputs[0])
    def axis(i,y):
        a=ar('SUBTRACT',sep.outputs[i],.5,2.4,y)
        a=ar('MULTIPLY',a,4.695,3.4,y)
        a=ar('ABSOLUTE',a,None,4.4,y)
        return ar('POWER',a,2.69,5.4,y)
    q=ar('ADD',axis(0,.68),axis(1,-1.),6.45,.235)
    h=ar('SUBTRACT',1.09,q,7.5,.24,'Rounded ends',True)
    gate=ar('MULTIPLY',sep.outputs[2],1.21,6.45,-1.41,'Dorsal surface',True)
    h=ar('MULTIPLY',h,gate,8.57,.19)
    weight=ar('MULTIPLY',h,6.86,9.64,.28,'Soft edge',True)
    bump=add('Bump',9.6,-1.15,'Cuticle')
    bump.inputs['Distance'].default_value=.000369
    bump.inputs['Strength'].default_value=.424
    wire(h,bump.inputs['Height'])
    paint=add('BsdfPrincipled',10.74,-.58,'Natural nail plate' if not rose else 'Muted rose')
    col=np.array(mat.diffuse_color[:3])
    tint=np.clip(col*.726+np.array([.151,.076,.079]),.0,.897)
    paint.inputs['Base Color'].default_value=(.289,.062,.086,1.) if rose else (*tint,1.)
    paint.inputs['Roughness'].default_value=.312 if rose else .407
    paint.inputs['Coat Weight'].default_value=.083
    wire(bump.outputs[0],paint.inputs['Normal'])
    mix=add('MixShader',12.61,.9)
    for j,v in enumerate((weight,surface,paint.outputs[0])):wire(v,mix.inputs[j])
    wire(mix.outputs[0],out.inputs['Surface'])
    out.location=(mix.location.x+237,mix.location.y)
    if grain:
        import json
        tint=np.array(mat.diffuse_color[:3])
        ref=json.loads((ROOT/'assets/portraits/arms.json').read_text())[grain]
        r=np.power((np.array(ref)/255.+.055)/1.055,2.4)
        amp=np.power(tint*.936/r,.945)
        uv=add('UVMap',-3.6,3.19)
        uv.uv_map=ATLAS
        skin=add('TexImage',-2.31,3.45,'Palm and knuckles')
        skin.image=bpy.data.images['arm-'+grain+'.jpg']
        wire(uv.outputs['UV'],skin.inputs[0])
        shade=add('VectorMath',-.51,3.7)
        shade.operation='MULTIPLY';shade.inputs[1].default_value=tuple(amp)
        wire(skin.outputs['Color'],shade.inputs[0])
        col=add('MixRGB',2.3,3.5,'Wrist transition')
        col.inputs[1].default_value=(*tint,1.)
        wire(attr.outputs['Alpha'],col.inputs[0]);wire(shade.outputs[0],col.inputs[2])
        wire(col.outputs[0],base.inputs['Base Color'])
        detail=add('Bump',3.7,3.21,'Surface detail')
        detail.inputs['Strength'].default_value=.105
        detail.inputs['Distance'].default_value=.00035
        wire(col.outputs[0],detail.inputs['Height'])
        wire(detail.outputs[0],base.inputs['Normal'])
        base.inputs['Roughness'].default_value=.512
        base.inputs['Subsurface Weight'].default_value=.062
        base.inputs['Subsurface Scale'].default_value=.0031
        base.inputs['Specular IOR Level'].default_value=.259
def coat(o,d):
    m=o.data;k=d['f'][3]
    skin=m.materials[next(p.material_index for p in m.polygons if k in p.vertices[:])]
    grain=d.get('style','m')+('1' if skin.diffuse_color[0]>=.28 else '2')
    label='Palm  |  '+grain+'  '+skin.name
    if label not in bpy.data.materials:
        mat=bpy.data.materials.new(label)
        mat.diffuse_color=skin.diffuse_color
        mat.use_nodes=True
        texture(mat,grain)
    mat=bpy.data.materials[label]
    return mat,mat
def previous(o):
    # The full instrument/prop grips keep their positions and skin shaders.
    # Only the polish mask is replaced. The singer already uses the more
    # specific five-plate treatment in opposition.py.
    if not o.get('Performance seed') or o.get('Opposition'):return
    if any('Arm • ' in v.name for v in o.data.materials):
        v=regions(o);me=o.data
        full=[np.flatnonzero(v=='Fingers.'+tag) for tag in 'RL']
        ids=[f[:1649] for f in full if len(f)>1000]
        if not ids:return
        arm=[(j,m) for j,m in enumerate(me.materials) if 'Arm • ' in m.name]
        assert len(arm)==1,(o.name,[m.name for j,m in arm])
        idx,mat=arm[0];k='m' if 'Arm • m' in mat.name else 'f'
        rgba=np.zeros((len(me.vertices),4),'f')
        chosen=np.zeros(len(me.vertices),bool)
        for f in ids:rgba[f]=beds(k);chosen[f]=True
        bind_beds(me,rgba)
        # Preserve picks, jewellery and ornaments outside the hand topology.
        L=np.empty(len(me.polygons),'i');me.polygons.foreach_get('loop_start',L)
        a=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',a)
        ok=np.logical_and.reduceat(chosen[a],L)
        mi=np.empty(len(L),'i');me.polygons.foreach_get('material_index',mi)
        assert ok.sum()==len(ids)*1638,(o.name,int(ok.sum()),len(ids))
        mi[ok]=idx
        me.polygons.foreach_set('material_index',mi)
        texture(mat,rose=o['Role']=='bass')
        me.update()
        return len(ids)

HAND='Finish / fingers.'
def hands(o,s,visible=False):
    if not o.get('Performance seed'):return
    previous(o)
    if not o.name.startswith('Fan '):return
    z=regions(o)
    r=[]
    q=coordinates(o.data.vertices)
    from sidefit import section
    _,sl=section(o.data,z=='Coat')
    for tag in 'RL':
        f=np.flatnonzero(z=='Fingers.'+tag)
        if len(f)>1000:continue
        assert len(f) in (140,316)
        side=tag
        assert not o.modifiers.get(HAND+side)
        d=dict(tag=tag,length=len(f),scale=o['Height m']/1.78,role=o['Role'],f=f,n=int(o.name.split()[1]))
        kind,angle,sc,h=configuration(d,q)
        cap=d['cap']=sl['RL'.index(side)]
        d['arm']=np.flatnonzero(z=='Arm.'+side)
        long=len(cap)>16 or (len(cap)==12 and length(np.diff(cm(q[cap]),axis=0)).sum()>.36)
        d['cut']='long' if long else 'short'
        if not long:
            group=o.vertex_groups.new(name='Cuff seam.'+side)
            ix,drop=collar(d)
            group.add(ix.tolist(),1.,'REPLACE')
            group.add(drop.tolist(),.5,'REPLACE')
        tree=factory(side,len(f),long)
        ob=hand_piece(kind,s,side,len(f))
        d['style']='f' if (' f' in ' '.join(m.name for m in o.data.materials if 'Arm • ' in m.name)) or o.get('Bottom cut') is None else 'm'
        skin,polish=coat(o,d)
        m=o.modifiers.new(HAND+side,'NODES');m.node_group=tree
        m.show_viewport=visible;m.show_render=True;m.show_expanded=False
        slots={q.name:q.identifier for q in tree.interface.items_tree if getattr(q,'in_out','')=='INPUT'}
        k=d['n']*3+int(side=='L')
        values=[('Gesture',ob),('Reach',sc),('Shift',h),('Turn',angle),('Skin',skin),('Nails',polish),
                ('Tempo',float(tau*(2 if d['role']=='cheer' else 1)/o['Performance period'])),('Phase',float((.741*k)%tau))]
        for key,val in values:m.properties.inputs[slots[key]]['value']=val
        r.append((tag,kind))
    if r:
        o.update_tag()
        off_knee(o)
    return r
def finish(s):
    changed={o.name:z for o in s.objects if (z:=hands(o,s))}
    print('Anatomical hands',len(changed),sum(len(v) for v in changed.values()),flush=True)
    return changed

def off_knee(o):
    if not o.name.startswith('Fan  1070 ') or o.get('Wrist roll'):return
    # Let the resting palm turn out slightly as the leg crosses the chair.
    m=o.modifiers[HAND+'L']
    key=next(i.identifier for i in m.node_group.interface.items_tree if i.name=='Turn')
    m.properties.inputs[key]['value']+=.265
    o['Wrist roll']=.265
    o.update_tag()
    return 1
