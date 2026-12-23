loadfile('complexion.py')
# Only the cropped hm08 head surface and small sets of expression deltas are used here.
# Source data released CC0 by MakeHuman Community. Scene rebuild is offline.
with np.load(root/'assets'/'Heads.npz') as inputs:
    HeadInputs={k:inputs[k] for k in inputs.files}
headfaces=HeadInputs['faces'].tolist()
headzones=HeadInputs['regions']
# One continuous surface from mandible to sternum. The cropped hm08 ring
# has 50 points. Relax these onto the body plane as the head turns.
def neck_topology():
    from collections import Counter
    base=HeadInputs['caucasian-female-young']
    faces=HeadInputs['faces'][headzones<4]
    edges=[(a,b) for f in faces.tolist() for a,b in zip(f,f[1:]+[f[0]])]
    degree=Counter(tuple(sorted(e)) for e in edges)
    boundary={a:b for a,b in edges if degree[tuple(sorted((a,b)))]==1}
    q=815
    ring=[]
    for k in range(len(boundary)):
        ring.append(q);q=boundary[q]
    assert q==815 and len(ring)==50
    # A smooth, broad bend. Keep the mobile jaw forward of the throat.
    ax,ay,az=base.T
    selected=np.where((az<-23.) & (ay<65.))[0]
    weight=np.clip((az[selected]+25.8)/-48.9,0,1)**1.087
    rel=np.clip((az[selected]+25.8)/-53.7,0,1)
    theta=np.arctan2(-ax[selected],ay[selected]+20.3)
    pitch=np.arange(50)*np.pi/25
    around=np.vstack((-np.sin(pitch),np.cos(pitch))).T
    extra=[]
    n=len(base)
    prev=ring
    for k in range(4):
        active=list(range(n+k*50,n+(k+1)*50))
        for j in range(50):
            extra.append((prev[j],prev[j-1],active[j-1],active[j]))
        prev=active
    return ring,selected,weight[:,None],rel,theta,around,extra
cervical=neck_topology()
# Low-frequency warmth around cheeks, orbital shadow and a progressive beard
# density are attached to the animated vertices, so no painted strip swims.
live_fields=None
def paint_portrait(ob):
    global live_fields
    if live_fields is None:return
    start,paints=live_fields
    attr=ob.data.color_attributes.new(name='Skin tone',type='FLOAT_COLOR',domain='POINT')
    col=np.ones((len(ob.data.vertices),4),dtype=np.float32)
    col[start:start+len(paints)]=paints
    # The final 200 vertices fade to the same base shader at the collar.
    col[start+len(paints):start+len(paints)+200,3]=0.
    attr.data.foreach_set('color',col.reshape(-1))
    live_fields=None
def complexion(seed,start,sex,pose,beard):
    global live_fields
    ref=HeadInputs['caucasian-female-young']
    x,y,z=ref.T
    x=np.abs(x)
    def raised(a,k):return np.minimum(1.,np.maximum(0.,.5+a/k))
    def bell(a,b,w,h):return np.exp(-((x-a)/w)**2-((z-b)/h)**2)
    face=raised(y-42,22)
    makeup=(1. if sex else .53)
    red=(bell(35,45,26,19)*.77+bell(3,37,13,9)*.5+bell(69,53,9,44)*.74)*face
    orbits=bell(29,82,19,9)*face*makeup*.886
    fold=bell(30,65.5,22,5.6)*face
    lip=bell(0,11,22,9)*face*makeup*.487
    temper=raised(0.-z,18)*.06
    tint=np.stack([1.016+red*.039-orbits*.279-fold*.122+lip*.026-temper,
        1.002-red*.188-orbits*.367-fold*.217-lip*.323-temper,
        1.-red*.129-orbits*.273-fold*.127-lip*.118-temper],axis=1)
    lashshadow=bell(32,78.2,18.,5.3)*face*makeup
    tint*=1.-lashshadow[:,None]*np.array([.35,.337,.269])
    if beard:
        mask=raised(4.7+np.maximum(0,x-17)*.934+.00161*x*x-z,9.5)*raised(z+34.8,13)*raised(68.-x,13)*raised(y-27,21)
        mask*=1.-.65*bell(0,4.,15.,4.)
        mask=np.maximum(mask,.79*bell(55,37,10.1,64.)*raised(y-28,14))
        moustache=raised(23.-x,7)*raised(y-80,18)*np.exp(-((z-22.2+.013*x*x)/5.31)**2)
        mask=np.maximum(mask,moustache)
        value=(.23 if pose=='drums' else .32 if pose in ('guitar','keys') or seed==7801 else .114)
        tint*=1-mask[:,None]*value*np.array([.91,.836,.785])
    # Fade into the plain skin mat at the base of the neck, and wrap
    # the side-light round the sternocleidomastoid up to the jaw.
    weight=raised(z+50.,39.)
    cords=(np.exp(-((x-39.-.39*(z+53.))/7.)**2))*raised(-z-21,19)*raised(y-9,15)
    tint*=(1-.125*cords)[:,None]
    live_fields=(start,np.column_stack((tint,weight)))
