"""Export separate portable rig examples from Two Fans.blend.
Each object keeps its skin. One morph per integer sample carries the
cloth and face residuals in rest space. The supplied .blend stays absolute.
"""
from pathlib import Path
import bpy,sys,struct,json,math,numpy as np
from mathutils import Matrix
home=Path(__file__).resolve().parents[1]
checks=home/'work'/'exchange'
checks.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
assert s.name.startswith('Two Fans')
s.render.fps=24;s.render.fps_base=1.
s.sync_mode='NONE'
actor=next(o for o in s.objects if o.get('Performance seed')==sys.argv[-1])
assert actor.get('Role')=='transit'
sys.path.insert(0,str(home/'scripts'))
from transfer import transfer
atlas=transfer(actor,checks)
name='Florida' if actor.get('Team palette')=='FL' else 'Georgia'
rig=actor.parent
assert rig.type=='ARMATURE' and rig.parent is None
n=int(actor.get('Performance period',actor['Gait period']))
s.frame_set(1)
s.frame_start=1;s.frame_end=n+1
rig.matrix_basis=Matrix.Identity(4)
rig.show_in_front=False
actor.name=name+'   |   Supporter'
rig.name=name+'   |   Walk'
s.name='Walk  •  '+str(n)+' frames'
modifier=next(m for m in actor.modifiers if m.type=='ARMATURE')
assert modifier.object==rig
def sample(f):
    s.frame_set(f)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    ob=actor.evaluated_get(dg)
    v=np.empty((len(ob.data.vertices),3),np.float32)
    ob.data.vertices.foreach_get('co',v.ravel())
    assert np.allclose(ob.matrix_world, np.eye(4),atol=1e-5)
    assert np.isfinite(v).all()
    return v
true=np.asarray([sample(i) for i in range(1,n+2)])
assert np.max(np.abs(true[-1]-true[0]))<.0001
np.save(checks/(name+'.npy'),true)
# Keep a small set of landmarks for the separate player. These indices
# address the Blender source. UV and material boundaries split vertices on export.
def marks(actor,name,true):
    from earcheck import ears
    from crown_test import inspect_cap
    def region(tag):
        group=actor.vertex_groups['Select | '+tag].index
        return np.array([v.index for v in actor.data.vertices if any(g.group==group for g in v.groups)],dtype=int)
    ids=int(region('Face')[0])+np.array([881,1664,1655,3805,1507,955,1111,3271],int)
    hair=region('Hair')
    # The group may also contain a long tail. Measure the section seated
    # on the head and retain the 24 closest roots as reference points.
    dist=np.linalg.norm(true[0,hair]-true[0,ids[0]],axis=1)
    part=dict(face=ids,hair=hair[np.argsort(dist)[:24]])
    cap=inspect_cap(actor)
    if cap is not None:part['cap']=cap
    if actor.get('Lobe L'):
        for tag,(lobe,a,count,shell) in ears(actor).items():
            part['ear'+tag]=np.array([lobe,a,count],int)
            part['shell'+tag]=shell
    return part
np.savez_compressed(checks/(name+'-points.npz'),**marks(actor,name,true))
modifier.show_viewport=False
bpy.context.view_layer.update()
absolute=np.asarray([sample(i) for i in range(1,n+1)])
assert np.abs(absolute-true[:-1]).max()>.1
s.frame_set(1);mesh=actor.data
actor.shape_key_clear()
assert mesh.shape_keys is None
mesh.vertices.foreach_set('co',absolute[0].ravel())
mesh.update()
base=actor.shape_key_add(name='Basis',from_mix=False)
keys=mesh.shape_keys;keys.use_relative=True
for j in range(1,n):
    key=actor.shape_key_add(name='At '+str(j+1),from_mix=False)
    key.data.foreach_set('co',absolute[j].ravel())
    key.relative_key=base;key.interpolation='KEY_LINEAR'
    for frame in sorted(set([1,j,j+1,j+2,n+1])):
        key.value=float(frame==j+1)
        key.keyframe_insert('value',frame=frame)
