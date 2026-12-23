"""Set the grain along each lock and continue a few crown ribbons down
the back of the closer heads. All points remain part of the editable keyed
mesh. The design coordinates below are millimetres in the wearer's frame.
"""
import numpy as np
from math import pi,tau
from drape import Pattern,smooth,unit,coordinates
from headroom import local
from sidefit import regions
styles={'bob','long','waves'}
leading={991,976,864,616,977,617,981,861}
def panels(o,ids):
    full=o.get('Detail')=='Portrait'
    rig=bool(o.get('Rig'))
    cap=bool(o['Ball cap'])
    if rig:
        assert len(ids)==16222 and not cap
        first=720+461*22
        loose=ids[first:first+660].reshape(11,60)
        locks=ids[first+660:first+660+1364].reshape(31,11,4)
        return loose,list(locks)
    width,steps,count,shaft,skip=(38,14,30,5,288) if full else (26,11,17,4,144)
    skip+=int(o.get('Individual scalp locks',0))*(12 if cap else 22)
    loose=ids[skip:skip+steps*width].reshape(steps,width)
    bundles=[]
    j=skip+steps*width
    for i in range(count):
        reach=i in (0,count-1) and (o['Hair']!='bob' or not cap)
        n=steps+3*reach
        bundles.append(ids[j:j+n*shaft].reshape(n,shaft))
        j+=n*shaft
    return loose,bundles

def grain(o,shell,locks):
    m=o.data
    slot=next(i for i,ma in enumerate(m.materials) if ma.name.startswith('Cuticle '))
    field=np.full((len(m.vertices),3),np.nan)
    for j,part in enumerate([shell,*locks]):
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
    k=np.where(j==0,1.146,.122+.018*np.sin(3.74*j))
    uv=np.empty((len(m.loops),2),'f')
    tex=m.uv_layers['Tailoring'].data
    tex.foreach_get('uv',uv.ravel())
    uv[ptr,0]=.291+.0413*np.cos(j*2.5321)+a*k+.00171*np.sin(1.114*j+4.96*b)+.00128*np.cos(j*2.51+8.71*b)
    uv[ptr,1]=.704*b
    lut[pos]=slot
    m.polygons.foreach_set('material_index',lut)
    tex.foreach_set('uv',uv.ravel())

