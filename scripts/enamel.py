"""Use the moving corners of the mouth as the anchors for the two
front teeth and two smaller neighbours, with a soft incisal edge."""
import bpy
import numpy as np
from patina import Graph
from drape import coordinates
from sidefit import regions

def gloss(source):
    name='Enamel / incisal edges'
    if name in bpy.data.materials:return bpy.data.materials[name]
    m=source.copy();m.name=name
    q=Graph(m);bs=q.bs
    uv=q.node('TexCoord',-1428,612,'Edge coordinates')
    d=q.node('SeparateXYZ',-1182,618,'Along and up')
    q.connect(uv.outputs['UV'],d.inputs[0])
    x,y=d.outputs[:2]
    circle=q.op('MULTIPLY',x,np.pi*2,-932,672,'Span')
    light=q.op('COSINE',circle,0.,-737,671)
    ridge=q.op('MULTIPLY_ADD',light,.5,-527,717,'Edges',.5)
    line=q.op('POWER',ridge,11.,-324,713,'Small indent')
    factor=q.op('MULTIPLY_ADD',line,-.391,-114,684,'Shade',1.)
    tip=q.op('MULTIPLY_ADD',y,-.32,-316,309,'Into the lip',1.02)
    gleam=q.op('MULTIPLY',factor,tip,101,556,'Translucency')
    base=(.653,.599,.516,1.)
    q.connect(q.coat(base,gleam,1.,326,598,'Incisors'),bs.inputs['Base Color'])
    q.bump(factor,.000281,.476,169,177,'Separation')
    bs.inputs['Roughness'].default_value=.283
    bs.inputs['Specular IOR Level'].default_value=.319
    bs.inputs['Subsurface Weight'].default_value=.222
    bs.inputs['Subsurface Scale'].default_value=.00108
    q.relocate(582,618)
    return m

def smile(o):
    seed=int(o['Performance seed'])
    if seed not in (308,7801):return
    from combing import fan_axes
    axes=fan_axes(o)
    m=o.data
    first=np.flatnonzero(regions(o)=='Face')[0]
    ix=np.arange(first+4724,first+4756).reshape(8,4)
    rim=np.arange(first+4388,first+4388+68)
    indices=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',indices)
    used=(indices>=ix.min())&(indices<=ix.max())
    assert used.sum()==32
    slot=m.polygons[next(p.index for p in m.polygons if int(ix[0,0]) in p.vertices[:])].material_index
    source=m.materials[slot]
    assert 'DED3BF' in source.name
    m.materials.append(gloss(source))
    visible=len(m.materials)-1
    rear='Enamel / shade'
    if rear not in bpy.data.materials:
        x=source.copy();x.name=rear
        x.diffuse_color=(.537,.457,.388,1.)
        x.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=x.diffuse_color
    m.materials.append(bpy.data.materials[rear])
    for poly in m.polygons:
        k=indices[poly.loop_start]
        if ix[0,0]<=k<=ix[-1,-1]:poly.material_index=visible
        if rim[0]<=k<=rim[-1]:poly.material_index=visible+1
    uv=m.uv_layers['Tailoring'].data
    data=np.empty((len(uv),2),'f');uv.foreach_get('uv',data.ravel())
    coords=np.stack([(np.arange(8)[:,None]+[0.,1.,1.,0.])*.5,np.tile([0.,0.,1.,1.],(8,1))],axis=2)
    data[used]=coords.reshape(-1,2)[indices[used]-ix[0,0]]
    uv.foreach_set('uv',data.ravel())
    for k in [m.vertices]+[d.data for d in m.shape_keys.key_blocks]:
        p=coordinates(k)
        org,r=axes(p)
        step=coords[:,:,0]
        short=np.power(np.cos(step*np.pi),2)
        back=np.array([-.08,.124,-.114,.096])
        shade=back[(step-.001).clip(0,3).astype(int)]
        dy=-.446*short+.131*shade
        dz=.332*short+shade+.179*np.abs(step-2.)-.186
        p[ix]+=dy[:,:,None]*r[1]+dz[:,:,None]*r[2]
        p[rim]-=r[1]*.857
        k.foreach_set('co',p.ravel())
    m.update()
    o['Smile']='Tooth shade and incisal margin'
