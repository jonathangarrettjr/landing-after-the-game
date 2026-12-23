"""Groom for the foreground performers. Roots are cast against the real
morphed cranium. All curves are built into the actor and travel with the
head. No particle cache or handler is involved."""
def comb_shell(hair):
    key='Cuticle • '+hair.name.split('•')[-1].strip()
    if key in bpy.data.materials:return bpy.data.materials[key]
    m=mat(key,hair.diffuse_color,.449)
    nt=m.node_tree;bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Specular IOR Level'].default_value=.209
    bs.inputs['Sheen Weight'].default_value=.078
    if 'Anisotropic IOR Level' in bs.inputs:bs.inputs['Anisotropic IOR Level'].default_value=.448
    a=node(nt,'ShaderNodeTexCoord',-1212,217)
    q=node(nt,'ShaderNodeVectorMath',-1015,200)
    q.operation='MULTIPLY';q.inputs[1].default_value=(3589.,11.3,1.)
    link(nt,a,'UV',q,0)
    noise=node(nt,'ShaderNodeTexNoise',-791,219)
    noise.inputs['Scale'].default_value=1.0;noise.inputs['Detail'].default_value=2.73;noise.inputs['Distortion'].default_value=.231
    link(nt,q,0,noise,'Vector')
    cp=node(nt,'ShaderNodeValToRGB',-501,307)
    tone=np.array(hair.diffuse_color[:3])
    ramp(cp,[(.192,tuple(.098*tone)),(.561,tuple(.635*tone)),(.759,tuple(1.904*tone))])
    link(nt,noise,'Fac',cp,'Fac')
    link(nt,cp,'Color',bs,'Base Color')
    bu=node(nt,'ShaderNodeBump',-322,-121)
    bu.inputs['Strength'].default_value=.32;bu.inputs['Distance'].default_value=.000483
    link(nt,noise,'Fac',bu,'Height');link(nt,bu,'Normal',bs,'Normal')
    return m
def salon_crown(scalp,steps,nh,hd,cap,hair,H,W,loft,tilt,style):
    offset=len(ms)
    rows=[[H(*scalp(i*tau/nh,t)) for i in range(nh)] for t in steps]
    if record['basis'] and hd:
        dv=[.0,.011,.035,.063,.172,.247,.371,.49,.612,.761,.91,.992] if len(steps)==12 else steps
        uvs=[]
        for a,b in zip(dv,dv[1:]):
            for j in range(nh):
                def mapping(k,t):
                    w=t*tilt*(.031 if style=='fade' else .068)
                    return (k/nh+w+.0028*sin(6.*k*tau/nh+2.*t)*sin(pi*t),t)
                uvs.extend([mapping(j,a),mapping(j+1,a),mapping(j+1,b),mapping(j,b)])
        record.setdefault('panels_uv',[]).append((offset,np.asarray(uvs)))
    loft(rows,comb_shell(hair) if hd else hair,False)
def fibre_mat(hair,tag,k):
    key='Groom • '+tag+' '+hair.name.split('•')[-1].strip()
    if key in bpy.data.materials:return bpy.data.materials[key]
    base=np.minimum(1.,k*np.array(hair.diffuse_color[:3]))
    m=mat(key,tuple(base),.492)
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Specular IOR Level'].default_value=.288
    bs.inputs['Sheen Weight'].default_value=.158
    bs.inputs['Sheen Roughness'].default_value=.491
    return m
