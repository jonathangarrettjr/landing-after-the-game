"""Camera-distance tailoring. Joint detail remains separate from animation.
Hand surfaces follow the rig and can be switched off in the modifier stack.
All masks live on the material or on the mesh, without driver expressions.
"""
import bpy,math,numpy as np
from pathlib import Path
from footlights import one,tooth
from fingerboard import ease
root=Path(__file__).resolve().parents[1]
TAG='Hands / performance'

def tag(me):
    a=np.empty(len(me.vertices),'f')
    me.attributes[TAG].data.foreach_get('value',a)
    return a

def anchors(o,ev):
    """Correspondence from unmodified landmarks to evaluated pose after
    splitting out the hands. The rest of the body keeps its original order.
    """
    full=tag(ev.data)
    org=tag(o.data)
    null=np.flatnonzero(org==0.)
    valid=np.flatnonzero(full==0.)
    assert len(null)<=len(valid) and np.count_nonzero(full)>np.count_nonzero(org)
    lookup=np.zeros(len(org),np.int32)
    lookup[null]=valid[:len(null)]
    return lookup,full

def refine(o,zone,k):
    # Skin geometry includes nail beds. Tactile detail follows every
    # performance key without touching props, jewellery or buttons.
    me=o.data
    with np.load(root/'assets'/'portraits'/'knuckles.npz') as h:
        pts=h[k+'rest'][372:]*1000
        joints=h[k+'joints']*1000
        fw=h[k+'bind'][:,:60].reshape(-1,5,3,4)[:,:,:,2:].sum(3)
    x,y,z=pts.T
    fingers=np.clip(fw.sum((1,2)),0.,1.)
    dorsal=ease((.6-y)/9.6)
    palm=ease((y-1.3)/9.6)
    start=ease((z+7.2)/26.)
    stop=ease((124.-z)/44.)
    # Fair the outline where wrist and thenar meet. Leave the contact
    # points at the tips and the grip under the thumb in place.
    fair=(.21+.66*(1.-fingers))*start*stop
    fair+=.19*ease((24.-abs(z))/22.)
    fair=np.clip(fair,0.,1.)
    c=np.ones((len(x),3),float)
    relief=np.zeros(len(x))
    for j in range(1,5):
        # Side creases at proximal and distal joints. Use rest locations
        # for reference so they turn with the knuckles while playing.
        chain=joints[j]
        for joint in (1,2):
            axis=chain[joint+1]-chain[joint-1]
            axis/=np.linalg.norm(axis)
            delta=pts-chain[joint]
            along=delta@axis
            red=fw[:,j].sum(1)*np.exp(-(along/6.2)**2)
            line=np.exp(-((along+.49+.58*np.sin(.21*x))/1.7)**2)+.42*np.exp(-((along-3.3)/1.58)**2)
            coverage=fw[:,j].sum(1)*line
            c-=coverage[:,None]*np.array([.18,.214,.207])
            c+=red[:,None]*np.array([.041,-.082,-.052])
            relief+=np.maximum(0.,red-.45*coverage)*.42
        h=joints[j,0]
        a=np.clip(z/h[2],0.,1.)
        center=h[0]*(.285+.715*a)-1.74*np.sin(.036*z)
        height=np.exp(-((x-center)/(2.97+2.13*a))**2)
        ridge=dorsal*np.exp(-((z-57.)/55.)**4)*height
        knuckle=np.exp(-((x-h[0])/11.)**2-((z-h[2])/12.7)**2)*ease((h[1]+1.8-y)/9.)
        relief+=ridge*.895+knuckle*1.04
        c+=(ridge+.27*knuckle)[:,None]*np.array([.12,.101,.081])
        c-=np.exp(-((x-center+5.)/3.2)**2)[:,None]*(dorsal*start*stop)[:,None]*np.array([.123,.136,.141])
    # Soft blue through dorsal skin. Warmer pads over the bent joints.
    vein1=x-3.2-z*.163-1.7*np.sin(.138*z)
    vein2=x+4.+z*.136+2.17*np.cos(.094*z)
    vein=np.exp(-(vein1/2.4)**2)+np.exp(-(vein2/2.67)**2)
    vein*=dorsal*start*stop
    relief+=vein*.395
    c-=vein[:,None]*np.array([.262,.101,.035])
    crease=(np.exp(-((z-61.3+x*.279-.003*x*x)/2.63)**2)+.78*np.exp(-((z-31.-x*.56)/2.71)**2))*palm
    c-=crease[:,None]*np.array([.127,.189,.16])
    digits=fw[:,:,2].sum(1)
    c-=digits[:,None]*np.array([.031,.137,.1])
    n=len(me.vertices)
    tint=me.color_attributes['Stage portrait'];ink=np.empty((n,4),'f')
    tint.data.foreach_get('color',ink.ravel())
    attr=me.attributes.new(name=TAG,type='FLOAT',domain='POINT')
    tags=np.zeros(n,'f')
    mask=o.vertex_groups.new(name='Detail | Tendons')
    soft=o.vertex_groups.new(name='Detail | Thenar')
    for side,sign in [('L',1.),('R',-1.)]:
        part=np.flatnonzero(zone=='Fingers.'+side)[:len(x)]
        arm=np.flatnonzero(zone=='Arm.'+side)[-372:]
        assert part[0]-arm[0]==372 and len(part)==1649
        tags[arm]=sign;tags[part]=sign*2.
        ink[part,:3]*=np.clip(c,.53,1.19)
        values=np.round(np.minimum(1.,relief/1.35),2)
        for value in np.unique(values):
            if value>.01:mask.add(part[values==value].tolist(),float(value),'REPLACE')
        values=np.round(fair,2)
        for value in np.unique(values):
            if value>.01:soft.add(part[values==value].tolist(),float(value),'REPLACE')
    attr.data.foreach_set('value',tags)
    me.color_attributes["Stage portrait"].data.foreach_set('color',ink.ravel())
    # Mould the underlying skin before adding surface detail. First
    # finish the hands, keeping the rest of the geometry stable in memory.
    mod=o.modifiers.new('Finish / palm to wrist','SMOOTH')
    mod.vertex_group=soft.name;mod.factor=.635;mod.iterations=4
    mod=o.modifiers.new('Finish / extensor tendons','DISPLACE')
    mod.vertex_group=mask.name;mod.mid_level=0.
    mod.strength=.00231 if k=='m' else .00161;mod.direction='NORMAL'
    nt=bpy.data.node_groups.new('Playing hands / '+o['Role'],'GeometryNodeTree')
    nt.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    nt.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def add(name,x,y):
        q=nt.nodes.new(name);q.location=(x,y);return q
    def wire(a,i,b,j):nt.links.new(a.outputs[i],b.inputs[j])
    before=add('NodeGroupInput',-657,206)
    after=add('NodeGroupOutput',453,185)
    t=add('GeometryNodeInputNamedAttribute',-867,-51)
    t.data_type='FLOAT';t.inputs['Name'].default_value=TAG
    val=add('ShaderNodeMath',-649,-43);val.operation='ABSOLUTE'
    wire(t,'Attribute',val,0)
    mask=add('FunctionNodeCompare',-457,-11)
    mask.data_type='FLOAT';mask.operation='GREATER_THAN';mask.inputs['B'].default_value=.51
    wire(val,0,mask,'A')
    cut=add('GeometryNodeSeparateGeometry',-277,212);cut.domain='POINT'
    wire(before,'Geometry',cut,'Geometry');wire(mask,0,cut,'Selection')
    sub=add('GeometryNodeSubdivisionSurface',-46,-27)
    sub.inputs['Level'].default_value=1
    sub.inputs['Edge Crease'].default_value=.036
    wire(cut,'Selection',sub,0)
    join=add('GeometryNodeJoinGeometry',215,193)
    wire(sub,0,join,0);wire(cut,'Inverted',join,0)
    wire(join,0,after,'Geometry')
    mod=o.modifiers.new('Finish / playing hands','NODES')
    mod.node_group=nt
    o['Hand contour']='Live detail after deformation • L positive / R negative'

