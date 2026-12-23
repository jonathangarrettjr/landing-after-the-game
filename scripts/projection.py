"""Bind original photographic reference plates to the moving skin in rest space.
The two UV layers have different purposes. A complete CC0 texture wraps around
the ears, neck and lids. The additional colour layer is restricted to exposed
facial tissue. The eyes themselves and oral cavity are fully geometrical."""
from functools import lru_cache
# center, pupil separation, corner-to-corner width of mouth, chin to forehead
# landmarks, diffuse reflectance reference at cheek, offset of the nose/lip.
anchors={
 'A1':(329.,171.,151.,[578,521,471,446,425,380,366,347,294,254,232,209,122,43],(194,135,114),5.),
 'A2':(944.,169.,144.,[577,543,491,462,440,400,386,367,316,272,249,212,126,54],(192,131,107),1.),
 'A3':(330.,171.,150.,[1217,1176,1128,1093,1072,1031,1019,999,940,895,872,844,756,672],(196,140,118),5.),
 'A4':(948.,179.,158.,[1211,1161,1109,1073,1051,1004,987,970,919,876,855,832,748,670],(168,109,81),-1.),
 'B1':(325.,168.,151.,[566,509,457,434,414,378,363,346,294,246,227,214,129,48],(197,142,128),4.),
 'B2':(948.,176.,144.,[561,522,481,446,422,386,372,349,304,264,240,202,122,50],(162,106,82),3.),
 'B3':(317.,183.,163.,[1205,1162,1120,1080,1049,1012,995,972,924,884,858,827,742,664],(174,120,99),4.),
 'B4':(951.,184.,164.,[1203,1156,1095,1064,1043,993,979,948,903,861,842,817,732,650],(121,85,72),3.),
 'C1':(324.,174.,160.,[569,514,452,429,409,373,359,334,286,248,229,210,131,46],(196,127,110),3.),
 'C2':(945.,168.,146.,[567,524,487,446,421,386,373,347,304,253,236,200,120,47],(211,153,131),1.),
 'C3':(322.,176.,152.,[1208,1162,1117,1075,1051,1010,996,973,924,880,854,816,743,667],(182,120,96),3.),
 'C4':(949.,186.,167.,[1216,1158,1096,1062,1042,995,980,958,915,871,850,819,746,677],(165,109,91),3.),
 'D1':(325.,158.,141.,[572,523,461,438,415,375,360,342,298,257,235,218,152,84],(191,135,111),5.),
 'D2':(945.,160.,147.,[567,527,478,447,429,394,383,362,310,271,247,220,138,54],(197,140,125),2.),
 'D3':(325.,176.,142.,[1188,1150,1118,1081,1051,1015,1002,977,939,899,869,838,755,674],(166,115,99),6.),
 'D4':(943.,174.,144.,[1208,1155,1099,1065,1046,1003,986,968,925,880,855,828,744,672],(170,116,93),1.),
 'E1':(329.,156.,141.,[577,527,476,453,434,396,382,360,317,276,261,245,165,90],(206,145,126),3.),
 'E2':(942.,168.,142.,[571,528,492,456,427,395,382,358,317,283,256,223,149,76],(150,100,82),3.),
 'E3':(323.,168.,148.,[1195,1153,1119,1082,1056,1015,1001,980,940,893,866,838,756,682],(190,124,102),5.),
 'E4':(942.,172.,150.,[1193,1141,1098,1063,1032,995,977,954,920,884,864,835,752,682],(108,73,62),5.),
 'F1':(319.,159.,139.,[581,526,477,449,426,389,374,355,312,269,250,230,152,88],(194,131,110),3.),
 'F2':(945.,163.,134.,[581,533,489,457,437,397,385,363,321,279,254,225,151,79],(194,134,112),3.),
 'F3':(322.,168.,134.,[1185,1140,1104,1076,1054,1019,1009,988,943,893,869,841,779,737],(189,133,103),3.),
 'F4':(946.,156.,131.,[1208,1152,1097,1070,1048,1005,991,967,920,878,863,828,754,694],(199,141,122),2.),
 'G1':(317.,176.,155.,[567,509,473,435,409,369,352,331,295,255,235,207,122,51],(136,93,76),6.),
 'G2':(949.,170.,140.,[557,520,476,437,409,378,360,340,304,263,240,208,131,68],(179,122,97),2.),
 'G3':(321.,165.,147.,[1197,1151,1113,1082,1065,1027,1011,991,941,898,878,850,772,698],(191,137,116),3.),
 'G4':(954.,170.,139.,[1207,1153,1088,1061,1045,998,984,964,910,872,855,836,759,691],(181,124,101),2.),
}
roles={
    7801:'A1',308:'A2',8525:'A3',293:'A4',
    92:'B1',14:'B2',882:'B3',148:'B4',
    9961:'C1',1243:'C2',6817:'C3',2335:'C4',
    7157:'D1',3915:'D2',1462:'D3',5233:'D4',
    13374:'E1',3423:'E2',42167:'E3',87366:'E4',
    83168:'F1',80741:'F2',80743:'F3',80744:'F4',
    76002:'G1',76001:'G2'
}
assert len(set(roles.values()))==26
def performer_key(seed,sex,pose,skin):
    if 'noplate' in arg:return None
    if seed in roles:return roles[seed]
    if seed not in priority_cast:return None
    deep=skin.diffuse_color[0]<.28
    adult=seed%8==0
    if sex:
        if deep:palette=['C3','D3','E2','E3','G2','F3']
        else:palette=['C2','D2','F2','F3','A3','G3']
    else:
        if deep:palette=['C4','D4','E4','G1','A4','B4']
        else:palette=['C1','D1','E1','F1','F4','G4']
    return palette[-1] if adult else random.Random(seed^87161).choice(palette[:-1])