ad=keys.animation_data
for fc in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
    for pt in fc.keyframe_points:pt.interpolation='LINEAR'
modifier.show_viewport=True
bpy.context.view_layer.update()
test=np.asarray([sample(i) for i in range(1,n+2)])
err=np.linalg.norm(test-true,axis=2)
print('Maximum error after conversion',float(err.max()),flush=True)
assert err.max()<.0002
# Use normal glTF metallic/roughness shading. Textured elements retain
# the composite colours baked with the source UVs and material attributes.
for m in {x.material for x in actor.material_slots if x.material}:
    tree=m.node_tree
    old=next((node for node in tree.nodes if node.type=='BSDF_PRINCIPLED'),None)
    r=old.inputs['Roughness'].default_value if old else .56
    metal=old.inputs['Metallic'].default_value if old else 0.
    paint=m.diffuse_color[:3]
    tree.nodes.clear()
    p=tree.nodes.new('ShaderNodeBsdfPrincipled');p.name='Principled BSDF'
    p.inputs['Base Color'].default_value=(*paint,1.)
    p.inputs['Roughness'].default_value=r
    p.inputs['Metallic'].default_value=metal
    if m in atlas:
        tex=tree.nodes.new('ShaderNodeTexImage')
        tex.image=atlas[m]
        tex.location=(-375,89)
        tree.links.new(tex.outputs['Color'],p.inputs['Base Color'])
    out=tree.nodes.new('ShaderNodeOutputMaterial')
    out.location=(362,91)
    tree.links.new(p.outputs[0],out.inputs['Surface'])
for layer in list(actor.data.uv_layers):
    if layer.name!='Tailoring':actor.data.uv_layers.remove(layer)
s.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True);actor.select_set(True)
bpy.context.view_layer.objects.active=rig
dest=home/'Cast'/(name+' Walk.glb')
print('Exporting',dest.name,n,flush=True)
q=bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',check_existing=False,
    use_selection=True,export_materials='EXPORT',export_normals=True,
    export_image_format='AUTO',export_vertex_color='NONE',export_all_vertex_colors=False,
    export_animations=True,export_anim_slide_to_zero=True,export_animation_mode='SCENE',export_anim_scene_split_object=False,
    export_frame_range=True,export_frame_step=1,export_force_sampling=True,
    export_optimize_animation_size=False,export_skins=True,export_rest_position_armature=True,
    export_morph=True,export_morph_normal=True,export_morph_animation=True,
    export_yup=True,export_extras=False)
assert q=={'FINISHED'}
buf=dest.read_bytes()
id,version,length,jsz,magic=struct.unpack('<4sIII4s',buf[:20])
assert id==b'glTF' and version==2 and length==len(buf) and magic==b'JSON'
d=json.loads(buf[20:20+jsz])
assert len(d['animations'])==len(d['meshes'])==len(d['skins'])==1
assert len(d['skins'][0]['joints'])==15
assert len(d['meshes'][0]['primitives'][0]['targets'])==n-1
assert not any('uri' in b for b in d['buffers'])
expected=9 if name=='Georgia' else 6
assert len(d.get('images',[]))==expected and all('bufferView' in a and 'uri' not in a for a in d['images'])
assert sum('baseColorTexture' in a.get('pbrMetallicRoughness',{}) for a in d['materials'])==expected
print(expected,'colour maps embedded',flush=True)
assert all(item.get('mimeType')=='image/png' for item in d['images'])
anim=d['animations'][0]
results={}
for channel in anim['channels']:
    sam=anim['samplers'][channel['sampler']]
    acc=d['accessors'][sam['input']]
    result=(float(acc['min'][0]),float(acc['max'][0]),acc['count'])
    results[channel['target']['path']]=result
print('Timing',results,flush=True)
assert 'weights' in results and 'rotation' in results
for t0,t1,count in results.values():
    assert abs(t0)<.0001 and abs((t1-t0)-n/24)<.0001 and count==n+1,(t0,t1,count)
print(name,'saved',dest.stat().st_size,'bytes',len(d['materials']),'materials',flush=True)