def swept_groom(scalp,style,cap,seed,hair,H,W,tilt,pose):
    if not record['full']:return
    if style=='tapered':return
    if not (record['rig'] or seed in (132620,132619,132623,132625,7219)):return
    # The animation keys are head-relative. Generate the cut once and
    # update only the head basis for the intervening keys.
    if record['basis']:
        n=(1840 if seed in (308,882,92) else 1056 if pose in ('keys','bass') else 461)
        if cap:n=647 if seed==7801 else 218
        rng=np.random.default_rng(seed%(2**32))
        k=11 if not cap else 6
        vp=np.linspace(0.,1.,k)[None,:]
        theta0=(np.arange(n)[:,None]*2.3999632+rng.uniform(-.07,.07,(n,1)))%tau
        if cap:
            theta0=(theta0/tau)*3.884+2.762
        fore=np.maximum(0,np.sin(theta0))
        xi=rng.uniform(-1,1,(n,1))
        length=rng.uniform(.179,.941,(n,1))
        if cap:length*=.41
        edge=rng.uniform(-.054,.007,(n,1))
        edge+=rng.uniform(.002,.29,(n,1))*(rng.random((n,1))>.693)
        angle=theta0+vp*length*tilt*(.487+.296*xi)+.019*np.sin(4.3*theta0+vp*3.2)
        if style in ('pony','bun'):
            # Longer strands sweep outwards and back from the temples.
            angle=theta0-np.cos(theta0)*vp*length*(.732+.092*xi)+.024*np.sin(theta0*6.127+vp*4.91)
        height=edge+vp*length
        # Build a fine sampling grid independent of the display cage.
        az=128
        vmap=np.array([-.079,-.054,-.029,-.014,0.,.019,.042,.072,.107,.149,.193,.247,.321,.411,.513,.612,.716,.814,.91,.997])
        verts=np.asarray([[scalp(tau*i/az,float(v)) for i in range(az)] for v in vmap])
        j0=np.clip(np.searchsorted(vmap,height)-1,0,len(vmap)-2)
        mix=((height-vmap[j0])/(vmap[j0+1]-vmap[j0])).clip(0,1)[:,:,None]
        i0=np.floor(angle*az/tau).astype(int)%az
        ft=np.mod(angle*az/tau,1.)[:,:,None]
        def row(ju):return (1.-ft)*verts[ju,i0]+ft*verts[ju,(i0+1)%az]
        grid=row(j0)*(1.-mix)+row(j0+1)*mix
        def unit(q):return q/np.maximum(1.e-10,np.linalg.norm(q,axis=-1,keepdims=True))
        # Flatten the actual root to the skull. As the strand clears the comb
        # it breaks up the silhouette in measurable fractions of a millimetre.
        radial=unit(grid-np.array((0,-4.,81.)))
        spring=np.sin(vp*pi)**.73
        loose=(rng.random((n,1))<.108)*rng.uniform(.51,1.731,(n,1))
        span=(.96+.619*xi+loose*1.67)*spring
        span+=.489*np.sin(angle*5.91+vp*9.)*spring+.42
        if cap:span=span*.727
        lift=span-1.69*np.exp(-vp*23.9)-.29*np.exp((vp-1.)*18.)
        lift+=.651*np.exp(-((height+.009)/.036)**2)
        grid+=lift[:,:,None]*radial
        rootmask=(height<.026)
        samples=np.argwhere(rootmask)
        bvh=cranial_bvh[1]
        centre=Vector((0,-4,81))
        for i,j in samples:
            pt,_,_,depth=bvh.ray_cast(centre,Vector(radial[i,j]),184.)
            if depth is None:continue
            if j==0:
                grid[i,j]=np.array(pt)-.304*radial[i,j]
            else:
                delta=np.dot(grid[i,j]-np.asarray(pt),radial[i,j])
                grid[i,j]+=radial[i,j]*max(0.,.36-delta)
        lateral=unit(np.cross(radial,np.gradient(grid,axis=1)))
        # Silhouette break-up, in three chromatic groups. The taper has finite
        # width at both ends so a moving triangle never degenerates.
        radius=(.039+.189*rng.uniform(.22,1.,(n,1)))*(.082+.918*np.sin(np.pi*vp)**.59)
        radius+=.022
        vec=lateral*radius[:,:,None]
        V=np.stack([grid-vec,grid+vec],axis=2).reshape(-1,3)
        base=np.arange(n)[:,None]*k*2+np.arange(k-1)[None,:]*2
        faces=np.stack([base,base+1,base+3,base+2],axis=-1).reshape(-1,4).tolist()
        tones=rng.choice(4,n,p=(.237,.424,.266,.073))
        materials=[fibre_mat(hair,tag,gain) for tag,gain in [('Root',.312),('Body',.679),('Ends',1.341),('Warm strands',2.182)]]
        record['groom']=(V,)
        record['data']['Individual scalp locks']=n
    else:
        V=record['groom'][0]
        faces=[]
    p0=np.asarray(W(H(0,0,0)))
    xyz=np.asarray([W(H(1,0,0)),W(H(0,1,0)),W(H(0,0,1))])-p0
    start=len(ms)
    mesh((V@xyz+p0).tolist(),faces,hair,True)
    if record['basis']:
        C=np.array([mats.setdefault(m,len(mats)) for m in materials])
        ms[start:]=np.repeat(C[tones],k-1).tolist()

