# Shared weathering, extrusions, modular assemblies and coordinate spaces.
from mathutils import Matrix,Quaternion
def pivot(name,xyz=(0,0,0),angle=0,objs=None):
    flush()
    kids=list(coll.objects if objs is None else objs)
    O=obj(name,None,xyz)
    O.rotation_euler.z=angle
    O.empty_display_type='CIRCLE';O.empty_display_size=.48
    for child in kids:
        if child.parent==None:child.parent=O
    return O
def timetrack(thing,path,mode='LINEAR',loop=False):
    if not thing.animation_data or not thing.animation_data.action:return
    for curve in thing.animation_data.action.layers[0].strips[0].channelbag(thing.animation_data.action_slot).fcurves:
        if path and curve.data_path!=path:continue
        for pt in curve.keyframe_points:pt.interpolation=mode
        if loop and not any(a.type=='CYCLES' for a in curve.modifiers):curve.modifiers.new('CYCLES')
def beam(A,B,w,d,m):
    A=Vector(A);B=Vector(B);D=(B-A).normalized();U=D.cross(Vector((0,0,1)))
    if U.length<.01:U=Vector((1,0,0))
    U.normalize();V=D.cross(U)
    mesh([P+U*(u*w/2)+V*(v*d/2) for P in (A,B) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))],cube,m)
def solidpoly(P,z,h,m):
    n=len(P)
    mesh([(x,y,q) for q in [z,z+h] for x,y in P],
        [tuple(reversed(range(n))),tuple(range(n,n*2))]+[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)],m)
def curved(P,Q,w,z,h,m):
    x,y=P;X,Y=Q
    box(((x+X)*.5,(y+Y)*.5,z+h/2),(hypot(x-X,y-Y)+w*.044,w,h),m,atan2(Y-y,X-x))
def cable(A,B,sag,rad,m,n=9):
    A=Vector(A);B=Vector(B)
    def p(t):return A.lerp(B,t)-Vector((0,0,4*sag*t*(1-t)))
    for k in range(n):rod(p(k/n),p((k+1)/n),rad,m,6)
def profile(x,y,z,sections,m,n=14):
    # Lathe the whole section. Horizontal ledges become annular faces.
    vv=[(x+r*cos(k*tau/n),y+r*sin(k*tau/n),z+h) for h,r in sections for k in range(n)]
    ff=[tuple(reversed(range(n))),tuple(range(len(vv)-n,len(vv)))]
    for j in range(len(sections)-1):
        for k in range(n):
            a=j*n+k;b=j*n+(k+1)%n
            ff.append((a,b,b+n,a+n))
    mesh(vv,ff,m)
def hoop(center,rx,rz,r,material,ang=0,n=32):
    X,Y,Z=center
    def p(a):return (X+cos(a)*rx*cos(ang),Y+cos(a)*rx*sin(ang),Z+sin(a)*rz)
    for j in range(n):rod(p(j*tau/n),p((j+1)*tau/n),r,material,7)
def coating(m,lo,hi,size=1.45,grain=.02,spec=.32,space='Position'):
    nt=m.node_tree;sh=nt.nodes.get('Principled BSDF')
    geo=node(nt,'ShaderNodeNewGeometry',-1180,270)
    tex=node(nt,'ShaderNodeTexNoise',-910,230)
    tex.inputs['Scale'].default_value=size
    tex.inputs['Detail'].default_value=5.5
    tex.inputs['Roughness'].default_value=.68
    link(nt,geo,space,tex,0)
    color=node(nt,'ShaderNodeValToRGB',-560,330)
    ramp(color,[(.22,lo),(.79,hi)])
    link(nt,tex,0,color,0);link(nt,color,0,sh,'Base Color')
    rough=node(nt,'ShaderNodeMapRange',-470,48)
    rough.inputs[1].default_value=.21;rough.inputs[2].default_value=.78
    rough.inputs[3].default_value=max(.08,spec-.16);rough.inputs[4].default_value=spec+.17
    link(nt,tex,0,rough,0);link(nt,rough,0,sh,'Roughness')
    if grain>0:
        bump=node(nt,'ShaderNodeBump',-320,-316)
        detail=node(nt,'ShaderNodeTexNoise',-869,-276);detail.inputs['Scale'].default_value=53
        detail.inputs['Detail'].default_value=3.1
        link(nt,geo,space,detail,0);link(nt,detail,0,bump,'Height')
        bump.inputs['Strength'].default_value=.24;bump.inputs['Distance'].default_value=grain
        link(nt,bump,0,sh,'Normal')
    return m
def pane(name,h='#3b6881',opacity=.36,blur=.105):
    m=mat(name,h,blur,.69)
    nt=m.node_tree;bs=nt.nodes.get('Principled BSDF')
    tr=node(nt,'ShaderNodeBsdfTransparent',-198,-290)
    mx=node(nt,'ShaderNodeMixShader',286,26);mx.inputs[0].default_value=opacity
    link(nt,tr,0,mx,1);link(nt,bs,0,mx,2)
    out=nt.nodes.get('Material Output');out.location=534,0;link(nt,mx,0,out,0)
    return m
def clothmat(n,col,em=.02):
    m=mat(n,col,.63,0,em)
    b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Sheen Weight'].default_value=.19
    return m
