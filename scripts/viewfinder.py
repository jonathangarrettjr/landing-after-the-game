"""Glass, video indicator and case bevel on the crowd's handsets."""
import bpy
from pathlib import Path
import numpy as np
from drape import coordinates
root=Path(__file__).resolve().parents[1]

def dial(front):
    name='Handset  |  '+('Recording' if front else 'Optics')
    if name in bpy.data.materials:return bpy.data.materials[name]
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    mat.diffuse_color=(.132,.193,.327,1.) if front else (.016,.015,.024,1.)
    t=mat.node_tree
    tap=t.nodes.get('Principled BSDF')
    out=t.nodes.get('Material Output')
    tap.location=(1180,200);out.location=(1515,200)
    tap.inputs['Roughness'].default_value=.163 if front else .303
    tap.inputs['Coat Weight'].default_value=.35
    tap.inputs['Metallic'].default_value=.052 if front else .57
    def node(kind,x,y,name):
        n=t.nodes.new('ShaderNode'+kind);n.location=(x,y);n.label=name;return n
    def wire(a,b):
        if hasattr(a,'node'):t.links.new(a,b)
        else:b.default_value=a
    def vector(a,x,y,op,value,name=''):
        q=node('VectorMath',x,y,name);q.operation=op
        wire(a,q.inputs[0]);wire(value,q.inputs[1])
        return q.outputs['Value' if op=='DISTANCE' else 'Vector']
    def test(a,x,y,b):
        q=node('Math',x,y,'')
        q.operation='LESS_THAN';wire(a,q.inputs[0]);wire(b,q.inputs[1]);return q.outputs[0]
    def mix(a,b,c,x,y,title):
        n=node('MixRGB',x,y,title)
        for k,v in enumerate([a,b,c]):wire(v,n.inputs[k])
        return n.outputs[0]
    uv=node('UVMap',-1295,200,'Case space in mm');uv.uv_map='Tailoring'
    u=uv.outputs[0]
    if front:
        # Use one of the original stage rehearsals for the viewfinder.
        filename=root/'assets/portraits/viewfinder.png'
        photo=bpy.data.images.load(str(filename),check_existing=True)
        photo.pack()
        photo.filepath='//assets/portraits/viewfinder.png'
        for f in photo.packed_files:f.filepath=photo.filepath
        pic=node('TexImage',-540,567,'From the courtyard')
        pic.image=photo;pic.extension='CLIP'
        q=vector(u,-1060,525,'MULTIPLY',(.0059,.010489,1.))
        q=vector(q,-825,525,'ADD',(.508,.439,0.))
        wire(q,pic.inputs['Vector'])
        col=mix(pic.outputs[1],(.011,.017,.028,1.),pic.outputs[0],-158,424,'Live view')
        D=vector(u,-774,-107,'DISTANCE',(0.,-54.,0.))
        col=mix(test(D,-430,-38,8.7),col,(.86,.91,1.,1.),71,225,'Ring')
        col=mix(test(D,-430,-208,7.33),col,(.009,.016,.025,1.),312,163,'Inset')
        col=mix(test(D,-431,-399,5.96),col,(1.,.042,.029,1.),543,74,'Recording')
        dot=vector(u,-768,-615,'DISTANCE',(-26.,60.,0.))
        col=mix(test(dot,-451,-632,1.85),col,(1.,.034,.012,1.),775,74,'Tally')
        wire(col,tap.inputs['Emission Color']);tap.inputs['Emission Strength'].default_value=2.42
    else:
        D=vector(u,-900,614,'DISTANCE',(20.,54.,0.))
        col=mix(test(D,-662,668,8.65),(.011,.012,.019,1.),(.2,.228,.276,1.),-323,659,'Satin aluminium')
        col=mix(test(D,-662,441,7.49),col,(.002,.003,.008,1.),-103,605,'Barrel')
        col=mix(test(D,-662,221,4.58),col,(.021,.047,.117,1.),110,539,'Optical coating')
        col=mix(test(D,-662,-3,3.01),col,(.002,.006,.013,1.),330,460,'Aperture')
        dot=vector(u,-900,-315,'DISTANCE',(4.,54.,0.))
        col=mix(test(dot,-660,-316,3.15),col,(.52,.47,.341,1.),563,305,'Flash')
        dot=vector(u,-900,-562,'DISTANCE',(18.2,56.,0.))
        col=mix(test(dot,-660,-554,1.29),col,(.376,.485,.689,1.),799,203,'Lens')
    wire(col,tap.inputs['Base Color'])
    return mat

def finish(o,glass,side,frame):
    me=o.data
    a,b=dial(True),dial(False)
    screen=len(me.materials)
    me.materials.append(a)
    me.materials.append(b)
    p=coordinates(me.vertices)
    c,axes=frame(p[glass],side)
    # X always increases to the viewer's right.
    axes[0]*=np.sign(np.linalg.det(axes))
    x=(p-c)@axes.T*1000./(o['Height m']/1.78)
    start=int(glass[0])
    close=any('Phone • record' in m.name for m in me.materials)
    M=me.uv_layers['Tailoring']
    r=np.empty(len(me.polygons),'i');me.polygons.foreach_get('material_index',r)
    vi=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',vi)
    head=np.empty(len(me.polygons),'i');me.polygons.foreach_get('loop_start',head)
    end=start+(103 if close else 16)
    sel=(vi>=start)&(vi<end)
    ok=np.logical_and.reduceat(sel,head)
    face=vi[head]
    r[ok]=screen
    r[ok&((face<start+8)|(face>=start+80))]=screen+1
    tex=np.empty((len(vi),2),'f')
    M.uv.foreach_get('vector',tex.ravel())
    tex[sel]=x[vi[sel]][:,[0,2]]
    M.uv.foreach_set('vector',tex.ravel())
    me.polygons.foreach_set('material_index',r)
    vg=o.vertex_groups.new(name='Case rim')
    vg.add(glass[:8].tolist(),1.,'REPLACE')
    mod=o.modifiers.new('Finish / case radius','BEVEL')
    mod.limit_method='VGROUP';mod.vertex_group=vg.name;mod.width=.00364*o['Height m']/1.78
    mod.segments=4;mod.harden_normals=True;mod.use_clamp_overlap=False
    mod.show_viewport=False;mod.show_render=True;mod.show_expanded=False
    me.update()