def stage_tresses(guide,radii,front,az,lock,ink,bright,H,W,strand):
    # Map growth lines along the moving guide and surround the main lock with
    # a few tapered flyaways. Their roots follow the skull each frame.
    n=len(guide)
    if record['basis']:
        tip=len(ms)+1
        key='lock '+str(lock)
        base=lock*.1133%1.
        chart=[]
        for j in range(n-1):
            for k in range(7):
                def uv(k1,j1):
                    a=j1/(n-1)
                    return (base+k1*.0152+.0059*sin(a*8.21+lock)+.00943*a,a)
                chart.extend([uv(k,j),uv(k+1,j),uv(k+1,j+1),uv(k,j+1)])
        record.setdefault('panels_uv',[]).append((tip,np.asarray(chart)))
    strand(guide,radii,comb_shell(ink),7)
    # Narrow ribbons follow small ellipses around the support.
    # All coordinates are in head space in millimetres.
    k=9 if front else 4
    name='wisp '+str(lock)
    if record['basis']:
        rg=np.random.default_rng(39826+lock)
        phi=np.arange(k)[:,None]*2.3999632+rg.uniform(-.083,.083,(k,1))
        tt=np.linspace(0,1,n)[None]
        phase=phi+3.597*tt+.116*lock
        phi+=az
        mid=phi+np.sin(phase)*.533+.419*tt
        rad=np.stack([np.cos(mid),np.sin(mid),tt*.211-.11+np.cos(phase)*.27],axis=-1)
        tangent=np.stack([-np.sin(mid),np.cos(mid),tt*0.+np.sin(phase)*.121],axis=-1)
        delta=(.871+np.sin(tt*pi)**.43*(rg.uniform(.189,.521,(k,1))+.123*np.sin(2.71*phase)))
        v=rad*delta[:,:,None]
        v*=np.minimum(1.,np.maximum(.04,tt*7.))[:,:,None]
        v+=tt[:,:,None]**5*np.array([0.,0.,1.])*rg.uniform(-14.6,9.,(k,1,1))
        tangent*=((.076+np.sin(pi*tt)**.73*rg.uniform(.119,.28,(k,1))))[:,:,None]
        record[name]=(v,tangent)
    offsets,tangent=record[name]
    pts=np.asarray(guide)[None,:,:]+offsets*np.minimum(11.,np.asarray(radii))[None,:,None]
    vv=np.stack([pts-tangent,pts+tangent],axis=2).reshape(-1,3)
    faces=[]
    if record['basis']:
        i=np.arange(k)[:,None]*2*n+2*np.arange(n-1)[None,:]
        faces=np.stack([(i+0),(i+1),(i+3),(i+2)],axis=2).reshape(-1,4).tolist()
    pos=np.asarray(W(H(0,0,0)))
    rot=np.asarray([W(H(1,0,0)),W(H(0,1,0)),W(H(0,0,1))])-pos
    mesh((vv@rot+pos).tolist(),faces,bright if lock%4==0 else ink,True)