# The lower eyelash helper in the base mesh is a broad fitting ribbon.
# Set it aside for the separate lid line. These IDs trace the true anterior
# margin of the upper lid and therefore inherit blinks and small eye squints.
def lid_index():
    q=np.array([57,54,1,0,6,9,12])
    p=HeadInputs['caucasian-female-young']
    other=np.array([np.argmin(((p-p[k]*np.array([-1.,1.,1.]))**2).sum(1)) for k in q])
    return np.vstack((other,q))
lidindices=lid_index()
skin_surface=headzones!=4
# Cache skull projections only for one performance cycle. The face topology
# is independent of hair motion, so the rest surface can guide every lock.
from mathutils.bvhtree import BVHTree
cranial_bvh=[None,None,{}]
def scalp_anchor(seed,inpoint,t,v,pose,snip=False):
    if cranial_bvh[0]!=seed:
        head=portrait_cache[1][0] if record['full'] else record['portrait'][1]
        skull=BVHTree.FromPolygons(head.tolist(),HeadInputs['faces'][headzones<4].tolist())
        cranial_bvh[:]=[seed,skull,{}]
    cache=cranial_bvh[-1]
    key=(t,v)
    if key in cache:return cache[key]
    origin=Vector((0,-4,81))
    delta=Vector(inpoint)-origin
    axis=delta.normalized()
    pos,n,face,d=cranial_bvh[1].ray_cast(origin,axis,200)
    if d is None:return inpoint
    q=max(0.,min(1.,v*3.511))
    sh=q*q*(3.0-2*q)
    r=(.53 if pose=='drums' else .79)+.45*sin(t*128+1.2)+.41*sin(68.8*t-.37)
    rise=7.12 if pose=='drums' else 17.831 if pose=='vocal' else 11.734
    depth=d+r+sh*(rise+2.416*sin(7.91*t+7*v))
    bias=(.33 if pose=='drums' else .486)
    depth+=(max(d+3.9,delta.length)-depth)*min(1.,max(v,0.)*7.)*(bias if record['full'] else .312)
    if record['rig'] and not snip and pose!='drums':depth-=2.741*max(0.,1.-v*17.)
    if snip:
        # Short sides and a close back under fitted caps. Fade gradually
        # into the skull above the hat band, clear of the inner bill.
        depth=d+.337+(3.22+.59*sin(t*61))*sh
        depth-=max(0.,axis.z-.072)*15.028
    xy=origin+depth*axis
    if pose=='guitar':
        xy.x-=10.6*max(float(v),0.)**1.2
        xy.z+=5.468*max(0.,sin(t))**2*sin(pi*max(v,0.)**.81)
        xy.y-=4.652*v
    if pose=='keys':
        xy=origin+axis*(d+(.5+3.971*sh)+.438*math.sin(28.1*t+v*11.))
    if pose=='vocal':
        xy.x+=4.88*sin(3*v+t)*v
        xy.z+=5.196*cos(2.3*t+3*v)*sin(v*pi)
    pt=tuple(xy);cache[key]=pt
    return pt
