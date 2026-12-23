"""Close views of the walking pair.

Each rig retains its existing vertices, pose keys and UVs. Direct a subset
of the fine ribbons over the crown or along the ponytail. The reference
frame is inferred from the sclera, so the cut turns with the head even in
the transition poses. Hair design coordinates are millimetres.
"""
import numpy as np
from mathutils.bvhtree import BVHTree
from footlights import eye_chart, gaze
from drape import unit, coordinates, smooth, Pattern
from math import tau
from sidefit import regions

def fan_axes(o):
    me=o.data
    mat=next(i for i,m in enumerate(me.materials) if m.name.startswith('Eyes • ivory'))
    ix=np.unique([j for p in me.polygons if p.material_index==mat for j in p.vertices])
    white=ix.reshape(2,-1)
    ref=eye_chart([-1.39,-.28,.453,.82,1.08,1.156,1.29,1.41,1.568])*np.array([14.78,15.263,14.32])
    fetch=np.linalg.pinv(np.column_stack([ref,np.ones(len(ref))]))
    centre=ref.mean(0)+[0.,73.651,71.861]
    def space(p):
        r=(fetch@p[white[0]])[:3];c=p[white].mean((0,1))-centre@r
        return c,r
    return space

def sheet(o,trunk,bundles):
    """Narrow UV stripes on the loose part of a ponytail. The tight
    curls after each broad lock retain their old contrasting highlights."""
    m=o.data
    slot=next(i for i,x in enumerate(m.materials) if x.name.startswith('Cuticle '))
    field=np.full((len(m.vertices),3),np.nan)
    for j,part in enumerate([trunk,*bundles]):
        rows,wide=part.shape
        field[part,0]=np.arange(wide)/wide
        field[part,1]=np.arange(rows)[:,None]/(rows-1)
        field[part,2]=j
    tex=m.uv_layers['Tailoring'].data
    uv=np.empty((len(m.loops),2),'f')
    tex.foreach_get('uv',uv.ravel())
    used=np.empty(len(m.loops),'i')
    m.loops.foreach_get('vertex_index',used)
    first=np.empty(len(m.polygons),'i')
    m.polygons.foreach_get('loop_start',first)
    for index in np.flatnonzero(np.isfinite(field[used[first],0])):
        poly=m.polygons[int(index)]
        if poly.loop_total!=4:continue
        ix=slice(poly.loop_start,poly.loop_start+4)
        data=field[used[ix]].copy()
        a,b,j=data.T
        if np.ptp(a)>.6:a[a<.2]+=1.
        if np.ptp(b)<1.e-6:continue
        sc=.621 if j[0]==0 else (.077+.022*np.cos(1.252*j))
        uv[ix,0]=.33+.0261*np.sin(j*3.164)+a*sc+.0033*np.sin(b*9.342+3.14*j)
        uv[ix,1]=b*.822
        poly.material_index=slot
    assert np.isfinite(uv).all()
    tex.foreach_set('uv',uv.ravel())

