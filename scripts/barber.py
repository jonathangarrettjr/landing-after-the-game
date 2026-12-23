"""Adjust the line of the short beard on the Georgia walker.

The soft tone under the hair is a point attribute on the animated face.
A pair of crossing stroke directions adds the grain. All color comes
from the packed skin maps, without baking light or shadow onto the head.
"""
from pathlib import Path
import numpy as np
import bpy
from sidefit import regions
from drape import smooth, unit
from patina import Graph

def grain(o):
    if str(o.get('Performance seed'))!='7801':return
    m=o.data
    idx=np.flatnonzero(regions(o)=='Face')
    data=Path(__file__).resolve().parents[1]/'assets'
    with np.load(data/'Heads.npz') as h:
        keep=np.unique(h['faces'][h['regions']!=4])
        xyz=h['caucasian-female-young'][keep].copy()
    face=idx[:len(xyz)]
    # Line the beard from below the ear to the corner of the mouth.
    # The roots are denser in the hollow under the lower lip.
    X,y,z=xyz.T
    x=np.abs(X)
    bell=lambda a,b,r,h:np.exp(-((x-a)/r)**2-((z-b)/h)**2)
    def edge(v,w):return smooth(.5+v/w)
    crest=2.738+.592*np.maximum(x-21.,0.)+.0082*np.maximum(x-12.,0.)**2
    crest+=1.53*np.cos(X/5.94)+1.44*np.sin(X/12.93)
    hard=edge(crest-z,19.)*edge(z+31.,13.)*edge(y-25.,19.)
    hard*=edge(67.-x,16.)
    hard=np.maximum(hard,.634*bell(59,31,7.76,30.)*edge(y-17.,18.))
    hard=np.maximum(hard,.63*bell(28.,12.,6.2,11.)*edge(y-69.,16.))
    hard=np.maximum(hard,.724*bell(0.,-4.6,11.,7.)*edge(y-72.,12.))
    hard=np.maximum(hard,.45*edge(21.-x,10.)*np.exp(-((z-22.66+.012*x*x)/5.242)**2)*edge(y-84.,8.))
    hard*=edge(58.-z,25.)*edge(z+34.,18.)
    hard*=1.-.873*bell(7.,10.,15.,8.74)
    hard*=1.-.473*bell(16.,-4.2,10.6,10.)
    hard*=1.-.285*bell(1.,-21.2,23.,16.)
    hard*=.963+.028*np.sin(.71*y-.41*z)+.019*np.sin(.612*X)
    a=np.zeros((len(m.vertices),4),'f')
    a[face]=np.column_stack([np.clip(hard,0.,1.),bell(53.,16.,16.5,28.),bell(45.,43.,11.,13.),np.ones(len(x))])
    layer=m.color_attributes.new(name='Beard / fade',type='BYTE_COLOR',domain='POINT')
    layer.data.foreach_set('color',a.ravel())
    # Coordinates in millimetres. The line turns around the cheek and
    # under the chin, where a front projection would smear the strokes.
    arc=np.arctan2(X,np.maximum(12.,y-9.))*72.
    down=z+.45*(y-45.)*edge(-z-12.,12.)
    w=arc+.184*np.tanh(X/29.)*down+.75*np.sin(z/9.)
    uvw=np.zeros((len(m.vertices),3),'f')
    uvw[face]=np.column_stack([w,down*.282,y*.284])
    m.attributes.new(name='Beard / map',type='FLOAT_VECTOR',domain='POINT')
    m.attributes['Beard / map'].data.foreach_set('vector',uvw.ravel())
    shader=next(m for m in o.data.materials if m.name.startswith('Close ') and 'A1 ' in m.name)
    q=Graph(shader)
    orig=next(n for n in q.nt.nodes if n.type=='TEX_IMAGE' and n.image and Path(n.image.filepath).name=='m3b.jpg')
    bare=next((i for i in bpy.data.images if i.source=='FILE' and Path(i.filepath).name=='m3.jpg'),None)
    if bare is None:
        bare=bpy.data.images.load(str(data/'portraits'/'m3.jpg'),check_existing=True)
        bare.pack()
        # Files saved by this script live in work/ or Cast/. Both the
        # image and the packed descriptor carry a relative source name.
        bare.filepath_raw='//'+'./'*165+'m3.jpg'
        bare.filepath_raw='//../assets/portraits/m3.jpg'
        for b in bare.packed_files:
            b.filepath='//'+'./'*165+'m3.jpg'
            b.filepath=bare.filepath
    assert bare.packed_file
    clean=q.node('TexImage',-1276,105,'Between hair follicles')
    clean.image=bare
    target=[e.to_socket for e in orig.outputs['Color'].links]
    regain=q.coat(clean.outputs['Color'],orig.outputs['Color'],.371,-844,186,'Soft trace of growth','MIX')
    for entry in target:q.connect(regain,entry)
    # Dark recesses, varied lengths and grazing light off follicle tips.
    t=q.node('Attribute',-1235,-1581,'Growth direction')
    t.attribute_name='Beard / map'
    steps=t.outputs['Vector']
    core=q.noise(steps,1.891,-972,-1681,'Short strokes')
    dust=q.noise(steps,.501,-971,-2096,'Patches')
    deep=q.op('MULTIPLY_ADD',core,-3.776,-738,-1731,'Dark grain',2.363)
    deep.node.use_clamp=True
    b=q.op('MULTIPLY_ADD',dust,.506,-718,-2107,'Bunches',.731)
    rough=q.op('MULTIPLY',deep,b,-481,-1744,'Stubble')
    a=q.op('MULTIPLY_ADD',rough,-.809,-209,-1729,'Fawn to umber',1.026)
    r=q.node('VertexColor',-185,-2166,'Beard shape')
    r.layer_name='Beard / fade'
    keep=q.node('SeparateXYZ',48,-2142,'Cheek')
    q.connect(r.outputs['Color'],keep.inputs[0])
    amount=q.op('MULTIPLY',keep.outputs[0],.936,287,-2013,'Contour')
    tone=q.coat((.818,.958,1.112,1.),a,.967,291,-1714,'Faint cool undertone')
    src=q.bs.inputs['Base Color'].links[0].from_socket
    painted=q.coat(src,tone,amount,1698,624,'Stubble')
    q.connect(painted,q.bs.inputs['Base Color'])
    glint=q.op('MULTIPLY',rough,amount,568,-1719,'Fibre height')
    q.bump(glint,.000362,.386,1731,-245,'Fibre tips')
    q.relocate(1947,773)
    m.update()
    o['Cut']='Sideburn fade and cheek grain'
