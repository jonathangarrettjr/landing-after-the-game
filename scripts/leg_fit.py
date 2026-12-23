"""Grade denim and twill over the thigh, including seated and dancing
poses. Do not move the shared hip, kneecap, lower leg or planted foot."""
import numpy as np
def unit(q):return q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1.e-11)
def length(q):return np.linalg.norm(q,axis=-1)
def dot(q,r):return np.sum(q*r,axis=-1,keepdims=True)
def smooth(x):
    a=np.clip(x,0.,1.)
    return a*a*(3.-2.*a)
def cm(q):return q.mean(-2)
def radii(q):return length(q-cm(q)[...,None,:])
def index_leg(d,s):
    n=8 if d['detail']=='Gallery' else 16 if not d['rig'] else 20
    ix=np.arange(d['l']) if s=='R' else np.arange(d['l'],d['l']+d['r'])
    if d['cut']=='jeans':
        count={8:11,16:23,20:37}[n];knee={8:6,16:10,20:17}[n]
        cloth=ix[n+2:n+2+n*count].reshape(-1,n)
        main=cloth
    elif d['cut']=='shorts':
        count=7 if n==8 else 10
        cloth=ix[n+2:n+2+n*count].reshape(-1,n)
        end=len(ix)-n*7 if len(ix)>n*(count+14)+2 else len(ix)
        bare=ix[n+2+n*count:end].reshape(-1,n)
        knee=7 if n==8 else 10
        main=np.vstack([cloth,bare[2:]])
        knee=len(main)-(4 if n==8 else 7)
    elif d['role']=='drums':
        cloth=main=ix[:20*n].reshape(20,n)
        knee=10
    else:
        main=ix.reshape(-1,n)
        cloth=main
        knee=2 if n==8 else 4
    return main,cloth,knee

