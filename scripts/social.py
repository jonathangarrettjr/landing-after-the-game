"""Small changes to social spacing after watching the close takes.
Offsets are in horizontal scene metres. These are stationary groups on
level paving. The roots carry the entire figure including the head,
hands, props and keyed gesture, so nobody moves faster or slower.
"""
from mathutils import Vector
# Index in the cast list, horizontal offset and optional turn.
MARKS={
    35:(-0.077,-0.082,0.000),
    91:(-0.085,-0.220,0.000),
    142:(-0.179,-0.046,0.000),
    153:(-0.023,0.138,0.000),
    169:(-0.152,-0.057,0.000),
    189:(0.117,0.011,0.000),
    190:(-0.022,-0.095,0.000),
    195:(0.239,0.131,0.000),
    203:(0.069,-0.011,0.000),
    206:(0.107,-0.033,0.000),
    224:(-0.188,-0.056,0.000),
    246:(0.071,0.012,0.000),
    252:(-0.151,0.035,0.000),
    289:(-0.148,-0.035,0.000),
    334:(0.149,-0.049,0.000),
    335:(0.161,0.036,0.000),
    397:(0.204,0.025,0.000),
    405:(-0.084,0.037,0.000),
    412:(-0.046,0.062,0.000),
    508:(0.093,-0.049,0.000),
    534:(-0.025,-0.118,0.000),
    538:(0.067,0.025,0.000),
    622:(-0.038,0.213,0.000),
    623:(0.114,0.022,0.000),
    637:(0.103,-0.048,0.000),
    872:(0.127,0.034,0.000),
    1012:(0.225,-0.055,0.000),
    1085:(-0.108,-0.080,0.000),
    1086:(0.173,-0.174,0.000),
}
def arrange(scene,subset=False):
    import math
    from mathutils import Matrix
    subjects={int(o.name.split()[1]):o for o in scene.objects
              if o.get("Performance seed") and o.name.startswith('Fan ')}
    n=0
    import bpy
    bpy.context.view_layer.update()
    for number,(x,y,turn) in MARKS.items():
        if subset and number not in subjects:continue
        o=subjects[number]
        if o.get('Placement finish'):continue
        assert o.get('Role') not in ('sit','transit') and not o.get('Rig'),o.name
        assert o.parent is None and not o.animation_data,(o.name,str(o.parent))
        m=o.matrix_world.copy()
        p=m.translation.copy()
        if abs(turn)<.0001:
            o.location+=Vector((x,y,0.))
        else:o.matrix_world=Matrix.Translation(p+Vector((x,y,0.)))@Matrix.Rotation(math.radians(turn),4,'Z')@Matrix.Translation(-p)@m
        o['Placement finish']=(x,y,turn)
        print('Spacing',o.name,tuple(round(v,3) for v in p),x,y,turn,flush=True)
        n+=1
    return n
