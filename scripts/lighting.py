# Coastal blue hour. Stratus is a projected noise field on a dome, independent of building lights.
def river_night():
    nt=world.node_tree
    nt.nodes.clear()
    tc=node(nt,'ShaderNodeTexCoord',-1840,310)
    def mathop(name,x,y,a0=None,a1=None,a2=None):
        o=node(nt,'ShaderNodeMath',x,y);o.operation=name
        for j,v in enumerate((a0,a1,a2)):
            if isinstance(v,tuple):link(nt,v[0],v[1],o,j)
            elif v is not None:o.inputs[j].default_value=v
        return o
    sp=node(nt,'ShaderNodeSeparateXYZ',-1640,530);link(nt,tc,'Generated',sp,0)
    elev=mathop('MULTIPLY',-1440,480,(sp,2),-1)
    factor=mathop('MULTIPLY_ADD',-1210,525,(elev,0),1.5,.157)
    sky=node(nt,'ShaderNodeValToRGB',-910,574)
    ramp(sky,[(0,'#17223d'),(.16,'#535689'),(.255,'#294e84'),(.426,'#07265c'),(.763,'#091741'),(1,'#050f27')]);link(nt,factor,0,sky,0)
    h=mathop('MAXIMUM',-1430,214,(elev,0),.002)
    f=mathop('ADD',-1210,210,(h,0),.026)
    pr=node(nt,'ShaderNodeVectorMath',-974,177);pr.operation='DIVIDE';link(nt,tc,'Generated',pr,0);link(nt,f,0,pr,1)
    tr=node(nt,'ShaderNodeVectorMath',-789,121);tr.operation='MULTIPLY';tr.inputs[1].default_value=(.823,.946,3.478)
    link(nt,pr,0,tr,0)
    n=node(nt,'ShaderNodeTexNoise',-601,129)
    for k,v in [('Scale',.891),('Detail',7.96),('Roughness',.522),('Distortion',.302)]:n.inputs[k].default_value=v
    wind=node(nt,'ShaderNodeVectorMath',-655,324);wind.operation='ADD';link(nt,tr,0,wind,0)
    for f,offset in [(1,(0.,0.,0.)),(3073,(-.086,.023,-.008))]:
        wind.inputs[1].default_value=offset
        wind.inputs[1].keyframe_insert('default_value',frame=f)
    timetrack(nt,None)
    link(nt,wind,0,n,0)
    nr=node(nt,'ShaderNodeValToRGB',-399,135)
    ramp(nr,[(.332,'#000000'),(.466,'#4c4c4c'),(.571,'#c2c2c2'),(.714,'#ffffff')])
    link(nt,n,0,nr,0)
    banks=node(nt,'ShaderNodeValToRGB',-619,-172)
    ramp(banks,[(0,'#253354'),(.155,'#784b64'),(.19,'#804f69'),(.31,'#48527d'),(.54,'#162f5d'),(1,'#101e3d')]);link(nt,factor,0,banks,0)
    cloud=node(nt,'ShaderNodeMixRGB',-88,420);link(nt,nr,0,cloud,0);link(nt,sky,0,cloud,1);link(nt,banks,0,cloud,2)
    ln=node(nt,'ShaderNodeLightPath',-256,-290)
    other=mathop('MAXIMUM',-29,-88,(ln,0),(ln,'Is Glossy Ray'))
    mix=node(nt,'ShaderNodeMixRGB',192,362);mix.inputs[1].default_value=(*rgb('#44577c'),1)
    link(nt,other,0,mix,0);link(nt,cloud,0,mix,2)
    b=node(nt,'ShaderNodeBackground',422,325);b.inputs[1].default_value=.84;link(nt,mix,0,b,0)
    output=node(nt,'ShaderNodeOutputWorld',648,323);link(nt,b,0,output,0)
    # Low-contrast falloff added before fog glow. This avoids volume noise at night.
    world.mist_settings.start=51;world.mist_settings.depth=800;world.mist_settings.falloff='LINEAR'
    s.view_layers[0].use_pass_mist=True
    scale=node(com,'ShaderNodeMath',-168,-261);scale.operation='MULTIPLY'
    scale.inputs[1].default_value=.301
    link(com,rl,'Mist',scale,0)
    haze=node(com,'ShaderNodeMix',59,46);haze.data_type='RGBA'
    haze.inputs[7].default_value=(*rgb('#1c3055'),1)
    link(com,scale,0,haze,0);link(com,rl,'Image',haze,6)
    gl.location=(308,30);out.location=(580,55)
    link(com,haze,2,gl,0)
    # Directional light picks out zinc, fronds and roof seams. Light for the buildings is local.
    moon=bpy.data.lights.new('Moon • river rim','SUN')
    moon.energy=.34;moon.angle=.235;moon.color=rgb('#a6c7ff')
    ob=obj('Moon • river rim',moon,(8,-94,107));aim(ob,(-44,0,0))
    for i in range(5):
        a=-1.18+i*.59
        area('Landing • upper roof',ar(a,53,24),ar(a,52,13.45),'#ffbb8a',1622,16,10)
    area('Landing • front canopy',ar(-.41,70,19),ar(-.41,70,8),'#ffb990',2670,23.7,13.6)
    area('Bridge spill on river',(144,-207,11),(154,-207,-1.6),'#1863ff',3566,4,74)
    # Amber sign lighting is kept to a line of small fixtures.
    for m in bpy.data.materials:
        if m.name.startswith(('Fans','City |','Trusses','Office','Flags','Lamp')) or m in [tile,roof,rim,seafoam,neon,amber,red,ad,stone,litglass[1]]:exclude_as_lamp(m)
    s.cycles.use_light_tree=True
river_night()