fullface=HeadInputs['faces'][skin_surface].tolist()+cervical[-1]
def relax_points():
    ref=HeadInputs['caucasian-female-young']
    x,y,z=ref.T
    # Ease the lateral angle of the mandible below the ear without
    # smoothing the earlobe or the point of the chin.
    zb=np.where((z<22.) & (y<65.))[0]
    ix=zb[~np.isin(zb,cervical[0])]
    rows=[set() for _ in ref]
    for p in headfaces:
        for i,k in enumerate(p):
            rows[k].update((p[(i+1)%4],p[i-1]))
    ri=max(len(rows[k]) for k in ix)
    neigh=np.array([list(rows[k])+[k]*(ri-len(rows[k])) for k in ix])
    jaw=np.clip((21.7-z[ix])/25.,0.,1.)
    side=np.clip((64.7-y[ix])/15.6,0.,1.)
    ear=np.clip((64.9-abs(x[ix]))/3.9,0.,1.)
    q=jaw*side*ear
    q=np.where(z[ix]<-16.,side,q)
    return ix,neigh,(q*q*(3.-2.*q)*.615)[:,None]
transition_indices=relax_points()
def neck_weights():
    # Solve the transition once, on the actual edge graph. Both guide loops
    # are pinned. Each of the five intervening loops has harmonic weights
    # from the jaw to the shirt. This prevents an over-wide remnant of the
    # cropped shoulders when an actor turns or looks down.
    mesh0=HeadInputs['faces'][headzones<4]
    neighbours=[set() for _ in range(len(HeadInputs['vertices']))]
    for face in mesh0.tolist():
        for a,b in zip(face,face[1:]+[face[0]]):
            neighbours[a].add(b);neighbours[b].add(a)
    rings=[cervical[0]]
    used=set(rings[0])
    for k in range(6):
        next_ring=sorted({j for i in rings[-1] for j in neighbours[i]}-used)
        rings.append(next_ring)
        used.update(next_ring)
    pins=rings[0]+rings[-1]
    solve=sum(rings[1:-1],[])
    ids={v:i for i,v in enumerate(solve+pins)}
    N=len(solve)
    M=np.zeros((N,N+len(pins)))
    for k,p in enumerate(solve):
        M[k,k]=1.
        for j in neighbours[p]:M[k,ids[j]]=-1./len(neighbours[p])
    w=np.linalg.solve(M[:,:N],-M[:,N:])
    assert np.max(abs(w.sum(1)-1))<.0001
    return np.array(solve),np.array(pins),w
throat=neck_weights()
def neck_bend(arr,body,W,female):
    ring,idx,w,depth,t,base,_=cervical
    t0=np.array(W(body(0,0,1.5)))
    basis=np.array([W(body(.1,0,1.5)),W(body(0,.1,1.5)),W(body(0,0,1.6))])-t0
    basis*=10.
    r=.0499 if female else .0575
    ry=.0511 if female else .0576
    def ringrow(rx,rz,cy,z,drop):
        a,b=base.T
        return np.c_[a*rx,b*rz+cy,(z-1.5)-drop*np.maximum(0,b)**2]
    arr[ring]=ringrow(r,ry,.004,1.482,.006)@basis+t0
    moving,pins,weights=throat
    arr[moving]=weights@arr[pins]
    j,adj,w=transition_indices
    for _ in range(10):arr[j]+=w*(arr[adj].mean(1)-arr[j])
    # The flare to the trapezius is below the visible neck in the collar.
    lo=np.vstack([ringrow(r+.003,ry+.001,.003,1.473,.005),
        ringrow(r+.013,ry+.003,.003,1.459,.003),
        ringrow(.094,.067,.002,1.435,.003),
        ringrow(.117,.073,0,1.392,0.)])
    return np.vstack((arr,lo@basis+t0))
def skin_finish(m,concert=False):
    name='Portrait • '+m.name.split('•')[-1].strip()
    if concert:name='Live '+name
    if name in bpy.data.materials:return bpy.data.materials[name]
    q=mat(name,m.diffuse_color,.465)
    bs=q.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Specular IOR Level'].default_value=.303
    bs.inputs['Subsurface Weight'].default_value=.108
    bs.inputs['Subsurface Scale'].default_value=.0035
    bs.inputs['Subsurface Radius'].default_value=(1.,.42,.239)
    bs.inputs['Sheen Weight'].default_value=.034
    textile_texture(q,310.,.00019,.099,.019,.883,1.003,.692)
    if concert:
        nt=q.node_tree
        v=node(nt,'ShaderNodeVertexColor',-338,408)
        v.layer_name='Skin tone'
        tex=bs.inputs['Base Color'].links[0].from_socket
        a=node(nt,'ShaderNodeMixRGB',-95,279)
        a.blend_type='MULTIPLY';a.inputs[0].default_value=1
        nt.links.new(tex,a.inputs[1]);link(nt,v,'Color',a,2);link(nt,a,0,bs,'Base Color')
        bs.inputs['Subsurface Weight'].default_value=.212
        bs.inputs['Specular IOR Level'].default_value=.335
        bs.inputs['Roughness'].default_value=.467
    return q
