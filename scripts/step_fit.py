"""The climb shares the walking rig. As the planted foot pushes off,
let the front of the trouser pocket follow the thigh and give the inner
seam a little more room. Keep the knee, ankle, shoe and footfall keys.
"""
import numpy as np
from sidefit import regions

def step_fit(o):
    if not o.get("Performance seed") or not o.parent or 'Stair contacts' not in o.parent:return False
    assert o['Bottom cut'] in ('shorts','jeans') and o.get('Seat ease') and not o.get('High step')
    short=o['Bottom cut']=='shorts'
    hip=o.vertex_groups['Hips']
    z=regions(o)
    for side in ('L','R'):
        upper=o.vertex_groups['Thigh.'+side]
        # Only the cloth between the pelvis and the quads follows this turn.
        idx=np.flatnonzero(z=='Leg.'+side)[22:22+20*7].reshape(7,20)
        for j,row in enumerate(idx):
            if j==0:continue
            for k,id in enumerate(row):
                f=max(0.,-np.sin(2.*np.pi*k/20.))
                b=max(0.,np.cos(2.*np.pi*k/20.)*(1. if side=='R' else -1.))
                delta=([0,-.082,-.129,-.100,-.012,.049,.024] if short else [0,-.057,-.072,-.042,.008,.026,.009])[j]*f**1.82
                if short and j<=5:
                    seam=o.vertex_groups['Ease | Leg panels']
                    original=next(g.weight for g in o.data.vertices[int(id)].groups if g.group==seam.index)
                    gain=[0,.42,.85,.89,.761,.41][j]*(.57+.43*max(0.,b))*(1.-.88*f**2)
                    seam.add([int(id)],original*(1.-gain),'REPLACE')
                if abs(delta)<.00002:continue
                v=o.data.vertices[int(id)]
                weights={g.group:g.weight for g in v.groups}
                assert abs(weights.get(hip.index,0.)+weights.get(upper.index,0.)-1.)<1.e-4
                t=weights.get(hip.index,0.)+delta
                t=max(.0001,min(.9999,t))
                hip.add([int(id)],t,'REPLACE')
                upper.add([int(id)],1.-t,'REPLACE')
        if short:
            from drape import coordinates
            ids=idx[1:6]
            angle=np.arange(20)[None,:]*np.pi/10.
            ease=np.array([2.06,6.15,7.96,7.24,3.73])[:,None]*.001*float(o['Height m'])/1.78
            outward=(1. if side=='L' else -1.)
            alpha=-outward*np.cos(angle)
            v=np.maximum(alpha,0.)**1.19
            shift=np.stack([outward*v,np.maximum(0.,np.sin(angle))**1.27,np.zeros_like(v)],axis=-1)
            for block in [o.data.vertices]+[k.data for k in o.data.shape_keys.key_blocks]:
                q=coordinates(block)
                q[ids]+=ease[...,None]*shift
                inner=np.maximum(-alpha,0.)**1.7
                ids2=idx[1:7]
                step=np.array([1.8,4.21,6.64,8.12,7.23,3.89])[:,None]*.001
                q[ids2,0]+=outward*step*inner
                q[ids2,2]-=np.array([6.9,11.7,11.9,10.04,6.26,2.9])[:,None]*.001*inner
                block.foreach_set('co',q.ravel())
    o['High step']='Pocket ease'
    o.data.update()
    return True

def finish(s):
    count=sum(1 for o in s.objects if step_fit(o))
    print('People ascending the stairs',count,flush=True)
    return count
