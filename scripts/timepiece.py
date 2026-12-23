"""A field watch with a dark sunburst dial, minute ticks and bright hands.
The dial is painted in the existing UV channel. The time is an invented
detail. Like the printed tickets it is a static part of the costume.
"""
import bpy, numpy as np
from math import sin, cos, tau
from patina import Graph

def material(source):
    name="Wrist | night dial"
    if name in bpy.data.materials:return bpy.data.materials[name]
    m=source.copy();m.name=name
    q=Graph(m)
    bs=q.bs
    uv=q.node("TexCoord",-2820,634,"Dial on the crystal")
    sep=q.node("SeparateXYZ",-2631,618,"Coordinates")
    q.connect(uv.outputs['UV'],sep.inputs[0])
    x,y=[q.op('MULTIPLY_ADD',sep.outputs[i],2.,-2435,719-278*i,tag,-1.) for i,tag in enumerate(['Across','Up'])]
    a=q.op('ARCTAN2',x,y,-2217,994,'Clockwise')
    xx=q.op('MULTIPLY',x,x,-2218,713,'Distance')
    r2=q.op('MULTIPLY_ADD',y,y,-2004,659,'Radius',xx)
    r=q.op('SQRT',r2,0.,-1793,667)
    dots=q.op('LESS_THAN',r,.081,-1542,723,'Pin')
    ring=q.op('GREATER_THAN',r,.921,-981,1018,'Bezel')
    def marks(freq,key,lo,hi,soft,yn):
        slot=q.op('MULTIPLY',a,float(freq),-1783,yn,key)
        face=q.op('COSINE',slot,0.,-1588,yn)
        g=q.op('GREATER_THAN',face,soft,-1395,yn)
        p=q.op('GREATER_THAN',r,lo,-1572,yn+201)
        h=q.op('LESS_THAN',r,hi,-1396,yn+201)
        f=q.op('MULTIPLY',g,p,-1195,yn+16)
        return q.op('MULTIPLY',f,h,-994,yn+36)
    hours=marks(12,'Hours',.681,.892,.914,1453)
    minutes=marks(60,'Minutes',.838,.876,.806,2022)
    def hand(at,w,length,yn,label):
        # Local angle relative to the 12 o'clock position.
        p,q0=sin(at*tau),cos(at*tau)
        u=q.op('MULTIPLY',x,p,-1783,yn,label)
        v=q.op('MULTIPLY',x,q0,-1783,yn-234)
        g=q.op('MULTIPLY_ADD',y,q0,-1582,yn,'Along',u)
        h=q.op('MULTIPLY_ADD',y,-p,-1582,yn-267,'Cross',v)
        left=q.op('GREATER_THAN',g,-.091,-1376,yn)
        tip=q.op('LESS_THAN',g,length,-1363,yn+235)
        stem=q.op('MULTIPLY',left,tip,-1178,yn+79)
        side=q.op('ABSOLUTE',h,0.,-1363,yn-267)
        width=q.op('LESS_THAN',side,w,-1176,yn-224)
        return q.op('MULTIPLY',stem,width,-981,yn+36)
    little=hand(9.233/12.,.0512,.547,-56,'Short hand')
    large=hand(14./60.,.0327,.79,-871,'Minute hand')
    paint=q.op('MAXIMUM',hours,minutes,-716,1626)
    hands=q.op('MAXIMUM',little,large,-709,33)
    face=q.op('MAXIMUM',paint,hands,-508,1146)
    metal=q.op('MAXIMUM',dots,ring,-712,758)
    steel=q.coat((.0141,.035,.059,1.),(.437,.303,.141,1.),metal,-279,499,'Midnight blue and brass','MIX')
    markers=q.coat(steel,(.936,.854,.724,1.),face,-61,759,'Luminous markers','MIX')
    q.connect(markers,bs.inputs['Base Color'])
    bs.inputs['Metallic'].default_value=.319
    bs.inputs['Roughness'].default_value=.297
    bs.inputs['Coat Weight'].default_value=.412
    bs.inputs['Coat Roughness'].default_value=.176
    bs.inputs['Emission Color'].default_value=(.34,.423,.39,1.)
    q.connect(q.op('MULTIPLY',face,.468,-59,1049,'Low light'),bs.inputs['Emission Strength'])
    q.bump(face,.000139,.28,-84,338,'Raised marks')
    q.relocate(219,826)
    return m

def plate(o,bands):
    m=o.data
    watches=[b for b in bands if len(b.metal)]
    if not watches or not m.uv_layers.active:return
    assert len(watches)==1
    glass=watches[0].metal[-14:]
    ids=np.empty(len(m.loops),'i')
    m.loops.foreach_get('vertex_index',ids)
    count=np.empty(len(m.polygons),'i')
    m.polygons.foreach_get('loop_total',count)
    heads=np.empty(len(m.polygons),'i')
    m.polygons.foreach_get('loop_start',heads)
    where=np.flatnonzero((count==14)&np.isin(ids[heads],glass))
    assert len(where)==1,(o.name,'face index',where)
    face=m.polygons[int(where[0])]
    uv=m.uv_layers.active
    source=m.materials[face.material_index]
    assert 'crystal' in source.name
    pretty=material(source)
    m.materials.append(pretty)
    face.material_index=len(m.materials)-1
    loops=np.arange(face.loop_start,face.loop_start+14)
    assert np.array_equal(np.sort(ids[loops]),glass)
    for j in loops:
        t=(ids[j]-glass[0])*tau/14.
        uv.data[int(j)].uv=(.5+.5*cos(t),.5+.5*sin(t))
    # The back of the crystal enters the top of the solid watch housing.
    o['Timepiece']='Static field dial'