def shadeof(m,key,gain,rough=.521):
    return mat('Portrait • '+key+' '+m.name.split('•')[-1].strip(),tuple(min(1,q*gain[i]) for i,q in enumerate(m.diffuse_color[:3])),rough)
def portrait_rest(seed,female,skin,pose,smile):
    key='female' if female else 'male'
    H=HeadInputs
    r=random.Random(seed^77329)
    u=r.uniform
    # Continuously varied forms and ages for anonymous adults.
    regions=['caucasian','african','asian']
    w=np.array([u(0.06,.87),u(.063,.52),u(.043,.255)],dtype=np.float32)
    extra=r.choice([0,0,0,1,2])
    if skin.diffuse_color[0]<.273:extra=1
    w[extra]+=.73
    w/=w.sum()
    age=r.uniform(.014,.204)+(.21 if seed%8==0 else 0)
    if pose in ['vocal','guitar','bass','drums','keys']:age=.161 if pose in ['guitar','keys'] else .038
    def blend(q):return sum(H[a+'-'+q]*w[k] for k,a in enumerate(regions))
    P=(1-age)*blend(key+'-young')+age*blend(key+'-old')
    P+=blend('mouth-corner-puller')*(.18+.438*smile)
    P+=blend('mouth-elevation')*u(.02,.135)
    # Adult facial breadth and lower-face proportion. Tighten only soft
    # tissue around the chin, away from the eyeballs and lids.
    xx,yy,zz=P.T
    cheek=np.exp(-((zz-33)/41.)**2-((np.abs(xx)-51.)/20.)**2)
    mandible=np.exp(-((zz-3)/31.)**2-((np.abs(xx)-46.)/18.)**2)
    P[:,0]*=u(.999,1.032)+.021*cheek+(.033 if female else .046)*mandible
    P[:,2]+=np.exp(-((zz+14.)/22.)**2)*np.clip((yy-36.)/46.,0,1)*(2.28 if female else 2.13)
    P[:,2]+=.69*np.sin(xx*.082+.817*seed)*np.exp(-((zz-31)/56.)**2)*np.clip((yy-67)/29.,0,1)
    # A small soft lobe below the piercing, with a rounded underside.
    # Blend the tweak off before the jaw or the rim of the helix.
    earlobe=np.exp(-((abs(xx)-71.)/4.75)**2-((yy-9.)/8.)**2-((zz-28.)/7.)**2)
    P[:,2]-=earlobe*(1.861 if female else 2.048)
    P[:,2]=73+(P[:,2]-73)*u(.974,1.008)
    if pose=='vocal':
        P[:,0]*=1.028
        P[:,2]=73+(P[:,2]-73)*.981
        P+=blend('mouth-corner-puller')*.218
        P+=blend('mouth-elevation')*.081
    close=blend('eye-left-closure')+blend('eye-right-closure')
    brow=blend('eyebrows-left-up')+blend('eyebrows-right-up')
    return P,blend('mouth-open'),close,brow
def portrait_surface(H,W,body,seed,female,skin,pose,smile,opening,shut,lips,inner,eyeliner,tooth,hair,beard,expression):
    global portrait_cache
    if not portrait_cache or portrait_cache[0]!=seed:
        portrait_cache=(seed,portrait_rest(seed,female,skin,pose,smile))
    P,M,E,B=portrait_cache[1]
    V=P+M*opening+E*shut+B*expression
    T=np.array(W(H(0,0,0)))
    R=np.array([W(H(1,0,0)),W(H(0,1,0)),W(H(0,0,1))])-T
    arr=neck_bend(V @ R + T,body,W,female)
    if mesh is points_only:
        vs.extend(arr.tolist())
    else:
        zones=headzones.copy()
        stubble=shadeof(skin,'Fade',(.64,.646,.697) if pose!='drums' else (.709,.716,.758))
        lip=lips if pose=='vocal' else shadeof(skin,'Lips',(.779,.373,.459) if female else (.851,.612,.655))
        inband=pose in ('vocal','guitar','bass','drums','keys')
        complexion(seed,len(vs),female,pose,beard)
        face=facial_albedo(seed,female,skin,pose,beard,inband)
        plate=performer_key(seed,female,pose,skin)
        if plate:
            face=studio_skin(face,plate)
            record['plate']=plate
            record['data']['Skin reference']=plate
        record['face_origin']=len(ms)
        zones=zones[skin_surface]
        colors=(face,face,inner,shadeof(skin,'Soft shadows',(.313,.25,.191)),eyeliner,tooth,stubble)
        k0=len(ms)
        mesh(arr.tolist(),fullface,skin,True)
        mapping=np.array([mats.setdefault(m,len(mats)) for m in colors])
        ms[k0:k0+len(zones)]=mapping[zones].tolist()
        ms[k0+len(zones):k0+len(fullface)]=[mapping[0]]*(len(fullface)-len(zones))
    def bonded(which):return (V[HeadInputs[which+'_i']]*HeadInputs[which+'_w']).sum(axis=2)
    return bonded('brows'),bonded('whiskers'),V[lidindices],V