@lru_cache(None)
def projection(tag):
    # Landmarks correspond to the common unexpressed hm08 rest surface.
    # Use a fitted, nonuniform distance along the nose, upper lip and jaw.
    real=HeadInputs['caucasian-female-young']
    x,y,z=real.T;ax=np.abs(x)
    middle,spacing,lipwidth,rows,ref,shift=anchors[tag]
    def smooth(x):
        x=np.clip(x,0.,1.)
        return x*x*(3.-2*x)
    def bell(q):return np.exp(-(q*q))
    lip=bell((z-11.4)/17.)*bell(ax/35.)
    nose=bell((z-37)/12.5)*bell(ax/19.)
    px=(spacing/60.4)
    width=px+lip*(lipwidth/39.2-px)+nose*(2.711-px)
    u=middle+shift*bell((z-20)/27.)-width*x
    v=np.interp(z,[-24,-8,5.4,11.8,18.8,29.5,35,43.,57.,72.1,82.,94.,121.,146],rows)
    v+=bell((z-29.)/27.)*ax**2*.0019
    v+=np.minimum(1.,ax/25.)*bell((z-11.)/8.)*3.71
    # Protect both moving eyes, lash lines, lip occlusion and the nostril rim.
    orbital=((ax-30.)/18.9)**2+((z-72.)/9.9)**2
    mask=smooth((orbital-.791)/.781)
    mask*=smooth((y-37)/32.)
    mask*=smooth((z+29.)/16.)
    # Fade before the extreme jaw and temples. Restrict the footprint
    # to the actual reference silhouette, even across projected UV cells
    # with a large change in the viewing angle.
    border=np.interp(z,[-24,-10,0,12,28,47,73,95,115,146],
        [79,103,119,137,146,154,158,153,136,104])
    mask*=smooth((border-np.abs(u-middle))/35.)
    mask*=smooth((65.-ax)/14.)
    mask*=smooth((142.2-z-.00353*x*x)/13.7)
    mask*=1.-.312*nose*bell((z-34.)/6.2)
    # Narrow seam in the mouth so the slit cannot be printed on the lip.
    mask*=1.-.55*bell((z-11.81)/1.7)*bell(ax/24.)
    uv=np.c_[u/1254.,1.-v/1254.]
    ids=HeadInputs['faces'][headzones<4]
    return uv[ids].reshape(-1,2).astype('f'),mask[ids].reshape(-1).astype('f')
