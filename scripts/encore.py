"""Close concert photography. The five portraits share physical texture
scales, but have their own strand pattern, complexion and expression. All
measurements in head space are in mm and follow the existing rig.
"""
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
from footlights import eye_chart

MAP='Portrait / landmarks'
MASK='Portrait / response'
def sat(q):return np.clip(q,0.,1.)
def unit(q):return q/np.maximum(1.e-9,np.linalg.norm(q,axis=-1,keepdims=True))
def symmetric(p,ix):
    reflected=[np.argmin(np.linalg.norm(p-p[j]*np.array([-1.,1.,1.]),axis=1)) for j in ix]
    return np.r_[ix,reflected].astype('i')

def complexion(actor,material,h,base):
    """Layer pigment, lip folds, subtle contrast under the eye and the
    tear line. The extra maps are attributes, not baked facial textures.
    """
    me=actor.data
    role=actor['Role']
    woman=role in ('vocal','bass')
    p=h['caucasian-female-young'].astype('d')
    # The raw archive includes 120 eyelash coordinates. The render cage
    # has its own lashes. Only the skin shell uses this paint field.
    p=p[:4388]
    n=len(me.vertices);region=slice(base,base+len(p))
    x,y,z=p.T;side=x>0.;x=np.abs(x)
    ink=np.empty((n,4),'f')
    attr=me.color_attributes['Stage portrait']
    attr.data.foreach_get('color',ink.ravel())
    patch=lambda X,Z,W,H:np.exp(-((x-X)/W)**2-((z-Z)/H)**2)
    face=sat((y-38.)/21.)
    cheeks=patch(41,49,21.72,13.4)*face
    nose=patch(10,40,13,12.7)*face
    flush=patch(51,71,11.,8.)*face
    lower=patch(29,64,15.,3.87)*face
    lid=patch(31.5,79.6,16.9,3.25)*face
    corner=patch(22.,11.9+1.6*side,3.1,5.37)*face
    cupid=patch(0,20.1,3.33,4.16)*face
    expression=patch(26.3-.36*(z-11.8),21.,2.09,14.3)*face
    mouth=patch(0,11.6,18.44,4.0)*face
    lip=np.unique(h['faces'][h['regions']==1])
    mouth[lip]=np.maximum(.962,mouth[lip])
    wet=symmetric(p,[27,30,33,36,41,44,47,50,53,72])
    cap=symmetric(p,[57,54,1,0,6,9,12,15])
    brow=(p[h['brows_i']]*h['brows_w']).sum(2)[1]
    arc=np.interp(x,brow[:,0],brow[:,2])
    eyebrow=sat((x-6.)*.243)*sat((57.-x)*.135)*face*np.exp(-((z-arc+.24)/(4.-.031*(x-29)))**2)
    # Slight differences of colour across each face and between left and right.
    freckles=(.86+.14*side)*patch(43,54,22.5,17.55)+.37*patch(21,62,35,18)
    density={'vocal':.74,'guitar':.91,'bass':1.,'drums':.811,'keys':.63}[role]
    freckle=sat(freckles*density)*face
    pigment=ink[region,:3]
    def tone(mask,t):
        pigment[:]*=1.+mask[:,None]*np.array(t)
    tone(cheeks*(1.+.184*side),(.095,-.029,-.031) if woman else (.068,-.084,-.081))
    tone(nose,(.068,-.036,-.049))
    tone(lower,(-.084,-.15,-.132))
    tone(eyebrow,(-.532,-.521,-.435) if woman else (-.172,-.16,-.161))
    tone(expression,(-.16,-.18,-.192))
    tone(flush,(-.069,-.097,-.054))
    tone(corner,(-.14,-.232,-.21))
    tone(cupid,(-.111,-.136,-.132))
    tone(lid,(-.18,-.224,-.163) if woman else (-.06,-.085,-.063))
    tone(mouth,(.112,-.036,.092) if woman else (.032,-.037,-.031))
    pigment[cap]*=[.64,.51,.48] if woman else [.802,.77,.714]
    pigment[wet]*=[1.356,.827,.782]
    gloss=ink[region,3]
    gloss[:]=sat(.759*gloss+.14*cheeks+.42*mouth+.08*lower-.46*eyebrow)
    gloss[cap]=.118
    gloss[wet]=1.
    attr.data.foreach_set('color',ink.ravel())
    # X and Y run along and across the mouth. Z measures the depth of
    # the template face. The shader reads millimetres at rest, in motion.
    coord=np.zeros((n,3),'f')
    coord[region]=p[:,[0,2,1]]
    uv=me.attributes.new(name=MAP,domain='POINT',type='FLOAT_VECTOR')
    uv.data.foreach_set('vector',coord.ravel())
    mask=np.zeros((n,4),'f')
    mask[region,:3]=np.stack([freckle,mouth,face],axis=1)
    mask[base+wet,3]=1.
    mask[base+cap,3]=.048
    v=me.color_attributes.new(name=MASK,domain='POINT',type='BYTE_COLOR')
    v.data.foreach_set('color',mask.ravel())
    finish_skin(material,role)


