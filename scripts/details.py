def surface(m,water=False):
    t=m.node_tree;b=t.nodes.get('Principled BSDF')
    geo=node(t,'ShaderNodeNewGeometry',-1200,100)
    vec=node(t,'ShaderNodeVectorMath',-1000,100);vec.operation='MULTIPLY'
    vec.inputs[1].default_value=(.772,4.237,1) if water else (1,1,1)
    link(t,geo,'Position',vec,0)
    bump=node(t,'ShaderNodeBump',-320,-230)
    if water:
        n=node(t,'ShaderNodeTexNoise',-790,100);n.inputs['Scale'].default_value=1.1;n.inputs['Detail'].default_value=3.1;n.inputs['Roughness'].default_value=.51
        n.inputs['Distortion'].default_value=.18
        link(t,vec,0,n,0)
        # Smaller ripples ride a broad crossing swell. The scale changes with
        # the current so distant point lights retain an uneven specular trail.
        cross=node(t,'ShaderNodeVectorMath',-1000,-370);cross.operation='MULTIPLY'
        cross.inputs[1].default_value=(1.34,.72,1)
        link(t,geo,'Position',cross,0)
        w=node(t,'ShaderNodeTexNoise',-786,-392)
        w.inputs['Scale'].default_value=.387;w.inputs['Roughness'].default_value=.51
        w.inputs['Detail'].default_value=2.81;w.inputs['Distortion'].default_value=.29
        link(t,cross,0,w,0)
        carrier=node(t,'ShaderNodeBump',-521,-358)
        carrier.inputs['Distance'].default_value=.059;carrier.inputs['Strength'].default_value=.716
        link(t,w,0,carrier,'Height'); link(t,carrier,'Normal',bump,'Normal')
        rg=node(t,'ShaderNodeMapRange',-492,192)
        for idx,val in enumerate([.28,.72,.041,.138]):rg.inputs[idx+1].default_value=val
        link(t,w,'Fac',rg,0);link(t,rg,'Result',b,'Roughness')
        link(t,n,0,bump,'Height')
        bump.inputs['Distance'].default_value=.048;bump.inputs['Strength'].default_value=.523
    else:
        n=node(t,'ShaderNodeTexBrick',-760,120)
        for k,v in [('Scale',1.0),('Color1',(*rgb('#af6447'),1)),('Color2',(*rgb('#593034'),1)),('Mortar',(*rgb('#3a3137'),1)),('Mortar Size',.0035),('Mortar Smooth',.012),('Brick Width',.252),('Row Height',.126)]:n.inputs[k].default_value=v
        link(t,vec,0,n,0);link(t,n,0,b,'Base Color');link(t,n,1,bump,'Height');bump.invert=True
        bump.inputs['Distance'].default_value=.00283;bump.inputs['Strength'].default_value=.63
        noise=node(t,'ShaderNodeTexNoise',-780,-310);noise.inputs['Scale'].default_value=.73;link(t,geo,'Position',noise,0)
        rg=node(t,'ShaderNodeMapRange',-540,-415);rg.inputs[3].default_value=.216;rg.inputs[4].default_value=.603;link(t,noise,0,rg,0);link(t,rg,0,b,'Roughness')
    link(t,bump,0,b,'Normal')
surface(river,True);surface(tile)
def post(x,y,h=4.2,classic=False):
    rod((x,y,0),(x,y,h),.092,green,12,.055)
    for z,r,H in [(0,.23,.15),(.15,.17,.63),(.76,.16,.1),(h-.32,.135,.13),(h,.11,.09)]:rod((x,y,z),(x,y,z+H),r,green,12,r*.78)
    for k in range(3 if not classic else 2):
        a=tau*k/3 if not classic else k*pi
        X=x+cos(a)*.52;Y=y+sin(a)*.52
        rod((x,y,h-.51),(X,Y,h-.21),.041,green)
        rod((X,Y,h-.25),(X,Y,h+.01),.058,green)
        ball((X,Y,h+.155),(.168,.168,.248),bulb,12,7)
        rod((X,Y,h+.32),(X,Y,h+.45),.194,green,12,.042)
        ball((X,Y,h+.47),.047,brass)
    light('Honey • acorns',(x,y,h+.1),'#ffc585',320,.56)
