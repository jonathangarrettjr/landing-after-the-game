"""Give the two guitar rigs room to play. The measurements below
are in millimetres in each player's space. This runs once at assembly.
"""
from pathlib import Path
from math import sin,cos,pi
import bpy,bmesh,numpy as np
from luthier import pieces
from fingerboard import instrument
from sidefit import regions,section
from suede import tag
base=Path(__file__).resolve().parents[1]

def unit(p):return p/np.maximum(np.linalg.norm(p,axis=-1,keepdims=True),1.e-9)
def smooth(p):
    p=np.clip(p,0.,1.)
    return p*p*(3.-2.*p)
def local(role):
    theta=-.19 if role=='guitar' else .21
    axis=np.array([[cos(theta),sin(theta),0.],[-sin(theta),cos(theta),0.],[0.,0.,1.]])
    root=np.array([-2660.,-18820.,1150.] if role=='guitar' else [2530.,-18940.,1150.])
    return root,axis
def world(o):
    p=np.empty((len(o.data.vertices),3),'f')
    o.data.vertices.foreach_get('co',p.ravel())
    m=np.asarray(o.matrix_world)
    return 1000.*(p@m[:3,:3].T+m[:3,3])
def edit(o,p):
    inv=np.linalg.inv(np.asarray(o.matrix_world))
    o.data.vertices.foreach_set('co',np.asarray(.001*p@inv[:3,:3].T+inv[:3,3],'f').ravel())
    o.data.update()
def lines(o):
    bm=bmesh.new();bm.from_mesh(o.data)
    result=[(i,o.data.materials[m].name) for i,m in pieces(bm)]
    bm.free()
    return result
def stage(o,role):
    origin,ax=local(role)
    zero,rot,_=instrument(role)
    p=world(o);rel=(p-origin)@ax.T
    data=lines(o)
    last=max(j for j,(ix,name) in enumerate(data) if name.endswith('Pilot'))
    # The stand, telescoping pole, boom, mic and its cable follow the
    # pedal board in the original mesh. Every part stays connected.
    assert np.linalg.norm(rel[data[last+1][0]].mean(0)-[-972.,473.,732.5])<.1
    end=np.concatenate([q for q,name in data[last+1:]])
    delta,lift=(58.,-14.) if role=='guitar' else (10.,-4.)
    p[end]+=ax[1]*delta+ax[2]*lift*smooth((rel[end,2:3]-750.)/421.)
    o['Boom adjustment mm']=[delta,lift]
    # Move the projecting selector off the path of the picking hand.
    # Keep its slot, shaft and ivory tip together at the upper horn.
    marks=np.array([[39.,-84.5,27.],[42.,-82.5,33.],[47.,-81.,39.]])
    change=np.array([63.,144.,-2.36])@rot
    moved=0
    instrument_space=(p-1000.*zero)@rot.T
    for ix,name in data[:last]:
        x=instrument_space[ix].mean(0)
        if np.min(np.linalg.norm(marks-x,axis=1))<.14:
            p[ix]+=change
            moved+=1
    assert moved==3
    edit(o,p)
    o['Selector position']='Upper horn • brass and ivory'
    print('Stage clearances',role,len(end),delta,lift,flush=True)

def cables(o):
    """The cabinet returns sweep round the outside of both sets of
    boots and plug into the side of the effects board.
    """
    p=world(o)
    data=lines(o)
    def points(role):
        ret=[]
        root,axes=local(role)
        for j,(ix,label) in enumerate(data):
            if not label.startswith('Snake') or len(ix)!=14:continue
            ends=(p[ix].reshape(2,7,3).mean(1)-root)@axes.T
            if 405.<ends[1,1]<567. and abs(ends[1,0])<873. and 10.8<ends[1,2]<11.2:ret.append(j)
        return ret
    for role in ['guitar','bass']:
        found=points(role)
        assert len(found)==2,(role,found)
        root,axes=local(role)
        for j,end in enumerate(found):
            if role=='bass':
                # Start the turn earlier so the two cable runs travel
                # behind the stance without overlapping either shoe.
                path=np.array([[592.,-1218.],[540.,-1020.],[494.,-815.],
                               [449.,-604.],[407.,-398.],[392.,-190.],
                               [405.,37.],[469.,251.],[445.,378.],[369.,442.],[292.,442.]])
                path[:,0]+=j*np.array([21.,31.,39.,46.,49.,54.,65.,78.,74.,0.,0.])
                path[:,1]+=j*np.array([0.,0.,0.,0.,0.,0.,0.,7.,64.,87.,87.])
            else:
                path=np.array([[-901.,-298.],[-798.,-32.],[-687.,216.],[-526.,377.],[-369.,446.],[-292.,446.]])
                path[:,0]+=j*np.array([-29.,-56.,-92.,-88.,0.,0.])
                path[:,1]+=j*np.array([8.,35.,84.,94.,74.,74.])
            chain=np.stack([ix for ix,label in data[end-len(path)+1:end+1]]).reshape(-1,2,7)
            a=(p[chain[0,0]].mean(0)-root)@axes.T
            z=np.linspace(a[2],10.2,len(path))
            z[-2:]=[27.6,36.2]
            r=np.vstack([a,np.column_stack([path,z])])
            direction=unit(np.diff(r,axis=0))
            d=unit(np.vstack([direction[0],direction])+np.vstack([direction,direction[-1]]))
            x=unit(np.cross(d,[0.,0.,1.]))
            y=np.cross(d,x)
            angle=2.*np.pi*np.arange(7)/7.
            rad=np.full((len(r),1,1),9.)
            rad[-2:]=10.4
            rings=r[:,None]+rad*(np.cos(angle)[None,:,None]*x[:,None]+np.sin(angle)[None,:,None]*y[:,None])
            rings=rings@axes+root
            p[chain[:,0]]=rings[:-1];p[chain[:,1]]=rings[1:]
    edit(o,p)
    o['Effects wiring']='Four returns on the deck, at the ends of the boards'

