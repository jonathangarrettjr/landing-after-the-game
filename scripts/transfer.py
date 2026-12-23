"""Bake the colours of the UV-mapped materials for each portable actor.
In-memory operation in the disposable exporter scene. The master is untouched.
"""
from pathlib import Path
import bpy,sys,json
def transfer(actor,folder):
    directory=Path(folder)
    directory.mkdir(exist_ok=True,parents=True)
    s=bpy.context.scene
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.render.use_motion_blur=False
    s.render.use_compositing=False
    s.render.use_persistent_data=False
    s.cycles.samples=1
    s.render.threads_mode='FIXED'
    s.render.threads=3
    s.render.bake.use_selected_to_active=False
    s.render.bake.use_clear=True
    s.render.bake.target='IMAGE_TEXTURES'
    s.render.bake.margin_type='EXTEND'
    s.render.bake.margin=8
    s.render.bake.normal_space='TANGENT'
    uid=str(actor['Performance seed'])
    materials={slot.material for slot in actor.material_slots if slot.material}
    def target(label,w,h):
        img=bpy.data.images.new(uid+' '+label,width=w,height=h,alpha=False,float_buffer=False)
        img.colorspace_settings.name='sRGB'
        img.generated_color=(.068,.042,.035,1.)
        img.file_format='PNG'
        return img
    scratch=target('off chart',8,8)
    atlas={}
    store=[]
    sizes={'Close':(1632,2112),'Arm':(1024,1024),'Stadium':(4096,4096),
           'Twill':(2048,2048),'Iris':(512,512),'Rib':(1536,192),
           'Gores':(2048,768),'Visor':(1024,512),'Dial':(640,640)}
    def label(m):
        if m.name.startswith('Finish / '):return m.name.split()[2]
        if m.name.startswith('Wrist | night dial'):return 'Dial'
        return m.name.split(' ')[0]
    for m in sorted(materials,key=lambda it:it.name):
        nt=m.node_tree
        base=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        draw=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
        dest=draw.inputs['Surface']
        store.append((nt,dest.links[0].from_socket,dest))
        tex=nt.nodes.new('ShaderNodeTexImage')
        sheet=label(m)
        if sheet in sizes:
            size=sizes[sheet]
            image=atlas[m]=target(sheet,*size)
            print('Baking',uid,sheet,size,flush=True)
        else:image=scratch
        tex.image=image
        for n in nt.nodes:n.select=False
        tex.select=True
        nt.nodes.active=tex
        emission=nt.nodes.new('ShaderNodeEmission')
        color=base.inputs['Base Color']
        if color.is_linked:nt.links.new(color.links[0].from_socket,emission.inputs[0])
        else:emission.inputs[0].default_value=color.default_value
        nt.links.new(emission.outputs['Emission'],dest)
        nt.nodes.active=tex
    expected=set(sizes) if uid=='7801' else set(sizes)-{'Dial','Gores','Visor'}
    assert {label(m) for m in atlas}==expected and len(atlas)==len(expected)
    bpy.ops.object.select_all(action='DESELECT')
    actor.hide_set(False)
    actor.hide_render=actor.hide_viewport=False
    actor.select_set(True);bpy.context.view_layer.objects.active=actor
    s.frame_set(1)
    print('Using',actor.data.uv_layers.active.name,flush=True)
    assert actor.data.uv_layers.active.name=='Tailoring'
    baked=bpy.ops.object.bake(type='EMIT',target='IMAGE_TEXTURES',use_clear=True,use_selected_to_active=False,margin=8,margin_type='EXTEND',uv_layer='Tailoring')
    assert baked=={'FINISHED'}
    for m,image in atlas.items():
        key=label(m)
        path=directory/(uid+'_'+key+'.png')
        image.filepath_raw=str(path)
        image.save()
        print('Colour plate',key,path.stat().st_size,flush=True)
        assert path.stat().st_size>2200,(key,path.stat().st_size)
    for nt,fro,to in store:nt.links.new(fro,to)
    bpy.data.images.remove(scratch)
    return atlas
if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    who=sys.argv[-1]
    actor=next(o for o in bpy.context.scene.objects if o.get('Performance seed')==who)
    transfer(actor,root/'work'/'exchange')
