"""Inventory an actual Blender file. A source mesh is counted once even if linked.
The evaluated totals include visible modifiers and generated text in the active view layer."""
from pathlib import Path
import sys,collections,json,time,math
import bpy,numpy as np
from collections import Counter
root=Path(__file__).resolve().parents[1]
out=root/'work'
out.mkdir(exist_ok=True)
label=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'census'
scene=bpy.context.scene
scene.frame_set(1804)
graph=bpy.context.evaluated_depsgraph_get()
actors=[o for o in scene.objects if o.get('Performance seed')!=None]
report={'blender':bpy.app.version_string,'frame':scene.frame_current,'bytes':Path(bpy.data.filepath).stat().st_size,
        'scenes':len(bpy.data.scenes),'objects':len(scene.objects),'types':dict(Counter(o.type for o in scene.objects)),
        'materials':len(bpy.data.materials),'collections':len(bpy.data.collections),
        'modifiers':dict(Counter(m.type for o in scene.objects for m in o.modifiers)),
        'actions':len(bpy.data.actions),'roles':dict(Counter(x['Role'] for x in actors)),
        'actors':len(actors),'rigged_people':sum(any(m.type=='ARMATURE' for m in x.modifiers) for x in actors)}
report['cast']={
    'faces':dict(Counter(o['Detail'] for o in actors)),
    'linked_portrait_objects':sum(bool(o.get('Linked portrait')) for o in scene.objects),
    'linked_portrait_meshes':len(set(o.data for o in scene.objects if o.get('Linked portrait'))),
    'mapped_skin_reference':sum(bool(o.get('Skin reference')) for o in actors),
    'anatomical_arms_on_actors':sum('Anatomical reach' in o for o in actors),
    'hand_contacts_on_actors':sum('Articulation' in o for o in actors),
    'joint_count':sum(len(o.pose.bones) for o in scene.objects if o.type=='ARMATURE'),
    'hats':sum(bool(o.get('Ball cap')) for o in actors),
    'earring_pairs':sum('Lobe L' in o and 'Lobe R' in o for o in actors)}
report['active_lights']=sum(o.type=='LIGHT' and not o.hide_render for o in scene.objects)
seen=set();geo=Counter();users=Counter();count=Counter();layers=Counter();shape=Counter();active=Counter()
layer_sets=collections.defaultdict(Counter)
rows=[]
def dimensions(m):
    return Counter(vertices=len(m.vertices),edges=len(m.edges),faces=len(m.polygons),triangles=len(m.loops)-2*len(m.polygons))
for o in scene.objects:
    if o.type!='MESH':continue
    m=o.data
    users[m.name]+=1
    d=dimensions(m)
    count.update(d)
    coll=o.users_collection[0].name
    layer_sets[coll].update(d)
    rows.append([o.name,coll,m.name,d['vertices'],d['faces'],len(o.modifiers),len(m.shape_keys.key_blocks) if m.shape_keys else 0])
    if m in seen:continue
    seen.add(m)
    geo.update(d)
    if m.shape_keys:
        nv=d['vertices'];nk=len(m.shape_keys.key_blocks)
        shape.update(meshes=1,shape_keys=nk,key_vertices=nv*nk)
        layers.update(d)
    if d['vertices']:
        corners=np.empty(len(m.loops),'i')
        m.loops.foreach_get('vertex_index',corners)
        used=np.zeros(len(m.vertices),'?');used[corners]=True
        unused=int((~used).sum())
        if unused:
            geo.update(vertices_without_faces=unused)
            rows[-1].append(unused)
for ob in graph.objects:
    if ob.type in ['MESH','FONT','CURVE','SURFACE'] and not ob.hide_render:
        m=ob.to_mesh(preserve_all_data_layers=False,depsgraph=graph)
        if m:
            active.update(dimensions(m));ob.to_mesh_clear()
report.update(unique_meshes=len(seen),linked_meshes=sum(1 for n in users.values() if n>1),unique_mesh_data=dict(geo),
    objects_before_modifiers=dict(count),evaluated_frame=dict(active),shape_key_data=dict(shape),
    deformed_mesh_data=dict(layers),top_linked=users.most_common(12),by_collection=dict(layer_sets))
# Inventory indirect meshes too. For example, an Object Info node can
# supply a palm which is never placed directly in the scene collection.
import csv
by_mesh=collections.defaultdict(list)
for row in rows:
    by_mesh[row[2]].append(row)
indirect=Counter()
file_geo=Counter()
file_rows=[]
for mesh in bpy.data.meshes:
    parts=dimensions(mesh)
    file_geo.update(parts)
    uses=by_mesh.get(mesh.name,[])
    if uses:
        example=min(uses,key=lambda r:r[0])
        first=example[0]
        layer=example[1]
        shape_count=example[6]
    else:
        indirect.update(parts)
        example=next((o for o in bpy.data.objects if o.type=='MESH' and o.data==mesh),None)
        first=example.name if example else ''
        layer='Outside scene collections'
        shape_count=len(mesh.shape_keys.key_blocks) if mesh.shape_keys else 0
    file_rows.append([mesh.name,layer,first,len(uses),parts['vertices'],parts['faces'],parts['triangles'],shape_count])
assert all(file_geo[t]==geo[t]+indirect[t] for t in ('vertices','faces','triangles'))
assert len(file_rows)==len(bpy.data.meshes)
file_rows.sort(key=lambda r:(r[1],r[0]))
with (out/(label+'-meshes.csv')).open('w',newline='',encoding='utf-8-sig') as handle:
    writer=csv.writer(handle,lineterminator='\n')
    writer.writerow(['Mesh','First collection','Example object','Direct placements','Vertices','Faces','Triangles','Shape keys'])
    writer.writerows(file_rows)
report.update(file_meshes=len(file_rows),file_mesh_data=dict(file_geo),
              indirect_meshes=len(file_rows)-len(seen),indirect_mesh_data=dict(indirect))
path=out/(label+'.json')
path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
(out/(label+'-rows.json')).write_text(json.dumps(rows,ensure_ascii=False),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k not in ['top_linked','by_collection','roles']},indent=1),flush=True)
print('Top',users.most_common(4))
print('Close',sum(x['Detail']!='Gallery' for x in actors),len(actors))