def lift(o):
    """Open the strumming elbow by 28 mm, easing to zero across the
    hand. The independent fasteners follow the same sleeve sections.
    """
    m=o.data
    _,sl=section(m,regions(o)=='Coat')
    assert sl.shape==(2,25,24)
    weights=np.zeros(len(m.vertices))
    lift=np.array([0.,0.,0.,0.,1.34,4.76,9.9,16.6,21.,24.,26.,28.,28.,28.,27.,24.1,21.1,
                   17.2,14.7,13.89,12.,11.54,10.41,8.7,8.34])
    weights[sl[0]]=lift[:,None]
    skin=tag(m)
    arm=np.flatnonzero(skin<-.1)
    assert len(arm)==2021 and np.ptp(arm)==2020
    with np.load(base/'assets'/'portraits'/'knuckles.npz') as data:
        z=data['mrest'][:,2]*1000.
    weights[arm]=np.interp(z,[-415.,-336.,-282.,-202.,-157.,-104.,-63.,-39.,-26.,-17.,-.5,18.,32.,53.],
                         [11.,21.,26.,28.,26.,18.,12.8,10.,8.3,7.9,6.,3.7,1.1,0.])
    buttons=np.arange(arm[0]-102,arm[0]).reshape(3,34)
    mi=next(j for j,mat in enumerate(m.materials) if 'polished brass' in mat.name)
    assert len(np.unique([k for p in m.polygons if p.material_index==mi for k in p.vertices if arm[0]-102<=k<arm[0]]))==102
    # Positions in the original tailored rows (.1 mm precision).
    weights[buttons]=np.interp([1.687,1.648,1.609],[1.54,1.662,1.713],lift[16:19])[:,None]
    weight=np.around(weights/28.,4)
    select=o.vertex_groups.new(name='Elbow and fasteners | pick side')
    for v in np.unique(weight):
        if v>0.:select.add(np.flatnonzero(weight==v).tolist(),float(v),'REPLACE')
    forward=local('guitar')[1][1]
    for c,dim in enumerate('XY'):
        m=o.modifiers.new('Play / clear lacquer '+dim,'DISPLACE')
        m.vertex_group=select.name;m.direction=dim
        m.mid_level=0.
        m.strength=forward[c]*.028
    # The upper horn presses the narrow line of gold back onto the
    # lapel instead of passing through that free edge at full reach.
    from suede import patterns
    _,panels=patterns(o.data,regions(o))
    x=int(panels[0])
    pad=np.zeros(len(weight))
    pad[x+24:x+48]=np.repeat([0.,0.,0.,0.,0.,0.,0.,.144,.856,1.,.344,0.],2)
    pad[x:x+24:2]=pad[x+24:x+48:2]*.283
    pad[x+1:x+24:2]=pad[x+24:x+48:2]*.761
    pad[x+48:x+58]=np.repeat([.88,.956,.355,.046,0.],2)*np.tile([.814,.381],5)
    fold=o.vertex_groups.new(name='Jacket | contact at the piping')
    for k in np.unique(pad):
        if k>0:fold.add(np.flatnonzero(pad==k).tolist(),float(k),'REPLACE')
    for c,dim in enumerate('XY'):
        mod=o.modifiers.new('Play / press trim '+dim,'DISPLACE')
        mod.vertex_group=fold.name;mod.direction=dim
        mod.mid_level=0.;mod.strength=-forward[c]*.00374
    o['Elbow room mm']=28
def play(s):
    active=s.frame_current
    s.frame_set(2689)
    for label,role in [('Electric guitar','guitar'),('Bass','bass')]:
        item=s.objects.get('Band  /  '+label+', strap and patch cable')
        if item and not item.get('Boom adjustment mm'):stage(item,role)
    o=s.objects.get('Live • Guitar')
    if o and not o.get('Elbow room mm'):lift(o)
    for o in s.objects:
        if o.name.startswith('Stage dressing  |  Amp cabinets') and not o.get('Effects wiring'):cables(o)
    s.frame_set(active)