class Pony:
    def __init__(self,o,where,p):
        self.o=o;self.space=where
        z=regions(o);first=np.flatnonzero(z=='Hair')[0]
        self.count=int(o['Individual scalp locks'])
        self.sides=60;self.cols=12
        self.shell=np.arange(first,first+720).reshape(12,60)
        self.ribbons=np.arange(first+720,first+720+self.count*22).reshape(-1,11,2)
        group=self.ribbons[-1,-1,-1]+1
        self.trunk=np.arange(group,group+182).reshape(13,14)
        switches=np.arange(group+182,group+182+39*91).reshape(-1,91)
        self.tresses=switches[:,:52].reshape(39,13,4)
        self.lines=switches[:,52:].reshape(39,13,3)
        band=group+182+39*91
        self.band=np.arange(band,band+80).reshape(-1,20)
        assert np.all(z[self.band]=='Hair')
        names=o.data.materials
        poly=o.data.polygons[next(p.index for p in o.data.polygons if self.band[1,1] in p.vertices[:])]
        assert '15141B' in names[poly.material_index].name
        self.rng=np.random.default_rng(31874+int(o['Performance seed']))
        org,r=self.space(p)
        self.local=(p-org)@np.linalg.inv(r)
        num=self.count
        self.ntail=int(.2462*num)
        self.nover=int(.1812*num)
        order=self.rng.permutation(num)
        self.tail=self.ribbons[order[:self.ntail]]
        self.over=self.ribbons[order[self.ntail:self.ntail+self.nover]]
        self.upper()
        self.base()
        sheet(o,self.trunk,self.tresses)

    def upper(self):
        s=self.local[self.shell].copy()
        phi=np.arange(60)*tau/60.
        # Round the two high temple points just above the ears. Leave
        # the exposed lobe, piercing and front wisps where they were.
        az=(phi+np.pi)%(2*np.pi)-np.pi
        side=np.where(abs(az)<np.pi*.5,az,np.sign(az)*np.pi-az)
        weights=(1.-smooth(np.arange(12)/5.5))[:,None]
        dz=-9.78*np.exp(-((side+.097)/.151)**2)+5.23*np.exp(-((side-.224)/.105)**2)
        s[:,:,2]+=weights*dz
        s[:,:,0]+=weights*(1.22*np.exp(-((side+.124)/.224)**2)*np.cos(phi))
        # Spread the abrupt notch over five knots. The long curve behind
        # the ear should sit underneath the stiffer part of the ponytail.
        for s0,d in [(0,1),(30,-1)]:
            cols=(s0+d*np.arange(-5,6))%60
            w=(1.-smooth(np.arange(12)/4.0))[:,None]
            rise=np.array([0.,2.4,4.24,5.66,2.41,-4.57,1.27,1.81,-.5,.91,.0])
            s[:,cols,2]+=w*rise
            widen=np.array([0.,1.18,2.21,3.22,3.52,3.78,1.74,.893,.642,0.,0.])
            s[:,cols,0]+=w*widen*d
        # Comb the lower rows upwards from the hairline. Compress
        # excess volume behind the ears without intersecting the skull.
        weight=smooth((np.minimum(np.arange(60)-31.,59.-np.arange(60)))/4.65)
        for i,(drop,tuck) in enumerate([(22.,.107),(20.1,.061),(17.2,.108),(11.8,.128),(5.31,.097),(1.6,.063),(.0,.038)]):
            w=weight*(.921+.079*np.sin(6.11*phi))
            s[i,:,2]-=w*drop
            s[i,:,:2]*=1.-(w*tuck)[:,None]
        # Round the silhouette at the end of the comb lines.
        axis=s[-1].mean(0)
        axis[2]=s[-2,:,2].mean()+1.69
        s[-1]=axis+.009*(s[-2]-axis)
        for j,w in ((10,.67),(9,.261),(8,.095)):
            distance=np.linalg.norm(s[j,:,:2]-axis[:2],axis=1)
            s[j,:,2]=(1.-w)*s[j,:,2]+w*(axis[2]-.0043*distance**2)
        self.hat=s
        rows=[]
        for i in range(11):
            for j in range(60):
                a=i*60+j;b=i*60+(j+1)%60
                rows.append([a,b,b+60,a+60])
        rows.append(list(range(660,720)))
        tree=BVHTree.FromPolygons(s.reshape(-1,3).tolist(),rows)
        # Round the stray tips over the part without pressing down the hair
        # on either side. Keep some fine variations above the new surface.
        skip=np.r_[self.over[:,0,0],self.tail[:,0,0]]
        fresh=self.ribbons[~np.isin(self.ribbons[:,0,0],skip)]
        work=self.local[fresh]
        live=work.mean(2)
        near=np.where(live[:,:,2]>183.)
        q=live[near];w=work[near]
        for k,(x,y,z) in enumerate(q):
            pt,_,_,_=tree.ray_cast((x,y,224.),(0.,0.,-1.),78.)
            if pt is None:continue
            stop=pt.z+1.12+.55*np.sin(3.76*k)
            if z>stop:w[k,:,2]-=z-stop
        self.soft=fresh[near];self.tip_points=w
        # A narrow transition between the combed hair and the face. Sample a
        # root on the actual forehead, curl it away from the skin and settle
        # the free end between the brushed locks. Avoid the earlobes.
        h0=int(np.flatnonzero(regions(self.o)=='Face')[0])
        tris=self.o.data.loop_triangles
        tri=np.empty((len(tris),3),'i')
        tris.foreach_get('vertices',tri.ravel())
        skin=tri[(tri.min(1)>=h0)&(tri.max(1)<h0+4388)]-h0
        face=BVHTree.FromPolygons(self.local[h0:h0+4388].tolist(),skin.tolist(),all_triangles=True)
        rs=np.random.default_rng(1163)
        # Take from the denser areas, avoiding existing fine hairs at the edge.
        eligible=fresh[(self.local[fresh[:,0,0],2]>107.)|(self.local[fresh[:,0,0],1]<-26.)]
        n=min(331,len(eligible))
        self.edge=eligible[rs.permutation(len(eligible))[:n]]
        paths=[]
        centre=np.array([0.,-1.,82.])
        cur=np.linspace(0,1,11)
        for j in range(n):
            u=rs.uniform(3.52,26.7) if j%3 else rs.uniform(2.36,6.77)
            if j%3==0 and j%2==0:u=30.-u
            front=np.clip((min(u,30.-u)-4.9)/4.,0.,1.)
            turn=rs.uniform(-.964,.965)*(.43+.784*front)
            turn+=(.33-(u>15)*.66)*front
            def sample(k,delta):
                col=u+turn*delta
                idx=int(col)
                return s[k,idx]*(1.-col+idx)+s[k,(idx+1)%60]*(col-idx)
            a=sample(0,0)
            e=sample(int(rs.integers(2,5)),1.)
            across=unit(e-a)
            yaw=unit(np.cross(across,unit(a-centre)))
            pos=a-across*rs.uniform(1.91,6.85)+yaw*rs.uniform(-1.4,1.1)
            pos[2]-=rs.uniform(.536,3.921)
            v=unit(pos-centre)
            pick=face.ray_cast(centre,v,161.)[0]
            root=np.asarray(pick) if pick is not None else a-3.15*v
            drift=rs.uniform(-1.733,1.83)
            amount=rs.uniform(.55,1.13)
            lift=rs.uniform(.11,1.28)
            tip=rs.uniform(.042,.104)
            tentative=root+cur[:,None]*(e-root)+np.sin(np.pi*cur)[:,None]*yaw*drift
            path=[]
            for k,p0 in enumerate(tentative):
                w=unit(p0-centre)
                found=tree.ray_cast(centre,w,175.)[0]
                d=face.ray_cast(centre,w,171.)[0]
                reach=np.linalg.norm(p0-centre)
                base=np.linalg.norm(np.asarray(d)-centre) if d is not None else reach
                wall=np.linalg.norm(np.asarray(found)-centre) if found is not None else base
                t=cur[k]
                r=base+smooth((t-.067)/.427)*max(0.,wall-base)+lift*np.sin(np.pi*t)**.45
                if t==0.:r=base-.16
                if t==1.:r=wall-.653
                path.append(centre+w*r)
            path=np.asarray(path)
            side=unit(np.cross(np.gradient(path,axis=0),path-centre))
            side*=tip*amount*(.32+np.sin(cur*np.pi)**.651)[:,None]
            paths.append(np.stack([path-side,path+side],axis=1))
        self.feather=np.asarray(paths)
        # Bring strands from both temples towards the tied section. Keep a
        # few of them just above the comb line to break up the rim light.
        n=self.nover
        rand=lambda a,b:self.rng.uniform(a,b,(n,1))
        head=np.array([0,-4.,81.])
        pick=rand(-2.29,7.11)
        pick+=self.rng.choice([0.,30.],(n,1))
        pick=np.where(pick>15.,60.-pick,pick)%60.
        a=pick.astype(int);sh=pick-a
        i=rand(.51,4.16).astype(int)
        q=s[i,a]*(1.-sh[:,:,None])+s[i,(a+1)%60]*sh[:,:,None]
        pad=rand(.9,1.1)
        goal=np.concatenate([rand(-22.,22.),-105*pad,rand(111.,132.)],axis=1)[:,None,:]
        t=np.linspace(0.,1.,11)[None,:,None]
        v=unit(q-head);w=unit(goal-head)
        neck=unit(v*(1.-t)+w*t+np.sin(t*np.pi)*np.concatenate([rand(-.081,.081),rand(-.067,.067),rand(.0,.34)],axis=1)[:,None])
        track=np.empty_like(neck)
        for j in range(n):
            for i in range(11):
                d=neck[j,i];pt,_,_,_=tree.ray_cast(head,d,192.)
                track[j,i]=np.array(pt) if pt is not None else head+87.*d
        curve=np.sin(t[:,:,0]*np.pi)
        lift=rand(.41,1.43)+rand(.12,2.32)*(rand(0.,1.)>.897)
        long=rand(.33,1.7)*np.sin(12.8*t[:,:,0]+rand(0.,tau))
        amount=-.71+(1.36+lift+long*.197)*curve**.52
        tangent=unit(np.gradient(track,axis=1))
        trans=unit(np.cross(tangent,neck))
        size=rand(.038,.115)*(.23+curve**.57)
        rest=track+neck*amount[:,:,None]
        side=trans*size[:,:,None]
        self.flow=np.stack([rest-side,rest+side],axis=2)

    def base(self):
        n=self.ntail
        rng=self.rng
        random=lambda a,b:rng.uniform(a,b,(n,1))
        self.which=rng.integers(0,len(self.tresses),size=n)
        t=np.linspace(0.,1.,11)[None,:]
        u=(t*random(.81,1.015)+.004)*12
        self.index=np.clip(u.astype(int),0,11)
        self.mix=(u-self.index)[:,:,None]
        # Short hairs leave the bundle at different places. The loops on
        # each side are still locked into the same root under the elastic.
        self.beta=random(-2.6,2.6)+t*random(-.847,.72)+np.sin(t*5.2+random(-3,3))*.17
        arc=np.sin(t*np.pi)**.7
        spin=random(.124,.231)
        thin=random(.51,1.)
        self.width=((arc*.8+.206)*spin*thin)[:,:,None]
        fly=(random(0.,1.)<.191)*random(.51,1.481)
        self.offset=(arc*(random(.14,.627)+.201*np.sin(t*11.+random(-3.,3.))+fly))
        self.offset[:,:2]*=.419
        self.offset[:,0]=-.54
        self.wiggle=arc*(.573+fly*2.45)*np.sin(t*10.699+random(0.,tau))
        self.tip=(fly*t**4*random(-8.81,10.01))[:,:,None]
        self.phase=random(0.,tau)

    def fit(self,p,origin,r):
        p[self.soft]=self.tip_points@r+origin
        p[self.edge]=self.feather@r+origin
        p[self.shell]=self.hat@r+origin
        p[self.over]=self.flow@r+origin
        inv=np.linalg.inv(r)
        sections=(p[self.tresses]-origin)@inv
        trunk=(p[self.trunk].mean(1)-origin)@inv
        centres=sections.mean(2)
        # The hair mass swings on the original keyed centre line.
        # Vary the spread, taper and bend of the surrounding locks,
        # working in the plane perpendicular to that guide.
        t=np.linspace(0.,1.,13)[None,:,None]
        rng=np.random.default_rng(17562)
        nr=len(self.tresses)
        pair=lambda x,y:rng.uniform(x,y,(nr,1,1))
        phase=pair(0.,tau)
        wave=pair(-1.,1.)
        start=centres-trunk
        tang=unit(np.gradient(trunk,axis=0))[None]
        uncurl=unit(np.cross(tang,start))
        spread=np.zeros_like(start)
        pull=pair(.318,1.936)*t**1.32*np.sin(11.741*t+phase)
        roll=pair(.916,1.077)+.041*np.sin(13.6*t+phase*.66)
        spread+=start*((roll-1.)*smooth((t-.138)/.182))
        spread+=uncurl*(wave*(t**1.624)*6.75+pull)
        spread+=unit(start)*t**2.26*pair(-3.8,5.244)
        spread+=tang*(pair(-6.,6.)*t**3)
        scale=1.+smooth((t-.15)/.31)*pair(-.346,.089)-.216*smooth((t-.78)/.22)
        new=centres+spread
        cross=sections-centres[:,:,None]
        lifts=new[:,:,None]+cross*scale[:,:,None]
        p[self.tresses]=lifts@r+origin
        ribbons=(p[self.lines]-origin)@inv
        ribbons=new[:,:,None]+(ribbons-centres[:,:,None])*scale[:,:,None]
        p[self.lines]=ribbons@r+origin
        sections=lifts
        centres=new
        radii=np.linalg.norm(sections-centres[:,:,None,:],axis=3).mean(2)
        # Interpolate down the existing animated bundles. Build the
        # transverse frame from the central spine, away from the neck.
        def along(v):
            a,b=v[self.which[:,None],self.index],v[self.which[:,None],self.index+1]
            return a+(b-a)*self.mix
        guide=along(centres)
        width=along(radii[:,:,None])[:,:,0]
        axis=unit(np.gradient(guide,axis=1))
        outer=along(centres-trunk)
        across=unit(np.cross(axis,outer))
        normal=unit(np.cross(across,axis))
        ray=normal*np.cos(self.beta[:,:,None])+across*np.sin(self.beta[:,:,None])
        side=unit(np.cross(axis,ray))
        radius=(.934+self.offset)*width
        path=guide+ray*radius[:,:,None]+side*self.wiggle[:,:,None]+axis*self.tip
        edge=self.width*(side*np.cos(self.phase[:,:,None])+ray*np.sin(self.phase[:,:,None]))
        wisp=np.stack([path-edge,path+edge],axis=2)
        p[self.tail]=wisp@r+origin