def patterns(me,zone):
    small=zone=='Layers'
    # Find the two insert panels and two lapels by their seam counts.
    # Both inscriptions are sewn to the same front as the undershirt.
    import bmesh
    bm=bmesh.new();bm.from_mesh(me)
    groups={};blocks={}
    for v in bm.verts:
        if v.tag or not small[v.index]:continue
        st=[v];v.tag=True;ps=[]
        while st:
            q=st.pop();ps.append(q.index)
            for e in q.link_edges:
                y=e.other_vert(q)
                if not y.tag:y.tag=True;st.append(y)
        if len(ps) not in (24,10,203,8):continue
        blocks[min(ps)]=len(ps)
    bm.free()
    first=[j for j,n in blocks.items() if n==203]
    panel=[j for j,n in blocks.items() if n==24 and blocks.get(j+24)==24 and blocks.get(j+48)==10]
    assert len(first)==1 and len(panel)==2,(first,panel)
    return first[0],np.array(sorted(panel))

def material_detail(o,bias):
    me=o.data
    # Coarse ribbing and a soft nap on the base layer.
    for i,slot in enumerate(me.materials):
        if slot.name.startswith('Fans • 21202A') and o['Role']=='guitar':
            m,bs=one(o,i);tooth(m,'jacket')
            bs.inputs['Base Color'].default_value=(.013,.014,.022,1)
            bs.inputs['Sheen Weight'].default_value=.06
            bs.inputs['Roughness'].default_value=.72
            bs.inputs['Specular IOR Level'].default_value=.166
        if slot.name.startswith('Fans • 5A1222') and o['Role']=='vocal':
            m,bs=one(o,i);tooth(m,'jacket')
            bs.inputs['Roughness'].default_value=.554
            bs.inputs['Specular IOR Level'].default_value=.188
        if slot.name.startswith('Live Portrait • '):
            m,bs=one(o,i)
            old=bs.inputs['Base Color']
            bs.inputs['Subsurface Weight'].default_value=.096
            bs.inputs['Roughness'].default_value=.561
            bs.inputs['Specular IOR Level'].default_value=.234
            bs.inputs['Emission Strength'].default_value=0.
            nt=m.node_tree
            a=nt.nodes.new('ShaderNodeMixRGB');a.blend_type='MULTIPLY';a.location=(-591,467)
            a.inputs[0].default_value=1.
            if old.is_linked:nt.links.new(old.links[0].from_socket,a.inputs[1])
            else:a.inputs[1].default_value=old.default_value
            a.inputs[2].default_value=bias
            nt.links.new(a.outputs[0],old);tooth(m,'arm')