def turn(p,cut,ids,n,trunk,locks):
    # The root of the cut sits just inside the actual cranium. Use rows
    # from the animated hairline to carry the part through the head turn.
    c,a=local(p,cut)
    def put(v,pts):
        p[v]=c+(pts@a)*(.001*cut.s)
    def get(v):return ((p[v]-c)@a.T)*(1000./cut.s)
    crown=get(ids[:720].reshape(12,60))
    mid=crown[6].mean(0)
    axis=unit(crown[6,0,:2]-crown[6,30,:2])
    across=np.array([*axis,0.])
    forward=np.array([-axis[1],axis[0],0.])
    ztop=crown[9,:,2].mean()+.62
    # Give each side a different weight and vary the level of the part.
    phase=2.*pi*(cut.seed%1087)/1087.
    kind=cut.object['Hair']
    short=kind=='bob'
    waves=kind=='waves'
    raised=27. if cut.hood else (25. if n==617 else 15.)
    def fall(beta,v,layer):
        v,b,layer=np.broadcast_arrays(v,beta,layer)
        f=np.cos(b);g=np.sin(b)
        # The tips turn toward the nape. At the side of the face leave
        # a few uneven, longer locks. A hood raises the lower edge.
        end=(22.+raised+6.*np.maximum(0.,-g)-3.*f+4.*np.cos(4.*b+phase))
        if not short:end=(-155. if not waves else -108.)+29.*f**2+8.1*np.cos(4*b)+6.4*np.cos(7*b+phase)+9.14*np.sin(b*3.91+phase)
        height=ztop+(end-ztop)*v
        blend=smooth((201.-height)/95.)
        bend=smooth((ztop-height)/139.)
        tip=smooth((v-.685)/.334)
        twist=(.036+.027*np.sin(b*5.91-.19))*np.sin(5.84*v+phase)+.063*v*np.sin(3.51*b+.61)
        turn=b+twist
        wave=1.76*np.sin(12.2*b-4.*v)+1.51*np.sin(23.2*b+5.36*v)
        if waves:wave+=7.5*np.sin(15.21*v+3.62*b+phase)
        rad=(62.6+24.8*bend+1.4*np.sin(v*pi*1.32)+wave*.79-3.73*tip)
        lens=(69.5+35.8*bend+4.*np.sin(pi*v)+wave-9.76*tip)
        rx=rad+layer
        ry=lens+layer
        x=np.cos(turn)*rx
        y=np.sin(turn)*ry-4.4*v**2
        q=mid+x[...,None]*across+y[...,None]*forward
        q[...,2]=height+(2.8*np.sin(b*15.251)+.91*np.cos(b*29.327))*v**3
        if not short:
            w=smooth((109.-height)/157.)
            follow=np.stack([f*(112.+wave+layer-6.88*tip)+6.21*np.cos(phase+v*5.5),-135.+np.minimum(0.,g)*(19.+layer+.54*wave)-9.51*smooth((17.-height)/91.)+2.76*np.cos(phase+8.*v),q[...,2]],axis=-1)
            q+=w[...,None]*(follow-q)
        # Conform the first sections to a horizontal slice of this person's
        # swept crown. Release into the curl as the hair passes the ear.
        phi=(turn*60./tau)%60.
        col=phi.astype(int)%60
        f0=(phi-np.floor(phi))[None,:,:,None]
        rib=crown[4:11,col]*(1.-f0)+crown[4:11,(col+1)%60]*f0
        k=((rib[:,:,:,2]<height).sum(0)-1).clip(0,5)
        i,j=np.indices(k.shape)
        a0=rib[k,i,j]
        a1=rib[k+1,i,j]
        t=((height-a0[...,2])/np.maximum(1.,a1[...,2]-a0[...,2])).clip(0.,1.)
        point=a0+t[...,None]*(a1-a0)
        out=unit((point-mid)*[1.,1.,0.])
        lift=.091*layer*(1.-smooth((ztop-height)/50.77))-5.647+(5.341+.27*wave+.346*layer)*smooth((ztop-height)/50.77)
        point+=lift[...,None]*out
        point[...,2]=q[...,2]
        q=point+(q-point)*blend[...,None]
        return q
    margin=.613 if short else .336
    a0,a1=-pi-margin,margin
    v=np.linspace(1.,0.,11)[:,None]
    b=np.linspace(a0,a1,30)[None,:]
    strand_width=1.73+8.33*(1.-smooth((v-.67)/.331))
    outer=fall(b,v,strand_width)
    inner=fall(b[:,::-1],v,-strand_width*.844)
    put(trunk,np.concatenate([outer,inner],axis=1))
    # Separate the silhouette into swept tapered sections. Roots and the
    # tapered finish vary individually. Sweep the cross-section in a plane
    # perpendicular to the tangent so highlights follow the strand.
    idx=np.arange(len(locks))[:,None]
    th=a1+(a0-a1)*idx/(len(locks)-1)
    t=np.linspace(0.,1.,11)[None,:]
    th=th+.037*np.sin(idx*1.612+phase+5.*t)+.024*np.cos(idx*2.44+4.56*t)
    v=t*(1.005+.0114*np.sin(phase+7.389*idx)+.00715*np.sin(3.41*idx))
    guide=fall(th,v,3.+6.3*np.sin(t*pi)**.501+.91*np.sin(idx+3.46*t))
    thick=(.24+5.14*np.sin(t*pi)**.76)*(.337+.663*smooth(t/.371))*(.87+.21*np.cos(3.254*idx))
    u=unit(np.gradient(guide,axis=1))
    ring=unit(np.cross(u,np.stack([np.cos(th),np.sin(th),np.zeros_like(th)],axis=-1)))
    north=np.cross(u,ring)
    radial=thick[:,:,None,None]*(ring[:,:,None]*np.array([1.56,0.,-1.56,0.])[None,None,:,None]+north[:,:,None]*np.array([0.,.822,0.,-.822])[None,None,:,None])
    put(np.array(locks),guide[:,:,None]+radial)
    # Replace a portion of the crown-only ribbons with finer edges that
    # continue into the front pieces. Keep their original split normals.
    curls=ids[720:10862].reshape(461,11,2)[1::3]
    i=np.arange(len(curls))[:,None]
    b=a1+(a0-a1)*((i*.6180339887+.2)%1.)
    b=b+.024*np.sin(5.4*t+1.33*i)+.0037*np.cos(7.3*i+17.*t)
    v=t*(1.004+.0088*np.sin(3.1*i+phase))
    space=.21+(10.19+5.79*np.cos(i*5.946+phase)+3.42*np.sin(i+5.*v))*smooth(v/.343)
    ribbon=fall(b,v,space)
    half=(.076+.17*np.sin(pi*t)**.71)[...,None]*np.stack([-np.sin(b),np.cos(b),.05*np.cos(b*5.2)],axis=-1)
    put(curls,np.stack([ribbon-half,ribbon+half],axis=2))

