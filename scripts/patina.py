"""Complexion follow-through for the nearer spectators.
Slightly cool pigment beneath the jaw, finer pores on lips and cheeks,
highlights on the lower lid and bridge of the nose. All coordinates belong
to the surface or its undeformed rest pose, never to a camera.
"""
from pathlib import Path
import numpy as np
import bpy
from sidefit import regions
class Graph:
    def __init__(self,m):
        self.nt=m.node_tree
        self.bs=self.nt.nodes.get('Principled BSDF')
    def connect(self,src,to):
        if hasattr(src,'node'):
            self.nt.links.new(src,to)
        else:to.default_value=src
    def node(self,kind,x,y,label):
        q=self.nt.nodes.new("ShaderNode"+kind)
        q.location=x,y;q.label=label
        return q
    def op(self,kind,a,b,x,y,tag='',last=None):
        q=self.node("Math",x,y,tag);q.operation=kind
        self.connect(a,q.inputs[0]);self.connect(b,q.inputs[1])
        if last is not None:self.connect(last,q.inputs[2])
        return q.outputs[0]
    def noise(self,uv,freq,x,y,tag):
        q=self.node("TexNoise",x,y,tag)
        q.inputs['Scale'].default_value=freq
        q.inputs['Detail'].default_value=2.136
        q.inputs['Roughness'].default_value=.542
        self.connect(uv,q.inputs['Vector'])
        return q.outputs['Fac']
    def coat(self,base,layer,fac,x,y,tag,kind='MULTIPLY'):
        q=self.node("MixRGB",x,y,tag)
        q.blend_type=kind
        self.connect(fac,q.inputs[0]);self.connect(base,q.inputs[1]);self.connect(layer,q.inputs[2])
        return q.outputs[0]
    def bump(self,signal,dist,strength,x,y,tag):
        q=self.node("Bump",x,y,tag)
        q.inputs['Distance'].default_value=dist
        q.inputs['Strength'].default_value=strength
        normal=self.bs.inputs['Normal']
        if normal.is_linked:self.connect(normal.links[0].from_socket,q.inputs['Normal'])
        self.connect(signal,q.inputs['Height'])
        self.connect(q.outputs['Normal'],normal)
    def relocate(self,x,y):
        self.bs.location=(x,y)
        self.nt.nodes.get("Material Output").location=(x+331,y)

def layers(h):
    p=h['caucasian-female-young']
    x,y,z=p.T;x=np.abs(x)
    clamp=lambda a:np.clip(a,0.,1.)
    def bell(X,Z,W,H):
        return np.exp(-((x-X)/W)**2-((z-Z)/H)**2)
    front=clamp((y-49.)/18.)
    mouth=bell(0,11.8,17.4,6.45)
    lips=np.unique(h['faces'][h['regions']==1])
    mouth[lips]=np.maximum(mouth[lips],.90)
    lid=bell(30,68.5,11.85,2.17)
    nose=bell(4,43,13.,16.)
    brow=bell(7,98.,32.,15.31)
    cheek=bell(44,56.,26.,9.12)
    shine=clamp((.99*mouth+lid+.74*nose+.53*cheek+.49*brow)*front)
    throat=clamp((-z-2.)/35.)*clamp((82.-y)/32.)
    ears=bell(74.,47.,8.9,36.)*clamp((36.-y)/17.)
    side=bell(37.+.35*(z+50.),-45.,7.84,28.)*clamp((y-3.)/21.)
    # The lowest rows have no portrait colour. Keep a hint of reflected
    # light there and below the clavicle, right through to the inner collar.
    shadow=clamp(throat*(.679+.257*side)+.232*ears)
    eyes=bell(29.,74.,15.5,8.84)*front
    a=np.ones((len(p)+200,4),'f')
    a[:len(p),:3]=np.c_[shine,shadow,eyes]
    a[len(p):,:3]=(0.,.708,0.)
    # The production meshes discard 120 unreferenced lash points. Keep
    # the original template for the skin and omit those unused positions.
    used=np.unique(h['faces'][h['regions']!=4])
    return a[np.r_[used,np.arange(len(p),len(p)+200)]]

def pigment(o,table):
    me=o.data
    n=len(me.vertices)
    ids=np.flatnonzero(regions(o)=='Face')
    assert len(ids)>len(table) and ids[len(table)-1]==ids[0]+len(table)-1
    field=me.color_attributes.new(name='Blush and sheen',type='BYTE_COLOR',domain='POINT')
    val=np.zeros((n,4),'f')
    val[ids[:len(table)]]=table
    field.data.foreach_set('color',val.ravel())