def plate_uvs(me,poly0,plate):
    uv,mask=projection(plate)
    start=me.polygons[poly0].loop_start
    layer=me.uv_layers.new(name='Expression',do_init=False)
    full=np.zeros((len(me.loops),2),'f')
    full[start:start+len(uv)]=uv
    layer.data.foreach_set('uv',full.ravel())
    field=me.attributes.new(name='Detail falloff',type='FLOAT',domain='POINT')
    ids=np.empty(len(me.loops),'i')
    me.loops.foreach_get('vertex_index',ids)
    weights=np.zeros(len(me.vertices),'f')
    weights[ids[start:start+len(uv)]]=mask
    field.data.foreach_set('value',weights)
    me.uv_layers.active_index=0;me.uv_layers[0].active_render=True
def studio_skin(face,plate):
    name='Close • '+plate+' '+face.name
    existing=bpy.data.materials.get(name)
    if existing:return existing
    q=face.copy()
    q.name=name
    nt=q.node_tree
    bs=nt.nodes.get('Principled BSDF')
    orig=bs.inputs['Base Color'].links[0].from_socket
    p=node(nt,'ShaderNodeUVMap',-1748,988)
    p.uv_map='Expression'
    tex=node(nt,'ShaderNodeTexImage',-1501,968)
    tex.image=bpy.data.images.load(str(facepath/('Northbank_'+plate[0]+'.png')),check_existing=True)
    tex.label='Complexion • '+plate
    link(nt,p,'UV',tex,'Vector')
    amount=node(nt,'ShaderNodeAttribute',-861,881)
    amount.attribute_name='Detail falloff'
    gain=node(nt,'ShaderNodeVectorMath',-1074,1011)
    gain.operation='MULTIPLY'
    c=np.array(anchors[plate][4],float)
    ref=np.power((c/255+.055)/1.055,2.4)
    gain.inputs[1].default_value=tuple(np.array(face.diffuse_color[:3])**.94/ref**.94*np.array([.848,.842,.846]))
    link(nt,tex,'Color',gain,0)
    mix=node(nt,'ShaderNodeMixRGB',162,671)
    mix.label='Cut around eyeballs and jaw'
    link(nt,amount,'Fac',mix,0)
    nt.links.new(orig,mix.inputs[1])
    link(nt,gain,0,mix,2);link(nt,mix,0,bs,'Base Color')
    b0=bs.inputs['Normal'].links[0].from_socket
    bump=node(nt,'ShaderNodeBump',183,-156)
    bump.inputs['Distance'].default_value=.000352
    bump.inputs['Strength'].default_value=.227
    nt.links.new(b0,bump.inputs['Normal'])
    link(nt,mix,0,bump,'Height');link(nt,bump,'Normal',bs,'Normal')
    bs.location=(452,326);nt.nodes.get('Material Output').location=(824,323)
    bs.inputs['Specular IOR Level'].default_value=.388
    bs.inputs['Subsurface Weight'].default_value=.112
    return q

def iris_mesh(theta,divs,idx,first):
    # Concentric spherical strips. Separate iris UVs from the eyelids.
    irkey='Iris • '+['Amber','Hazel','Slate','Chestnut'][idx]
    if irkey in bpy.data.materials:m=bpy.data.materials[irkey]
    else:
        base=['#704932','#575946','#4a5561','#483120'][idx]
        m=mat(irkey,base,.298)
        nt=m.node_tree;bs=nt.nodes.get('Principled BSDF')
        tex=node(nt,'ShaderNodeTexImage',-543,237)
        tex.image=bpy.data.images.load(str(facepath/('Iris%d.png'%idx)),check_existing=True)
        bs.inputs['Specular IOR Level'].default_value=.19
        bs.inputs['Coat Weight'].default_value=.17
        bs.inputs['Coat Roughness'].default_value=.168
        link(nt,tex,0,bs,'Base Color')
    if record['basis']:
        pts=[]
        for k in theta:
            r=.496*cos(k)/cos(theta[0])
            pts.append([(.5+r*cos(tau*j/divs),.5-r*sin(tau*j/divs)) for j in range(divs)])
        chart=[]
        for x,y in zip(pts,pts[1:]):
            for j in range(divs):chart.extend((x[j],x[(j+1)%divs],y[(j+1)%divs],y[j]))
        record.setdefault('panels_uv',[]).append((first+1,np.array(chart)))
    return m
