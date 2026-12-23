"""Cloth relief follows the seams instead of sliding in world coordinates.
Two editable profiles meet on the compressed side of the jacket. The third
channel of the point attribute is length along the arm, in half-arm units.
"""
import bpy,numpy as np
from sidefit import regions,section,knots

ATTR='Sleeve grain'
def relief():
    nt=bpy.data.node_groups.new('Costume  |  Folding a sleeve','ShaderNodeTree')
    def socket(name,kind,direction):return nt.interface.new_socket(name=name,in_out=direction,socket_type='NodeSocket'+kind)
    socket('Grain','Vector','INPUT')
    socket('Relief','Float','OUTPUT')
    socket('Tint','Float','OUTPUT')
    def node(kind,x,y,label):
        q=nt.nodes.new('ShaderNode'+kind if kind[0]!='!' else 'NodeGroup'+kind[1:])
        q.location=(x,y);q.label=label
        return q
    def wire(a,b):
        if hasattr(a,'node'):nt.links.new(a,b)
        else:b.default_value=a
    def mul(x,y,a,b,label=''):
        z=node('Math',x,y,label);z.operation='MULTIPLY';wire(a,z.inputs[0]);wire(b,z.inputs[1]);return z.outputs[0]
    def add(x,y,a,b,label=''):
        z=node('Math',x,y,label);z.operation='ADD';wire(a,z.inputs[0]);wire(b,z.inputs[1]);return z.outputs[0]
    src=node('!Input',-1590,123,'')
    dst=node('!Output',874,93,'')
    def grain(vec,x,y,label):
        v=node('VectorMath',x,y,label);v.operation='DOT_PRODUCT'
        wire(src.outputs['Grain'],v.inputs[0]);wire(vec,v.inputs[1])
        return v.outputs['Value']
    def shape(y,coord,label,pts):
        c=node('FloatCurve',-672,y,label)
        c.width=313
        c.mapping.initialize()
        c.mapping.extend='HORIZONTAL'
        m=c.mapping.curves[0].points
        m[0].location=(0.,.5);m[-1].location=(1.,.5)
        for a,b in pts:m.new(a*.5,.5+b*.49)
        for a in m:a.handle_type='AUTO_CLAMPED'
        c.mapping.update()
        wire(coord,c.inputs['Value'])
        return c.outputs[0]
    q=node('TexNoise',-1275,-245,'Broken grain');q.noise_dimensions='3D'
    wire(src.outputs['Grain'],q.inputs['Vector']);wire(2.92,q.inputs['Scale']);wire(2.04,q.inputs['Detail'])
    wiggle=add(-914,-284,mul(-1081,-232,q.outputs['Fac'],.0445),-.02225)
    a=grain((-.055,.065,1.),-1298,643,'Shape A')
    b=grain((.076,-.043,1.),-1275,219,'Shape B')
    p=shape(568,add(-862,525,a,wiggle),'From the sleeve head',[
        (.198,0),(.267,.07),(.371,.18),(.408,-.17),(.477,.09),(.604,.09),(.711,-.18),(.752,-.49),(.798,.53),(.878,.11),(.934,-.37),(.956,-1.),(1.012,.81),(1.074,-.28),(1.126,.46),(1.181,.09),(1.25,-.33),(1.332,.21),(1.438,0),(1.605,0)])
    r=shape(-46,add(-865,68,b,wiggle),'Return from the cuff',[
        (.185,0),(.32,-.07),(.382,.15),(.404,-.19),(.553,.05),(.684,.197),(.741,-.15),(.833,.113),(.893,-.673),(.928,.44),(1.025,.06),(1.132,-.25),(1.212,.39),(1.26,-.46),(1.308,.376),(1.421,.04),(1.49,-.24),(1.534,.305),(1.603,0),(1.71,0)])
    theta=grain((.187,-.297,0),-1273,-702,'Round the arm')
    angle=add(-829,-700,theta,.583)
    w=add(-307,106,p,-.5)
    v=add(-305,-92,r,-.5)
    h=add(99,136,mul(-87,181,w,angle),mul(-87,-95,v,add(-308,-388,mul(-519,-442,angle,-.78),1.)))
    wire(h,dst.inputs['Relief'])
    wire(add(574,-162,mul(364,-98,h,.822,'Depth of dye'),1.),dst.inputs['Tint'])
    return nt

