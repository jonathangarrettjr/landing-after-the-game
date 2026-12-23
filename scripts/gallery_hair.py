"""Sweep the two long front sections back into the main fall. Tuck in
the tips, blending some longer lengths through the lower edge."""
import numpy as np
from crown_grain import styles,panels
from sidefit import regions
from drape import Pattern,smooth,unit,coordinates
from headroom import local



def style(p,cut,shell,locks):
    c,a=local(p,cut)
    def get(i):return (p[i]-c)@a.T*(1000./cut.s)
    def put(i,v):p[i]=c+v@a*(.001*cut.s)
    m=shell.shape[1]//2
    w=len(locks)
    line=get(shell[:,:m])
    edge=get(shell[:,m:][:,::-1])
    ang=6.283*(cut.seed%713)/713.
    # Continue the part through the back of the crown. Take the shape from
    # each actor's own scalp cage so this also works for tilted heads.
    if not cut.object['Ball cap']:
        dome=get(np.flatnonzero(cut.z=='Hair')[:144].reshape(6,24))
        u=np.linspace(-np.pi-.232,.232,m)[None,:]
        j=(u*24./(2*np.pi))%24.
        k=j.astype(int)
        rib=dome[:,k[0]%24]*(1.-(j-k))[:,:,None]+dome[:,(k[0]+1)%24]*(j-k)[:,:,None]
        axis=dome[2].mean(0)
        # The back part of the scalp starts close to the nape. Keep the
        # forward strips a little lower around the temple.
        v=np.array([.816,.652,.465,.277])[:,None]+.042*np.cos(6.7*u+ang)-.032*np.cos(u)**2
        ix=np.interp(v,[0,.23,.47,.69,.872,.996],np.arange(6))
        left=ix.astype(int)
        f=(ix-left)[...,None]
        rows=np.arange(m)[None,:]
        ref=rib[left,rows]*(1.-f)+f*rib[left+1,rows]
        out=unit((ref-axis)*[1.,1.,.287])
        wav=2.07*np.sin(u*16.3+ang+v*4.9)+1.12*np.cos(u*7.1+ang)
        layer=np.array([-.875,3.71,7.24,7.06])[:,None]+.68*wav
        outer=ref+out*layer[...,None]
        inner=ref+out*(layer-np.array([5.17,10.49,18.51,22.09])[:,None])[...,None]
        mix=np.array([1.,1.,.88,.37])[:,None,None]
        line[:-5:-1]+=mix*(outer-line[:-5:-1])
        edge[:-5:-1]+=mix*(inner-edge[:-5:-1])
        # Keep the crown just below the loose part at the join. The face,
        # the lower hairline in front of the ears and the cap stay put.
        lower=unit((dome-axis)*[1.,1.,.146])
        phi=np.arange(24)*np.pi/12
        back=smooth((.21-np.sin(phi))/.36)
        dome-=lower*(np.array([1.2,5.1,5.26,2.46,.0,.0])[:,None]*back[None,:])[:,:,None]
        put(np.flatnonzero(cut.z=='Hair')[:144].reshape(6,24),dome)
    # Ease the cut into a shallow, curved line where it brushes the shirt.
    # Steer the longest locks away from the raised sleeves during the cheer.
    end=np.arange(len(line))[:,None,None]
    fall=1.-smooth(end/3.7)
    mid=.5*(line+edge)
    ave=.46*mid+.27*np.concatenate([mid[:,:1],mid[:,:-1]],axis=1)+.27*np.concatenate([mid[:,1:],mid[:,-1:]],axis=1)
    x=np.linspace(-1.,1.,m)
    turn=fall*(ave-mid)
    turn[:,:,2]+=fall[:,:,0]*(3.3+5.92*x[None,:]**4+1.82*np.sin(11.46*x[None,:]+ang))
    # Let the longer points curl over the back of a raised hood.
    if cut.hood:
        drop=1.-smooth(end/4.316)
        turn[:,:,2]-=drop[:,:,0]*(17.3+3.75*np.cos(9.84*x+ang)-9.72*x**2)
        turn[:,:,1]-=drop[:,:,0]*(5.4+2.83*np.cos(10.43*x+ang))
        turn[:,:,0]-=drop[:,:,0]*(9.23*x-5.93*np.sin(7.75*x+ang))
    line+=turn
    edge+=turn
    put(shell[:,:m],line)
    put(shell[:,m:][:,::-1],edge)
    # Keep a little asymmetry at the two sides. Outward-facing normals
    # come from the animated cut, following both head and shoulders.
    for k in [0,w-1]:
        ids=locks[k]
        if len(ids)==len(shell):continue
        idx=0 if not k else m-1
        guide=line[:,idx]
        inner=edge[:,idx]
        face=unit(.5*(guide+inner-line[:,1 if idx==0 else m-2]-edge[:,1 if idx==0 else m-2]))
        side=unit(guide-inner)
        v=np.linspace(0.,1.,len(ids))
        t=1.+(.121+.049*np.sin(ang+1.17*k)-1.)*v
        r=(len(shell)-1)*t
        h=np.minimum(np.floor(r).astype(int),len(shell)-2)
        def profile(base):
            return base[h]+(r-h)[:,None]*(base[h+1]-base[h])
        d=profile(face)
        e=profile(side)
        raw=get(ids[::-1])
        rad=raw-raw.mean(1,keepdims=True)
        curl=np.sin(ang+k+v*7.6)
        section=profile(.71*guide+.29*inner)
        path=section+d*((2.+3.81*curl+4.38*v)*smooth(v/.278))[:,None]+e*((2.74+3.51*np.sin(7.8*v+ang)) * smooth(v/.236))[:,None]
        blend=.61+.39*smooth(v/.316)
        taper=raw.mean(1)+blend[:,None]*(path-raw.mean(1))
        put(ids[::-1],taper[:,None]+rad*(.42+.86*smooth(v/.36)[:,None,None]))
    active=np.array([g for g in locks if len(g)==len(shell)])
    n=len(active)
    ratio=np.arange(w) if n==w else np.arange(1,w-1)
    # End on the outer layer, varying length through the body of the cut.
    u=ratio/(w-1)*(m-1)
    j=np.minimum(m-2,u.astype(int))
    b=(u-j)[:,None]
    toe=line[0,j]+b*(line[0,j+1]-line[0,j])
    heel=edge[0,j]+b*(edge[0,j+1]-edge[0,j])
    back=unit(toe-heel)
    t=np.linspace(0.,1.,len(shell))[None,:,None]
    q=get(active)
    center=q.mean(2)
    wiggle=np.sin(2.46*ratio+ang)
    seek=toe+back*(1.311*wiggle-.85)[:,None]
    seek[:,2]+=2.45*wiggle+2.13*np.sin(5.19*ratio+ang)+4.3*np.abs(2.*u/(m-1)-1.)**7
    shift=seek-center[:,0]
    drift=shift[:,None]*(1.-smooth(t/.372))
    # Let the strands sink into the upper layers gradually over the crown.
    hair=center+drift
    curve=(line[:,j]*(1.-b)+line[:,j+1]*b).transpose(1,0,2)
    toward=(edge[:,j]*(1.-b)+edge[:,j+1]*b).transpose(1,0,2)
    spread=unit(curve-toward)
    raised=curve+spread*(-.37+2.17*np.cos(ratio[:,None]*7.13+ang+3.96*t[:,:,0])-2.45*t[:,:,0])[:,:,None]
    ramp=smooth((t-.237)/.506)
    hair+=ramp*(raised-hair)
    # Carry softer sections right into the part, one slightly longer
    # than the next. Turn the flat end faces below the crown surface.
    cutback=smooth((t-.49)/.476)
    hair+=spread*(1.34*cutback-1.66*smooth((t-.76)/.236))
    ratio0=(1.-.854*cutback)
    put(active,(q-center[:,:,None])*ratio0[:,:,None]+hair[:,:,None])