class Board:
    def __init__(self,material):
        self.nt=material.node_tree
        self.bs=self.nt.nodes.get('Principled BSDF')
        assert self.bs
    def add(self,kind,x,y,label):
        n=self.nt.nodes.new('ShaderNode'+kind)
        n.location=(x,y);n.label=label
        return n
    def wire(self,a,b):
        if hasattr(a,'node'):self.nt.links.new(a,b)
        else:b.default_value=a
    def term(self,cmd,a,b,x,y,label,z=None):
        n=self.add('Math',x,y,label)
        n.operation=cmd
        self.wire(a,n.inputs[0]);self.wire(b,n.inputs[1])
        if z is not None:self.wire(z,n.inputs[2])
        return n.outputs[0]
    def tint(self,mix,a,b,x,y,label,mode='MULTIPLY'):
        n=self.add('MixRGB',x,y,label)
        n.blend_type=mode
        self.wire(mix,n.inputs[0]);self.wire(a,n.inputs[1]);self.wire(b,n.inputs[2])
        return n.outputs[0]
    def noise(self,v,scale,x,y,label,detail=1.68):
        n=self.add('TexNoise',x,y,label)
        self.wire(v,n.inputs['Vector'])
        self.wire(scale,n.inputs['Scale'])
        n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=.604
        return n.outputs['Fac']
    def bump(self,v,depth,weight,normal,x,y,label):
        n=self.add('Bump',x,y,label)
        self.wire(depth,n.inputs['Distance']);self.wire(weight,n.inputs['Strength'])
        self.wire(v,n.inputs['Height']);self.wire(normal,n.inputs['Normal'])
        return n.outputs[0]
    def map(self,v,a,b,c,d,x,y,label):
        n=self.add('MapRange',x,y,label)
        for key,value in zip(['Value','From Min','From Max','To Min','To Max'],[v,a,b,c,d]):
            self.wire(value,n.inputs[key])
        n.clamp=True
        return n.outputs[0]
    def info(self,socket):
        a=self.bs.inputs[socket]
        return a.links[0].from_socket if a.is_linked else a.default_value

