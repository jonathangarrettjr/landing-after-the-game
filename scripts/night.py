# Live cues. Data-block keys work in a newly started Blender.
def live_show():
    for i,o in enumerate(s.objects):
        if o.type!='LIGHT':continue
        data=o.data
        if o.name.startswith(('Backlight','Spill beyond','Drum rim','Warm front','Silk wash','Show • fill')):
            base=data.energy
            for f in range(0,577,3):
                time=f/24
                hot=.5+.5*cos(time*2*pi*2+i*pi)
                pulse=.5+.5*sin(time*pi*.5+i*1.11)
                if o.name.startswith(('Warm front','Show • fill')):gain=.68+.24*pulse+.09*hot
                else:gain=.42+.94*pulse+.53*hot**2
                data.energy=base*gain
                data.keyframe_insert('energy',frame=1+f)
    for side in (-1,1):
        o=light('FOH • audience sweep',(side*5.51,-10.55,5.62),'#4c83ff' if side>0 else '#ed4088',2100,.36,(0,4,0),43)
        for f in range(0,577,6):
            tt=f/24
            phi=tt*pi/2+side*.65
            aim(o,(11*sin(phi)+side*2,4+6*cos(phi*.5),.48))
            o.data.energy=2200+1030*cos(2*pi*tt)+430*sin(phi)
            o.keyframe_insert('rotation_euler',frame=1+f)
            o.data.keyframe_insert('energy',frame=1+f)
    for m in bpy.data.materials:
        if not m.name.startswith('Fans • '):continue
        nt=m.node_tree
        shader=nt.nodes.get('Principled BSDF')
        if not shader:continue
        shader.inputs['Sheen Weight'].default_value=.105
        shader.inputs['Roughness'].default_value=.57
    for nod in river.node_tree.nodes:
        if nod.bl_idname=='ShaderNodeTexNoise':
            nod.noise_dimensions='4D'
            for f,v in [(1,0.),(3073,23.04 if nod.inputs['Scale'].default_value>.9 else 8.94)]:
                nod.inputs['W'].default_value=v;nod.inputs['W'].keyframe_insert('default_value',frame=f)
live_show()
timetrack(river.node_tree,None)
