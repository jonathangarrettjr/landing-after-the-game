"""Cycles preparation in the disposable background render, after loading.
Compare evaluated Bevel results for linked fittings. Transmit identical results to
Cycles as native linked meshes. Neither the workshop nor the public .blend is saved.
"""
import bpy,hashlib,numpy as np
def share_repeats(scene):
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    groups={}
    for ob in scene.objects:
        if not ob.get('Module','').startswith(('Cafe  |','Column  |')) or ob.type!='MESH':continue
        if not ob.modifiers or any(m.type!='BEVEL' or not m.show_render or not m.show_viewport for m in ob.modifiers):continue
        if ob.animation_data or ob.data.shape_keys or ob.data.animation_data:continue
        if any(mat.link=='OBJECT' for mat in ob.material_slots):continue
        ev=ob.evaluated_get(dg)
        m=ev.data
        eq=hashlib.sha256()
        for a,name,count,ty in [(m.vertices,'co',3,'f'),(m.loops,'vertex_index',1,'i'),
                    (m.polygons,'loop_start',1,'i'),(m.polygons,'material_index',1,'i'),
                    (m.polygons,'use_smooth',1,'?'),(m.corner_normals,'vector',3,'f')]:
            numbers=np.empty(count*len(a),ty)
            a.foreach_get(name,numbers);eq.update(numbers)
        key=ob.data,eq.digest()
        groups.setdefault(key,[]).append(ob)
    todo=[];before=0;after=0
    for key,objs in groups.items():
        if len(objs)<2:continue
        m=bpy.data.meshes.new_from_object(objs[0].evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
        before+=len(objs)*len(m.vertices)
        after+=len(m.vertices)
        todo.append((objs,m))
    uses=0
    for objs,m in todo:
        for ob in objs:
            ob.modifiers.clear()
            ob.data=m;uses+=1
    bpy.context.view_layer.update()
    print('Cycles instances',uses,'shared',len(todo),'source vertices',before,'to',after,flush=True)
share_repeats(s)

