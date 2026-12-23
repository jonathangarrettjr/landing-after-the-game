"""Seat a shoulder strap against a folded lapel, keeping the binding,
stitching and the four rails of the brass buckle attached to the leather."""
import numpy as np
def smooth(v):
    v=np.clip(v,0.,1.)
    return v*v*(3.-2.*v)
def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-9)
def points():
    tape=np.arange(1908)
    lead=tape[:188].reshape(47,4)
    pins=tape[1844:].reshape(4,2,8)
    edges=tape[188:1844].reshape(46,36)
    which=tape*0-1
    ix=np.arange(47)
    which[lead]=ix[:,None]
    for a,b in [(0,5),(10,14),(18,23),(28,32)]:
        width=b-a
        which[edges[:,a:b]]=ix[:-1,None]
        which[edges[:,b:b+width]]=ix[1:,None]
    which[pins[0]]=4
    which[pins[1]]=7
    which[pins[2:,0]]=4
    which[pins[2:,1]]=7
    assert np.all(which>=0)
    return which
def fit_sections(h,lapels):
    """Articulated suits. h contains posed points in metres. A small
    roll lets one edge sit higher than the other. The other side stays
    against the coat. Preserve the two ends attached to the instrument.
    """
    band=h[:,:188].reshape(len(h),47,4,3)
    tangent=unit(band[:,:,1]-band[:,:,0])
    upper=unit(band[:,:,2:].mean(2)-band[:,:,:2].mean(2))
    axis=unit(np.cross(tangent,upper))
    norm=np.cross(axis,tangent)
    arc=np.arange(47)
    if lapels:
        front=smooth((arc-.45)/4.7)*smooth((22.-arc)/11.)
        tip=smooth((arc-7.)/6.8)*smooth((22.-arc)/6.4)
        back=smooth((arc-19.)/4.65)*smooth((30.-arc)/4.85)
        roll=20.6*front-2.47*back
        outside=5.35*front+13.7*tip+3.42*back
        slide=15.1*front
    else:
        # On the shorter jacket the outer edge rests on the seam
        # between sleeve and body rather than on a folded lapel.
        first=smooth((arc-6.5)/6.7)*smooth((21.-arc)/4.9)
        second=smooth((arc-19.5)/4.5)*smooth((30.-arc)/5.)
        third=smooth((arc-25.)/5.)*smooth((37.-arc)/4.)
        outside=12.8*first+11.*second+3.76*third
        roll=-.96*outside
        slide=0.*arc
    angle=np.deg2rad(roll)[None,:,None]
    delta=(norm*outside[None,:,None]-tangent*slide[None,:,None])*.001
    ix=points()
    centre=band[:,:,0][:,ix]
    z=axis[:,ix]
    v=h-centre
    return h+delta[:,ix]+np.cross(z,v)*np.sin(angle[:,ix])+np.cross(z,np.cross(z,v))*(1.-np.cos(angle[:,ix]))

def adjust(o):
    from drape import coordinates
    from joint_space import Dressing,garment_period
    from sidefit import regions
    if not o.get('Performance seed') or o.get('Role') not in ('guitar','bass'):return 0
    z=regions(o)
    ix=np.flatnonzero(z=='Harness')
    assert len(ix)==1908 and o.get('Rig') and o.get('Stage hem')
    me=o.data
    storage=[me.vertices]+[k.data for k in me.shape_keys.key_blocks]
    d=Dressing(o,ix)
    raw=np.stack([coordinates(k)[ix] for k in storage])
    original=raw.astype(float)
    w=[]
    period=garment_period(o)
    for j in range(len(raw)):
        f=1+(max(0,j-1)%(len(raw)-2))*period/(len(raw)-2)
        w.append(d.blend(d.skin(f))[d.map])
    transform=np.stack(w)
    m=transform[:,:,:3,:3]
    posed=np.einsum('bnij,bnj->bni',m,original)+transform[:,:,:3,3]
    new=fit_sections(posed,o['Role']=='guitar')
    delta=np.einsum('bnij,bnj->bni',np.linalg.inv(m),new-posed)
    assert np.max(abs(delta))<.051 and np.max(abs(delta[:,[0,187]]))<.000001
    fitted=(original+delta).astype('f')
    assert np.array_equal(fitted[1],fitted[-1])
    for k,p in zip(storage,fitted,strict=True):
        a=coordinates(k)
        a[ix]=p
        k.foreach_set('co',a.ravel())
    me.update()
    return 1
def finish(s):
    count=sum(adjust(o) for o in s.objects)
    assert count==2
    print('Draped straps',count,flush=True)
    return count
