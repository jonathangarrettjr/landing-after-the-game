"""Re-import one portable person in a blank scene.
Compare every integer pose to the pre-export performance in both directions.
glTF can split vertices at UV, material or normal seams, so index order is immaterial.
"""
from pathlib import Path
import sys,math,json
import bpy,numpy as np
from mathutils.kdtree import KDTree
home=Path(__file__).resolve().parents[1];checks=home/'work'/'exchange'
label=sys.argv[-1];assert label in ('Florida','Georgia')
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=24;s.render.fps_base=1.
ref=np.load(checks/(label+'.npy'))
s.frame_start=0;s.frame_end=len(ref)-1;s.frame_set(0)
q=bpy.ops.import_scene.gltf(disable_bone_shape=True,filepath=str(home/'Cast'/(label+' Walk.glb')))
assert q=={'FINISHED'}
objects=[x for x in s.objects if x.type=='MESH']
rig,=[x for x in s.objects if x.type=='ARMATURE']
print('Armature',len(rig.data.bones),'bones. Mesh objects',len(objects),flush=True)
assert len(rig.data.bones)==15 and all(any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers) for o in objects)
print('Armature action',rig.animation_data.action.frame_range,flush=True)
def coords(o,dg):
    ob=o.evaluated_get(dg)
    vert=ob.data.vertices;w=np.asarray(ob.matrix_world)
    p=np.empty((len(vert),3),'f')
    vert.foreach_get('co',p.ravel())
    return p@w[:3,:3].T+w[:3,3]
def to_tree(p):
    data=KDTree(len(p))
    for i,v in enumerate(p):data.insert(v,i)
    data.balance()
    return data
def compare(src,dst):
    tree=to_tree(dst.tolist())
    return np.asarray([tree.find(v)[2] for v in src.tolist()])
table=[]
for f in range(len(ref)):
    s.frame_set(f);bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    p=np.vstack([coords(o,graph) for o in objects])
    assert np.isfinite(p).all()
    a=compare(ref[f],p)
    b=compare(p,ref[f])
    table.append([int(f),float(a.max()),float(b.max()),float(a.mean()),float(b.mean())])
    if f%6==0 or f==len(ref)-1:print(f,len(p),np.round(1000*np.array(table[-1][1:]),6),'mm',flush=True)
peak=float(np.asarray(table)[:,1:3].max())
report={'file':label+' Walk.glb','units':'metres','bones':len(rig.data.bones),
        'blender_vertices':len(ref[0]),'roundtrip_vertices':len(p),'frames':len(table),
        'max_distance':peak,'rows':table}
(checks/(label+'.json')).write_text(json.dumps(report,indent=1),encoding='utf-8')
assert peak<.0004,(label,peak)
print('PASS',label,len(table),'integer samples',peak,'m')
