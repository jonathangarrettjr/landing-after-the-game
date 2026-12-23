"""Fit the short sleeve at the arm opening and shape the fabric around
bent elbows. Preserve the shoulders, wrist seams and hands."""
import numpy as np
def unit(q):return q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1.e-11)
def length(q):return np.linalg.norm(q,axis=-1)
def dot(q,r):return np.sum(q*r,axis=-1,keepdims=True)
def smooth(x):
    a=np.clip(x,0.,1.)
    return a*a*(3.-2.*a)
def cm(q):return q.mean(-2)
def radii(q):return length(q-cm(q)[...,None,:])
def profile(p,d):
    # Units are metres at a stature of 1.78 m.
    axis=d['st']@p[:,d['ix']]
    a,e,w=axis[:,0:1],axis[:,4:5],axis[:,9:10]
    u=unit(e-a)
    sh=p[:,d['cap']]
    j=-1 if len(d['cap'])==8 else -3
    ring=sh[:,j];U=ring.mean(1,keepdims=True)
    delta=ring-U
    N=unit(np.cross(delta,np.roll(delta,-1,axis=1)).sum(1,keepdims=True))
    N=np.where(dot(N,u)>0,N,-N)
    r=length(delta).mean(1)[:,None,None]
    return a,e,w,u,sh,U,N,r

def relevant(d):
    n=d['cap'].shape[-1]
    if d['kind']=='mesh':
        ids=d['mesh'][d['rank']<7];rim=d['mesh'][d['rank']==0]
    else:
        ids=d['arm'][:n*(2 if len(d['cap'])==12 else 3)];rim=ids[:n]
    return ids,rim

def sleeve(p,d):
    if d['cut']!='short':return
    a,e,w,u,sh,U,N,r=profile(p,d)
    cap=d['cap'];band=len(cap)==8
    mesh=d['kind']=='mesh'
    # Keep the shoulders and chest seam. Adjust the ease gradually toward
    # the hem, retaining the weave, uneven opening and turned-in cloth.
    if band:
        R=np.clip(.899*r,.054,.065)
        centers=sh.mean(-2,keepdims=True)
        eta=dot(centers-a[:,None],u[:,None])/dot(U-a,u)[:,None]
        gain=1.-smooth((eta-.181)/.817)*(1.-R[:,None]/r[:,None])
        p[:,cap]=centers+gain*(sh-centers)
    else:
        centers=sh.mean(-2,keepdims=True)
        radial=sh-centers
        rr=length(radial).mean(-1)[:,:,None,None]
        R=np.clip(.843*r,.056,.074)
        eta=dot(centers-a[:,None],u[:,None])/dot(U-a,u)[:,None]
        gain=1.-smooth((eta-.115)/.835)*(1.-R[:,None]/r[:,None])
        gain[:,-2:]=(R[:,None]-np.array([.0026,.0036])[None,:,None,None])/rr[:,-2:]
        p[:,cap]=centers+gain*radial
    ids,rim=relevant(d)
    off=p[:,ids]-U
    cos=dot(N,u)
    h=dot(off,N)/cos
    ct=h*u
    # Round in planes normal to the humerus. Keep the original distance
    # behind the oblique edge so a hidden skin border never pops through.
    v=off-ct
    ray=unit(v-dot(v,u)*u)
    radius=length(v-dot(v,u)*u)[...,None]
    bend=w-e
    b=unit(bend-dot(bend,u)*u)
    z=dot(ray,b)
    base=np.minimum(np.clip(.674*r,.043,.056),R-(.010 if band else .013))
    goal=base*(1.+.031*(2.*z*z-1.)+.009*z-.042*smooth((h+.011)/.084))
    if mesh:
        weight=smooth((h+.058)/.041)*smooth((.077-h)/.066)
        weight*=smooth((radius-.003)/(.006 if band else .013))
        bias=np.clip(radius-goal,-.006,.006)*.41
        target=radius+(goal+bias-radius)*weight
    else:
        weight=smooth((.101-h)/.072)
        # Slightly more room deep inside the sleeve, beyond the lining.
        target=radius+(goal-radius)*weight
    # Preserve depth while expanding each individual radial vector.
    cross=target*(ray-u*dot(ray,N)/cos)
    p[:,ids]=U+ct+cross

    if not mesh:
        # The first course is buried under the turn-back. Check it against
        # all side planes of the lining, including an oblique shoulder.
        c=p[:,cap[-1]]
        centre=np.mean(c,axis=1,keepdims=True)
        v=c-centre
        e=np.roll(v,-1,1)-v
        n=unit(np.cross(v,e).sum(1,keepdims=True))
        out=unit(np.cross(e,n))
        x=p[:,rim]-centre
        depth=dot(x,n)*n
        side=x-depth
        reach=dot(v,out).swapaxes(1,2)-.0027
        s=(reach/np.maximum(.001,side@out.swapaxes(1,2))).min(2,keepdims=True)
        p[:,rim]=centre+depth+side*np.minimum(1.,s)