def finish_skin(material,role):
    g=Board(material);bs=g.bs
    for n in g.nt.nodes:
        if n.type=='TEX_NOISE' and n.label=='Pigment in the cheeks':n.inputs['Scale'].default_value=82.
        if n.label=='Light at lips, lids and brows':n.inputs[1].default_value=.16
        if n.label=='Mild colour breakup':
            n.inputs[1].default_value=.349;n.inputs[2].default_value=.832
        if n.type=='MAP_RANGE':
            n.inputs['To Min'].default_value=.415
            n.inputs['To Max'].default_value=.632
    pos=g.add('Attribute',-2134,-1760,'Neutral surface • mm')
    pos.attribute_name=MAP
    vec=pos.outputs['Vector']
    attr=g.add('VertexColor',-2128,-2163,'Face, lip and tear line');attr.layer_name=MASK
    c=g.add('SeparateColor',-1872,-2203,'Pigment • lip • upper face')
    g.wire(attr.outputs['Color'],c.inputs[0])
    dot=g.add('TexVoronoi',-1796,-1320,'Small freckles')
    dot.distance='EUCLIDEAN';dot.feature='F1';dot.voronoi_dimensions='3D'
    dot.inputs['Scale'].default_value=.264
    g.wire(vec,dot.inputs['Vector'])
    reach=g.map(dot.outputs['Distance'],.012,.262,.713,0.,-1510,-1378,'Diffuse edge')
    chosen=g.map(dot.outputs['Color'],.36,.729,.021,1.,-1516,-1692,'Scatter')
    level=g.term('MULTIPLY',reach,chosen,-1287,-1414,'Spot colour')
    tone=g.term('MULTIPLY',level,c.outputs[0],-1051,-1414,'Cheeks and nose')
    warmth=g.tint(tone,g.info('Base Color'),(.317,.178,.136,1.),-733,-1406,'Uneven melanin')
    dots=g.noise(vec,.641,-1824,-1788,'Pores',2.32)
    dense=g.map(dots,.264,.671,.878,1.086,-1278,-1717,'Midtone grain')
    coat=g.tint(c.outputs[2],warmth,dense,-523,-1412,'Break up smooth colour')
    g.wire(coat,bs.inputs['Base Color'])
    main=g.bump(dots,.00029,.391,g.info('Normal'),-989,-1702,'High frequency relief')
    line=g.add('VectorMath',-1787,-2517,'Lip line')
    line.operation='MULTIPLY'
    line.inputs[1].default_value=(1.,.119,.184)
    g.wire(vec,line.inputs[0])
    folds=g.noise(line.outputs[0],.891,-1528,-2464,'Vertical folds',1.35)
    lip=g.term('MULTIPLY',c.outputs[1],.578,-1230,-2317,'Lip relief')
    wet=g.bump(folds,.00042,lip,main,-721,-2329,'Mouth')
    g.wire(wet,bs.inputs['Normal'])
    shine=g.map(dots,.271,.733,-.051,.042,-965,-2072,'Shift roughness')
    dry=g.term('ADD',g.info('Roughness'),shine,-697,-2005,'Base variation')
    rim=g.term('MULTIPLY',attr.outputs['Alpha'],.212,-974,-2719,'Moist lid edges')
    sheen=g.term('SUBTRACT',dry,rim,-447,-2090,'With tear line')
    g.wire(g.term('MAXIMUM',sheen,.145,-195,-1971,'Limit gloss'),bs.inputs['Roughness'])
    bs.inputs['Subsurface Scale'].default_value=.00211
    bs.inputs['Subsurface Weight'].default_value=.107
    bs.inputs['Specular IOR Level'].default_value=.311 if role!='drums' else .337


