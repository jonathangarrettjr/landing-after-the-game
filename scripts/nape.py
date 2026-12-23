"""Meet each reusable face at a single matched neck ring. The shared mesh
retains the jaw and nape profile of a foreground portrait. Only the lower neck
and shoulder need to be different for each member of the audience.
"""
def gallery_seam():
    F=HeadInputs['faces'][skin_surface]
    used=np.zeros(len(F),bool)
    ring=np.array(cervical[0])
    for k in range(4):
        used|=np.isin(F,ring).any(axis=1)
        ring=np.intersect1d(F[used],F[~used])
    assert len(ring)>30 and np.all(used.nonzero()[0]<len(portrait_uv))
    all_neck=np.vstack((F[used],cervical[-1]))
    inside=np.setdiff1d(all_neck,np.r_[ring,cervical[0],np.ravel(cervical[-1])])
    ids=np.r_[ring,np.setdiff1d(all_neck,ring)]
    newfaces=np.searchsorted(np.sort(ids),all_neck)
    out=np.argsort(ids)[newfaces]
    # Dirichlet interpolation between both anchors on the actual edge network.
    lookup={j:i for i,j in enumerate(ids)}
    adj=[set() for _ in ids]
    for f in out.tolist():
        for a,b in zip(f,f[1:]+f[:1]):
            adj[a].add(b);adj[b].add(a)
    moving=np.array([lookup[k] for k in inside])
    ring0=np.array([lookup[k] for k in cervical[0]])
    pins=np.r_[np.arange(len(ring)),ring0]
    L=np.eye(len(ids))
    for j in moving:L[j,list(adj[j])]=-1./len(adj[j])
    M=np.linalg.solve(L[moving][:,moving],-L[moving][:,pins])
    assert np.allclose(M.sum(1),1)
    facep=F[~used]
    unique,inv=np.unique(facep.ravel(),return_inverse=True)
    matches=np.searchsorted(unique,ring)
    assert (unique[matches]==ring).all()
    key=[881,1664,1655,3805,1507,955,1111,3271]
    idmarks=np.searchsorted(unique,key)
    assert (unique[idmarks]==key).all()
    return dict(head=~used,unique=unique,faces=inv.reshape((-1,4)).tolist(),
        area=out.tolist(),ring=ring,link=matches.tolist(),marks=idmarks.tolist(),
        ids=ids,moving=moving,pins=pins,weights=M,index0=ring0)
seams=gallery_seam()
def jawline(v,female):
    offset=np.array([0.,.017,1.557 if female else 1.554])
    pts=neck_bend(v*.001+offset,lambda i,j,k:(i,j,k),lambda q:q,female)
    return (pts-offset)*1000.
def shirt_to_jaw(female,skin,body,W,H):
    me,v=record['portrait']
    a=seams
    count=len(a['ring'])
    if record['basis']:
        cut_at('Neck join')
        record['regions'].append((len(vs)+count,'Nape'))
    T=np.array(W(H(0,0,0)))
    R=np.array([W(H(1,0,0)),W(H(0,1,0)),W(H(0,0,1))])-T
    arr=v[a['ids']]@R+T
    z=1.557 if female else 1.554
    idx=a['ids']>=len(HeadInputs['vertices'])
    idx[a['index0']]=True
    bottom=v[a['ids'][idx]]*.001+[0.,.017,z]
    origin=np.array(W(body(0,0,1.5)))
    axes=(np.array([W(body(.1,0,1.5)),W(body(0,.1,1.5)),W(body(0,0,1.6))])-origin)*10.
    arr[idx]=(bottom-[0,0,1.5])@axes+origin
    arr[a['moving']]=a['weights']@arr[a['pins']]
    mesh(arr.tolist(),a['area'],skin,True)
def gallery_seam_uv(me,v):
    layer,uvs=uv_sheet(me)
    strip=portrait_uv[seams['head'][:len(portrait_uv)]].reshape((-1,2))
    uvs[:len(strip)]=strip
    layer.data.foreach_set('uv',uvs.ravel())
    atr=me.color_attributes.new(name='Skin tone',type='BYTE_COLOR',domain='POINT')
    color=np.ones((len(me.vertices),4),'f')
    color[:len(v),3]=np.clip((v[:,2]+26.)/27.,0,1)
    color[np.array(seams['link']),3]=0.
    atr.data.foreach_set('color',color.ravel())
    me['Neck join']=seams['link']
    me['Measures']=seams['marks']