up=Vector((0,0,1))
ent=-pi/8
origin=Vector((0,0,0))
def EP(x,y,z):return Vector((x*cos(ent)+y*sin(ent),-x*sin(ent)+y*cos(ent),z))
def sector(A,B,rad,R,z,Z,m,n=17):
    for j in range(n):
        a=A+(B-A)*j/n;b=A+(B-A)*(j+1)/n
        arc(a,b,rad,R,z,Z,m)
def canopy(A,B,r,R,z,Z,clad=roof,n=20,step=.52):
    for j in range(n):
        a=A+(B-A)*j/n;b=A+(B-A)*(j+1)/n
        slope(a,b,r,R,z,Z,clad)
        if rough:continue
        k=max(2,round((b-a)*(r+R)*.5/step))
        for i in range(k):
            def p(rr,zz):return Vector(ar(a,rr,zz)).lerp(Vector(ar(b,rr,zz)),i/k)
            beam(p(r,z+.025),p(R,Z+.025),.05,.066,rim)
        for rr,zz in [(r,z),(R,Z)]:beam(ar(a,rr,zz-.055),ar(b,rr,zz-.055),.132,.225,rim)
def structural_column(x,y,z,h,shade=None,rad=.20):
    m=shade or stone
    rod((x,y,z),(x,y,z+h),rad,m,20)
    for off,d,r,mt in [(.0,.14,.28,base),(.14,.033,.23,teal),(.18,.07,.217,m),(h-.36,.05,.25,teal),(h-.28,.28,.29,m)]:rod((x,y,z+off),(x,y,z+off+d),r*rad/.20,mt,16)
    if h<6:
        for off,d,m in [(1.19,.205,teal),(1.238,.109,rim),(1.259,.063,brass)]:
            rod((x,y,z+off),(x,y,z+off+d),rad+.015+off*.004,m,20)
def lamp_bowl(x,y,top,z,r=.35,power=70,h='#ffe1a8',m=None):
    if top-z>.22:rod((x,y,z+.22),(x,y,top),.015,teal)
    profile(x,y,z,[(0,r),(.07,r*.97),(.204,r*.48),(.235,r*.16),(.29,r*.14)],m or stone)
    ball((x,y,z-.018),(r*.94,r*.94,.055),bulb,12)
    if power:light('Pendant • pool',(x,y,z-.15),h,power,.4)
# Material family for the 1980s market hall. World coordinates keep grain continuous across separate bays.
base=mat('Plinth • umber brick','#51312c',.53,.14)
tar=coating(mat('Ballast • roof gravel','#403d45',.83),'#252633','#87817a',.21,.009,.74)
stucco=coating(mat('Pavilion • shell stucco','#d4c3ac',.71),'#938478','#faf3db',.69,.0034,.63)
iron=mat('Gunmetal • powder coated','#233644',.29,.53)
painted=mat('Trusses • old white','#e7dfd5',.27,.28)
wood=coating(mat('Patio • oiled timber','#a96342',.41),'#4d211b','#a4552e',2,.002,.45)
adeck=mat('Roof apron • green patina','#57928e',.43,.36)
concrete=coating(mat('Warm cement','#878481',.56),'#6b686c','#c0b9af',.4,.002,.64)
velvet=clothmat('Canopy • deep Bordeaux','#871e2b')
navy=clothmat('Canvas • indigo','#19305d')
seablue=clothmat('Canvas • jade','#066860')
pale=clothmat('Canopy • ecru','#ede2c7')
banana=clothmat('Canopy • yellow','#fbbb19',.085)
reed=mat('Aged rattan','#855532',.48)
shop=mat('Bar • interior wall','#7b5741',.61,.04,.049)
coolwall=mat('Gallery • interior wall','#274556',.51,.03,.055)
paint=mat('Sign • gold leaf','#ffd371',.32,.45,.52)
plaster=mat('Soffit • pale cream','#e3d3be',.62)
tint=pane('Windows • pavilion green','#244d58',.59)
door=pane('Swing doors • tempered','#8cabb6',.238,.079)
clear=pane('Storefront • bronze grey','#557079',.365,.081)
soffit=mat('Ceiling louvre • walnut','#562e22',.57)
neon=mat('Letters • bright red','#ff3716',.29,0,3.5)
seafoam=mat('Letters • mint','#87ffe3',.27,0,2.68)
coating(roof,'#af3c16','#ed6025',.281,.00071,.359)
coating(rim,'#722908','#d75316',.37,.00013,.224)
coating(stone,'#b09e84','#f9f5ea',.99,.00095,.52)
asphalt=coating(mat('Street • asphalt','#45424a',.64),'#1e202a','#38333b',.29,.0018,.6)
flood=mat('LED • pearl','#fff2df',.33,0,7)
crimsonlight=mat('Rear lamps • garnet','#ff2211',.29,0,8)
highway=mat('Front lamps • Xenon','#ceeaff',.22,0,11)
# Emission mostly reads on camera. Keep heavy meshes out of the mesh-light sampler.
def exclude_as_lamp(m):
    if m and getattr(m,'cycles',None) is not None:
        try:m.cycles.emission_sampling='NONE'
        except:pass