def pressure(coords,instant):
    x,y,z=coords.T
    instant=instant*2.+1.
    amp=ease((instant-55.)/16.)*ease((94.-instant)/16.)
    return .047*amp*ease(x/.051)*ease((y-.192)/.091)*ease((1.524-z)/.071)

def sew(o,zone):
    me=o.data
    role=o['Role']
    jacket=role in ('guitar','vocal')
    if jacket:first,panels=patterns(me,zone)
    loops=np.empty(len(me.polygons),'i');me.polygons.foreach_get('loop_total',loops)
    ends=[q for i in np.flatnonzero(loops>9) if (q:=me.polygons[int(i)]) and zone[q.vertices[0]]=='Coat']
    assert len(ends)==3
    stop=max(ends[-1].vertices)+1
    N=len(ends[-1].vertices)
    half=stop-1-max(ends[-2].vertices)
    nr=half//N
    assert nr in (25,8),(o.name,N,nr)
    # Sleeve rows run from the cap to the last cuff. Let the surplus
    # fabric gather in a fan on the inside of the bend.
    arm=np.arange(stop-2*half,stop).reshape(2,nr,N)
    j=np.arange(nr)[None,:,None]
    phi=np.arange(N)[None,None,:]*(2.*math.pi/N)
    phi=phi+np.array([.15,2.33])[:,None,None]
    sal=np.sin;co=np.cos
    if nr==25:
        f=ease((j-1.)/3.)*ease((18.-j)/2.34)
        pinch=sal(2.016*j+1.604*sal(2.*phi-.35*j)+.572*co(3.*phi+.53*j))
        pleat=sal(6.*phi+1.78*sal(j*.45)+j*.196)
        cross=np.exp(-((j-10.8)/4.7)**2)
        base=f*((.036+.032*cross)*pinch+.019*pleat+.022*co(4*phi-1.16*j))
        cap=.029*sal(3.*phi-.29*j)*np.exp(-((j-3.12)/1.87)**2)
        base+=cap
        base+=.084*np.exp(-((j-16.99)/.77)**2)*(.8+.2*co(4*phi))
        base-=.037*np.exp(-((j-15.84)/.57)**2)*(.81+.19*co(2*phi))
        # Room for the polished studs by the cuffs.
        fade=ease((j-15.)/2.)*ease((19.-j)/2.)*np.exp(-((np.cos(np.arange(N)*2.*math.pi/N)-1.)/.29)**2)
        base*=1.-fade
    else:
        base=ease(j/3.)*ease((7.-j)/2.)*(.037*sal(5*phi-.81*j)+.041*co(3.*phi+.78*j))
    n=len(me.vertices)
    ink=np.empty((n,4),'f');me.color_attributes['Stage portrait'].data.foreach_get('color',ink.ravel())
    dye=np.minimum(1.09,.925+base*1.83-.142*np.exp(-((j-.9)/.58)**2))
    if nr==25:dye-=.15*np.exp(-((j-18.71)/.81)**2)
    # Shade the neck using the same canonical coordinates as the
    # portrait. The jaw stays in the unmodified soft tissue silhouette.
    start=int(np.flatnonzero(zone=='Face')[0])
    with np.load(root/'assets'/'Heads.npz') as hdr:p=hdr['caucasian-female-young']
    x,y,z=p.T
    x=np.abs(x)
    edge=ease((-z-23.)/21.)*ease((z+104.)/14.)*ease((53.-y)/24.)
    side=ease((y+9.)/31.)
    cord=(x-25.9-.38*(z+58.))
    soft=np.exp(-((cord+7.)/8.45)**2)
    tendo=np.exp(-(cord/7.6)**2)
    hollow=np.exp(-(x/14.4)**2-((z+39.)/9.47)**2)
    ink[start:start+len(x),:3]*=1.-edge[:,None]*np.array([.206,.281,.308])
    ink[start:start+len(x),:3]*=(1.+edge*side*(.134*tendo-.141*soft-.197*hollow))[:,None]
    # Falloff to the inset neckline, avoiding a second ring of highlights.
    skin=next(i for i,m in enumerate(me.materials) if 'Dermis ' in m.name)
    lo=np.unique([v for f in me.polygons if f.material_index==skin for v in f.vertices if v>=start+len(x)])
    if len(lo):ink[lo,:3]*=np.array([.803,.727,.706])
    ink[arm,:3]=dye[:,:,:,None]
    me.color_attributes['Stage portrait'].data.foreach_set('color',ink.ravel())
    # The same stitch pigmentation can follow the actual posed creases.
    for mat in me.materials:
        if ' / Knit • ' not in mat.name or not mat.name.startswith('Concert'):continue
        nt=mat.node_tree
        bs=nt.nodes.get('Principled BSDF')
        col=bs.inputs['Base Color']
        if not col.is_linked:continue
        at=nt.nodes.new('ShaderNodeVertexColor');at.layer_name='Stage portrait'
        at.location=(-442,867)
        mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1.
        mix.location=(-203,891);mix.label='Seams and gathered twill'
        nt.links.new(col.links[0].from_socket,mix.inputs[1])
        nt.links.new(at.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],col)
        bs.inputs['Sheen Weight'].default_value=.101
        bs.inputs['Sheen Roughness'].default_value=.543
    # Work with the current local cloth in each key. The armature continues
    # to deform each fold through the same shoulder, elbow and wrist.
    pts=np.empty((n,3),'f')
    for instant,block in enumerate([me.vertices]+[k.data for k in me.shape_keys.key_blocks],start=-1):
        block.foreach_get('co',pts.ravel())
        r=pts[arm];cen=r.mean(2,keepdims=True);rad=r-cen
        val=base
        if nr==25:
            inner=cen[:,6]+cen[:,15]-2.*cen[:,11]
            inner*=1./np.maximum(.00001,np.linalg.norm(inner,axis=2))[:,:,None]
            along=np.sum(inner[:,None,:,:]*rad,axis=-1)
            val=base*(1.+.348*cross*ease((along+.023)/.059))
        gathered=rad*(1.+val[:,:,:,None])
        # A soft transverse fold, easing out at the edge of the cuff.
        ringavg=.5*(np.roll(gathered,1,2)+np.roll(gathered,-1,2))
        smoothing=(.24+.213*np.exp(-((j-10.)/5.66)**2))*ease((nr-j-2.)/3.)
        pts[arm]=cen+gathered+(ringavg-gathered)*smoothing[:,:,:,None]
        if jacket:
            # Miter the upper piping across the lapel, bury the lower end
            # of the collar and join the neckline to the button placket.
            l,r=panels.tolist()
            neck=pts[first:first+203].reshape(7,29,3)
            e=np.linspace(0.,1.,15)[:,None]
            left,right=pts[l+23],pts[r+23]
            side=right-left;side/=np.linalg.norm(side)
            front=np.cross([0.,0.,1.],side)
            ct=pts[l+22]
            for a in [l,r]:
                tshirt=pts[a:a+24].reshape(12,2,3)
                flap=pts[a+48:a+58].reshape(5,2,3)
                # Register the shirt hem just behind the piping. The
                # broad triangle at the bust otherwise crosses the velvet.
                tshirt[8:11,1]=flap[:3,0]-front*.00162
                tshirt[8:11,0,2]=flap[:3,0,2]
                tshirt[11,1]=flap[2,0]*.37+flap[3,0]*.63-front*.00134
                tshirt[11,0,2]=tshirt[11,1,2]
            mid=(pts[l:l+24:2]+pts[r:r+24:2])*.5
            pts[l:l+24:2]=pts[r:r+24:2]=mid
            ct=mid[-1]
            newseam=np.vstack([left*(1.-e)+ct*e,ct*(1.-e[1:])+right*e[1:]])
            gap=newseam-neck[0]
            neck+=gap[None,:,:]*np.array([1.,.76,.44,.24,.126,.045,0.])[:,None,None]
            for a in [l,r]:
                stripe=pts[a+24:a+48].reshape(12,2,3)
                flap=pts[a+48:a+58].reshape(5,2,3)
                # Carry the piping along the fold with a slight return.
                width=stripe[8:,1]-stripe[8:,0]
                seam=flap[:4,0]+front*.00253
                stripe[8:]=seam[:,None,:]+np.stack([width*.087,width*.796],axis=1)
                collar=pts[a+58:a+66].reshape(4,2,3)
                collar[0]+=front*.0036
                collar[1]+=front*.00248
                # Double the outer turn over the shoulder to intercept light.
                flap[3,1]-=front*.00392
            # Draw a center seam to the shirt and ensure the two hems
            # meet just under the narrow ribbed collar.
            for a in [l,r]:
                tshirt=pts[a:a+24].reshape(12,2,3)
                tshirt[:11,0]+=front*.00116
        if role=='vocal':
            # The right cuff passes under a front lock as the microphone
            # crosses at the end of the phrase. The lock yields, and
            # springs back when the elbow opens out.
            if 27<instant<47:
                press=pressure(pts[o['Comb start']:],instant)
                pts[o['Comb start']:,1]-=press
        block.foreach_set('co',pts.ravel())
    o['Sleeve pattern']='Per-key tension folds and fitted hem • '+str(nr)+' loops'