class Clipper:
    """Ease the clipped hair at the temples, following the real face
    surface up under the hat. There is no independent beard shell."""
    def __init__(self,o,where,p):
        z=regions(o)
        hair=np.flatnonzero(z=='Hair')[0]
        head=np.flatnonzero(z=='Face')[0]
        self.shell=np.arange(hair,hair+720).reshape(12,60)
        group=np.arange(hair+720,hair+720+647*12).reshape(647,6,2)
        assert np.all(z[group]=='Hair')
        org,r=where(p)
        local=(p-org)@np.linalg.inv(r)
        s=local[self.shell].copy()
        tri=o.data.loop_triangles
        idx=np.empty((len(tri),3),'i');tri.foreach_get('vertices',idx.ravel())
        pick=idx[(idx.min(1)>=head)&(idx.max(1)<head+4388)]-head
        tree=BVHTree.FromPolygons(local[head:head+4388].tolist(),pick.tolist(),all_triangles=True)
        for k,d in ((0,1),(30,-1)):
            # Blend the tapered cut into the under-surface of the cap.
            for i in range(1,7):
                j=(k+i*d)%60
                rate=np.clip(1.-np.arange(12)/6,0.,1.)**.7
                s[:,j,0]+=d*rate*[.27,.41,.71,-.68,-1.66,-1.27][i-1]
                s[:,j,2]+=rate*[.0,.91,-.36,.78,1.64,1.13][i-1]
        # Keep the rear of the short cut close to the animated occipital
        # bone. The short turned-under edge ends in the nape. Place the
        # exposed second row far enough out to cover the skin between knots.
        origin=np.array([0.,-2.,0.])
        source=s.copy()
        n=60
        for j in range(32,59):
            d=min(j-32,58-j)
            blend=smooth(d/3.121)
            x=source[0,j,0]
            end=6.71+.00683*x*x+.824*np.sin(.181*x)+.689*np.cos(.312*x)
            sl=blend*(end-source[0,j,2])
            for i in range(7):
                a=s[i,j]
                a[2]+=sl*(1.-smooth(i/6.2))
                axis=origin.copy();axis[2]=a[2]
                radial=unit(a-axis)
                pt=tree.ray_cast(axis+radial*151.,-radial,114.)[0]
                if pt is None:continue
                height=(a-np.array(pt))@radial
                # The inner row is the only one allowed inside the skin.
                goal=[-.641,1.82,2.86,4.08,4.981,4.651,2.871][i]
                delta=goal-height
                if i>=4:delta=max(0.,delta)
                a+=radial*blend*delta
        self.co=s
        delta=s-source
        # Carry short ribbons with the revised surface, allowing uneven tips.
        strands=local[group].copy()
        ctr=strands.mean(axis=2)
        u=(np.arctan2(ctr[:,:,1]+2.,ctr[:,:,0])*n/tau)%n
        ia=u.astype(int).clip(0,n-1);a=u-ia
        ib=(ia+1)%n
        heights=source[:8,ia,2]*(1.-a)+source[:8,ib,2]*a
        ka=np.clip(np.sum(ctr[:,:,2][None]>heights,axis=0)-1,0,6)
        jj,ii=np.indices(ka.shape)
        lifts=heights[ka,jj,ii]
        b=np.clip((ctr[:,:,2]-lifts)/np.maximum(heights[ka+1,jj,ii]-lifts,.1),0.,1.)
        interpolate=lambda k:delta[k,ia]*(1.-a[...,None])+delta[k,ib]*a[...,None]
        offset=interpolate(ka)*(1.-b[...,None])+interpolate(ka+1)*b[...,None]
        offset*=smooth((74.21-ctr[:,:,2:3])/19.46)
        strands+=offset[:,:,None]
        self.reed=group
        self.cover=strands
        rng=np.random.default_rng(73291)
        # Reassign a minority of the original short hair ribbons to the fade.
        self.guides=group[rng.permutation(len(group))[:178]]
        flows=[]
        for d in [-1.,1.]:
            for i in range(89):
                a=i/89.
                bottom=38.77+43.01*a+rng.uniform(-3.72,3.09)
                reach=27.91+.429*max(0.,bottom-46.)+rng.uniform(-6.638,2.553)
                height=rng.uniform(3.61,7.84)
                slope=rng.uniform(1.19,4.67)
                path=[]
                for f in np.linspace(0.,1.,6):
                    start=[100.*d,reach-f*slope-.41*np.sin(f*np.pi),bottom+height*f]
                    v,n,_,_=tree.ray_cast(start,(-d,0.,0.),70.)
                    assert v is not None
                    path.append(np.array(v))
                g=np.array(path)
                t=np.linspace(0.,1.,6)
                # Keep the first millimetre in the sideburn, clear of the ear.
                g[:,0]+=d*np.array([-.236,.136,.35,.494,.358,.084])*rng.uniform(.89,1.31)
                line=unit(np.cross(np.gradient(g,axis=0),[d,.23,0.]))
                width=np.array([.029,.123,.151,.152,.147,.028])*rng.uniform(.46,1.07)
                flows.append(np.stack([g-line*width[:,None],g+line*width[:,None]],axis=1))
        self.flow=np.asarray(flows)

    def fit(self,p,origin,r):
        p[self.reed]=self.cover@r+origin
        p[self.shell]=self.co@r+origin
        p[self.guides]=self.flow@r+origin