from sidefit import regions,section
from hinge_test import trace
from deltoid import loops
from joint_space import Dressing,garment_period
from drape import coordinates
def anatomy(o):
    z=regions(o)
    _,sl=section(o.data,z=='Coat')
    key='m' if any(m.name.startswith('Arm ') and ' m' in m.name for m in o.data.materials) else 'f'
    n=int(o.name.split()[1]) if o.name.startswith('Fan ') else 0
    role=o['Role'];scale=o['Height m']/1.78;he=o.get('Detail')
    p=coordinates(o.data.vertices)
    for i,side in enumerate('RL'):
        cut,kind,ix,st=trace(o,z,sl,p,side,key)
        cap,arm,f=sl[i],np.flatnonzero(z=='Arm.'+side),np.flatnonzero(z=='Fingers.'+side)
        mesh=f[0]-372+np.arange(372) if len(f)>1000 else np.empty(0,dtype=int)
        yield dict(cap=cap,arm=arm,mesh=mesh,rank=loops()[0][:372],f=f,ix=ix,st=st,key=key,scale=scale,kind=kind,cut=cut,role=role,name=o.name,tag=side,rig=bool(o.get('Rig')),n=n,length=len(f),detail=he)
def shape(p,arms):
    for d in arms:
        sleeve(p,d)
def fit(o):
    if not o.get('Performance seed') or o.get('Arm fit'):return
    arms=list(anatomy(o))
    ids=[]
    for d in arms:
        if d['cut']=='short':ids.extend([d['cap'].ravel(),relevant(d)[0]])
    if not ids:return
    keep=np.unique(np.concatenate(ids))
    refs=np.unique(np.r_[keep,arms[0]['ix'],arms[1]['ix']])
    m=o.data
    scale=arms[0]['scale']
    storage=[m.vertices]+([k.data for k in m.shape_keys.key_blocks] if m.shape_keys else [])
    if o.get('Rig'):
        raw=[coordinates(k) for k in storage]
        def edit(p,f,bind):
            t=p[None].astype(float)/scale
            shape(t,arms)
            p[keep]=t[0,keep]*scale
            return {}
        Dressing(o,refs).retarget(edit,(),cycle=garment_period(o))
        for k,orig in zip(storage,raw):
            orig[keep]=coordinates(k)[keep]
            k.foreach_set('co',orig.ravel())
    else:
        a=np.stack([coordinates(k) for k in storage])
        p=a.astype(float)/scale
        shape(p,arms)
        a[:,keep]=p[:,keep]*scale
        for k,v in zip(storage,a):k.foreach_set('co',v.ravel())
    o['Arm fit']='Natural arm girth • fitted hems'
    m.update()
    return True
def finish(s):
    done=sum(1 for o in s.objects if fit(o))
    print('Short sleeves fitted',done,flush=True)
    return done

