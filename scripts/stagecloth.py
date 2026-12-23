"""Tailoring for the three close stage cameras. Coordinates travel with
the cloth. The side seams and lines of thread are made by a shader group
with a measured stitch length so they remain coherent across poses.
"""
import math,bpy,numpy as np
from sidefit import regions,section
from suede import patterns

TAG='Seam in millimetres'
def machine():
    nt=bpy.data.node_groups.new('Costume  |  Double needle','ShaderNodeTree')
    def socket(name,ty,direction):
        return nt.interface.new_socket(name=name,in_out=direction,socket_type='NodeSocket'+ty)
    socket('Seam','Vector','INPUT')
    interval=socket('Stitch length mm','Float','INPUT')
    interval.default_value=4.2
    interval.min_value=.75;interval.max_value=13.
    socket('Dye','Float','OUTPUT')
    socket('Profile','Float','OUTPUT')
    def node(type,x,y,label=''):
        n=nt.nodes.new(type)
        n.location=(x,y);n.label=label
        return n
    def wire(v,port):
        if hasattr(v,'node'):nt.links.new(v,port)
        else:port.default_value=v
    def calc(what,x,y,a,b=0.,label=''):
        v=node('ShaderNodeMath',x,y,label)
        v.operation=what
        wire(a,v.inputs[0]);wire(b,v.inputs[1])
        return v.outputs[0]
    src=node('NodeGroupInput',-1488,118)
    dst=node('NodeGroupOutput',832,84)
    split=node('ShaderNodeSeparateXYZ',-1307,145,'Width / length / weight')
    wire(src.outputs[0],split.inputs[0])
    across,along,weight=split.outputs[:3]
    x=calc('ABSOLUTE',-1128,397,across)
    valley=calc('MULTIPLY',-936,434,x,-.68)
    groove=calc('ADD',-763,437,valley,1.,'Pressed seam')
    groove.node.use_clamp=True
    ditch=calc('MULTIPLY',-253,454,groove,-.512)
    line=calc('SUBTRACT',-933,191,x,2.75,'Rows 5.5 mm apart')
    line=calc('ABSOLUTE',-760,183,line)
    line=calc('MULTIPLY',-586,191,line,-1.109)
    ridge=calc('ADD',-410,195,line,1.)
    ridge.node.use_clamp=True
    t=calc('DIVIDE',-1001,-210,along,src.outputs[1])
    cycle=calc('MULTIPLY',-814,-214,t,math.tau)
    phase=calc('SINE',-632,-207,cycle)
    thread=calc('MULTIPLY',-437,-204,phase,.552)
    thread=calc('ADD',-265,-205,thread,.743,'Waxed thread')
    thread.node.use_clamp=True
    dash=calc('MULTIPLY',-84,155,ridge,thread)
    dye=calc('ADD',100,232,ditch,dash)
    dye=calc('MULTIPLY',281,114,dye,weight)
    wire(dye,dst.inputs['Profile'])
    dye=calc('MULTIPLY',460,291,dye,.615)
    wire(calc('ADD',636,302,dye,1.),dst.inputs['Dye'])
    return nt

def embroider(mat,nt):
    root=mat.node_tree
    bs=root.nodes.get('Principled BSDF')
    if not bs or any(n.label=='Double needle' for n in root.nodes):return
    x,y=bs.location
    def node(kind,label,a,b):
        q=root.nodes.new(kind);q.label=label;q.location=(x+a,y+b);return q
    def wire(s,d):root.links.new(s,d)
    v=node('ShaderNodeAttribute','Coordinates on cloth',-1074,-1247)
    v.attribute_name=TAG
    sew=node('ShaderNodeGroup','Double needle',-851,-1231)
    sew.node_tree=nt
    wire(v.outputs['Vector'],sew.inputs['Seam'])
    norm=bs.inputs['Normal'];bc=bs.inputs['Base Color']
    bump=node('ShaderNodeBump','Thread relief',-289,-1224)
    bump.inputs['Strength'].default_value=.58;bump.inputs['Distance'].default_value=.00134
    wire(sew.outputs['Profile'],bump.inputs['Height'])
    if norm.is_linked:wire(norm.links[0].from_socket,bump.inputs['Normal'])
    wire(bump.outputs[0],norm)
    ink=node('ShaderNodeMixRGB','Stitching',-515,-1229)
    ink.blend_type='MULTIPLY';ink.inputs[0].default_value=1.
    if bc.is_linked:wire(bc.links[0].from_socket,ink.inputs[1])
    else:ink.inputs[1].default_value=bc.default_value
    wire(sew.outputs['Dye'],ink.inputs[2]);wire(ink.outputs[0],bc)

