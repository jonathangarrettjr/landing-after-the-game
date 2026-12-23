"""Measure the glyph outlines of small signs at their actual print sizes.
Apply this after all sign objects have been made. Keep editable text and original materials.
"""
def space(scene):
    import bpy
    import numpy as np
    from mathutils import Vector
    panels={'WINGS':(.521,.181,.991),'FRIES':(.387,.143,.780),
            'COLD':(.299,.120,.592),'DRINKS':(.449,.136,.414)}
    def select(body,x,y,z):
        if x<-35 and y<-26 and z<1.3 and body in panels:return panels[body]
        if -32<x<-31.4 and abs(y+3.81)<.25:
            if body=='JACKSONVILLE':return 5.055,.78,7.251
            if body=='L A N D I N G':return 4.242,.71,6.229
            if body=='H O O T E R S':return 4.24,.639,4.075
        if body=='E N T R Y' and y>70 and z<.85:return .698,.109,.75
        if body=='$10' and y>70 and .94<z<1.07:return .493,.346,1.044
        if body=='SAFETY  ZONE':return 1.82,.293,.411
        if body=='S I D E L I N E':return 1.005,.096,.682
    bpy.context.view_layer.update()
    jobs=[]
    for o in scene.objects:
        if o.type!='FONT' or o.get('Letter spacing'):continue
        v=o.matrix_world.translation
        plan=select(o.data.body,*v)
        if plan:
            if o.data.body in panels:o.data.space_character=1.086
            elif o.data.body=='JACKSONVILLE':o.data.space_character=1.079
            elif o.data.body=='SAFETY  ZONE':o.data.space_character=1.083
            jobs.append((o,plan))
    bpy.context.view_layer.update()
    for o,(width,height,centre) in jobs:
        b=np.asarray(o.bound_box)
        v=b.min(0);w=b.max(0)
        o.scale.x=width/(w[0]-v[0]);o.scale.y=height/(w[1]-v[1])
        mid=(w+v)*.5
        offset=o.rotation_euler.to_matrix()@Vector((mid[0]*o.scale.x,mid[1]*o.scale.y,0))
        # Keep every sign centred in its own frame, even with asymmetric glyphs.
        o.location-=offset
        o.location.z+=centre-o.matrix_world.translation.z
        o['Letter spacing']='Measured lines | %.3f x %.3f m'%(width,height)
    bpy.context.view_layer.update()
    print('Reset lettering on',len(jobs),'lines',flush=True)
    assert len(jobs) in [0,17],[(j.name,p) for j,p in jobs]