# The fabric changes the radius of the biceps. After the hem is fitted,
# keep the skin on its own side of the bend and extend the contour with
# matching sculpted rings through every shape key on the coarser meshes.
from sidefit import knots

def open_fold(o,arms=None,stats=None):
    if not o.get('Performance seed') or not o.name.startswith('Fan '):return {}
    if o.get("Elbow arc"):return {}
    if arms is None:arms=list(anatomy(o))
    if not any(d['kind']=='rings' and d['cut']!='long' for d in arms):return {}
    me=o.data
    storage=[me.vertices]+[c.data for c in me.shape_keys.key_blocks]
    coords=np.stack([coordinates(k) for k in storage])
    result={}
    prolong=[]
    for d in arms:
        if d['kind']!='rings' or d['cut']=='long':continue
        neck=d['cap']
        n=neck.shape[1]
        t=knots(len(neck),False)[-3] if len(neck)>2 else None
        # Ring stations are shared by the short-sleeve sweeps.
        j=(1+int(.431>t-.087)+int(n==16 and .558>t-.087) if t is not None else 5+int(n==16))
        indices=d['arm'][n*j:n*(j+1)]
        a,e,w=(d['st'].astype(float)@coords[:,d['ix']])[:,[0,4,-1],:].transpose(1,0,2)
        u=unit(e-a);v=unit(w-e)
        ray=unit(u+v)
        scale=d['scale']
        side=coords[:,indices].astype(float)
        pos=np.einsum('ijk,ik->ij',side-e[:,None],ray)/scale
        if stats is not None:
            stats.append([o.name,d['tag'],len(neck),n,j,bool(o.get('Rig')),round(float(pos.max()*1000),4),int(indices[0])])
        # Round off the corner of the biceps nearest the forearm, with a
        # tangent approach to the separating plane, leaving 3 mm of ease.
        if pos.max()<-.0018 and np.min((u*v).sum(axis=1))>.66:continue
        gap=np.maximum(0.,pos+.005)
        offset=np.where(gap<.004,gap*gap/.008,gap-.002)
        movement=np.max(offset)

        if o.get('Rig'):
            raise AssertionError((o.name,t,n,j,movement))
        side-=offset[:,:,None]*scale*ray[:,None]
        coords[:,indices]=side
        # Ease the bend on the outer edge and follow the olecranon.
        flex=np.clip((.13-np.sum(u*v,axis=1))/.53,0.,1.)
        flex=flex**2*(3-2*flex)
        inside=unit(v-u)
        h=5 if n==16 else 2
        inds=d['arm'][n*j:n*(j+h+1)].reshape(h+1,n)
        p=coords[:,inds].astype(float)
        D=np.einsum('kijb,kb->kij',p-e[:,None,None],inside)
        if n==16:
            # Smooth the outside as a continuous surface in the bend
            # plane, preserving the compressed section on the inside.
            r=(p-e[:,None,None])/scale
            X=np.sum(r*inside[:,None,None],axis=-1)
            Y=np.sum(r*ray[:,None,None],axis=-1)
            Z=np.sum(r*np.cross(inside,ray)[:,None,None],axis=-1)
            # A smooth lower bound on the outer contour. Spread the tip
            # over both adjacent bands rather than flattening the middle.
            reach=np.minimum(.006,-.0315+.0083*(Y/.026)**2)
            gap=reach-X
            correction=.5*(gap+np.sqrt(gap*gap+.008**2))
            envelope=np.exp(-((Z/.035)**2))*.84
            rear=np.clip((.008-X)/.044,0.,1.)
            rear=rear*rear*(3-2*rear)
            crown=.012*rear*np.exp(-((Y-.008)/.041)**2-(Z/.038)**2)
            corner=np.exp(-((X-.007)/.029)**2-((Y-.048)/.028)**2-(Z/.032)**2)
            shift=(crown-.012*corner)[...,None]*inside[:,None,None]-(.0115*corner)[...,None]*ray[:,None,None]
            # Where the tip extends all the way back to the previous ring,
            # ease both together, with no change of regime across keys.
            height=X[:,2].min(1)-X[:,3].min(1)
            mix=np.clip((height-.002)/.009,0.,1.)
            gain=(.065+.714*mix*mix*(3.-2.*mix))[:,None,None,None]
            rounded=(correction*envelope)[...,None]*inside[:,None,None,:]
            shift=rounded+gain*(shift-rounded)
            p[:,1:-1]+=scale*flex[:,None,None,None]*shift[:,1:-1]
            # Fill the long arc from the elbow to the first forearm
            # course, leaving the inner fold linear.
            f=np.clip((-.004*scale-D[:,3])/(.03*scale),0.,1.)
            correction=(p[:,3]+p[:,4]-p[:,2]-p[:,5])*(.114*f*f*(3.-2.*f)*flex[:,None])[...,None]
            curve=np.stack([(2*p[:,3]+p[:,4])/3.+correction,(p[:,3]+2*p[:,4])/3.+correction],axis=1)
            prolong.append((inds[3:5],curve.astype('f'),d['tag']))
        else:
            # Add two sections on either side of the central course.
            # Interpolate a convex quadratic at the bony point, staying on
            # the original rails near the compressed inner crease.
            D=np.einsum('kijb,kb->kij',p-p.mean(2,keepdims=True),inside)
            mix=np.clip((.019*scale-D[:,1])/(.036*scale),0.,1.)
            mix=mix*mix*(3.-2*mix)*(.36+.64*flex[:,None])
            start=coords[:,d['arm'][n*(j-1):n*j]].astype(float)
            end=coords[:,d['arm'][n*(j+3):n*(j+4)]].astype(float)
            folds=np.stack([.095*(start-p[:,0]+p[:,1]-p[:,0]),
                            .115*(p[:,0]+p[:,2]-2*p[:,1]),
                            .106*(p[:,1]+end-2*p[:,2])],axis=1)*mix[:,None,:,None]
            curve=np.stack([((2*p[:,0]+p[:,1])/3.+folds[:,0]/9.),
                            ((p[:,0]+2*p[:,1])/3.+folds[:,1]/9.),
                            ((2*p[:,1]+p[:,2])/3.+folds[:,1]/9.),
                            ((p[:,1]+2*p[:,2])/3.+folds[:,2]/9.)],axis=1)
            p+=folds
            prolong.append((inds,curve.astype('f'),d['tag']))
        coords[:,inds]=p
        indices=inds.ravel()

        result[d['tag']]=dict(first=int(indices[0]),count=int(n*(h+1)),around=n,extra=48 if n==12 else 32,peak_mm=round(float(1000*movement*scale),5),
            changed=int((offset.max(0)>1.e-7).sum()),keys=len(coords)-1)
    if result:
        if prolong:
            coords=add_sections(o,prolong,coords)
            storage=[me.vertices]+[c.data for c in me.shape_keys.key_blocks]
        for block,co in zip(storage,coords):block.foreach_set('co',co.ravel())
        me.update()
        o['Elbow arc']='Continuous bend • '+', '.join(result)
    return result

