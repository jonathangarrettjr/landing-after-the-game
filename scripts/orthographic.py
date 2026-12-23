"""Export the architectural surfaces for the companion drawing.

Use Blender's background mode from a blank startup file. Append the scene
collections needed for an elevation and plan. Bake evaluated triangles to
a working file only. The editable Blender scene is never saved or changed.
"""
from pathlib import Path
import sys, json
from collections import Counter
import bpy, numpy as np
from mathutils import Vector

root=Path(__file__).resolve().parents[1]
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
src=root/'work'/(args[0] if args else 'Performance Master.blend')
out=root/'work'/'orthographic'
out.mkdir(exist_ok=True,parents=True)
assert src.is_file() and src.resolve().is_relative_to(root/'work')
s=bpy.context.scene
s.render.threads_mode='FIXED'
s.render.threads=2
for o in list(s.objects):
    bpy.data.objects.remove(o,do_unlink=True)

# Isolate architecture. The two sections deliberately omit people, cars
# (including their headlights), trees and the south bank.
selection={'01','02','02b','03','04','05','06','11','15','16','16a','18','20b'}
with bpy.data.libraries.load(str(src),link=False) as (index,output):
    output.collections=[v for v in index.collections if v.split()[0] in selection]
    output.objects=[v for v in index.objects if v.startswith((
        'Sleiman  /  01','Sleiman  /  02','Sleiman  /  03','River breeze | flag',
        'Sleiman  /  04','Fountain • inlaid','Paved parking • ('))]
for c in output.collections:
    if c and c.name not in s.collection.children:
        s.collection.children.link(c)
for o in output.objects:
    if o and o.name not in s.objects:
        s.collection.objects.link(o)
sys.path.insert(0,str(root/'scripts'))
s.frame_set(428)
dg=bpy.context.evaluated_depsgraph_get()
bpy.context.view_layer.update()
materials=[];lookup={}
def material(m):
    key=m.name if m else ''
    if key not in lookup:
        idx=lookup[key]=len(materials)
        light=0
        if m:
            bs=m.node_tree and m.node_tree.nodes.get('Principled BSDF')
            if bs:light=float(bs.inputs['Emission Strength'].default_value)
        materials.append((key,list(m.diffuse_color[:3]) if m else [.21]*3,light))
    return lookup[key]

# Write individual compact buffers as the objects are evaluated. Only the
# metadata is needed in memory for the rest of the export.
directory=[];nums=Counter()
with (out/'mesh.bin').open('wb') as file:
    for o in sorted(s.objects,key=lambda o:o.name):
        if o.type not in ('MESH','CURVE','FONT') or o.hide_render:continue
        if o.name.startswith(('The St Johns','Southbank','Garden • Independent sign',
                              'West   |   disappearing','Northbank  |  night streets',
                              'Garden • fine','Stage haze','Paved parking • (13, -509)')):continue
        if o.name.startswith(('Sleiman','River breeze')):key='08'
        elif o.name.startswith('Fountain • inlaid'):key='04'
        elif o.name.startswith('Paved parking'):key='20'
        else:
            g=[a.name.split()[0] for a in o.users_collection if a.name.split()[0] in selection]
            if not g:continue
            key=g[0]
        e=o.evaluated_get(dg)
        b=np.array([e.matrix_world@Vector(q) for q in e.bound_box])
        if (b[:,0].min()>218 or b[:,0].max()<-474 or b[:,1].min()>322 or
            b[:,1].max()<-213 or b[:,2].max()<-2.5):continue
        me=e.data if e.type=='MESH' else e.to_mesh()
        if not me:continue
        n=len(me.vertices)
        me.calc_loop_triangles()
        m=len(me.loop_triangles)
        if not n or not m:continue
        vertices=np.empty((n,3),np.float32)
        tri=np.empty((m,3),np.int32)
        codes=np.empty(m,np.int32)
        me.vertices.foreach_get('co',vertices.ravel())
        me.loop_triangles.foreach_get('vertices',tri.ravel())
        me.loop_triangles.foreach_get('material_index',codes)
        M=np.array(e.matrix_world,np.float32)
        vertices=vertices@M[:3,:3].T+M[:3,3]
        slots=np.array([material(ms.material) for ms in e.material_slots] or [material(None)],np.int32)
        indices=slots[np.minimum(codes,len(slots)-1)]
        assert np.isfinite(vertices).all()
        pos=file.tell()
        vertices.astype('<f4',copy=False).tofile(file)
        tri.astype('<i4',copy=False).tofile(file)
        indices.astype('<i4',copy=False).tofile(file)
        directory.append([key,o.name,pos,n,m,vertices.min(0).tolist(),vertices.max(0).tolist()])
        nums[key]+=m
        if e.type!='MESH':e.to_mesh_clear()
assert all(nums[g]>0 for g in ['01','02','03','04','05','08','11','15','16','16a'])
(out/'parts.json').write_text(json.dumps(dict(objects=directory,materials=materials,triangles=nums),ensure_ascii=False,indent=1),encoding='utf-8')
print('Orthographic drawing',len(directory),'objects',sum(nums.values()),'triangles',len(materials),'materials',flush=True)
