"""Fit the 21 patrons standing on individual switchback treads.
 
The front of each shoe faces toward the stage. Reduce an overly wide
stance by translating the complete shoe and adjusting the lower leg. Do
the same work in every shape key, including its basis. The inside edge
of a higher riser has a nosing. Allow for that extra projection.
"""
import numpy as np
import sidefit

def station(o):
    side=1. if o.location.x>0. else -1.
    run=5.62/16
    j=int((abs(o.location.x)-15.22)/run)
    assert 0<=j<16
    centre=(15.22+(j+.5)*run)*side
    upper=o.location.z>2.62
    up=side*(1 if upper else -1)
    top=(j+.5 if upper else 15.5-j)*2.575/16+(2.575 if upper else 0)+.0875
    return centre,up,top

def stand(o):
    if 'Tread stance' in o:return
    assert not o.get('Rig') and not o.animation_data and o.parent is None
    centre,up,top=station(o)
    assert abs(o.location.z-top)<.004 and abs(o.location.x-centre)<.015
    step=np.array(o.matrix_basis.to_3x3(),dtype=float)
    axis=np.linalg.solve(step,[1.,0.,0.])
    region=sidefit.regions(o)
    keys=[o.data.vertices]+[s.data for s in o.data.shape_keys.key_blocks]
    buffers=[]
    for points in keys:
        v=np.empty((len(points),3),np.float32)
        points.foreach_get('co',v.ravel())
        buffers.append(v)
    data=np.array(buffers)
    x=data@step[0]+o.location.x-centre
    z=data@step[2]
    h=np.clip((.79-z)/.608,0,1)
    # Start smoothly at the upper thigh and bend through the knee.
    h=h*h*(3.-2.*h)
    delta=[]
    soles=[]
    for foot in ('R','L'):
        boot=region=='Shoe.'+foot
        leg=region=='Leg.'+foot
        assert boot.any() and leg.any()
        high=x[:,boot]*up
        dx=min(0.,.144-high.max())+max(0.,-.165-high.min())
        dx=float(dx*up)
        assert abs(dx)<.074
        data[:,boot]+=np.asarray(dx*axis,dtype=np.float32)
        data[:,leg]+=np.asarray((h[:,leg]*dx)[...,None]*axis,dtype=np.float32)
        delta.append(dx)
        soles.append(z[:,boot].min(axis=1))
    assert np.ptp(soles)<.00005
    for src,v in zip(keys,data):
        src.foreach_set('co',v.ravel())
    o.data.update()
    o.location.z=top+.00035-float(np.min(soles))
    o['Tread stance']=delta
    o['Surface level']=top

def fit(cast):
    for n in range(1039,1068):
        if n in cast and abs(cast[n].location.x)>15.48:stand(cast[n])

def check(scene):
    assert sum('Stringer shift' in o for o in scene.objects)==4
    r=[o for o in scene.objects if 'Tread stance' in o]
    assert len(r)==21
    for o in r:
        assert abs(station(o)[2]-o['Surface level'])<.00001

def beams(scene,subset=False):
    # A small corner of each centre stringer originally projected through
    # the high side of the step. Keep its section and slope intact and
    # lower the beam 36 mm into the tread. The side beams carry the rail.
    stairs=[o for o in scene.objects if o.name.startswith('Scissor stair ')]
    if not subset:assert len(stairs)==4
    for obj in stairs:
        if 'Stringer shift' in obj:continue
        assert obj.type=='MESH' and obj.data.users==1
        matrix=np.array(obj.matrix_world,float)
        local=np.linalg.solve(matrix[:3,:3],[0.,0.,-.036])
        mesh=obj.data
        data=np.empty((len(mesh.vertices),3),np.float32)
        mesh.vertices.foreach_get('co',data.ravel())
        xyz=data@matrix[:3,:3].T+matrix[:3,3]
        Y=-12.81 if 'river' in obj.name else 3.95
        for j,y in enumerate((Y-1.015,Y+1.015)):
            picks=np.abs(np.abs(xyz[:,1]-y)-.118)<.0004
            v=xyz[picks]
            assert len(v)==8 and np.allclose(np.ptp(v,axis=0),(5.7366,.236,2.8296),atol=.001)
            assert abs(np.mean(v[:,2])-(1.1615+j*2.575))<.0001
            data[picks]+=local.astype(np.float32)
        mesh.vertices.foreach_set('co',data.ravel())
        mesh.update()
        obj['Stringer shift']=.036
