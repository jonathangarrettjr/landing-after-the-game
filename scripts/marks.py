"""Small changes to the original blocking, in metres in the waterfront system."""
import json
def standing_marks():
    offsets=json.loads((scripts/'marks.json').read_text(encoding='utf-8-sig'))
    bpy.context.view_layer.update()
    count=0
    for ob0 in s.objects:
        key=ob0.get('Performance seed')
        if key not in offsets:continue
        if ob0.animation_data or ob0.get('Role')=='transit':continue
        # These are positions on the floor plan. Resolve rotated parent spaces
        # such as the entrance axis before applying the direction vector.
        dx,dy=offsets[key]
        push=Vector((dx,dy,0))
        if ob0.parent:push=ob0.parent.matrix_world.to_3x3().inverted_safe()@push
        ob0.location+=push
        count+=1
    print('Rehearsal marks',count,'of',len(offsets),flush=True)
standing_marks()