portrait_cache=None


def textile_texture(material,scale,depth,weight,tex,lo,hi,rough):
    nt=material.node_tree
    bs=nt.nodes.get('Principled BSDF')
    uv=node(nt,'ShaderNodeTexCoord',-1080,-219)
    no=node(nt,'ShaderNodeTexNoise',-859,-127)
    no.inputs['Scale'].default_value=scale
    no.inputs['Detail'].default_value=2.
    no.inputs['Roughness'].default_value=rough
    link(nt,uv,'Generated',no,'Vector')
    rg=node(nt,'ShaderNodeValToRGB',-565,145)
    base0=list(material.diffuse_color)[:3]
    ramp(rg,[(.24,tuple(q*lo for q in base0)),(.81,tuple(q*hi for q in base0))])
    link(nt,no,'Fac',rg,'Fac'); link(nt,rg,'Color',bs,'Base Color')
    bu=node(nt,'ShaderNodeBump',-298,-219)
    bu.inputs['Strength'].default_value=weight
    bu.inputs['Distance'].default_value=depth
    link(nt,no,'Fac',bu,'Height');link(nt,bu,'Normal',bs,'Normal')
    bs.inputs['Sheen Weight'].default_value=tex
def woven(material):
    name='Knit • '+material.name.split('•')[-1].strip()
    if name in bpy.data.materials:return bpy.data.materials[name]
    q=mat(name,material.diffuse_color,.642)
    textile_texture(q,189.,.00052,.161,.121,.738,1.126,.658)
    return q


def comb_finish(m):
    key='Brushed hair | '+m.name.split('•')[-1].strip()
    if key in bpy.data.materials:return bpy.data.materials[key]
    hair=mat(key,tuple(m.diffuse_color[:3]),.392)
    nt=hair.node_tree
    bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Specular IOR Level'].default_value=.213
    bs.inputs['Roughness'].default_value=.457
    if 'Anisotropic IOR Level' in bs.inputs:bs.inputs['Anisotropic IOR Level'].default_value=.49
    bs.inputs['Sheen Weight'].default_value=.095
    bs.inputs['Sheen Roughness'].default_value=.323
    uv=node(nt,'ShaderNodeTexCoord',-1100,-202)
    v=node(nt,'ShaderNodeVectorMath',-908,-156)
    v.operation='MULTIPLY';v.inputs[1].default_value=(6.93,6.93,1.041)
    link(nt,uv,'Generated',v,0)
    no=node(nt,'ShaderNodeTexNoise',-681,-177)
    no.inputs['Scale'].default_value=68;no.inputs['Detail'].default_value=2
    no.inputs['Roughness'].default_value=.641
    link(nt,v,0,no,'Vector')
    rg=node(nt,'ShaderNodeValToRGB',-392,382)
    base0=list(m.diffuse_color)[:3]
    ramp(rg,[(.213,tuple(q*.321 for q in base0)),(.817,tuple(q*1.681 for q in base0))])
    link(nt,no,'Fac',rg,'Fac');link(nt,rg,'Color',bs,'Base Color')
    bu=node(nt,'ShaderNodeBump',-308,-224)
    bu.inputs['Strength'].default_value=.218;bu.inputs['Distance'].default_value=.000336
    link(nt,no,'Fac',bu,'Height');link(nt,bu,'Normal',bs,'Normal')
    return hair