def ease_strands(ob):
    mod=ob.modifiers.get('Finish / soften locks')
    if not mod:return
    tree=mod.node_group
    old=next(n for n in tree.nodes if n.bl_idname=='GeometryNodeSubdivisionSurface')
    source=old.inputs[0].links[0].from_socket
    dest=old.outputs[0].links[0].to_socket
    tree.nodes.remove(old)
    def node(key,x,y):
        n=tree.nodes.new(key);n.location=x,y
        return n
    sub=node('GeometryNodeSubdivideMesh',-133,11)
    sub.inputs['Level'].default_value=1
    tree.links.new(source,sub.inputs[0])
    pos=node('GeometryNodeInputPosition',-448,-312)
    blur=node('GeometryNodeBlurAttribute',-221,-213)
    blur.data_type='FLOAT_VECTOR'
    blur.inputs['Iterations'].default_value=1
    blur.inputs['Weight'].default_value=.517
    tree.links.new(pos.outputs[0],blur.inputs['Value'])
    place=node('GeometryNodeSetPosition',77,43)
    tree.links.new(sub.outputs[0],place.inputs[0])
    tree.links.new(blur.outputs['Value'],place.inputs['Position'])
    prior=next(link for link in list(dest.links) if link.from_node.bl_idname=='GeometryNodeSeparateGeometry')
    body=prior.from_socket
    tree.links.remove(prior)
    tree.links.new(place.outputs[0],dest)
    tree.links.new(body,dest)

def cut(s):
    for o in s.objects:
        if o.type!='MESH' or not o.name.startswith('Live ') or not o.get('Footlights') or o.get('Hand contour'):continue
        me=o.data;role=o['Role']
        g={v.index:v.name[9:] for v in o.vertex_groups if v.name.startswith('Select | ')}
        zone=np.array([next((g[j.group] for j in v.groups if j.group in g),'') for v in me.vertices])
        female=role in ('vocal','bass')
        material_detail(o,(.717,.622,.568,1.) if role=='guitar' else (.841,.776,.762,1.))
        ease_strands(o)
        sew(o,zone)
        refine(o,zone,'f' if female else 'm')
        me.update()
        print('Tailored',o.name,flush=True)
    s.frame_set(s.frame_current)