def tune(o):
    if not o.get('Rig') or o.get('Detail')!='Portrait':return False
    m=o.data;seed=int(o['Performance seed'])
    slots=[m.name for m in o.data.materials]
    if not any(a.startswith('Iris • ') for a in slots):return False
    assert not o.get('Glance calibration um')
    gaze(o,slots)
    axes=fan_axes(o)
    ids=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',ids)
    counts=np.empty(len(m.polygons),'i');m.polygons.foreach_get('loop_total',counts)
    slot=np.empty(len(m.polygons),'i');m.polygons.foreach_get('material_index',slot)
    labels=np.repeat(slot,counts)
    def with_prefix(tag):
        matches=np.array([s.startswith(tag) for s in slots])
        return np.unique(ids[matches[labels]])
    skin=regions(o)=='Face'
    shine=with_prefix('Eyes • reflected').reshape(2,-1)
    liner=with_prefix('Fans • 2E1C19')
    liner=liner[skin[liner]]
    long=len(liner)==308
    eyelashes=liner.reshape(2,154) if long else None
    pony=None
    if seed==7801:pony=Clipper(o,axes,coordinates(m.vertices))
    if seed==308:
        pony=Pony(o,axes,coordinates(m.vertices))
        o['Tied section']='Fine ribbons resampled on moving bundles'
    for block in [m.vertices]+[k.data for k in m.shape_keys.key_blocks]:
        p=coordinates(block)
        origin,r=axes(p)
        if long:
            for j,d in enumerate((-1.,1.)):
                f=eyelashes[j,28:].reshape(14,3,3)
                lashes=p[f].astype('d')
                c=lashes.mean(2,keepdims=True)
                t=np.linspace(0.,1.,len(f))[:,None,None]
                wave=np.sin(t*17.5+.681*j)
                root=c[:,:1]
                swipe=root+(c-root)*(1.22+.287*t[:,None])
                far=(.394+1.13*t+.213*wave)*r[2]+d*(.317+.69*t+.068*wave)*r[0]
                swipe[:,1]+=.103*far
                swipe[:,2]+=far
                span=np.array([1.443,1.916,2.137])[None,:,None,None]
                p[f]=swipe+(lashes-c)*span
        if pony:pony.fit(p,origin,r)
        block.foreach_set('co',p.ravel())
    o['Cornea']='Ellipsoidal lens, original focus marks'
    m.update()
    return True