def add_sections(o,prolong,poses,cloth=False):
    """Preserve old indices for the wrist anchor and every body weight.
    Extend only the longitudinal strips on the coarser elbows, with UVs
    interpolated on each panel so a split in the weave stays separate.
    """
    import bmesh
    m=o.data
    bm=bmesh.new(use_operators=False)
    bm.from_mesh(m)
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    bm.edges.index_update()
    bm.faces.index_update()
    layers=list(bm.loops.layers.uv.values())
    assert len(layers)==len(m.uv_layers)>0,(o.name,len(layers))
    deflayer=bm.verts.layers.deform.active
    oldlen=len(bm.verts)
    pieces=[poses]
    for ids,curve,tag in prolong:
        count=ids.shape[1]
        select=o.vertex_groups['Select | Coat' if cloth else 'Select | Arm.'+tag].index
        bm.verts.ensure_lookup_table()
        registry={int(v):bm.verts[int(v)] for v in ids.ravel()}
        for j in range(len(ids)-1):
            low,high=ids[j:j+2]
            lo,hi=list(map(int,low)),list(map(int,high))
            row1=[registry[x] for x in lo]
            row2=[registry[x] for x in hi]
            verts=[]
            for sub in (0,1):
                block=curve[:,2*j+sub]
                pieces.append(block)
                row=[]
                for pt in block[0]:
                    v=bm.verts.new(pt.tolist())
                    v[deflayer][select]=1.
                    row.append(v)
                verts.append(row)
            rows=[row1,*verts,row2]
            clear=[]
            strips=[]
            for k in range(count):
                edge=bm.edges.get((row1[k],row2[k]))
                assert edge is not None and len(edge.link_faces)==2,(o.name,tag,k,j,lo,hi)
                clear.append(edge)
                p=(k+1)%count
                face,=[f for f in edge.link_faces if row1[p] in f.verts]
                assert face.smooth and len(face.verts)==4
                ll=list(face.loops)
                idx=[r.vert.index for r in ll]
                first=idx.index(lo[k])
                positive=idx[(first+1)%4]==lo[p]
                lut={r.vert.index:np.array([r[uv].uv[:] for uv in layers]) for r in ll}
                strips.append((positive,face.material_index,lut))
            for e in clear:bm.edges.remove(e)
            for k,(positive,slot,lookup) in enumerate(strips):
                p=(k+1)%count
                for layer in range(3):
                    cells=[(k,layer),(p,layer),(p,layer+1),(k,layer+1)]
                    if not positive:cells=cells[::-1]
                    panel=bm.faces.new([rows[v][i]for i,v in cells])
                    panel.material_index=slot
                    panel.smooth=True
                    for loop,(i,v) in zip(panel.loops,cells):
                        vals=lookup[lo[i]]+(lookup[hi[i]]-lookup[lo[i]])*(v/3.)
                        for uv,value in zip(layers,vals):loop[uv].uv=value
    bm.verts.index_update()
    bm.to_mesh(m)
    bm.free()
    m.update()
    full=np.concatenate(pieces,axis=1)
    assert full.shape[1]==len(m.vertices)==oldlen+sum(q.shape[1]*2*(len(q)-1) for q,b,t in prolong)
    return full