def tailor_leg(p,d,s):
    main,cloth,k=index_leg(d,s);n=cloth.shape[-1]
    short=d['cut']=='shorts'
    drummer=d['role']=='drums'
    if d['cut'] not in ('jeans','shorts') and not drummer:return
    seated=d['role'] in ('sit','drums')
    C=p[:,cloth].copy()
    knee=cm(p[:,main[k]])
    center=C.mean(-2,keepdims=True)
    front=unit(C[:,:,3*n//4]-C[:,:,n//4])
    radius=radii(C).mean(-1)
    # Follow the femur from the upper leg to the knee. The opening of
    # shorter shorts must leave room for the quadriceps.
    base=center[:,2,0]
    u=unit(knee-base)
    t=dot(center[:,:,0]-base[:,None],u[:,None])[...,0]/np.maximum(.112,length(knee-base)[:,None])
    x=np.clip(t,0.,1.)
    above=np.clip(radius[:,2:3],.088,.106)
    if short:
        # One shape per leg for the whole loop, independent of knee angle.
        end=cm(C[:,-1])
        skins=cloth[-1,-1]+1+np.arange(n*2).reshape(2,n)
        B=p[:,skins]
        ub=unit(end-cm(C[:,-4]))
        v=C[:,-1]-end[:,None]
        norm=unit(np.cross(v,np.roll(v,-1,1)).sum(1))
        norm=np.where(dot(norm,ub)>0.,norm,-norm)
        Bm=cm(B)
        depth=dot(Bm-end[:,None],norm[:,None])
        # Remove excess bell from longer shorts while allowing a little
        # break on the double line of stitching at the hem.
        taper=np.clip((length(end-base)-.011)/.218,0,1)
        start=np.clip(.046+.51*above,.091,.099)
        opening=np.maximum(.078,.093-.013*taper)
        run=length(center[:,:,0]-base[:,None])/np.maximum(.024,length(end-base)[:,None])
        a=np.clip(run,0.,1.)
        curve=.62*smooth(a)+.38*a
        goal=(1.-curve)*start+curve*opening[:,None]
        gain=np.clip((np.arange(len(cloth))[None,:]-.6)/1.81,0.,1.)
        goal[:,-3:]+=np.array([-.0009,.0007,.0001])
        target=radius+gain*(goal-radius)*.925
        # Keep some of the fabric's angular variation. The edge stands
        # free of the thigh at the narrowest side of the folded cloth.
        offset=C-center
        rr=length(offset)
        reduce=(.42*smooth((np.arange(len(cloth))-.9)/2.6))[None,:,None]
        offset*=1.+reduce[...,None]*(np.clip(radius[...,None]/np.maximum(.003,rr),.84,1.17)[...,None]-1.)
        C=center+offset*(target/radius)[:,:,None,None]
        # Recentre the last two courses of bare skin inside the new hem.
        end=cm(C[:,-1])
        newcenter=end[:,None]+depth*norm[:,None]
        gap=Bm-newcenter
        m=newcenter+gap*.202
        V=B-Bm[:,:,None]
        b=radii(B).mean(-1)
        want=opening[:,None]*np.array([.81,.799])[None]
        V*=np.clip(want/b,.947,1.20)[:,:,None,None]
        hem=C[:,-1]-end[:,None]
        e=np.roll(hem,-1,1)-hem
        normal=unit(np.cross(e,unit(np.cross(hem,e).sum(1,keepdims=True))))
        free=dot(hem,normal)[:,:,0]
        avail=free[:,None]-.004-((m-end[:,None])@normal.swapaxes(1,2))
        extent=(V@normal[:,None].swapaxes(2,3)).max(2)
        rate=np.minimum(1.,np.min(avail/np.maximum(extent,.01),axis=-1))
        skin=m[:,:,None]+V*rate[:,:,None,None]
        p[:,skins]=skin
        # On the shortest cuts the next skin ring can sit almost exactly in
        # the hem plane. Ease that part of the cloth without shrinking the
        # kneecap. The same turn is carried across both rows of stitches.
        edge=skin[:,1]
        Q=p[:,skins[1]+n]
        advance=dot(Q-edge,norm[:,None])
        t0=dot(end[:,None]-edge,norm[:,None])/np.maximum(advance,.0001)
        point=edge+np.clip(t0,0.,1.)*(Q-edge)-end[:,None]
        reach=(point@normal.swapaxes(1,2)).max(1)
        ease=np.maximum(0.,((reach+.0048)/free-1.).max(1))
        f=smooth((np.arange(len(cloth))-1.1)/(len(cloth)-4.1))
        C+=ease[:,None,None,None]*f[None,:,None,None]*(C-cm(C)[:,:,None])
    else:
        # Leave the kneecap, shin, calf and instep unmodified.
        ii=np.arange(len(cloth))[None,:]
        floor=radius[:,k:k+1]
        goal=.959*above-(.959*above-(floor+.0025))*(.56*x+.44*smooth(x))
        gain=smooth((ii-.52)/1.76)*smooth((1.-x)/.36)*(ii<k)
        target=radius+gain*(np.minimum(radius*1.021,goal)-radius)*.749
        C=center+(C-center)*(target/radius)[:,:,None,None]
    if seated:
        # Distribute the turn over the fly and the upper thigh. Roll the
        # front into the waistband without moving the inseam or seat.
        f=np.maximum(0.,-np.sin(np.arange(n)*np.pi*2/n))**1.18

        for j in [1,2,3,2,1,3,4]:
            left=C[:,j-1];right=C[:,j+1]
            span=np.maximum(.003,length(right-left))
            z=unit(right-left)
            a=C[:,j]-left
            amount=np.clip(dot(a,z)[...,0]/span,.235,.765)
            diff=left+(right-left)*amount[...,None]-C[:,j]
            C[:,j]+=(f*(.525 if j in (1,2) else .392))[None,:,None]*diff
    # Soften the side seam over the upper thigh, avoiding the shared rise
    # as well as the stitching itself.
    for j in range(1,min(k-1,len(C[0])-3 if short else k-1)):
        left=C[:,j-1];right=C[:,j+1]
        z=unit(right-left)
        a=C[:,j]-left
        diff=dot(a,z)*z-a
        w=.271 if j<4 else .18
        C[:,j]+=w*diff
    if not seated:
        # A wide stance tensions the front of the thigh. Recut the line
        # from the pocket to the knee. Project in the sagittal plane so
        # the fly stays shared and the two sides retain their own shape.
        fore=np.maximum(0.,-np.sin(np.arange(n)*np.pi*2/n))**1.78
        cross=unit(C[:,0,3*n//4]-C[:,0,n//4])
        up=np.array([0.,0.,1.])
        count=min(k-1,4 if not short else len(cloth)-4)
        for j in [1,2,3,2,1,3,4]:
            if j>count:continue
            a=C[:,j-1];b=C[:,j+1];m=C[:,j]
            v=b-a;V=m-a
            d=dot(v,cross[:,None])*cross[:,None]+dot(v,up)*up
            D=dot(V,cross[:,None])*cross[:,None]+dot(V,up)*up
            alpha=np.clip(dot(D,d)/np.maximum(dot(d,d),.00001),0.,1.)
            shift=alpha*d-D
            stack=(.63 if j<=2 else .486)*(1. if not short else .68)
            C[:,j]+=stack*fore[None,:,None]*shift
    p[:,cloth[1:k]]=C[:,1:k]

from joint_space import Dressing,garment_period
from drape import coordinates
from sidefit import regions

def tailor(o):
    if not o.get("Performance seed") or o.get("Thigh fit"):return
    if o.get("Bottom cut") not in ('jeans','shorts') and o['Role']!='drums':return
    z=regions(o)
    L=np.flatnonzero(z=='Leg.R');R=np.flatnonzero(z=='Leg.L')
    d=dict(l=len(L),r=len(R),cut=o.get('Bottom cut','other'),rig=bool(o.get('Rig')),detail=o['Detail'],role=o['Role'])
    ix=np.r_[L,R]
    use=[]
    for s in 'RL':
        main,c,k=index_leg(d,s)
        use.append(c[1:k].ravel())
        if d['cut']=='shorts':use.append(c[-1,-1]+1+np.arange(c.shape[-1]*2))
    use=np.concatenate(use)
    keep=ix[use]
    scale=o['Height m']/1.78
    m=o.data
    storage=[m.vertices]+([k.data for k in m.shape_keys.key_blocks] if m.shape_keys else [])
    def apply(p):
        x=p[:,ix].astype(float)/scale
        for s in 'RL':tailor_leg(x,d,s)
        p[:,keep]=x[:,use]*scale
    if o.get('Rig'):
        raw=[coordinates(k) for k in storage]
        def edit(p,f,bind):
            apply(p[None])
            return {}
        Dressing(o,ix).retarget(edit,(),cycle=garment_period(o))
        for k,orig in zip(storage,raw):
            orig[keep]=coordinates(k)[keep]
            k.foreach_set('co',orig.ravel())
    else:
        a=np.stack([coordinates(k) for k in storage])
        apply(a)
        for k,v in zip(storage,a):k.foreach_set('co',v.ravel())
    o['Thigh fit']='Knee flexion • graded fabric and hems'
    m.update()
    pocket(o)
    return True
def finish(s):
    done=sum(1 for o in s.objects if tailor(o))
    print('Trousers fitted',done,flush=True)
    return done


"""Allow room where the front pocket passes the jersey on a deep dip.
A fitting mark is side, row, column and inward ease in millimetres.
Rows follow the stitched panels below the hip. The hem never moves.
"""
from drape import Pattern

POCKETS={
    425: ('R',2,14,3.25),
}

def pocket(o):
    if not o.name.startswith('Fan '):return
    number=int(o.name.split()[1])
    if number not in POCKETS or 'Pocket allowance' in o:return
    b=Pattern(o)
    assert not b.rig and o['Bottom cut'] in ('jeans','shorts')
    side,i,j,ease=POCKETS[number]
    left=np.flatnonzero(b.z=='Leg.L');right=np.flatnonzero(b.z=='Leg.R')
    info=dict(l=len(right),r=len(left),detail=o['Detail'],cut=o['Bottom cut'],rig=False,role=o['Role'])
    _,bands,knee=index_leg(info,side)
    cloth=np.r_[right,left][bands]
    rows,cols=cloth.shape
    assert 0<i<knee-1 and j<cols
    width=np.arange(cols)-j
    arc=np.abs((width+cols//2)%cols-cols//2)
    rise=np.arange(rows)-i
    w=np.exp(-.78*rise[:,None]**2-.86*arc[None,:]**2)
    w[(np.arange(rows)==0)|(np.arange(rows)>=knee-1)]=0.
    r,k=np.where(w>.04)
    use=cloth[r,k]
    m=o.data
    scale=ease*.001
    assert m.shape_keys
    for block in [m.vertices]+[s.data for s in m.shape_keys.key_blocks]:
        p=coordinates(block)
        inward=unit(p[b.rows[0],:2].mean(0)-p[use,:2])
        p[use,:2]+=inward*(w[r,k]*scale)[:,None]
        block.foreach_set('co',p.ravel())
    m.update()
    o['Pocket allowance']=ease
    return use.tolist()
