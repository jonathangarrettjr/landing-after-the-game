"""Set the decorative strips flush with the surrounding walking surface."""
def bed(scene):
    quay(scene)
    import numpy as np
    ob=next(o for o in scene.objects if o.type=='MESH' and o.name.startswith('Fountain • inlaid plaza'))
    if ob.get('Flush stone'):return
    me=ob.data
    a=np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',a.ravel())
    matrix=np.array(ob.matrix_world)
    assert np.max(abs(matrix-np.eye(4)))<.0001
    x,y,z=a.T
    radius=np.hypot(x,y)
    # Do not lower the basin, jets, island or edge. These belong to
    # the low circular fountain in the centre of Fountain Court.
    edge=np.zeros(len(x),bool)
    for j in range(3):
        edge|=(abs(abs(abs(x)-9.214-.533*j)-.23)<.00012)
    side=edge&(abs(abs(y+14.7)-14.7005)<.00012)&(abs(z-.027)<.00012)
    bands=((abs(abs(y+8.932)-.2615)<.00012)|(abs(abs(y-10.197)-.2615)<.00012))
    wide=bands&(abs(abs(abs(x)-17.437)-7.388)<.00012)&(abs(z-.035)<.00012)
    arcs=(y>-.004)&(radius>9.05)&(radius<10.36)&(abs(z-.019)<.00012)
    bands=side|wide|arcs
    num=[int(t.sum()) for t in (side,wide,arcs)]
    print('Paving',num,flush=True)
    assert min(num)>0,num
    # Keep a narrow separation from the underlying brick to avoid
    # coincident surfaces in the wide shots.
    z[arcs]=.00141
    z[side]=.00109
    z[wide]=.00197
    me.vertices.foreach_set('co',a.ravel())
    me.update()
    ob['Flush stone']='Stone stripes set flush for the walking and dancing figures.'

def bases(scene):
    """Keep a heavy central cast foot under the tabletops. Only the
    nine-sided, flared floor casting changes. The column and the table
    heights stay where they were.
    """
    import numpy as np
    count=0
    done=set()
    for o in scene.objects:
        if o.type!='MESH' or not o.name.startswith(('Food hall','Restaurant','Riverwalk','Patio gallery','Pavilion','West riverwalk','West promenade','Cafeteria')):continue
        me=o.data
        if me in done:continue
        done.add(me)
        if me.get('Table castings'):
            count+=me['Table castings'];continue
        faces=np.empty(len(me.polygons),'i')
        me.polygons.foreach_get('loop_total',faces)
        ix=np.where(faces==9)[0]
        if not len(ix):continue
        p=np.empty((len(me.vertices),3),'f')
        me.vertices.foreach_get('co',p.ravel())
        hit=0
        for k in ix:
            if k+1>=len(faces) or faces[k+1]!=9:continue
            i,j=[np.array(me.polygons[t].vertices) for t in (k,k+1)]
            a=p[i].astype(float);b=p[j].astype(float)
            x=a.mean(0);y=b.mean(0)
            if np.max(abs(y-x-[0,0,.062]))>.000035:continue
            if abs(np.linalg.norm(a-x,axis=1)-.287).max()>.00004:continue
            if abs(np.linalg.norm(b-y,axis=1)-.22).max()>.00004:continue
            p[i]=x+(a-x)*.66;p[j]=y+(b-y)*.66
            hit+=1
        if hit:
            me.vertices.foreach_set('co',p.ravel())
            me.update()
            me['Table castings']=hit
            count+=hit
            print('Table castings',o.name,hit,flush=True)
    return count