def final_folds(scene):
    adjusted={o.name:record for o in scene.objects if (record:=open_fold(o))}
    print('Sculpted elbow arcs',len(adjusted),sum(len(row) for row in adjusted.values()),flush=True)
    finish_long(scene)
    return adjusted


def long_curve(q):
    # Work from biceps to the end of the forearm, in metres at 1.78m.
    short=q.shape[1]==12
    j,l=(7,9) if short else (11,16)
    a=q[:,5];w=q[:,l]
    e=q[:,j].mean(1,keepdims=True)
    C=a.mean(1,keepdims=True)
    V=w.mean(1,keepdims=True)
    u=unit(e-C);v=unit(V-e)
    bend=unit(u+v)
    hinge=unit(np.cross(u,v))
    inside=unit(np.cross(hinge,bend))
    alpha=dot(bend,u).clip(.34,1.)
    upper=a-C;lower=w-V
    def project(r,z):
        a=dot(r,np.cross(hinge,z))
        b=dot(r,hinge)
        return unit(np.concatenate((a,b),axis=-1))
    front=project(upper,u);back=project(lower,v)
    direction=unit(.43*front+.57*back)
    # Radius variation follows the cut of the jersey, sweatshirt or jacket.
    r0=length(upper).mean(1)[:,None,None]
    r1=length(lower).mean(1)[:,None,None]
    r=.39*r0+.61*r1
    radial=direction[:,:,:1]
    r*=.979
    inside_r=r*radial
    lateral=r*direction[:,:,1:]
    A=dot(e-a,bend);B=dot(w-e,bend)
    # Keep the inside crease within the two regions of the sleeve,
    # even when the arm nearly doubles back on itself.
    peak=inside_r/alpha
    height=.087+0.*peak
    peak-=np.maximum(peak-height,0.)*.92
    # Roll over the outside of the joint, letting the inner edge
    # retain a little of the folded fabric.
    cushion=smooth(-radial/.34)
    top=peak+cushion*(inside_r-peak)*.953
    def vertex(dist,end,frac,side):
        offset=end-e
        p=abs(frac)
        if p<1.e-10:return e+inside*top+hinge*lateral
        x=p*dist*side
        # Use a cubic along the outer edge and reduce its influence at
        # the crease. Both derivatives at the top follow the elbow.
        ext=dot(offset,inside)
        slope=ext-peak
        rho=.15+.76*cushion*smooth((1.-alpha)/.29)
        t=np.minimum(1.,p/rho)
        y=peak+slope*p+((1.+2.*t)*(top-peak)-t*rho*slope)*(1.-t)**2
        k=dot(offset,hinge)
        z=lateral+(k-lateral)*p
        return e+x*bend+y*inside+z*hinge
    # Sample both tangents of each turn. The distant cut needs more
    # rows around the point than the original twelve sections provide.
    if short:
        stations=(-.48,-.32,-.16,0.,.18,.36,.54)
    else:
        stations=(-.766,-.491,-.347,-.241,-.121,0.,.127,.264,.391,.697)
    target=np.stack([vertex(A,a,-f,-1.) if f<0 else vertex(B,w,f,1.) for f in stations],axis=1)
    return target