class Features:
    def __init__(self,actor,h):
        self.o=o=actor;me=o.data
        self.h=h
        self.role=o['Role']
        self.female=self.role in ('vocal','bass')
        uv=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',uv)
        slot=np.empty(len(me.polygons),'i');me.polygons.foreach_get('material_index',slot)
        sizes=np.empty(len(slot),'i');me.polygons.foreach_get('loop_total',sizes)
        self.mat=np.repeat(slot,sizes)
        self.idx=uv
        self.mats=list(me.materials)
        self.skin=next(i for i,m in enumerate(self.mats) if 'Dermis ' in m.name)
        self.start=next(p for p in me.polygons if p.material_index==self.skin).vertices[0]-int(h['faces'][0,0])
        self.white=self.part('Eyes • ivory').reshape(2,-1)
        self.catch=self.part('Eyes • reflected').reshape(2,-1)
        self.brow=self.part('Brow warm').reshape(2,3,8,3)
        self.lashes=self.part('2E1C19').reshape(2,-1)
        self.enamel=self.part('enamel') if self.role=='vocal' else None
        ref=eye_chart([-1.39,-.28,.453,.82,1.08,1.156,1.29,1.41,1.568])*np.array([14.78,15.263,14.32])
        self.fetch=np.linalg.pinv(np.column_stack([ref,np.ones(len(ref))]))
        self.center=ref.mean(0)
        self.ref=ref
        self.p=np.empty((len(o.data.vertices),3),'f')
        me.vertices.foreach_get('co',self.p.ravel())
        self.origin,self.R=self.basis()
        self.local=(self.p-self.origin)@np.linalg.inv(self.R)
    def part(self,name):
        mat=next(i for i,m in enumerate(self.mats) if name in m.name)
        return np.unique(self.idx[self.mat==mat])
    def basis(self):
        R=self.fetch@self.p[self.white[0]]
        return self.p[self.white].mean((0,1))-self.center@R[:3],R[:3]
    def eyelids(self,R):
        p=self.p
        for j,sign in enumerate([-1.,1.]):
            # Retain the animation's narrow eyelash roots on the lid.
            # Arc the tips up and out, opening the fan toward the temple.
            strands=self.lashes[j,35:].reshape(-1,3,3)
            q=p[strands].astype('d')
            t=np.linspace(0.,1.,len(strands))[:,None,None]
            scale=.7 if not self.female else 1.
            line=q.mean(2,keepdims=True)
            f=1.+scale*np.array([.27,.671,1.09])[None,:,None,None]
            axis=(line-line[:,:1])*(1.+scale*(.031+.41*t[:,None]))
            line=line[:,:1]+axis
            step=np.arange(len(strands))[:,None,None]
            wave=.51*np.sin(step*5.12+.39*j)+.142*np.cos(step*2.34)
            tip=(sign*(.135+1.003*t+.16*wave)*R[0]+.17*R[1]+(.498+1.15*t+.773*wave)*R[2])*scale
            line[:,2]+=tip
            line[:,1]+=.073*tip
            p[strands]=line+(q-q.mean(2,keepdims=True))*f
            liner=self.lashes[j,:35].reshape(7,5)
            q=p[liner].astype('d')
            p[liner]=q+(q-q.mean(1,keepdims=True))*.274
            q=p[self.catch[j]].astype('d')
            p[self.catch[j]]=q+(q-q.mean(0))*.39
            # Preserve the paths carried by the eye keys. Push the outer
            # tails closer to the skin and feather the inner ends.
            arc=self.brow[j]
            q=p[arc].astype('d')
            extent=np.array([.204,.528,.657,.831,.952,.758,.427,.144])[None,:,None,None]
            a=np.array([-.727,.091,.616])[:,None,None,None]
            p[arc]=q+extent*(a*R[2]-.216*R[1])+(q-q.mean(2,keepdims=True))*.25
        if self.enamel is not None:
            # Round the lowest corners of the incisors. Their roots stay
            # behind the moving lip and their neighbours remain in contact.
            which=self.enamel.reshape(6,5,10)
            teeth=p[which].astype('d')
            rad=teeth-teeth.mean(2,keepdims=True)
            teeth+=rad*np.array([-.121,-.019,.011,.003,0.])[None,:,None,None]
            hollow=np.array([.033,.187,.36,.097,.206,.38])[:,None,None]
            teeth[:,0]+=R[2]*hollow
            teeth[:,1]+=R[2]*hollow*.581
            teeth+=R[2]*.207
            p[which]=teeth
    def shed(self):
        self.group,self.groom=fringe(self)
    def fit(self):
        me=self.o.data
        from vowels import Resonance,inflect
        voice=Resonance(self) if self.role=='vocal' else None
        keys=[me.vertices]+[block.data for block in me.shape_keys.key_blocks]
        for j,key in enumerate(keys):
            key.foreach_get('co',self.p.ravel())
            origin,R=self.basis()
            self.eyelids(R)
            self.hair(origin,R)
            if voice:
                t=max(0.,j-1)*2.*np.pi/(len(keys)-2)
                inflect(self,R,t)
                voice.measure(self.p,origin,R,t)
            key.foreach_set('co',self.p.ravel())
        if voice:voice.add()
        self.o['Concert detail']='Individual lid contours and forehead detail • '+self.role
        me.update()
        print('Player portrait',self.o.name,flush=True)
    def hair(self,origin,R):
        self.p[self.group]=self.groom@R+origin