def tailor(o,group):
    m=o.data
    body=regions(o)
    _,sl=section(m,body=='Coat')
    assert sl.shape==(2,25,24)
    t=np.r_[knots(22,True)[:-1],1.766,1.78,1.817,1.827]
    arr=np.zeros((len(body),3),'f')
    for i,rows in enumerate(sl):
        theta=np.arange(24)*np.pi/12.
        theta=theta[None,:]*(1.-2.*i)+i*2.38+{'vocal':1.813,'keys':-.27,'guitar':.39}[o['Role']]
        theta=theta+.488*(t[:,None]-1.)
        arr[rows,0]=np.cos(theta)
        arr[rows,1]=np.sin(theta)
        arr[rows,2]=.5*t[:,None]
    ch=m.attributes.new(name=ATTR,type='FLOAT_VECTOR',domain='POINT')
    ch.data.foreach_set('vector',arr.ravel())
    tri=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get('vertices',tri.ravel())
    ma=np.empty(len(tri),'i');m.loop_triangles.foreach_get('material_index',ma)
    active=np.isin(tri,sl[:,6:12]).all(1)
    mat=m.materials[np.bincount(ma[active]).argmax()]
    assert mat.name.startswith("Concert / ") and "Knit" in mat.name
    nt=mat.node_tree
    bs=nt.nodes.get('Principled BSDF')
    def node(kind,name,x,y):
        q=nt.nodes.new('ShaderNode'+kind)
        q.label=name
        q.location=(bs.location.x+x,bs.location.y+y)
        return q
    def wire(a,b):nt.links.new(a,b)
    attr=node('Attribute','Two diagonal folds',-1125,-1675);attr.attribute_name=ATTR
    c=node('Group','Cloth under tension',-895,-1691);c.node_tree=group
    wire(attr.outputs['Vector'],c.inputs[0])
    bump=node('Bump','Ease',-290,-1683)
    bump.inputs['Distance'].default_value=.0088
    bump.inputs['Strength'].default_value=.76
    wire(c.outputs['Relief'],bump.inputs['Height'])
    u,v=bs.inputs['Normal'],bs.inputs['Base Color']
    wire(u.links[0].from_socket,bump.inputs['Normal']);wire(bump.outputs['Normal'],u)
    fade=node('MixRGB','Velvet nap',-538,-1681)
    fade.blend_type='MULTIPLY';fade.inputs[0].default_value=1.
    wire(v.links[0].from_socket,fade.inputs[1]);wire(c.outputs['Tint'],fade.inputs[2]);wire(fade.outputs[0],v)
    bs.inputs['Roughness'].default_value=.531
    m.update()
def finish(scene):
    group=None
    for o in scene.objects:
        if o.get('Role') in ('vocal','guitar','keys') and o.get('Fastenings') and not o.data.attributes.get(ATTR):
            if not group:group=relief()
            tailor(o,group)
        if o.get('Role') in ('vocal','guitar') and o.get('Fastenings'):
            ease_front(o)
    for mat in bpy.data.materials:
        if mat.name=='Concert / oral cavity / vocal':
            bs=mat.node_tree.nodes.get("Principled BSDF")
            bs.inputs['Emission Color'].default_value=(.065,.009,.013,1.)
            bs.inputs['Emission Strength'].default_value=.132
        if mat.name=='Concert | vowel':
            bs=mat.node_tree.nodes.get("Principled BSDF")
            bs.inputs['Emission Strength'].default_value=.202

def ease_front(o):
    """Fit the two shirt panels to the animated coat, retaining the fold.

    The camera catches the center insert at a grazing angle when the
    singer bends. Fit the outer trim and center seam in every shape,
    including the guitarist's more subtle variation under the strap.
    """
    if o.get('Shirt facings'):return
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    from buttons import Jacket
    from suede import patterns
    from drape import coordinates
    m=o.data
    zone=regions(o)
    torso,_=section(m,zone=='Coat')
    _,sides=patterns(m,zone)
    tri=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get('vertices',tri.ravel())
    idx=np.searchsorted(torso,tri[np.isin(tri,torso).all(1)]).tolist()
    coat=Jacket(o)
    coat.links=[e for e in coat.links if e[-1]=='Shirt']
    assert len(coat.links)==(6 if o['Role']=='guitar' else 0)
    forward=Vector((.0,.083,.0))
    def project(tree,v,space):
        pt,_,_,d=tree.ray_cast(Vector(v)+forward,(.0,-1.,.0),.18)
        assert pt is not None
        return float(pt.y)+space*.001
    for key in [m.vertices]+[b.data for b in m.shape_keys.key_blocks]:
        p=coordinates(key)
        tree=BVHTree.FromPolygons(p[torso].tolist(),idx,all_triangles=True)
        for i,h in enumerate((13.3,14.8,13.9,13.1,12.9,13.8),1):
            a,b=sides+2*i
            y=project(tree,p[a],h)
            p[[a,b],1]=y
            for j in (a,b):
                side=p[j+1]
                side[1]=project(tree,side,8.+.63*(h-13.))
                seam,edge=p[j+24:j+26]
                seam[:]=side
                seam[1]+=.00127
                edge[1]=project(tree,edge,-1.0)
        if coat.links:coat.place(p)
        key.foreach_set('co',p.ravel())
    m.update()
    o['Shirt facings']='Center seam • eased on the turn'