def long_sleeve(o):
    if o.get('Soft long sleeves') or o.get('Performance seed') is None or not o.name.startswith('Fan '):return {}
    arms=list(anatomy(o))
    if all(d['cut']!='long' for d in arms):return {}
    extra=[]
    m=o.data
    storage=[m.vertices]+[a.data for a in m.shape_keys.key_blocks]
    v=np.stack([coordinates(k) for k in storage])
    info={}
    for d in arms:
        cap=d['cap']
        if d['cut']!='long':continue
        short=len(cap)==12
        if not short and d['role']!='sit':continue
        assert not d['rig'] and len(cap) in (12,22)
        old=v[:,cap].astype(float)/d['scale']
        c=cm(old)
        j,l=(7,9) if short else (11,16)
        theta=np.arccos(dot(unit(c[:,j]-c[:,5]),unit(c[:,l]-c[:,j])).clip(-1.,1.))
        # A small bend already has a smooth outline. Do not frame
        # nearly straight arms using an unstable fold direction.
        if short and np.max(theta)<.81 and d['role']!='sit':continue
        q=long_curve(old)
        if short:
            span=cap[6:9]
            v[:,span]=d['scale']*q[:,[0,3,6]]
            extra.append((span,(q[:,[1,2,4,5]]*d['scale']).astype('f'),d['tag']))
        else:v[:,cap[6:16]]=q*d['scale']
        info[d['tag']]=[len(cap),round(float(np.degrees(theta.max())),2)]
    if not info:return {}
    if extra:
        off=len(m.vertices)
        v=add_sections(o,extra,v,cloth=True)
        storage=[m.vertices]+[a.data for a in m.shape_keys.key_blocks]
        for ids,curve,tag in extra:
            o['Sleeve bend.'+tag]=(off,curve.shape[1]*curve.shape[2])
            off+=curve.shape[1]*curve.shape[2]
        assert off==len(m.vertices)
    assert np.isfinite(v).all()
    for x,y in zip(storage,v):x.foreach_set('co',y.ravel())
    m.update()
    o['Soft long sleeves']=' '.join(info)
    return info

def finish_long(s):
    done={o.name:r for o in s.objects if (r:=long_sleeve(o))}
    print('Curved cloth',len(done),sum(map(len,done.values())),flush=True)
    return done