def turn_under(o,shell):
    # The two end caps of the swept section are non-planar. Connect
    # opposite banks directly so no diagonal can span the entire width.
    # This keeps the shape-key indices unchanged and inherits the face UVs.
    import bmesh
    m=o.data
    before=[coordinates(m.vertices)]+[coordinates(k.data) for k in m.shape_keys.key_blocks]
    count=len(m.polygons)
    bm=bmesh.new(use_operators=False)
    bm.from_mesh(m)
    bm.verts.ensure_lookup_table()
    n=shell.shape[1]
    assert n==60
    for end in (shell[0],shell[-1]):
        spans=[e for e in bm.verts[int(end[0])].link_faces if len(e.verts)==n]
        assert len(spans)==1
        face=spans[0]
        for j in range(1,n//2-1):
            part,edge=bmesh.utils.face_split(face,bm.verts[int(end[j])],bm.verts[int(end[-1-j])])
            assert part is not None
            if len(part.verts)>len(face.verts):face=part
        assert len(face.verts)==4
    bm.to_mesh(m)
    bm.free()
    m.update()
    assert len(m.polygons)==count+56
    root=int(shell[-1,0])
    span=np.arange(root,root+30)
    assert (np.linalg.norm(before[0][span]-before[0][root+59+root-span],axis=1)>.00045).all()
    for part,old in zip([m.vertices]+[k.data for k in m.shape_keys.key_blocks],before,strict=True):
        assert np.array_equal(coordinates(part),old),o.name

def finish(scene,whole=True):
    dressed=set()
    for ob in scene.objects:
        if not ob.name.startswith('Fan ') or ob.get('Hair') not in styles or ob.get('Detail')!='Portrait':continue
        n=int(ob.name.split()[1])
        if ob.get('Hair grain'):continue
        ids=np.flatnonzero(regions(ob)=='Hair')
        shell,bundles=panels(ob,ids)
        grain(ob,shell,bundles)
        if ob.get('Rig'):
            assert n in leading
            cut=Pattern(ob)
            for block in [ob.data.vertices]+[key.data for key in ob.data.shape_keys.key_blocks]:
                q=coordinates(block)
                turn(q,cut,ids,n,shell,bundles)
                block.foreach_set('co',q.ravel())
            if ob['Hair']!='bob':
                # The ends move with the shoulder blades as the head turns.
                # Use the same continuous falloff for the shell and ribbons.
                chair=ob.vertex_groups['Spine']
                scalp=ob.vertex_groups['Head']
                p=coordinates(ob.data.vertices)
                c,a=local(p,cut)
                h=(p[ids,2]-c[2])*(1000./cut.s)
                mix=np.rint(256.*.73*smooth((70.-h)/163.)).astype(int)
                for v in np.unique(mix[mix>0]):
                    item=ids[mix==v].tolist()
                    scalp.add(item,1.-float(v)/256.,'REPLACE')
                    chair.add(item,float(v)/256.,'REPLACE')
            turn_under(ob,shell)
            dressed.add(n)
        ob.data.update()
        ob['Hair grain']='Continuous from the part into the ends'
    if whole:assert dressed==leading,dressed
    print('Shoulder locks',len(dressed),flush=True)
