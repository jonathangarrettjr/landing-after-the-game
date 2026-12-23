"""Finish the visiting boats after the berth transforms are in place.
A matched Hook on each mooring shares its boat's real animation. No cache.
All vessel types, outfitting details and visitors are interpretive.
"""
import math
from math import sin,cos,pi,tau
import bpy
from mathutils import Vector,Matrix
import numpy as np

def surface(key,c,r=.33,metal=.0,glow=0.):
    name='Chandlery / '+key
    m=bpy.data.materials.get(name)
    if m is not None:return m
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=(*c,1.)
    b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*c,1.)
    b.inputs['Roughness'].default_value=r
    b.inputs['Metallic'].default_value=metal
    b.inputs['Emission Color'].default_value=(*c,1.)
    b.inputs['Emission Strength'].default_value=glow
    return m

class Joinery:
    def __init__(self):
        self.v=[];self.p=[];self.materials={};self.slot=[];self.smooth=[]
    def shape(self,v,p,m,smooth=False):
        n=len(self.v)
        self.v.extend(v)
        self.p.extend(tuple(i+n for i in face) for face in p)
        self.slot.extend([self.materials.setdefault(m,len(self.materials))]*len(p))
        self.smooth.extend([smooth]*len(p))
    def beam(self,a,b,r,material,count=8,end=None):
        self.path([a,b],r,material,count,end)
    def path(self,points,r,m,n=8,end=None):
        P=list(map(Vector,points))
        V=[];F=[]
        plane=Vector((0.,0.,1.))
        for j,x in enumerate(P):
            d=(P[min(j+1,len(P)-1)]-P[max(0,j-1)]).normalized()
            if abs(plane.dot(d))>.96:plane=Vector((1.,0.,0.))
            u=d.cross(plane).normalized()
            plane=u.cross(d).normalized()
            w=r+((end-r)*j/(len(P)-1) if end else 0.)
            V.extend(x+w*(u*cos(tau*k/n)+plane*sin(tau*k/n)) for k in range(n))
            for k in range(n) if j else []:
                i=j*n+k;l=j*n+(k+1)%n
                F.append((i-n,i,l,l-n))
        self.shape(V,F,m,True)
    def pane(self,vertices,m):
        self.shape(vertices,[tuple(range(len(vertices)))],m)
    def plate(self,p,size,mat):
        P=Vector(p);D=Vector(size)*.5
        V=[P+Vector((x*D.x,y*D.y,z*D.z)) for z in [-1,1] for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        self.shape(V,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
    def build(self,name):
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.p)
        for m in self.materials:me.materials.append(m)
        me.polygons.foreach_set('material_index',self.slot)
        me.polygons.foreach_set('use_smooth',self.smooth)
        me.update()
        return me

def finish(boat,j,d):
    g=Joinery()
    pin=surface('Anodised brightwork',(.572,.612,.642),.195,.81)
    gasket=surface('Black neoprene',(.013,.016,.022),.337,.11)
    brass=surface('Cleat fittings',(.393,.237,.109),.286,.58)
    paint=surface('Polar white',(.802,.811,.768),.246,.16)
    colors=[(.017,.125,.143),(.041,.052,.095),(.175,.055,.026),(.017,.052,.143),(.093,.114,.115),(.195,.044,.033)]
    navy=surface('Boot top %d'%(j+1),colors[j],.209,.283)
    fawn=surface('Flax upholstery',(.436,.354,.252),.685)
    canvas=surface('Navy canopy',(.018,.037,.069),.754)
    pane=surface('Polarised glass',(.021,.050,.063),.135,.239,.116)
    glow=surface('Cabin at anchor',(.884,.416,.135),.279,.172,.308)
    core=surface('Cabin pinlights',(.951,.604,.299),.317,.181,2.78)
    for side in [-1,1]:
        # Tie the forward stanchions and top lifeline back into the pulpit.
        for z in (1.567,1.885):
            g.beam((6.712-(6.712-4)*.177*(1-z*.816),side*.037*.933,z+.674),
                   (6.899,0.,z+.69),.021,pin)
        g.beam((6.686,side*.049,1.917),(6.899,0,2.575),.023,pin)
        # Spring cleats are already modelled on deck. Neat turns through the horns.
        for x,y in [(-5.41,1.75),(4.733,1.112)]:
            c=Vector((x,side*y,1.436+max(0.,x-1.08)*.084))
            if side==d:
                g.path([c+Vector((.138*sin(t),.069*cos(t),-.038+.041*cos(2*t)+.019*t/tau))
                        for t in np.linspace(0.,2.*tau,59)],.0196,brass)
        if j==1:continue
        # Curved windscreen rim and two articulated blades. Segment the
        # saloon windows and recess timber blinds under the upper capping.
        def screen(t,h,off=.0):
            return (3.827-.995*h+off,side*t*1.43,1.591+1.056*h+off)
        for h in (.111,.924):
            g.beam(screen(.001,h,.013),screen(1.,h,.013),.016,pin)
        g.beam(screen(.97,.056,.022),screen(.97,1.,.022),.028,paint)
        g.beam(screen(.002,.061,.022),screen(.002,1.,.022),.014,gasket)
        g.beam(screen(.785,.081,.036),screen(.445,.479,.036),.016,gasket)
        g.beam(screen(.485,.178,.044),screen(.39,.814,.044),.021,gasket)
        g.beam(screen(.473,.211,.058),screen(.395,.765,.058),.0074,pin)
        for i in range(6):
            x=-3.17+i*1.14
            e=1.558*side
            end=2.541
            closed=(i>2 or (j+2*i+side)%6==0)
            g.plate((x,e,2.112),(1.027,.011,.823),pane if closed else glow)
            g.plate((x,side*1.57,1.716),(1.081,.032,.043),pin)
            g.plate((x,side*1.564,2.551),(1.103,.031,.045),gasket)
            g.plate((x-.537,side*1.577,2.124),(.039,.023,.814),pin)
            if not closed:
                g.plate((x-.426,side*1.571,2.122),(.173,.012,.806),fawn)
                g.plate((x+.471,side*1.571,2.128),(.087,.012,.801),fawn)
                n=3+(j+side+2*i)%8
                for l in range(n):
                    g.plate((x,side*1.593,end-.064*(l+.5)),(1.029,.036,.026),fawn)
            else:
                g.plate((x,side*1.571,2.329),(1.013,.019,.018),pin)
            if i in (0,4):
                g.plate((x,1.618*side,2.643),(.226,.042,.026),core)
        # Cap rails on the open bridge frames and rub strips on the closed cabins.
        g.beam((-3.93,1.648*side,2.707),(3.215,1.648*side,2.707),.034,navy)
        for t in (-3.08,-.867,2.314):
            g.beam((t,1.656*side,1.576),(t,1.766*side,1.348),.022,pin)
        if j in (2,5):
            g.beam((-1.58,side*1.1,3.566),(.63,side*1.071,3.566),.048,pin)
            g.beam((-2.231,side*1.423,2.818),(1.124,side*1.429,2.818),.034,navy)
            for a,y in [(-1.58,1.10),(.63,1.071)]:
                g.beam((a,0,3.566),(a,side*y,3.566),.043,pin)
            g.beam((-1.58,side*1.1,3.483),(.63,side*1.071,3.483),.017,paint)
            # Canvas strips either side of the radar arch.
            if j==2:
                g.pane([(-1.61,side*.39,3.612),(.676,side*.39,3.612),(.676,side*1.126,3.59),(-1.61,side*1.14,3.59)],canvas)
        else:
            g.beam((-2.482,1.467*side,3.664),(1.769,1.467*side,3.664),.021,navy)
            for i in range(4):
                x=-2.123+i*1.174
                g.beam((x,1.215*side,2.795),(x-.092,1.215*side,3.581),.021,paint)
            g.plate((-.353,1.22*side,2.88),(3.53,.047,.107),navy)
            g.beam((-2.132,side*1.236,3.448),(1.35,1.236*side,3.448),.0129,pin)
            if side==1:g.beam((1.417,0.,2.807),(1.417,0.,3.571),.0185,paint)
        # Non-skid foredeck runners and handgrips follow the hull sheer.
        pts=[(3.53,.97,1.558),(4.19,1.157,1.616),(5.001,.9,1.723),(5.928,.453,1.878),(6.39,.106,1.959)]
        pts=[(xx,y*side,z) for xx,y,z in pts]
        g.path(pts,.022,pin)
        for q in pts:g.beam((q[0],q[1],q[2]-.172),q,.017,pin)
        g.beam((5.465,side*.184,1.738),(5.465,side*.184,1.821),.042,pin)
        g.beam((5.461,side*.18,1.814),(5.82,side*.18,1.877),.021,pin)
    if j!=1:
        for side in (-1,1):
            g.beam((-3.906,side*1.663,2.701),(-3.92,side*1.682,1.572),.05,paint)
            g.beam((-5.765,side*1.556,1.84),(-3.898,side*1.439,2.68),.028,pin)
        g.beam((3.215,-1.645,2.707),(3.215,1.645,2.707),.035,navy)
        g.beam((-3.923,-1.645,2.707),(-3.923,1.645,2.707),.035,navy)
        if j not in (2,5):
            for t in (-1.,1.):
                g.beam((t*2.128-.36,-1.479,3.667),(t*2.128-.36,1.479,3.667),.023,navy)
    me=g.build('Fittings • berth %02d'%(j+1))
    ob=bpy.data.objects.new(me.name,me)
    boat.users_collection[0].objects.link(ob)
    ob.parent=boat
    bevel=ob.modifiers.new('Soft edges • caps and metal','BEVEL')
    bevel.segments=2;bevel.width=.007;bevel.angle_limit=1.09


def berth(s):
    # Pair one of the existing quay horns to the matching fairlead. A line
    # can follow a ship under heave, pitch, roll and yaw as the quay end stays put.
    chart={}
    from pathlib import Path
    exec((Path(__file__).parent/'shoreline.py').read_text(encoding='utf-8-sig').split('def waterfront')[0],chart)
    margin=chart['margin']
    frame=s.frame_current
    s.frame_set(1)
    bpy.context.view_layer.update()
    line=surface('Braided warp',(.394,.351,.248),.609)
    for j in range(6):
        boat=s.objects.get('Guest berth • %02d'%j)
        if not boat:raise KeyError('Missing guest berth %d'%j)
        old=s.objects.get('Auxiliary sloop • deck and rigging.001' if j==1 else 'Cabin cruiser • %d.001'%j)
        assert old and len(old.data.vertices)==216 and not old.parent,(j,old)
        matrix=boat.matrix_world.copy()
        d=1 if matrix[1][1]>0 else -1
        finish(boat,j,d)
        g=Joinery()
        points=[];weights=[]
        for x,y in [(-5.41,1.75),(4.733,1.112)]:
            local=Vector((x,y*d,1.436+max(0,x-1.08)*.084))
            a=matrix@local
            k=round(a.x/6)*6
            b=Vector((k,margin(k)-3.727,-.523))
            path=[]
            for i in range(19):
                t=i/18
                path.append(a.lerp(b,t)-Vector((0.,0.,.52*t*(1.-t))))
                weights.extend([1.-t]*8)
            g.path(path,.021,line,8)
            points.append([list(local),list(b)])
        m=old.data
        old.data=g.build('Moorings %02d'%(j+1))
        if not m.users:bpy.data.meshes.remove(m)
        old.name=old.data.name
        vg=old.vertex_groups.new(name='Drift with boat')
        for i,w in enumerate(weights):
            if w>.00001:vg.add([i],w,'REPLACE')
        anchor=old.modifiers.new('Turn at the cleat','HOOK')
        anchor.object=boat
        anchor.matrix_inverse=matrix.inverted()@old.matrix_world
        anchor.vertex_group=vg.name
        anchor.falloff_type='NONE'
        old['Berth']=j+1
        old['Rope ends']=[v for q in points for xyz in q for v in xyz]
        print('Refit',boat.name,len(old.data.vertices),flush=True)
    s.frame_set(frame)