def linen(scene):
    """Dress each occupied table once. The detailed tables already have
    a tray at the centre. At other tables move the tray in to that spot.
    Keep a single opening for the folded paper in each metal dispenser.
    """
    import bmesh
    import numpy as np
    trays=[]
    candidates=[]
    for o in scene.objects:
        if o.type!='MESH' or not o.name.startswith(('10b ','Food hall')):continue
        me=o.data
        if me.get('Table service'):continue
        p=np.empty((len(me.vertices),3),'f')
        me.vertices.foreach_get('co',p.ravel())
        if o.name.startswith('10b '):
            if len(p)==146:
                v=p[-68:-60]
                if np.max(abs(np.ptp(v,axis=0)-[.26,.19,.018]))<.0001:
                    xy=v[:,:2].mean(0)-[.175,-.089]
                    candidates.append((o,xy))
            continue
        ids=np.where((abs(p[:,2]-5.94)<.00005))[0]
        hits=0
        for j in ids:
            if j+68>len(p):continue
            v=p[j:j+8]
            if abs(np.ptp(v,axis=0)-[.26,.19,.018]).max()>.0001:continue
            if abs(v[0,0]-v[:,0].min())>.0001 or abs(v[0,1]-v[:,1].min())>.0001:continue
            if abs(p[j+8:j+16,2].mean()-6.024)>.0001:continue
            trays.append(v[:,:2].mean(0))
            pleats(p[j:j+68])
            hits+=1
        if hits:
            me.vertices.foreach_set('co',p.ravel())
            me.update()
            me['Table service']=hits
    trimmed=0
    for o,xy in candidates:
        me=o.data
        if any(np.linalg.norm(z-xy)<.006 for z in trays):
            bm=bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.delete(bm,geom=list(bm.verts)[-68:],context='VERTS')
            bm.to_mesh(me);bm.free()
            assert len(me.vertices)==78
            trimmed+=1
        else:
            p=np.empty((len(me.vertices),3),'f')
            me.vertices.foreach_get('co',p.ravel())
            p[-68:]+=[-.175,.089,-.006]
            pleats(p[-68:])
            me.vertices.foreach_set('co',p.ravel())
        me.update();me['Table service']=1
    print('Napkin trays',len(trays),'set places',len(candidates),'duplicates removed',trimmed,flush=True)
    return trimmed

def pleats(v):
    import numpy as np
    origin=v[:8].mean(0)
    for k in range(3):
        q=v[16+8*k:24+8*k]
        x=(q[:,0]-q[:,0].mean())*.489
        y=q[:,1]-q[:,1].mean()
        h=(q[:,2]-q[:,2].min())/.04
        q[:,0]=origin[0]+x+(k-1)*(.019+.01*h)
        q[:,1]=origin[1]+.941*y
        q[:,2]=origin[2]+.143+h*(.018 if k!=1 else .026)+y*.033*(k-1)

