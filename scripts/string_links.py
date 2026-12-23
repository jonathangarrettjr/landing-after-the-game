"""Reference checks for the two fourteen-bar instrument performances.
Keep the editable armature, two non-rendering point buffers and ten strings together.
"""
import numpy as np

def binding(stage,role):
    name=role.title()
    player=stage.objects['Live • '+name]
    assert player.get('Fretwork cycle')==672
    assert player.get('Pitched cues')=={'guitar':67,'bass':70}[role]
    assert player.get('Instrument tuning')=={'guitar':'E A D G B E','bass':'B E A D'}[role]
    control=stage.objects['Phrasing  /  '+name+' • arm offsets']
    assert control['Player']==player.name and control.hide_render and control.hide_viewport
    assert len(control.data.edges)==len(control.data.polygons)==0
    scale=len(control.data.vertices)
    mods=list(player.modifiers)
    link=mods[0]
    assert link.name=='Performance / fingerwork' and link.show_render and link.show_viewport
    assert any(m.type=='ARMATURE' and m.object==player.parent for m in mods[1:])
    readers=[node for node in link.node_group.nodes if node.bl_idname=='GeometryNodeObjectInfo']
    assert len(readers)==1 and readers[0].inputs['Object'].default_value==control and readers[0].outputs['Geometry'].is_linked
    mapping=player.data.attributes['Fretwork point']
    assert mapping.domain=='POINT'
    index=np.empty(len(mapping.data),'i')
    mapping.data.foreach_get('value',index)
    points=index[index>=0]
    assert scale>3500 and np.array_equal(np.sort(points),np.arange(scale))
    assert sum(v.value for v in player.data.attributes['Fretwork | open cuff'].data)==2
    runs=stage.objects['Band  /  '+name+' • playing strings']
    assert not runs.hide_render and runs.parent['Moving strings']==runs.name
    assert runs['Courses']==(6 if role=='guitar' else 4)
    assert len(runs.data.vertices)==10*runs['Courses']*runs['Section points']
    assert len(runs.data.polygons)==10*runs['Courses']*(runs['Section points']-1)
    def channels(owner):
        action=owner.animation_data
        return action.action.layers[0].strips[0].channelbag(action.action_slot).fcurves
    for obj in (control,runs):
        k=obj.data.shape_keys
        assert not k.use_relative and len(k.key_blocks)==(1345 if obj==control else 673)
        first,last=k.key_blocks[0],k.key_blocks[-1]
        assert first.name.startswith('2689 • ') and last.name=='Repeat'
        p=np.empty((len(obj.data.vertices)*3,),'f')
        q=np.empty_like(p)
        first.data.foreach_get('co',p)
        last.data.foreach_get('co',q)
        assert np.array_equal(p,q)
        fs=channels(k)
        assert len(fs)==1 and fs[0].data_path=='eval_time'
        assert fs[0].range()[:]==(1.,673.) and fs[0].modifiers[0].type=='CYCLES'
        assert all(q.interpolation=='LINEAR' for q in fs[0].keyframe_points)
    joints={player.parent.pose.bones[bone+'.'+side].path_from_id(prop)
            for bone in ('Upper arm','Forearm','Hand') for side in 'LR'
            for prop in ('location','rotation_quaternion')}
    curves=[q for q in channels(player.parent) if q.data_path in joints]
    assert len(curves)==42
    for c in curves:
        assert len(c.keyframe_points)==673 and c.range()[:]==(1.,673.)
        assert c.modifiers[0].type=='CYCLES' and abs(c.evaluate(1)-c.evaluate(673))<1e-6
    return points