def finish_skin(m):
    q=Graph(m);bs=q.bs
    mask=q.node('VertexColor',371,1409,'Highlights, shadow and lids')
    mask.layer_name='Blush and sheen'
    channels=q.node('SeparateXYZ',588,1382,'Anatomy')
    q.connect(mask.outputs['Color'],channels.inputs[0])
    shine,below,orb=channels.outputs
    base=bs.inputs['Base Color'].links[0].from_socket
    r=bs.inputs['Roughness'].links[0].from_socket
    coord=next(n for n in q.nt.nodes if n.type=='TEX_COORD')
    uv=coord.outputs['UV']
    fine=q.noise(uv,364.,-1105,-693,'Pore scale')
    key=q.noise(uv,118.,-1105,-1055,'Melanin')
    w=q.op('MULTIPLY_ADD',key,.342,-882,-1042,'Soft variation',.838)
    pits=q.op('SUBTRACT',.405,fine,-881,-696,'Fine pores')
    pits.node.use_clamp=True
    skin=q.op('SUBTRACT',w,pits,-461,-769,'Pigment')
    fleck=q.coat(base,skin,.817,665,642,'Cold and warm specks')
    fall=q.coat(fleck,(.671,.546,.528,1.),below,886,688,'Undertone below the jaw')
    soften=q.coat(fall,(1.065,1.127,1.083,1.),orb,1101,686,'Lid line')
    q.connect(soften,bs.inputs['Base Color'])
    glint=q.op('MULTIPLY',shine,.195,898,1169,'Local gleam')
    rough=q.op('SUBTRACT',r,glint,1149,1102,'Skin moisture')
    q.connect(rough,bs.inputs['Roughness'])
    bs.inputs['Specular IOR Level'].default_value=.397
    bs.inputs['Subsurface Weight'].default_value=.128
    bs.inputs['Subsurface Scale'].default_value=.00281
    for b in q.nt.nodes:
        if b.type=='BUMP':b.inputs['Strength'].default_value=.305
    q.bump(fine,.000129,.246,886,-239,'Pore lip')
    q.relocate(1405,603)

def arm_skin(m):
    q=Graph(m);bs=q.bs
    uv=q.node("TexCoord",-1347,-186,'Second skin').outputs['UV']
    grain=q.noise(uv,389.,-1147,-353,'Follicles')
    blush=q.noise(uv,31.,-1147,-689,'Capillaries')
    tint=q.op('MULTIPLY_ADD',blush,.495,-928,-552,'Warm and cool',.748)
    shade=q.coat((.827,.701,.744,1.),(1.148,1.161,1.145,1.),tint,-681,-555,'Diffuse breakup','MIX')
    fleck=q.op('SUBTRACT',.39,grain,-932,-245,'Sun spots')
    fleck.node.use_clamp=True
    spots=q.op('MULTIPLY_ADD',fleck,-1.35,-703,-220,'Pigment',1.)
    base=bs.inputs['Base Color'].links[0].from_socket
    arm=q.coat(base,blush,.204,-203,534,'Natural variation')
    arm=q.coat(arm,shade,.788,31,490,'Skin colour')
    final=q.coat(arm,spots,.675,251,415,'Freckles')
    q.connect(final,bs.inputs['Base Color'])
    bs.inputs['Subsurface Weight'].default_value=.114
    bs.inputs['Specular IOR Level'].default_value=.346
    q.bump(grain,.000182,.326,105,-197,'Hair follicles')
    q.relocate(538,458)

def eye(m):
    q=Graph(m);bs=q.bs
    if 'reflected' in m.name:
        bs.inputs['Emission Strength'].default_value=2.956
    elif 'ivory' in m.name:
        bs.inputs['Base Color'].default_value=(.428,.357,.316,1.)
        bs.inputs['Roughness'].default_value=.234
        bs.inputs['Specular IOR Level'].default_value=.361
        bs.inputs['Subsurface Weight'].default_value=.17
        bs.inputs['Subsurface Scale'].default_value=.00182
        bs.inputs['Coat Weight'].default_value=.324
        bs.inputs['Coat Roughness'].default_value=.131
    elif 'pupil' in m.name or 'limbal ring' in m.name:
        bs.inputs['Roughness'].default_value=.149
        bs.inputs['Specular IOR Level'].default_value=.347
    elif 'Iris' in m.name:
        bs.inputs['Roughness'].default_value=.231
        bs.inputs['Specular IOR Level'].default_value=.313
        bs.inputs['Coat Weight'].default_value=.36
        bs.inputs['Coat Roughness'].default_value=.081
        if bs.inputs['Base Color'].is_linked:
            orig=bs.inputs['Base Color'].links[0].from_socket
            dye=(1.68,1.55,1.49,1.) if 'Chestnut' in m.name else (1.33,1.292,1.183,1.)
            q.connect(q.coat(orig,dye,.859,-238,462,'Honey at the iris'),bs.inputs['Base Color'])

def enhance(s):
    from facefilm import ribbons
    actors=[o for o in s.objects if o.get('Performance seed') and o.get('Detail')!='Concert' and o.get('Skin reference')]
    done=set()
    with np.load(Path(__file__).resolve().parents[1]/'assets'/'Heads.npz') as data:
        table=layers(data)
    for o in actors:
        assert not o.get('Warm skin')
        pigment(o,table)
        face=False
        for i,m in enumerate(o.data.materials):
            if m.name.startswith('Close ') and 'Dermis' in m.name:face=True
            if m.name in done:continue
            done.add(m.name)
            if m.name.startswith('Close ') and 'Dermis' in m.name:
                finish_skin(m)
            elif m.name.startswith('Cuticle '):
                ribbons(o,i)
            elif m.name.startswith('Arm '):
                arm_skin(m)
            elif m.name.startswith(('Eyes ','Iris ')):
                eye(m)
        assert face,o.name
        o['Warm skin']='Local sheen, contact tone at jaw, eye moisture'
        o.data.update()
    print('Game night portraits',len(actors),flush=True)
    return len(actors)