def grain(o,shell,locks):
    m=o.data
    import bpy
    base=next(ma for ma in m.materials if ma.name.startswith("Brushed hair |"))
    name='Cuticle • '+base.name
    found=bpy.data.materials.get(name)
    assert found is not None,name
    slot=m.materials.find(name)
    if slot<0:
        slot=len(m.materials)
        m.materials.append(found)
    dome=np.flatnonzero(regions(o)=='Hair')[:144].reshape(6,24)
    field=np.full((len(m.vertices),3),np.nan)
    for j,part in enumerate([shell,*locks,dome]):
        r,w=part.shape
        field[part,0]=np.arange(w)/w
        field[part,1]=np.arange(r)[:,None]/(r-1)
        field[part,2]=j
    ix=np.empty(len(m.loops),'i')
    m.loops.foreach_get('vertex_index',ix)
    first=np.empty(len(m.polygons),'i');m.polygons.foreach_get('loop_start',first)
    n=np.empty(len(first),'i');m.polygons.foreach_get('loop_total',n)
    lut=np.empty(len(first),'i');m.polygons.foreach_get('material_index',lut)
    pos=np.flatnonzero((n==4)&np.isfinite(field[ix[first],0]))
    ptr=first[pos,None]+np.arange(4)
    base=field[ix[ptr]]
    assert np.isfinite(base).all(),o.name
    a,b,j=base.transpose(2,0,1)
    a+=((np.ptp(a,axis=1)[:,None]>.62)&(a<.21))
    k=np.where((j==0)|(j==len(locks)+1),1.146,.122+.018*np.sin(3.74*j))
    uv=np.empty((len(m.loops),2),'f')
    tex=m.uv_layers['Tailoring'].data
    tex.foreach_get('uv',uv.ravel())
    uv[ptr,0]=.291+.0413*np.cos(j*2.5321)+a*k+.00171*np.sin(1.114*j+4.96*b)+.00128*np.cos(j*2.51+8.71*b)
    uv[ptr,1]=.704*b
    lut[pos]=slot
    if not o['Ball cap']:
        strand=np.flatnonzero(regions(o)=='Hair')[-414:]
        choice=np.flatnonzero((ix[first]>=strand[0])&(ix[first]<=strand[-1]))
        chosen=choice[n[choice]==4]
        loop=first[chosen,None]+np.arange(4)
        q=ix[loop]-strand[0]
        x=(q%3)/3.
        x+=((np.ptp(x,axis=1)[:,None]>.6)&(x<.21))
        uv[loop,0]=.231+q//18*.0321+x*.004
        uv[loop,1]=(q%18//3)*.045
        lut[choice]=slot
    m.polygons.foreach_set('material_index',lut)
    tex.foreach_set('uv',uv.ravel())


def fine(p,cut,ids,shell):
    # Short crest hairs follow the surface. Where they pass behind the ear
    # they take their direction from the same strips as the long hair.
    assert len(ids)==1616
    fine=ids[-414:].reshape(23,6,3)
    base=p[fine].astype(float)
    center=base.mean(2)
    n=np.arange(23)[:,None]
    theta=(n*2.399963+.0137*np.sin(5.21*n))%(2*np.pi)
    v=np.linspace(0.,1.,6)[None,:]
    back=np.sin(theta)<.128
    v1=np.where(back,.243,.416)
    delta=(.41+.38*np.sin(np.pi*v)**.71)*v1
    body=center[:,:,None]+delta[:,:,None,None]*(base-center[:,:,None])
    dome=ids[:144].reshape(6,24)
    cap=p[dome]
    across=unit((center-cap[2].mean(0)))
    p[fine]=body-.0034*across[:,:,None]*back[:,:,None,None]*(1.-smooth(v/.776))[:,:,None,None]

def finish(scene):
    count=0
    for o in scene.objects:
        if not o.name.startswith("Fan ") or o.get("Detail")!='Gallery' or o.get('Hair') not in styles or o.get('Flow'):continue
        ids=np.flatnonzero(regions(o)=='Hair')
        shell,locks=panels(o,ids)
        grain(o,shell,locks)
        cut=Pattern(o)
        for b in [o.data.vertices]+[k.data for k in o.data.shape_keys.key_blocks]:
            p=coordinates(b)
            style(p,cut,shell,locks)
            if not o['Ball cap']:
                fine(p,cut,ids,shell)
            b.foreach_set('co',p.ravel())
        o.data.update()
        o['Flow']='Gallery • part to ends'
        count+=1
    print('Gallery hair',count,flush=True)
    return count


# Construct a short haircut on the wearer's own scalp in bind space.
# Reuse the vertices from the angular strips to make one continuous surface.
def short_frame(o,skin,cage):
    # Derive the local axes once. In the high detail model all movement
    # is in the keyed geometry. The other model has a linked head.
    hook=o.modifiers.get('Fitted to head')
    if hook:
        matrix=np.asarray(hook.matrix_inverse)
        head=hook.object.data
        vertices=coordinates(head.vertices)*1000.
        def bind(co):
            return (co*.001-matrix[:3,3])@np.linalg.inv(matrix[:3,:3]).T
    else:
        head=o.data
        n=cage.shape[1]
        across=cage[:3,0]-cage[:3,n//2]
        x=unit(across.mean(0))
        tangent=unit(cage[-1].mean(0)-cage[0,[0,n//2]].mean(0))
        y=unit(np.cross(tangent,x))
        A=np.stack((x,y,np.cross(x,y)))
        unit_m=o['Height m']/1780.
        c=.5*(cage[0,0]+cage[0,n//2])+np.array([0.,-.58,-88.4])*unit_m@A
        def bind(co):return c+co@A*unit_m
        vertices=(skin-c)@A.T/unit_m
    from mathutils.bvhtree import BVHTree
    slots={i for i,v in enumerate(head.materials) if 'Dermis ' in v.name}
    # Exclude irises, brows and the small ear crescent.
    if head==o.data:
        limit=regions(o)=='Face'
        faces=[tuple(f.vertices) for f in head.polygons if f.material_index in slots and limit[f.vertices[0]]]
    else:
        faces=[tuple(f.vertices) for f in head.polygons if f.material_index in slots]
    assert len(faces)>3900,(o.name,len(faces))
    return BVHTree.FromPolygons(vertices.tolist(),faces),bind

def short_crop(o,tree,sizes):
    # Trace from inside the scalp. Angles are measured from the ear,
    # around the forehead to the other side and down to the nape.
    rng=int(o['Performance seed'])
    part=(2*(rng%2)-1)
    phase=(rng%239)*np.pi/119.5
    t=np.concatenate([np.arange(width)*np.pi*2./width for width in sizes])
    levels=np.array([0.,.022,.054,.117,.20,.301,.419,.553,.686,.808,.904,.952,.989])
    r=np.repeat(np.interp(np.linspace(0.,1.,len(sizes)),np.linspace(0.,1.,len(levels)),levels),sizes)
    x,y=np.cos(t),np.sin(t)
    a=np.arcsin(y)*24./np.pi
    line=np.array([-.865,-.855,-.838,-.816,-.79,-.757,-.721,-.676,-.606,-.46,-.278,-.019,.093,.045,-.227,-.284,-.052,.207,.342,.443,.479,.487,.483,.472,.464])
    brow=smooth((y-.52)/.42)
    side=part*x
    cut=o['Hair']
    edge=np.interp(a,np.arange(-12,13),line)+.021*np.sin(6*t+phase)+.012*np.sin(15*t+phase)+.008*np.sin(19*t+.6*phase)
    edge+=.019*side+.014*np.cos(4.81*phase)*y
    if cut=='swept':edge+=.044*side*brow
    # Transition to nearly level rings approaching the crown.
    base=.646*y-.156
    lat=(1-r)*(edge+(base-edge)*smooth(r/.923))+r*(np.pi*.5)
    axis=unit(np.column_stack((x,1.22*y,np.zeros_like(x))))*np.cos(lat)[:,None]
    axis[:,2]=np.sin(lat)
    origin=np.array([0.,-4.,81.])
    hits=[tree.ray_cast(origin,d,205.)[3] for d in axis]
    assert None not in hits,(o.name,hits.index(None))
    D=np.array(hits)
    # Gentle ridges, higher at the front and tapering round each ear.
    w=smooth((lat+.062)/1.452)
    fore=smooth(y+.21)
    up=smooth(r/.22)
    thick={'fade':7.7,'crop':12.6,'swept':15.8}[cut]
    top=thick+np.cos(phase*2.527)*1.23
    comb=t+part*r*.286
    ripple=np.sin(comb*8.+phase)*.765+.551*np.cos(13*comb+2.*phase+1.29*r)+.298*np.sin(comb*19.+3.81*r)
    volume=3.89+(top-3.89)*w+(1.2+2.8*fore)*np.sin(np.pi*r)
    volume+=ripple*(.414+1.32*w)*(1.-smooth((r-.49)/.429))
    if cut=='swept':volume+=((4.42+4.06*side)*fore+2.81*side)*np.sin(np.pi*r)
    if cut=='fade':volume-=1.29*(1.-w)
    volume=top+(volume-top)*(1.-smooth((r-.698)/.264))
    extra=smooth(r/.024)*3.31-1.479+up*(volume-1.831)
    radius=D+extra
    p=origin+axis*radius[:,None]
    p[:,0]+=part*(2.47 if cut=='swept' else 1.38)*r*r
    p[:,1]-=1.6*r*r
    # Flow across the top instead of radiating out into a star.
    wave=part*p[:,0]+p[:,1]*.331+np.sin(p[:,1]*.054+phase)*4.5
    tuft=np.sin(.257*wave+phase)*1.29+np.cos(.16*wave-.44*phase)*1.24
    lift={'fade':.29,'crop':.863,'swept':1.09}[cut]
    p[:,2]+=smooth((p[:,2]-142.)/53.)*tuft*lift
    if cut=='swept':
        front=smooth((p[:,1]+34.)/95.)*smooth((p[:,2]-107.)/78.)
        p[:,0]+=front*part*6.4
        p[:,2]+=front*(4.71+.07*wave)
    u=t/(np.pi*2)
    uv=np.stack((u,r),axis=-1)
    return p,uv

def crop_pigment(o,ids,uv):
    """Use each wearer's own hair and skin tones at the clipper line."""
    import bpy
    m=o.data
    head=o.modifiers['Fitted to head'].object.data if o.get('Detail')=='Gallery' else m
    tone=np.array(next(ma.diffuse_color[:3] for ma in m.materials if ma.name.startswith('Brushed hair |')))
    scalp=np.array(next(ma.diffuse_color[:3] for ma in head.materials if 'Dermis ' in ma.name))
    azimuth,r=uv.T
    front=smooth((np.sin(azimuth*2*np.pi)-.367)/.59)
    cut=o['Hair']
    length={'fade':.296,'crop':.114,'swept':.137}[cut]
    length*=.87+.13*np.cos(azimuth*4*np.pi)
    length=length*(1.-front)+.054*front
    side=(.874 if cut=='fade' else .688)
    amount=(side*(1.-front)+.289*front)*(1.-smooth(r/length))
    # Richer color at the roots, where less light reaches the scalp.
    depth=.714+.307*smooth(r/.54)
    depth+=.102*np.cos(azimuth*12*np.pi+r*4.88)*np.sin(np.pi*r)
    tone=tone+np.maximum(.006,.024-np.mean(tone)*.13)*np.array([.715,.521,.417])
    colour=(tone[None]*depth[:,None])*(1.-amount[:,None])+scalp[None]*.79*amount[:,None]
    attr="At the temples"
    assert not m.attributes.get(attr)
    field=m.color_attributes.new(name=attr,type='BYTE_COLOR',domain='POINT')
    pixels=np.zeros((len(m.vertices),4),'f')
    pixels[:,3]=1.
    pixels[ids,:3]=colour
    field.data.foreach_set('color',pixels.ravel())
    name='Short hair  |  Clipper fade'
    mat=bpy.data.materials.get(name)
    if mat is None:
        mat=bpy.data.materials.new(name)
        mat.use_nodes=True
        mat.diffuse_color=(.069,.036,.021,1)
        tree=mat.node_tree
        def node(name,x,y):
            part=tree.nodes.new('ShaderNode'+name)
            part.location=(x,y)
            return part
        def link(a,i,b,j):tree.links.new(a.outputs[i],b.inputs[j])
        bs=tree.nodes.get('Principled BSDF')
        bs.inputs['Specular IOR Level'].default_value=.204
        bs.inputs['Roughness'].default_value=.476
        bs.inputs['Sheen Weight'].default_value=.036
        col=node('VertexColor',-564,430)
        col.layer_name=attr
        src=node('TexCoord',-1712,161)
        def fibre(space,scale,y,label):
            v=node('VectorMath',-1494,y)
            v.operation='MULTIPLY'
            link(src,space,v,0)
            v.inputs[1].default_value=scale
            u=node('TexNoise',-1271,y)
            u.label=label
            u.inputs['Scale'].default_value=1.
            u.inputs['Detail'].default_value=2.67
            u.inputs['Roughness'].default_value=.56
            u.inputs['Distortion'].default_value=.112
            link(v,0,u,'Vector')
            return u
        long=fibre('UV',(743.,10.78,1.),331,'Comb')
        short=fibre('Generated',(362.,368.,1296.),-103,'Stubble')
        mix=node('MixRGB',-996,201)
        mix.inputs[0].default_value=.313
        link(long,'Fac',mix,1)
        link(short,'Fac',mix,2)
        val=node('ValToRGB',-803,97)
        stops=val.color_ramp.elements
        stops[0].position=.289
        stops[0].color=(.136,.126,.115,1)
        stops[1].position=.736
        stops[1].color=(2.729,2.601,2.417,1)
        mid=stops.new(.518)
        mid.color=(.783,.74,.715,1)
        link(mix,0,val,0)
        tint=node('MixRGB',-322,322)
        tint.blend_type='MULTIPLY'
        tint.inputs[0].default_value=1.
        link(col,0,tint,1)
        link(val,0,tint,2)
        link(tint,0,bs,'Base Color')
        bump=node('Bump',-313,-184)
        bump.inputs['Strength'].default_value=.423
        bump.inputs['Distance'].default_value=.000816
        link(mix,0,bump,'Height')
        link(bump,0,bs,'Normal')
    m.materials.append(mat)
    return len(m.materials)-1

def short_surface(o,ids,sizes,uv):
    import bmesh
    m=o.data
    slot=crop_pigment(o,ids,uv)
    bm=bmesh.new(use_operators=False)
    bm.from_mesh(m)
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    bucket={int(i) for i in ids}
    erase={e for i in bucket for e in bm.verts[i].link_edges}
    # Only replace the patch above the hairline.
    for edge in erase:
        assert all(v.index in bucket for v in edge.verts)
    for edge in sorted(erase,key=lambda e:e.index):
        bm.edges.remove(edge)
    layer=bm.loops.layers.uv['Tailoring']
    lookup=dict(zip(ids,uv,strict=True))
    def panel(indices):
        face=bm.faces.new([bm.verts[i] for i in indices])
        face.material_index=slot
        face.smooth=True
        corners=[lookup[loop.vert.index] for loop in face.loops]
        seam=max(z[0] for z in corners)-min(z[0] for z in corners)>.6
        for (x,y),loop in zip(corners,face.loops):
            if seam and x<.21:x+=1.
            loop[layer].uv=(.251+1.081*x+(.059+.042*np.cos(x*12.56637))*y**1.36+.00421*np.sin(x*37.6991+y*4.88),.935*y)
    bands=[v.tolist() for v in np.split(ids,np.cumsum(sizes[:-1]))]
    for down,up in zip(bands,bands[1:]):
        n=len(down)
        m1=len(up)
        ratio=n//m1
        assert n==ratio*m1
        for i in range(n):
            j=(i+ratio//2)//ratio
            k=(i+1+ratio//2)//ratio
            f=[down[i],down[(i+1)%n]]
            if j!=k:f.append(up[k%m1])
            panel(f+[up[j%m1]])
    top=bands[-1]
    panel([top[0],top[1],top[2],top[3]])
    panel([top[3],top[4],top[5],top[0]])
    bm.to_mesh(m)
    bm.free()
    m.update()

def short_hair(o):
    if not o.name.startswith('Fan ') or o.get('Ball cap') or o.get('Rig') or o.get('Detail') not in ('Gallery','Portrait') or o.get('Hair') not in ('fade','crop','swept') or o.get('Short cut'):return
    z=regions(o)
    ids=np.flatnonzero(z=='Hair')
    linked=o['Detail']=='Gallery'
    sizes=([48]*11+[24,6]) if linked else ([72]*19+[18,6])
    assert len(ids)==sum(sizes),(o.name,len(ids))
    m=o.data
    def states():return [m.vertices]+[k.data for k in m.shape_keys.key_blocks]
    before=np.stack([coordinates(q) for q in states()])
    rows,n=(6,24) if linked else (8,36)
    ref=before[0,ids[:rows*n]].reshape(rows,n,3).astype(float)
    tree,bind=short_frame(o,before[0],ref)
    pos,uv=short_crop(o,tree,sizes)
    fresh=bind(pos)
    short_surface(o,ids,sizes,uv)
    assert np.array_equal(z,regions(o))
    if linked:
        hook=o.modifiers['Fitted to head']
        hook.vertex_indices_set(list(hook.vertex_indices)+ids.tolist())
        new=np.repeat(fresh[None],len(before),axis=0)
    else:
        # Apply the same rigid movement as the old dome on each key.
        src=before[:,ids[:rows*n]].astype(float)
        c=src.mean(1,keepdims=True)
        q=src-c
        U,_,V=np.linalg.svd(q[0].T@q)
        R=U@V
        assert np.min(np.linalg.det(R))>.999999
        assert np.max(np.linalg.norm(q-q[0]@R,axis=-1))<.00001,o.name
        new=(fresh-c[0])@R+c
    for k,(old,pts) in enumerate(zip(states(),before,strict=True)):
        assert np.array_equal(coordinates(old),pts)
        pts[ids]=new[k]
        old.foreach_set('co',pts.ravel())
    o['Short cut']='Linked scalp' if linked else 'Keyed scalp'
    o.data.update()
    return True

def short_cuts(scene):
    count=sum(bool(short_hair(o)) for o in scene.objects)
    print("Joined short cuts",count,flush=True)
    return count