def fringe(parts):
    """Sweep a hand-selected portion of the existing 11-point guides over
    the front edge of the hairline, anchoring each end in the skull or the
    cut. Work in the local frame of the eyes. The crown stays editable.
    """
    me=parts.o.data
    if parts.role=='drums':
        return curled(parts)
    n=parts.o['Individual scalp locks']
    scalp=parts.part('Cuticle •')[:1680].reshape(20,84)
    locks=(np.arange(n*22)+scalp[-1,-1]+1).reshape(n,11,2)
    assert set(np.unique(parts.mat[np.isin(parts.idx,locks.ravel())]))==set(i for i,m in enumerate(parts.mats) if 'Groom •' in m.name)
    mesh=parts.local
    cap=mesh[scalp]
    rng=np.random.default_rng(int(parts.o['Performance seed'])+47216)
    centre=np.array([0.,-71.,9.])
    female=parts.female
    surface=BVHTree.FromPolygons(mesh[parts.start:parts.start+len(parts.h['caucasian-female-young'])].tolist(),parts.h['faces'][parts.h['regions']<4].tolist())
    def comb(a,v):
        x=np.mod(a,84.)
        y=np.clip(v,0,18.99)
        i=x.astype('i');j=y.astype('i')
        fx=(x-i)[...,None];fy=(y-j)[...,None]
        def row(j):return cap[j,i]*(1.-fx)+cap[j,(i+1)%84]*fx
        return row(j)*(1.-fy)+row(j+1)*fy
    def filled(points):
        result=np.empty_like(points)
        for ji,direction in enumerate(unit(points-centre).reshape(-1,3)):
            p,_,_,d=surface.ray_cast(centre,direction,213.)
            assert p is not None
            result.reshape(-1,3)[ji]=p
        return result
    # A side part and a few changing directions prevent a painted edge.
    near=mesh[locks[:,0,:]].mean(1)
    select=np.flatnonzero((near[:,1]>-14.)&(near[:,2]>9.)&(near[:,2]<68.))
    rng.shuffle(select)
    pick=select[:int(len(select)*.814)]
    guide=locks[pick]
    k=len(pick)
    clumps=max(42,k//4)
    bases=np.linspace(10.29,31.68,clumps)+rng.uniform(-.169,.176,clumps)
    ix=np.arange(k)%clumps
    def bundle(low,high):return rng.uniform(low,high,clumps)[ix,None]
    def rand(a,b):return rng.uniform(a,b,(k,1))
    az=bases[ix,None]+rand(-.221,.238)
    route=17.11 if female else 25.33
    part=np.tanh((az-route)/1.873)
    t=np.linspace(0.,1.,11)[None,:]
    shy=rand(.0,1.)<.205
    delta=(bundle(.541,1.394)+rand(-.189,.15))*part
    comb_len=bundle(3.29,8.1 if female else 6.81)+rand(-.628,1.11)
    # An occasional fine wisp trails sideways across the forehead.
    trail=rand(0.,1.)<.105
    a=az+delta*(1.-np.cos(np.pi*t))*np.where(trail,1.21,.58)
    a+=np.sin(np.pi*t)*(.521*delta+.143*np.sin(4.1*t+az*2.3)+rand(-.13,.167))
    advance=np.where(trail,comb_len*.449,comb_len)
    b=advance*t**1.225
    curve=comb(a,b)
    amount=bundle(.94,4.26)+rand(.531,2.871)+np.where(trail,2.126,0.)
    curve[:,:,2]-=(1.-sat(t*1.37))**1.553*amount
    curve[:,:,0]+=np.cos(az*.231+5.2*t)*(.387+rand(.1,.83))*(1.-t)
    ray=unit(curve-centre)
    # Sample the skin, which may be on the outside of the first rows.
    skin=filled(curve)
    above=np.einsum('ijk,ijk->ij',curve-skin,ray)
    crown=np.maximum(above,0.)
    arc=np.sin(t*np.pi)**.75*(bundle(.536,1.441)+rand(.096,.547))
    lift=crown+.237+arc+shy*(np.sin(t*np.pi)**.8*rand(.793,2.31))
    lift[:,0]=-.333
    lift[:,-1]=np.maximum(crown[:,-1]-.847,-.314)
    path=skin+ray*lift[...,None]
    # Elliptic ribbons use physical thickness and never collapse at the tip.
    widths=rand(.103,.236)*(.121+.891*np.sin((.052+.938*t)*np.pi)**.676)
    offset=unit(np.cross(ray,np.gradient(path,axis=1)))*widths[...,None]
    points=np.stack([path-offset,path+offset],axis=2)
    print('Recombed',parts.role,k,round(float(np.max(np.linalg.norm(np.diff(path,axis=1),axis=-1))),3),flush=True)
    assert k>=70
    from sweep import sweep
    return sweep(parts,scalp,locks,guide,points)


def curled(parts):
    """Split the existing curl paths into fine irregular fibres. Generate
    them from the original animation on each evaluation. No particle cache.
    """
    o=parts.o;nt=o.modifiers['Finish / soften locks'].node_group
    def node(kind,x,y,label):
        n=nt.nodes.new(kind);n.location=(x,y);n.label=label
        return n
    def link(a,i,b,j):nt.links.new(a.outputs[i],b.inputs[j])
    base=next(n for n in nt.nodes if n.bl_idname=='GeometryNodeSetSplineResolution')
    mesh=next(n for n in nt.nodes if n.bl_idname=='GeometryNodeCurveToMesh')
    pull=next(n for n in nt.nodes if n.bl_idname=='FunctionNodeRandomValue')
    pull.inputs['Min'].default_value=.00128
    pull.inputs['Max'].default_value=.00467
    turn=next(n for n in nt.nodes if n.bl_idname=='ShaderNodeMath' and n.operation=='MULTIPLY' and abs(n.inputs[1].default_value-.0031)<.0001)
    turn.inputs[1].default_value=.0055
    base.inputs['Resolution'].default_value=4
    bundle=node('GeometryNodeDuplicateElements',1059,-971,'Split the curl')
    bundle.domain='SPLINE';bundle.inputs['Amount'].default_value=3
    link(base,0,bundle,'Geometry')
    dots=node('GeometryNodeResampleCurve',1274,-984,'Per fibre')
    dots.inputs['Mode'].default_value='Count';dots.inputs['Count'].default_value=19;link(bundle,0,dots,0)
    off=node('FunctionNodeRandomValue',1269,-1237,'Kinks')
    off.data_type='FLOAT_VECTOR'
    off.inputs['Min'].default_value=(-.00127,-.00129,-.00147)
    off.inputs['Max'].default_value=(.00127,.00129,.00147)
    off.inputs['Seed'].default_value=492
    bend=node('GeometryNodeSetPosition',1499,-944,'Texture and flyaways')
    link(dots,0,bend,0);link(off,'Value',bend,'Offset')
    profile=node('GeometryNodeCurvePrimitiveLine',1506,-1219,'Ribbon')
    profile.inputs['Start'].default_value=(-.000162,0.,0.)
    profile.inputs['End'].default_value=(.000162,0.,0.)
    link(bend,0,mesh,0);link(profile,0,mesh,'Profile Curve')
    mesh.location=(1721,-943)
    out=next(n for n in nt.nodes if n.bl_idname=='GeometryNodeSetMaterial')
    out.location=(1959,-898)
    join=next(n for n in nt.nodes if n.bl_idname=='GeometryNodeJoinGeometry')
    join.location.x=2191
    next(n for n in nt.nodes if n.bl_idname=='NodeGroupOutput').location.x=2414
    # Temper the sheen on the dense centre of each curl.
    for mat in parts.mats:
        if ' / Brushed hair' in mat.name or 'Portrait • Tips' in mat.name:
            bs=mat.node_tree.nodes.get('Principled BSDF')
            bs.inputs['Sheen Weight'].default_value=.049
            bs.inputs['Specular IOR Level'].default_value=.126
            for n in mat.node_tree.nodes:
                if n.type=='BUMP':
                    n.inputs['Strength'].default_value=.742
                    n.inputs['Distance'].default_value=.00274
    curls=np.arange(o['Comb start'],len(parts.p)).reshape(746,56)
    core=curls[:,:35].reshape(746,7,5)
    v=parts.local[core];line=v.mean(2,keepdims=True)
    rng=np.random.default_rng(4732)
    amount=rng.uniform(.627,.949,(746,1,1,1))
    amount=1.+(amount-1.)*np.array([.26,.86,1.,1.,1.,.86,.17])[None,:,None,None]
    scale=amount*rng.uniform(.895,1.13,(746,7,5,1))
    return core.ravel(),(line+(v-line)*scale).reshape(-1,3)


def finish(s):
    h=dict(np.load(Path(__file__).resolve().parents[1]/'assets'/'Heads.npz'))
    for o in list(s.objects):
        if o.type!='MESH' or not o.name.startswith('Live ') or not o.get('Footlights') or o.get('Concert detail'):continue
        part=Features(o,h)
        complexion(o,part.mats[part.skin],h,part.start)
        part.shed()
        part.fit()
    from binding import join
    join(s)
    import soundboard
    soundboard.play(s)
    import welt,kitroom
    welt.tailor(s)
    kitroom.setup(s)
    s.frame_set(s.frame_current)