def finish(scene):
    group=None
    for o in scene.objects:
        if not o.get('Fastenings') or o.type!='MESH' or o.data.attributes.get(TAG):continue
        if group is None:group=machine()
        me=o.data
        body=regions(o)
        torso,sleeves=section(me,body=='Coat')
        _,nr,n=sleeves.shape
        assert n==24 and nr in (8,25) and len(torso)==638,(o.name,n,nr,len(torso),torso[0],torso[-1],sleeves[0,0,0])
        p=np.empty((len(body),3),'f')
        me.vertices.foreach_get('co',p.ravel())
        coords=np.zeros_like(p)
        # Two long seams down a sleeve. Negative distances and positive
        # distances place matching rows of stitches either side of a fold.
        for i,rows in enumerate(sleeves):
            r=p[rows]
            angular=2.*np.pi*np.arange(n)/n
            centre=r.mean(1,keepdims=True)
            length=np.cumsum(np.r_[0.,np.linalg.norm(np.diff(centre[:,0],axis=0),axis=1)])*1000.
            radius=np.linalg.norm(r-centre,axis=2)*1000.
            coords[rows,0]=radius*np.sin(angular-.338*(1.-2.*i))
            coords[rows,1]=length[:,None]
            coords[rows,2]=np.clip(np.minimum(length/44.,(length[-1]-length)/52.),.0,.95)[:,None]
        # Lower hem and side panels carry the facing on the jacket.
        t=torso[:7*40].reshape(7,40)
        h=np.mean(p[t,2],axis=1)
        offset=(h-h[0])*1.e3
        coords[t,0]=offset[:,None]-10.
        coords[t,1]=np.arange(40)*26.
        coords[t,2]=np.clip((64.-offset)/22.,0.,1.)[:,None]
        fabric=np.zeros(len(body),bool)
        fabric[torso]=True
        if o['Role'] in ('guitar','vocal'):
            neck,sides=patterns(me,body)
            for j in sides:
                for a,b in ((48,58),(58,66)):
                    panel=np.arange(j+a,j+b).reshape(-1,2)
                    width=np.linalg.norm(p[panel[:,0]]-p[panel[:,1]],axis=1)*1000.
                    dist=np.cumsum(np.r_[0.,np.linalg.norm(np.diff(p[panel[:,1]],axis=0),axis=1)])*1000.
                    coords[panel[:,0],0]=width-3.91
                    coords[panel[:,1],0]=-3.91
                    coords[panel,1]=dist[:,None]
                    coords[panel,2]=np.clip((width-5.)/14.,0.,1.)[:,None]
                    fabric[panel]=True
        ch=me.attributes.new(name=TAG,type='FLOAT_VECTOR',domain='POINT')
        ch.data.foreach_set('vector',coords.ravel())
        mat=np.empty(len(me.polygons),'i');me.polygons.foreach_get('material_index',mat)
        v=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',v)
        q=np.empty(len(me.polygons),'i');me.polygons.foreach_get('loop_start',q)
        for m in np.unique(mat[fabric[v[q]]]):
            mat0=me.materials[m]
            assert mat0.name.startswith('Concert /'),mat0.name
            embroider(mat0,group)
        if nr==25:
            mask=o.vertex_groups.new(name='Jacket / tension at elbow')
            for j,w in [(5,.089),(6,.218),(7,.454),(8,.662),(9,.731),(10,.833),(11,.814),
                        (12,.689),(13,.72),(14,.624),(15,.431),(16,.163)]:
                mask.add(sleeves[:,j].ravel().tolist(),w,'REPLACE')
            mod=o.modifiers.new('Finish / ease the elbow','SMOOTH')
            mod.vertex_group=mask.name;mod.factor=.591;mod.iterations=3
        print('Costume',o.name,nr,len(t),flush=True)
        me.update()