def supper(scene):
    """Dress the plates in the gallery with a small sandwich.
    Part of the imagined event service. Small geometry at the camera distance.
    """
    import numpy as np, bmesh, bpy, math
    palette=[
        ('Toasted brioche',(.53,.171,.033),.51),
        ('Lower crust',(.78,.338,.087),.63),
        ('Leaf',(.073,.264,.024),.55),
        ('Grilled patty',(.069,.022,.011),.69),
        ('Sharp cheddar',(.966,.346,.016),.47),
        ('Tomato',(.504,.026,.012),.38),
        ('Sesame',(.777,.572,.276),.52)]
    materials=[]
    for name,color,rough in palette:
        mat=bpy.data.materials.new('Gallery supper / '+name)
        mat.use_nodes=True
        bs=mat.node_tree.nodes.get('Principled BSDF')
        mat.diffuse_color=(*color,1.)
        bs.inputs['Base Color'].default_value=mat.diffuse_color
        bs.inputs['Roughness'].default_value=rough
        materials.append(mat)
    servings=0
    for ob in sorted(scene.objects,key=lambda ob:ob.name):
        if ob.type!='MESH' or not ob.name.startswith('10b  ') or ob.get('Supper'):continue
        me=ob.data
        if len(me.vertices) not in (78,146):continue
        p=np.empty((len(me.vertices),3),'f')
        me.vertices.foreach_get('co',p.ravel())
        if np.max(np.abs(p[:24,2].mean()-5.9515))>.0002:continue
        x,y,z=p[:24].mean(0)
        base=float(p[:24,2].max())-.00038
        v=p[24:38]
        if abs(np.linalg.norm(v[:,:2]-[x,y],axis=1).mean()-.078)>.0004:continue
        offset=len(me.materials)
        for m in materials:me.materials.append(m)
        mesh=bmesh.new();mesh.from_mesh(me)
        bmesh.ops.delete(mesh,geom=list(mesh.verts)[24:38],context='VERTS')
        rng=np.random.default_rng(317+sum(map(ord,ob.name)))
        twist=rng.uniform(0.,math.pi)
        def face(v,k,smooth):
            f=mesh.faces.new(v)
            f.smooth=smooth
            f.material_index=offset+k
        def courses(spec,k,n=24,leaf=0.,square=False):
            phi=twist+rng.uniform(-.09,.09)
            prev=None
            for r,h in spec:
                row=[]
                for j in range(n):
                    a=math.tau*j/n+phi
                    f=1.+.015*math.sin(5*a+.7*k)+.018*math.sin(3*a-.3*k)+leaf*(.11*math.sin(9*a)+.054*math.sin(13*a))
                    lift=.00092*math.sin(4*a+k)+leaf*.0035*math.sin(8*a)
                    if square:
                        f/=max(abs(math.cos(a-twist)),abs(math.sin(a-twist)))**.84
                        lift-=.013*max(0,(f-1.)/.384)
                    row.append(mesh.verts.new((x+r*f*math.cos(a),y+r*f*math.sin(a),base+h+lift)))
                if prev is not None:
                    for j in range(n):face((prev[j-1],prev[j],row[j],row[j-1]),k,True)
                else:face(row[::-1],k,False)
                prev=row
            face(row,k,True)
        courses([(.056,0),(.063,.004),(.064,.012),(.059,.019)],1)
        courses([(.042,.015),(.069,.019),(.073,.021),(.041,.023)],2,36,1.)
        courses([(.055,.018),(.066,.024),(.064,.036),(.056,.039)],3,26,.178)
        courses([(.053,.037),(.06,.039),(.058,.041)],4,24,0.,True)
        courses([(.057,.04),(.062,.042),(.061,.05)],5)
        courses([(.059,.049),(.065,.054),(.062,.066),(.051,.075),(.035,.081),(.014,.084),(.003,.084)],0,28)
        for j in range(25):
            a=j*2.399963
            r=.048*math.sqrt((j+.4)/25.)
            centre=(x+r*math.cos(a),y+r*math.sin(a),base+.0847-.0088*(r/.048)**2)
            arg=rng.uniform(0,math.tau)
            u,v=math.cos(arg),math.sin(arg)
            ring=[]
            for dx,dy in [(.0022,0),(0,.00092),(-.0022,0),(0,-.00092)]:
                ring.append(mesh.verts.new((centre[0]+dx*u-dy*v,centre[1]+dx*v+dy*u,centre[2])))
            high=mesh.verts.new((centre[0],centre[1],centre[2]+.0007))
            low=mesh.verts.new((centre[0],centre[1],centre[2]-.0031))
            for i in range(4):
                face((ring[i-1],ring[i],high),6,True)
                face((ring[i],ring[i-1],low),6,True)
        mesh.to_mesh(me);mesh.free();me.update()
        ob['Supper']='Illustrative food service'
        servings+=1
    print('Gallery plates',servings,flush=True)

def quay(scene):
    """Lower the seven narrow bands on either side of the river walk.
    The shoe contact plane is the same as the rest of the promenade.
    """
    import numpy as np
    ob=next(o for o in scene.objects if o.type=='MESH' and o.name.startswith('Fountain • inlaid plaza'))
    if ob.get('Quay finish'):return
    me=ob.data
    co=np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',co.ravel())
    x,y,z=co.T
    assert np.max(abs(np.asarray(ob.matrix_world)-np.eye(4)))<.0001
    edge=abs(abs(abs(x)-20.238)-9.41)<.00013
    row=np.zeros(len(co),bool)
    for k in range(7):
        row|=abs(abs(y+28.462-k*.174)-.074)<.00013
    top=edge&row&(abs(z-.035)<.00008)
    base=edge&row&(abs(z-.001)<.00008)
    assert top.sum()==base.sum()==56,(top.sum(),base.sum())
    z[top]=.00089
    z[base]=-.00711
    me.vertices.foreach_set('co',co.ravel())
    me.update()
    ob['Quay finish']='Seven flush inlays on each approach to the water.'
    print('Promenade paving',int(top.sum()),int(base.sum()),flush=True)

def dining(scene,strict=True):
    """A smaller surface on four cafe tables gives the shoulder bags room.
    Both rims have sixteen sides. Preserve the stand, height, dishes, glass
    and the table centre. The projecting metal trim supports the wood top.
    """
    import numpy as np
    surfaces={
        'Patio gallery • -1': [(-50.87,-26.33,.746),(-29.27,-26.33,.746)],
        'Patio gallery • 1': [(50.85,-26.33,.746)],
        'Food hall • 4': [(-29.18773,23.94032,5.896)]}
    total=0
    for name,items in surfaces.items():
        o=scene.objects.get(name)
        if o is None:
            assert not strict,name
            continue
        assert o.type=='MESH' and len(o.modifiers)==0
        me=o.data
        if 'Clear rim' in me:
            total+=me['Clear rim']
            continue
        assert np.max(abs(np.array(o.matrix_world)-np.eye(4)))<.00001
        n=len(me.vertices)
        p=np.empty((n,3),'f')
        me.vertices.foreach_get('co',p.ravel())
        for x,y,h in items:
            delta=p[:,:2]-[x,y]
            r=np.linalg.norm(delta,axis=1)
            for width,depth,new in [(.49,[-.022,.012],.445),(.469,[.014,.044],.433)]:
                mask=(np.abs(r-width)<.00005)&(np.min(abs(p[:,2,None]-h-np.array(depth)),axis=1)<.00005)
                assert mask.sum()==32,(o.name,x,y,width,mask.sum())
                mid=p[mask,:2].astype(float).mean(0)
                assert np.linalg.norm(mid-[x,y])<.00002
                p[mask,:2]=mid+(p[mask,:2]-mid)*(new/width)
            total+=1
        me.vertices.foreach_set('co',p.ravel())
        me.update()
        me['Clear rim']=len(items)
    if strict:assert total==4
    print("Cafe tables fitted",total,flush=True)
    return total

def cables(scene):
    """Shorten the low loop over the east gallery. Rehang the existing sockets."""
    import numpy as np
    o=scene.objects['Patio gallery • 1']
    me=o.data
    if me.get('Cable sag mm')==220:return
    assert me.users==1 and not o.modifiers and not me.shape_keys
    assert np.max(abs(np.array(o.matrix_world)-np.eye(4)))<1e-5
    a=np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',a.ravel())
    x,y,z=a.T
    idx=np.flatnonzero((abs(x-21.78)<.07)&(y>-24.665)&(y<-8.2)&(z>6.95)&(z<7.62))
    assert len(idx)==3360 and np.max(np.diff(idx))==1
    # The three runs use landscape.festoon with 20 cable sections per bay.
    # Each span has two pentagonal ends, a socket and a glass bulb.
    chain=a[idx].astype(float).reshape(3,20,56,3)
    for bay,run in enumerate(chain):
        t=np.linspace(0,1,21)
        zold=7.54-4*.36*t*(1-t)
        znew=7.54-4*.22*t*(1-t)
        anchor=run[:,10:16].mean(1)
        assert np.max(abs(anchor[:,2]-zold[:-1]))<1e-5
        assert np.max(abs(anchor[:,1]-([-24.57,-19.18,-13.79][bay]+t[:-1]*5.41)))<1e-5
        # Rotate the cross sections with each span, preserving the wire gauge.
        for i,p in enumerate(run):
            r=p[:10].reshape(2,5,3)
            mid=r.mean(1)
            assert np.max(abs(mid[:,2]-zold[i:i+2]))<1e-5
            slope=np.arctan2(np.diff([zold[i:i+2],znew[i:i+2]],axis=1)[:,0],5.41/20)
            angle=slope[1]-slope[0]
            c,s=np.cos(angle),np.sin(angle)
            r[:,:,1:]=(r[:,:,1:]-mid[:,None,1:])@np.array([[c,s],[-s,c]])+mid[:,None,1:]
            r[:,:,2]+=(znew-zold)[i:i+2,None]
            p[10:,2]+=znew[i]-zold[i]
        assert run[:,:,2].min()>7.13
        assert np.max(abs(run[:-1,5:10].mean(1)-run[1:,:5].mean(1)))<1e-5
    a[idx]=chain.reshape(-1,3)
    me.vertices.foreach_set('co',a.ravel())
    me.update()
    me['Cable sag mm']=220
    print('East gallery lighting fitted',len(idx),'vertices',flush=True)

