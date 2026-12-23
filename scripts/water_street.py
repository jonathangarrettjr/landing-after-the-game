"""North bank west of Hogan Street. World units in metres.

Estimate footprints from Duval 2017 relative to the Landing fountain.
Exterior profiles and lighting are a reconstruction. The casework at the
arts centre, the pedestrian areas and the internal arrangements of office
floors are for the distant views from the south and east. Keep the signs
as text, the floors as arrays and each roof separate from its supporting
structure. No linked assets or scene callbacks.
"""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix
from math import atan2, cos, sin, pi, sqrt

UP = Vector((0, 0, 1))
NAME = '16a  •  Water Street and the west riverfront'


def vec(p):
    return Vector(p if len(p) == 3 else (*p, 0))


class Section:
    """One editable set of faces, with a local origin at the site datum."""
    def __init__(self, bank, title, pivot, parent=None):
        self.bank = bank
        self.title = title
        self.pivot = vec(pivot)
        self.parent = parent
        self.points = []
        self.faces = []
        self.slot = []
        self.paint = {}

    def add(self, vertices, faces, mat):
        i = len(self.points)
        self.points.extend(tuple(vec(p)-self.pivot) for p in vertices)
        index = self.paint.setdefault(mat, len(self.paint))
        for f in faces:
            self.faces.append(tuple(i+k for k in f))
            self.slot.append(index)

    def panel(self, a, b, c, d, mat):
        self.add((a,b,c,d), ((0,1,2,3),), mat)

    def block(self, p, size, mat, a=0):
        x, y, z = (n*.5 for n in size)
        if min(x,y,z) <= 0:
            raise ValueError((self.title,size))
        u = Vector((cos(a)*x, sin(a)*x, 0))
        v = Vector((-sin(a)*y, cos(a)*y, 0))
        self.beam_basis(vec(p), u, v, UP*z, mat)

    def beam_basis(self, center, u, v, w, mat):
        ring = (center-u-v, center+u-v, center+u+v, center-u+v)
        self.add([p-w for p in ring]+[p+w for p in ring],
                 [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),
                  (2,3,7,6),(3,0,4,7)], mat)

    def between(self, a, b, width, depth, mat):
        a, b = vec(a), vec(b)
        d = (b-a)*.5
        v = d.cross(UP)
        if v.length < .000001:
            v = Vector((0,-1,0))
        v.normalize()
        self.beam_basis((a+b)*.5, v*(width*.5),
                        d.normalized().cross(v)*(depth*.5), d, mat)

    def rod(self, lo, hi, radius, mat, n=8, end=None):
        a,b = vec(lo),vec(hi)
        axis = (b-a).normalized()
        tangent = axis.orthogonal().normalized()
        other = axis.cross(tangent)
        ring = [tangent*cos(2*pi*i/n)+other*sin(2*pi*i/n) for i in range(n)]
        self.add([a+r*radius for r in ring]+[b+r*(radius if end is None else end) for r in ring],
                 [tuple(reversed(range(n))),tuple(range(n,2*n))]+
                 [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)], mat)

    def deck(self, xy, low, high, mat, scale=1.0):
        # Blender triangulates the two footprints separately.
        ring = [vec(p) for p in xy]
        n = len(ring)
        if sum(p.x*q.y-p.y*q.x for p,q in zip(ring,ring[1:]+ring[:1])) < 0:
            ring.reverse()
        c = sum(ring,Vector((0,0,0)))/n
        self.add([p+UP*low for p in ring]+[c+(p-c)*scale+UP*high for p in ring],
                 [tuple(reversed(range(n))),tuple(range(n,2*n))]+
                 [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)], mat)

    def finish(self, count=1, height=0, existing=None):
        mesh=bpy.data.meshes.new(self.title)
        mesh.from_pydata(self.points, [], self.faces)
        for mat in self.paint:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',self.slot)
        assert not mesh.validate(clean_customdata=False),self.title
        mesh.update()
        if existing is None:
            ob=bpy.data.objects.new(self.title,mesh)
            self.bank.group.objects.link(ob)
        else:
            ob=existing
            old=ob.data
            ob.data=mesh
            if old.users==0:
                bpy.data.meshes.remove(old)
            self.bank.collect(ob)
            ob.name=self.title
        ob.location=self.pivot
        if self.parent is not None:
            ob.parent=self.parent
            ob.location-=self.parent.location
        if count>1:
            bay=ob.modifiers.new('Office floors','ARRAY')
            bay.use_relative_offset=False
            bay.use_constant_offset=True
            bay.constant_offset_displace=(0,0,height)
            bay.count=count
        return ob


class Block:
    """Local horizontal station along a straight wall. Outside is -Y."""
    def __init__(self, a, b):
        self.a,self.b = vec(a),vec(b)
        self.u = (self.b-self.a).normalized()
        self.front=self.u.cross(UP)
        self.size=(self.b-self.a).length
        self.angle=atan2(self.u.y,self.u.x)

    def p(self,s,out,z):
        return self.a+self.u*s+self.front*out+UP*z

    def part(self, mesh, s, out, z, width, thick, high, mat):
        mesh.block(self.p(s,out,z), (width,thick,high), mat, self.angle)

    def ribbon(self,mesh,out,z,thick,high,mat,over=0):
        self.part(mesh,self.size*.5,out,z,self.size+2*over,thick,high,mat)


def walls(poly):
    return [Block(a,b) for a,b in zip(poly,poly[1:]+poly[:1])]


class Quay:
    def __init__(self,scene):
        if scene.get('Water Street revision'):
            raise ValueError('The western riverfront is already installed')
        self.scene=scene
        self.group=bpy.data.collections.new(NAME)
        scene.collection.children.link(self.group)
        self.rng=random.Random(270018)
        self.cabinet=scene.objects['Water Street | CSX headquarters']
        self.masthead=scene.objects['CSX']
        self.face=self.masthead.data.font
        self.channel=self.masthead.data.materials[0]
        self.slate=self.mat('Slate','#1d2532',.028,.34,.28)
        self.onyx=self.mat('Window spandrel','#101d2b',.051,.33,.32)
        self.glass=self.mat('Cool plate glass','#203953',.108,.18,.46)
        self.azure=self.mat('Backlit glazing','#34587c',.215,.21,.43)
        self.sea=self.mat('River glass','#254568',.126,.19,.42)
        self.cement=self.mat('Precast stone','#aea99b',.121,.57)
        self.sand=self.mat('Sandstone','#c3a17a',.154,.51)
        self.white=self.mat('Pale ribs','#c8cdcb',.257,.46)
        self.zinc=self.mat('Pale grey zinc','#8e969d',.146,.4,.24)
        self.eave=self.mat('Roof coping','#acb8c7',.189,.33,.4)
        self.iron=self.mat('Posts','#435266',.063,.56,.2)
        self.bronze=self.mat('Anodized aluminium','#af8153',.174,.38,.62)
        self.ochre=self.mat('Brushed clay','#a57c62',.188,.49)
        self.amber=self.mat('Wall wash','#ffbc71',1.943)
        self.honey=self.mat('Lobby lights','#ffe3b2',3.64)
        self.marine=self.mat('Cove lights','#73c6ff',2.44)
        self.red=self.mat('Aviation lamps','#ff291d',12.)
        self.taxi=self.mat('Street lights','#ffae56',9.34)
        self.cool=self.mat('Vertical strips','#d5e7ff',1.215)
        self.tones=[self.mat('Suite %02d'%i,c,e,.29,.21) for i,(c,e) in enumerate([
             ('#ff933c',.69),('#ffeabf',1.51),('#95a3b5',.52),('#c8d9e6',.62),
             ('#ffc876',.54),('#fff0d9',1.883),('#ffd694',1.27),('#fcaa75',.325),
             ('#ffd798',1.911),('#fff9e8',.743)])]

    def collect(self,ob):
        if ob.name not in self.group.objects:
            self.group.objects.link(ob)
        for col in list(ob.users_collection):
            if col!=self.group:
                col.objects.unlink(ob)

    def mat(self,name,color,lamp=0,rough=.45,metal=0):
        m=bpy.data.materials.new('Water St  /  '+name)
        m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF').inputs
        c=[int(color[i:i+2],16)/255 for i in [1,3,5]]
        rgba=tuple((v/12.92 if v<.04045 else ((v+.055)/1.055)**2.4) for v in c)+(1.,)
        m.diffuse_color=rgba
        p['Base Color'].default_value=rgba
        p['Roughness'].default_value=rough
        p['Metallic'].default_value=metal
        p['Emission Color'].default_value=rgba
        p['Emission Strength'].default_value=lamp
        m.cycles.emission_sampling='NONE'
        return m

    def root(self,title,p):
        ob=bpy.data.objects.new(title,None)
        self.group.objects.link(ob)
        ob.location=vec(p)
        ob.empty_display_type='PLAIN_AXES'
        ob.empty_display_size=2.
        return ob

    def letters(self,body,pos,angle,width,height,mat=None,ob=None,parent=None):
        if ob is None:
            f=bpy.data.curves.new('Water Street | '+body,'FONT')
            f.font=self.face
            ob=bpy.data.objects.new(body,f)
            self.group.objects.link(ob)
        else:
            self.collect(ob)
            f=ob.data
        f.body=body
        f.align_x='CENTER'
        f.align_y='CENTER'
        f.resolution_u=6
        f.bevel_depth=.004
        f.extrude=.013
        f.materials.clear()
        f.materials.append(mat or self.channel)
        ob.rotation_euler=(pi/2,0,angle)
        bpy.context.view_layer.update()
        q=[Vector(p) for p in ob.bound_box]
        w=max(v.x for v in q)-min(v.x for v in q)
        h=max(v.y for v in q)-min(v.y for v in q)
        ob.scale=(width/w,height/h,min(width/w,height/h))
        center=Vector(((max(v.x for v in q)+min(v.x for v in q))/2,
                       (max(v.y for v in q)+min(v.y for v in q))/2,0))
        center.x*=ob.scale.x
        center.y*=ob.scale.y
        ob.location=vec(pos)-ob.rotation_euler.to_matrix()@center
        if parent:
            ob.parent=parent
            ob.location-=parent.location
        ob['Letter envelope']=(width,height)
        return ob


    def beacon(self,section,pos,h=2.45):
        p=vec(pos)
        section.rod(p,p+UP*h,.087,self.iron,8)
        section.rod(p+UP*(h-.18),p+UP*(h+.11),.17,self.red,10,.118)

    def rooftop(self, mesh, center, width, depth, a=0):
        p=vec(center)
        sine,cosine=sin(a),cos(a)
        u,v=Vector((cosine,sine,0)),Vector((-sine,cosine,0))
        mesh.block(p+UP*.23,(width+.38,depth+.45,.45),self.iron,a)
        mesh.block(p+UP*1.01,(width,depth,1.55),self.zinc,a)
        mesh.block(p+UP*1.84,(width+.26,depth+.27,.21),self.eave,a)
        for k in [-1,1]:
            for i in range(4):
                mesh.block(p+v*(k*depth*.5)+UP*(.68+i*.261),
                           (width-.61,.098,.186),self.slate,a)
        n=max(1,int(width/2.89))
        for k in range(n):
            z=p+u*((k-(n-1)*.5)*width/n)+UP*1.939
            mesh.rod(z,z+UP*.25,1.08,self.iron,14)
            mesh.rod(z+UP*.25,z+UP*.292,.90,self.onyx,14)
            for j in range(4):
                mesh.block(z+UP*.316,(1.81,.046,.036),self.zinc,j*pi/4)

    def offices(self,title,root,poly,z,period,floors,interval,band,mat,edge,light,chambers=4):
        strips=Section(self,title+'  /  Floor bays',root.location,root)
        rooms=Section(self,title+'  /  Rooms after dark',root.location,root)
        for w in walls(poly):
            stations=max(2,round(w.size/interval))
            pitch=w.size/stations
            w.ribbon(strips,.081,z+band*.5,.24,band,mat,.068)
            w.ribbon(strips,.155,z+.08,.128,.113,edge,.117)
            w.ribbon(strips,.157,z+band-.042,.13,.12,self.iron,.118)
            w.ribbon(strips,.09,z+band+(period-band)*.65,.136,.046,edge)
            for i in range(stations):
                w.part(strips,pitch*i,.096,z+band*.5+period*.5,
                       .079,.188,period-band,self.iron)
            for j in range(floors):
                start=z+j*period+band
                i=0
                while i<stations:
                    n=min(stations-i,self.rng.choice([1,2,2,3,3,chambers]))
                    glowing=self.rng.random()<light*(1.-.22*(j%6==0))
                    window=self.rng.choice(self.tones if glowing else
                             [self.onyx,self.sea,self.glass,self.slate,self.onyx])
                    sill=self.rng.uniform(.07,.31) if glowing else .086
                    for h in range(i,i+n):
                        v=window if self.rng.random()>.09 else self.glass
                        size=(period-band-.146)
                        center=pitch*(h+.5)
                        w.part(rooms,center,.038,start+size*.5+.071,pitch-.135,.069,size,v)
                        if glowing and self.rng.random()<.63:
                            curtain=min(sill*2.8,size*.64)
                            w.part(rooms,center,.082,start+size+.068-curtain*.5,
                                   pitch-.168,.027,curtain,self.zinc if j%4==1 else self.cement)
                        if glowing and self.rng.random()<.49:
                            w.part(rooms,center,.092,start+.283,pitch*.89,.02,.162,self.onyx)
                    i+=n
        strips.finish(floors,period)
        rooms.finish()

    def railway(self):
        root=self.root("500 Water  /  CSX",(-389,-109,0))
        # The two wings follow the river, meeting at an obtuse angle.
        poly=[(-423.,-146.3),(-388.95,-117.2),(-344.,-101.4),(-351.18,-81.06),
              (-399.84,-98.17),(-437.27,-130.09)]
        b=Section(self,'CSX  /  Water Street wings',root.location,root)
        b.deck(poly,-.21,65.51,self.onyx)
        b.deck(poly,65.49,66.31,self.zinc,1.004)
        for side in walls(poly):
            side.ribbon(b,.07,66.28,.3,.22,self.white,.16)
            side.ribbon(b,.065,7.21,.58,.65,self.cement,.15)
            for i in range(2):
                side.part(b,(side.size-.61)*i+.303,.164,36.42,
                          .64,.51,58.17,self.white)
        self.offices('CSX',root,poly,7.331,4.144,14,1.645,1.534,
                     self.white,self.zinc,.24,6)
        for w in walls(poly)[:2]:
            m=int(w.size/2.16)
            for j in range(m):
                w.part(b,(j+.5)*w.size/m,.095,3.611,w.size/m-.148,.22,6.34,
                       self.rng.choice([self.tones[7],self.sand,self.sea,self.tones[1]]))
                if j%2==0:
                    w.part(b,j*w.size/m,.38,3.61,.61,.94,7.22,self.cement)
            w.ribbon(b,.93,6.81,2.61,.411,self.eave,.09)
            w.ribbon(b,2.25,6.733,.11,.183,self.honey)
        # Ground lobby and fourteen window bands lead up to the smaller
        # storage and mechanical enclosure. Keep this floor unlit.
        # River-facing conference pavilion, court and service roof.
        c=Vector((-386.5,-127.8,0))
        u=Vector((.861,.509,0))
        v=UP.cross(u)
        canopy=[]
        for k in range(18):
            t=pi*k/17
            canopy.append(c-u*(21*cos(t))-v*(11.6*sin(t)))
        canopy += [c+u*21+v*10,c-u*21+v*10]
        b.deck(canopy,-.21,7.651,self.glass)
        b.deck(canopy,7.66,8.41,self.cement,1.03)
        for k,w in enumerate(walls(canopy)[:17]):
            for j in range(4):
                w.ribbon(b,.072,1.03+j*1.91,.16,1.43,
                         self.tones[6] if k in [0,2,5,8,9,13,14] else self.sea)
                w.ribbon(b,.17,.28+j*1.91,.23,.16,self.white)
            w.part(b,0,.13,3.9,.21,.38,7.81,self.zinc)
            w.ribbon(b,.369,7.431,.12,.087,self.amber)
        b.finish(existing=self.cabinet)
        top=Section(self,'CSX  /  Mechanical floor and sign support',root.location,root)
        top.block((-394.26,-107.77,68.643),(23.,13.5,5.19),self.iron,.50)
        for h in [-1,1]:
            top.block((-394.26,-107.77,68.64+h*2.59),(23.5,14.,.25),self.zinc,.5)
        for x,y,a in [(-410,-124.6,.705),(-365.6,-99.34,.34)]:
            self.rooftop(top,(x,y,66.27),13.5,6.461,a)
        self.beacon(top,(-421,-142.17,66.3))
        self.beacon(top,(-347.3,-100.4,66.3))
        # The old illuminated wordmark and slogan sit above the parapet.
        # Both are live text. Place the luminous faces in front of all braces.
        w=walls(poly)[1]
        z=69.431
        w.ribbon(top,-.24,z,1.156,5.283,self.slate,-1.41)
        for x in (1.58,11.75,22.6,31.22,w.size-1.58):
            w.part(top,x,-.31,67.261,.24,.51,2.44,self.zinc)
            top.between(w.p(x,-.76,z+1.38),w.p(x,-4.81,66.29),.19,.26,self.iron)
        self.letters('How tomorrow moves',w.p(15.008,.59,z+.056),w.angle,
                     26.04,2.23,self.cool,parent=root)
        self.letters('CSX',w.p(37.689,.617,z+.389),w.angle,9.61,3.101,
                     self.channel,self.masthead,root)
        for d in (-1,1):
            x=37.689+d*6.104
            w.part(top,x,.598,z+.392,.366,.202,3.86,self.cool)
            for h in (-1,1):
                w.part(top,x-.387*d,.604,z+.392+h*1.82,1.064,.216,.261,self.cool)
            p=w.p(37.689+d*3.82,.578,z-1.941)
            top.rod(p-w.front*.1,p+w.front*.11,.436,self.channel,14)
        # Dark cap with an independent raised trim all around the cabinets.
        w.ribbon(top,.348,z+2.684,.271,.12,self.zinc,-1.33)
        w.ribbon(top,.342,z-2.632,.151,.119,self.iron,-1.339)
        for x in (1.481,w.size-1.481):
            w.part(top,x,.374,z,.154,.238,5.283,self.zinc)
        top.finish()


    def theatre(self):
        root=self.root("300 Water  /  Times-Union Center",(-233,-25,0))
        hall=Section(self,"Times-Union  /  Concert and recital halls",root.location,root)
        crown=Section(self,"Times-Union  /  Fly tower and copperwork",root.location,root)
        glass=Section(self,"Times-Union  /  River lobby",root.location,root)
        # The long axis follows the slanting shore. The street-facing wall
        # and the gallery end at different angles to the main auditorium.
        base=[(-307.3,-61.61),(-271.1,-58.74),(-239.7,-46.6),(-208.2,-37.4),
              (-185.23,-34.49),(-147.33,-31.8),(-151.3,-3.7),(-156.84,24.8),
              (-185.,18.42),(-217.5,10.3),(-273.78,9.8),(-304.68,-1.7)]
        hall.deck(base,.17,15.73,self.cement)
        crown.deck(base,15.74,16.34,self.zinc,1.002)
        for w in walls(base):
            w.ribbon(crown,.15,16.41,.37,.51,self.eave,.23)
            w.ribbon(crown,.25,15.574,.31,.22,self.iron,.16)
        for w in walls(base)[0:4]+walls(base)[7:10]:
            n=max(1,int(w.size/2.32))
            for k in range(n+1):
                w.part(hall,w.size*k/n,.157,7.7,.221,.39,15.261,self.white)
        # The tall rear block and adjacent projecting stage house.
        tower=[(-279.88,-56.41),(-256.32,-50.77),(-241.61,7.56),(-269.82,11.42)]
        hall.deck(tower,.12,25.51,self.iron)
        crown.deck(tower,25.51,26.05,self.zinc)
        for w in walls(tower):
            w.ribbon(crown,.05,26.14,.25,.39,self.eave,.17)
        shell=[(-328.5,-36.6),(-322,-47.1),(-270.7,-32.59),
               (-274.22,-7.42),(-326.02,-15.7),(-329.64,-24.7)]
        hall.deck(shell,.17,23.54,self.cement)
        for w in walls(shell):
            w.ribbon(crown,.14,23.66,.91,.77,self.white,.39)
            w.ribbon(crown,.151,22.3,.562,.73,self.iron,.12)
        # Ribbed curved roof, spanning the volume behind the stage.
        w=Block((-326.1,-28.47),(-269.2,-18.03))
        def vault(y,x):
            return w.p(x,y,23.76+4.71*(1.-(y/14.4)**2))
        for i in range(18):
            a=-14.4+1.6*i
            b=a+1.6
            crown.panel(vault(b,0),vault(b,w.size),vault(a,w.size),vault(a,0),self.zinc)
            for d in (0,w.size):
                crown.panel(w.p(d,a,23.514),w.p(d,b,23.514),vault(b,d),vault(a,d),self.white)
            for m in range(10):
                q=w.size*m/9
                crown.between(vault(a,q),vault(b,q),.122,.18,self.eave)
        self.rooftop(crown,(-202.661,-1.931,16.361),13.7,7.122,.219)
        self.rooftop(crown,(-208.21,-19.343,16.361),11.21,6.021,.223)
        for k in range(4):
            self.rooftop(crown,(-251.77+4.15*k,-29.37+1.11*k,16.353),3.37,3.61)
        # Tall bowed glazed bays. The underside of the roof picks up
        # warm light from the foyer behind the deep white piers.
        def arcade(rim,h,piers,spacing=2.67):
            for j,w in enumerate(walls(rim)[:-1]):
                n=max(1,round(w.size/spacing))
                pitch=w.size/n
                w.ribbon(glass,.074,1.21,.84,2.42,self.zinc,.17)
                w.ribbon(glass,.18,h-.26,.79,.69,self.white,.28)
                w.ribbon(glass,.38,h-1.056,.53,.136,self.honey,.045)
                w.ribbon(glass,.48,5.27,1.36,.68,self.cement,.19)
                for k in (0,1):
                    w.ribbon(glass,.218,9.41+3.12*k,.275,.156,self.white,.11)
                for m in range(n):
                    x=(m+.5)*pitch
                    w.part(glass,x,.08,3.5,pitch-.097,.159,2.83,
                           self.rng.choice([self.sand,self.tones[6],self.tones[1],self.tones[4]]))
                    w.part(glass,x,.08,.5*(h+4.51),pitch-.123,.188,h-6.381,
                           self.rng.choice([self.sea,self.glass,self.tones[7],self.azure,self.azure]))
                    # The foyer is a backdrop. Balcony edges, door frames
                    # and staggered pools of light read through the glass.
                    w.part(glass,x,.205,10.021,pitch-.21,.168,.134,self.zinc)
                    if (j+3*m)%8 in (1,2,3,7):
                        w.part(glass,x,.207,8.229,pitch-.29,.146,.216,
                               self.honey if (j+m)%7==2 else self.amber)
                        w.part(glass,x-.42,.214,7.096,.146,.151,2.285,self.zinc)
                    w.part(glass,x,.258,3.446,.095,.31,2.946,self.bronze)
                    if (j+3*m)%4==0:
                        w.part(glass,x,.326,1.721,pitch-.28,.126,2.41,self.glass)
                        w.part(glass,x,.41,3.1,pitch-.27,.23,.39,self.honey)
                        w.part(glass,x,.494,1.589,.082,.106,2.44,self.zinc)
                        w.part(glass,x+.229,.57,1.245,.054,.132,.553,self.bronze)
                        w.part(glass,x-.229,.57,1.245,.054,.132,.553,self.bronze)
                    w.part(glass,pitch*m,.25,.5*h+.4,.202,.411,h-1.88,self.eave)
                    if (j*n+m)%piers==0:
                        a=w.p(pitch*m,1.38,.22)
                        glass.rod(a,a+UP*(h-.36),.531,self.white,12,.447)
                        glass.rod(a,a+UP*1.17,.659,self.cement,12)
                        glass.rod(a+UP*(h-1.24),a+UP*h,.61,self.white,12,.79)
                        w.part(glass,pitch*m,1.94,h-.65,.62,4.2,.515,self.zinc)
                        w.part(glass,pitch*m,1.38,h-.962,.822,.815,.12,self.honey)
                w.ribbon(glass,1.48,h-.211,4.721,.496,self.cement,.21)
                w.ribbon(glass,3.85,h-.2,.26,.557,self.white,.105)
                w.ribbon(glass,1.23,.257,6.21,.347,self.sand,.31)
        # Classic semicircle over the promenade.
        c=Vector((-247,-49.76,0))
        d=Vector((.945,.327,0))
        v=UP.cross(d)
        arc=[c-d*(29.25*cos(pi*k/24))-v*(18.15*sin(pi*k/24)) for k in range(25)]
        hall.deck(arc,-.187,13.93,self.glass)
        crown.deck(arc,13.93,14.68,self.eave,1.016)
        arcade(arc,14.827,2)
        for j in range(0,25,2):
            crown.between(c+UP*14.69,arc[j]+UP*14.69,.121,.102,self.zinc)
        # East-facing entrance at Hogan Street.
        rim=[(-188.24,-35.77),(-165.7,-37.83),(-149.96,-36.41),(-144.17,-32.9)]
        rim+=[(-144.17+4.24*sin(pi*k/10)-10.22*k/10,-32.9+58.15*k/10)
              for k in range(1,11)]
        rim += [(-167.15,29.42),(-192.553,23.3)]
        hall.deck(rim,.08,17.034,self.onyx)
        crown.deck(rim,17.04,17.58,self.zinc,1.012)
        arcade(rim,17.84,3)
        step=Block(rim[6],rim[10])
        for j in range(5):
            step.ribbon(glass,4.22-.39*j,.122+j*.164,4.55-j*.578,.163,self.cement,.41)
        step.ribbon(glass,4.45,5.514,8.3,.683,self.eave,.85)
        step.ribbon(glass,8.27,5.06,.19,.229,self.honey,.55)
        # Wide river terrace, repeated downlights and the continuous band
        # wrapping around the south entrance.
        for w in walls(base)[1:5]:
            w.ribbon(hall,1.183,4.413,3.645,.484,self.white)
            w.ribbon(hall,2.95,4.238,.14,.145,self.amber)
        for k in range(9):
            t=k/8
            w=Block((-203.68,-37.763),(-160.57,-38.11))
            w.part(glass,w.size*t,.48,2.055,.67,.71,4.31,self.white)
        # Glazing lantern above the east vestibule. Skirting at grade
        # brings the foundations down to the plane of the quay.
        hall.deck(base,-.12,.184,self.iron)
        hall.deck(shell,-.11,.185,self.iron)
        hall.deck(rim,-.15,.201,self.zinc)
        hall.deck(tower,-.16,.136,self.iron)
        for k in range(7):
            p=Vector((-174.83+.757*k,-4.18+3.991*k,0))
            crown.block(p+UP*17.91,(6.08,3.794,.73),self.iron,.15)
            crown.block(p+UP*18.262,(5.93,3.671,.15),self.sea,.15)
            for h in (-1,0,1):
                crown.block(p+Vector((1.687*h,.245*h,18.368)),
                            (.12,3.7,.14),self.eave,.15)
        # Join the roof of the auditorium to the service areas.
        for c in (Vector((-226.58,-13.99,16.419)),Vector((-225.31,-18.983,16.41))):
            crown.block(c,(13.06,.56,.286),self.iron,.224)
            for j in range(6):
                q=c+Vector((1.861*(j-2.5),.423*(j-2.5),.18))
                crown.block(q,(1.581,.888,.26),self.eave,.224)
        # Roof hatches and the enclosed dimmer room at Water Street.
        crown.block((-262.64,-18.23,26.519),(6.356,19.908,1.09),self.eave,-.26)
        for k in range(6):
            crown.block((-264.6+.78*k,-25.15+2.913*k,27.115),
                        (5.516,2.671,.204),self.slate,-.26)
        hall.finish()
        glass.finish()
        crown.finish()


    def enterprise(self):
        # The polar axes of the tower are diagonal to the Water Street block.
        center=Vector((-178.1,105.49,0))
        root=self.root("225 Water  /  One Enterprise Center",center)
        wall=Section(self,"One Enterprise  /  Corner piers",center,root)
        roof=Section(self,"One Enterprise  /  Blue crown",center,root)
        atrium=Section(self,"One Enterprise  /  Winter garden",center,root)
        t=.592
        outline=[(-15.82,-21.13),(15.82,-21.13),(21.13,-15.82),(21.13,15.82),
                 (15.82,21.13),(-15.82,21.13),(-21.13,15.82),(-21.13,-15.82)]
        rot=Matrix.Rotation(t,3,'Z')
        poly=[center+rot@Vector((x,y,0)) for x,y in outline]
        main=walls(poly)
        wall.deck(poly,-.17,81.26,self.onyx)
        self.offices("One Enterprise",root,poly,8.,3.647,20,1.78,1.184,
                     self.zinc,self.eave,.265,4)
        for i,w in enumerate(main):
            for x in (0,w.size):
                w.part(wall,x,.306,44.412,.639,.669,73.39,self.white)
                w.part(wall,x,.66,44.412,.09,.061,73.39,self.cool)
            if i%2:
                w.ribbon(wall,.341,44.481,.286,73.101,self.glass,-.447)
                for dx in (-1,1):
                    w.part(wall,w.size*.5+dx*2.48,.56,44.51,.334,.29,73.34,self.zinc)
                w.ribbon(wall,.388,5.,.413,8.44,self.azure,-.307)
            else:
                w.ribbon(wall,.271,80.91,.83,1.747,self.white,.41)
                w.ribbon(wall,.443,79.19,.795,.19,self.cool,.41)
                for j in range(9):
                    w.part(wall,w.size*j/8,.61,77.027,.311,.66,6.73,self.white)
                for j in range(18):
                    w.part(atrium,(j+.5)*w.size/18,.147,4.042,w.size/18-.15,.299,7.9,
                           self.rng.choice([self.amber,self.sand,self.tones[6],self.tones[2]]))
                w.ribbon(atrium,.716,8.334,2.2,.921,self.eave,.77)
                w.ribbon(atrium,1.78,7.86,.139,.175,self.honey,.82)
                for j in range(5):
                    w.part(atrium,w.size*j/4,.682,4.211,.811,1.06,8.51,self.white)
        # Crowning planes of reflective glass and a smaller flat service roof.
        cap=[center+(p-center)*.503 for p in poly]
        roof.deck(cap,89.78,90.414,self.eave)
        for i,w in enumerate(main):
            z=walls(cap)[i]
            a=w.a+UP*81.2
            b=w.b+UP*81.2
            c=z.b+UP*90.13
            d=z.a+UP*90.13
            roof.panel(a,b,c,d,self.azure if i in (0,4,6,7) else self.glass)
            n=15 if i%2==0 else 4
            for j in range(n):
                u=j/n
                a1=a.lerp(b,u)
                b1=d.lerp(c,u)
                roof.between(a1,b1,.107,.124,self.eave if j not in (0,n-1) else self.marine)
            for j in range(1,6):
                roof.between(a.lerp(d,j/6),b.lerp(c,j/6),.122,.084,self.iron)
            z.ribbon(roof,.041,90.43,.331,.295,self.cool,.11)
        self.rooftop(roof,(-178.1,105.49,90.4),10.4,7.41,t)
        for i in [0,2,4,6]:
            self.beacon(roof,cap[i]+UP*90.5,1.81)
        self.beacon(roof,center+UP*92.01,6.312)
        # Hotel to the west. Alternating illuminated suites and curtain returns.
        hotel=[(-254.,76.604),(-229.32,76.604),(-229.32,150.48),(-254.,150.48)]
        hroot=self.root("245 Water  /  Omni",(-241.66,113.53,0))
        lodge=Section(self,'Omni  /  Tower and balcony recesses',hroot.location,hroot)
        lodge.deck(hotel,-.164,61.71,self.slate)
        lodge.deck(hotel,60.58,62.31,self.sand,1.02)
        screen=Section(self,'Omni  /  Room fronts and reveals',hroot.location,hroot)
        for i,w in enumerate(walls(hotel)):
            if i%2==0:
                w.ribbon(lodge,.431,34.416,.992,53.07,self.sand,.65)
                for k in (-1,0,1):
                    w.part(lodge,w.size*.5+k*2.311,1.063,34.38,2.051,.427,52.66,
                           self.glass if k==0 else self.ochre)
                for k in range(13):
                    w.part(lodge,w.size*.5,1.33,13.397+3.767*k,1.784,.131,1.681,
                           self.rng.choice([self.onyx,self.sea,self.tones[6]]))
                w.ribbon(lodge,.566,5.,1.076,6.181,self.ochre)
                continue
            # Hotel ballroom and service transom above a two-storey podium.
            w.ribbon(lodge,.156,9.713,.616,3.417,self.sand,.154)
            w.ribbon(lodge,.59,9.412,.47,2.04,self.glass,.139)
            w.ribbon(lodge,.72,10.937,.32,.147,self.ochre,.111)
            w.ribbon(lodge,.91,8.363,.639,.313,self.cement,.175)
            n=19
            pitch=w.size/n
            w.ribbon(screen,.275,12.038,.78,1.148,self.sand,.329)
            w.ribbon(screen,.67,11.969,.079,.39,self.ochre,.31)
            w.ribbon(lodge,.099,5.111,.446,7.65,self.tones[4])
            for k in range(n):
                w.part(lodge,pitch*k,.813,9.791,.677,.491,3.417,self.sand)
                w.part(lodge,pitch*(k+.5),.837,9.917,3.021,.084,.193,
                       self.tones[4] if k%6<3 else self.slate)
                w.part(screen,pitch*k,.32,13.493,1.077,.77,3.768,self.sand)
                w.part(screen,pitch*k,.732,13.564,.084,.093,3.768,self.cement)
                if k%3==0:
                    w.part(lodge,pitch*k,.487,4.156,1.045,1.266,8.164,self.white)
                for j in range(13):
                    m=self.onyx if self.rng.random()<.523 else self.rng.choice(self.tones[:8])
                    w.part(lodge,(k+.5)*pitch,.064,13.837+j*3.767,pitch-.82,.16,2.51,m)
                w.part(screen,(k+.5)*pitch,.298,13.716,.146,.32,2.53,self.iron)
            w.part(screen,w.size,.32,13.493,1.077,.76,3.768,self.sand)
            w.ribbon(lodge,.413,60.99,1.1,.56,self.cement)
            w.ribbon(lodge,.979,60.761,.124,.151,self.amber)
        for i in (-1,1):
            self.rooftop(lodge,(-241.22,113.+22*i,62.4),14.449,8.52,pi/2)
            self.beacon(lodge,(-231.,113.+35*i,62.32),2.81)
        lodge.block((-241.7,113.6,64.13),(13.,29.5,4.153),self.cement)
        lodge.block((-241.7,113.6,66.38),(14.1,30.47,.62),self.eave)
        # The low podium ties both buildings back to the street.
        podium=[(-254.83,72.6),(-193.25,72.6),(-192.5,101.4),(-181.17,118.99),
                (-194.6,143.12),(-255.03,143.12)]
        atrium.deck(podium,-.132,6.792,self.iron)
        atrium.deck(podium,6.77,7.228,self.cement)
        for w in walls(podium):
            n=max(1,round(w.size/4.11))
            for k in range(n):
                w.part(atrium,w.size*(k+.5)/n,.28,3.41,w.size/n-.36,.6,5.316,
                       self.rng.choice([self.tones[8],self.sand,self.tones[6],self.sea]))
                w.part(atrium,w.size*k/n,.72,3.272,.565,1.,6.54,self.cement)
            w.ribbon(atrium,.784,6.495,1.984,.379,self.sand,.266)
            w.ribbon(atrium,1.79,6.303,.167,.157,self.amber)
        atrium.block((-221.71,83.83,7.272),(11.184,9.374,.184),self.white)
        atrium.block((-221.71,83.83,7.381),(9.46,7.882,.087),self.marine)
        # Small pool enclosure above the ballroom with light from below.
        for sign in (-1,1):
            atrium.block((-221.71+5.92*sign,83.83,7.582),(.237,10.589,.743),self.zinc)
            atrium.block((-221.71,83.83+5.05*sign,7.691),(11.82,.243,.977),self.iron)
            for j in range(5):
                atrium.block((-225.3+1.72*j,83.83+sign*3.89,7.433),(1.043,.117,.083),self.honey)
        wall.finish()
        roof.finish()
        atrium.finish()
        lodge.finish()
        screen.finish(13,3.767)


    def promenade(self):
        # Preserve the two original octagonal shelters. Open up the old
        # uninterrupted sea wall at the landings and add the intervening
        # river terrace at the foot of the performing arts centre.
        root=self.root("Water Street  /  Northbank promenade",(-208,-85,0))
        quay=Section(self,"Northbank  /  River terrace and columns",root.location,root)
        trim=Section(self,"Northbank  /  Belvedere lanterns and balusters",root.location,root)
        land=Section(self,"Northbank  /  Foyer plaza and gardens",root.location,root)
        copper=self.mat('Weathered copper','#38676d',.149,.364,.47)
        dark=self.mat('Dark copper','#1c4848',.131,.45,.4)
        leaf=self.mat('River lawn','#3b5129',.075,.71,.0)
        paver=self.mat('Terrazzo','#ab8c7a',.107,.52,.11)
        pavement=self.mat('Apron','#977d70',.091,.48,.0)
        north=UP.orthogonal().normalized()
        axis=UP.cross(north)
        for x,y,r,n,full in [(-125.71,margin(-125.71)-6,12.7,8,True),
                             (-284,margin(-284)-6,12.7,8,True),
                             (-207.4,-83.9,15.4,24,False)]:
            c=Vector((x,y,0))
            def pos(k,radius,z):
                t=2*pi*k/n
                return c+(cos(t)*north+sin(t)*axis)*radius+UP*z
            if not full:
                quay.rod(c-UP*2.311,c-UP*.271,r-.71,self.iron,n)
                quay.rod(c-UP*.272,c+UP*.102,r,self.cement,n)
                quay.rod(c+UP*.102,c+UP*.125,r-.469,paver,n)
                quay.rod(c+UP*.125,c+UP*.133,r-1.699,self.sand,n)
                for k in range(16):
                    t=pi*k/8
                    p=c+Vector((cos(t),sin(t),0))*11.057
                    quay.rod(p+UP*.131,p+UP*.139,.574,paver,10)
            else:
                # Flashing and lit timber soffit under the existing roof.
                trim.rod(c+UP*5.981,c+UP*6.143,7.438,copper,n)
                trim.rod(c+UP*5.938,c+UP*5.986,7.391,self.honey,n)
                trim.rod(c+UP*5.891,c+UP*5.939,7.326,dark,n)
                trim.rod(c+UP*10.91,c+UP*11.17,.603,copper,n,.294)
                trim.rod(c+UP*11.16,c+UP*12.2,.108,self.bronze,n,.037)
                for i in range(8):
                    trim.between(pos(i,7.38,6.13),pos(i,.486,10.977),.121,.103,copper)
                    trim.between(pos(i+.5,4.9,5.91),pos(i+.5,.12,5.913),.143,.237,self.white)
                    p=pos(i+.5,5.51,5.582)
                    trim.rod(p-UP*.16,p+UP*.51,.178,self.honey,8,.237)
                    trim.rod(p-UP*.195,p-UP*.139,.197,self.bronze)
                    trim.rod(p+UP*.421,p+UP*.52,.234,self.bronze)
                trim.rod(c+UP*.101,c+UP*.119,4.387,paver,n)
            for k in range(n):
                a,b=pos(k,r-.39,0),pos(k+1,r-.39,0)
                t=(a+b)*.5
                if t.y>margin(t.x)-.225:continue
                w=Block(a,b)
                w.ribbon(trim,.008,.171,.224,.211,self.cement,.042)
                w.ribbon(trim,0,1.131,.172,.136,copper,.049)
                w.ribbon(trim,0,.346,.128,.12,copper,.049)
                w.ribbon(trim,0,.106,.246,.081,self.ochre,.031)
                count=max(1,round(w.size/2.446))
                for m in range(count+1):
                    d=w.size*m/count
                    w.part(trim,d,0,.666,.167,.157,1.067,dark)
                    if m<count:
                        w.part(trim,d+w.size/(2*count),.137,.133,.5,.058,.096,self.amber)
                        for l in range(1,10):
                            w.part(trim,d+l*w.size/(count*10),0,.724,.037,.041,.772,dark)
                for i in range(2):
                    q=w.p((i+.5)*w.size*.5,-.012,-1.03)
                    trim.rod(q-UP*1.046,q+UP*1.14,.236,self.iron,10)
                if k%2==1:
                    q=w.p(w.size*.5,-.31,0)
                    trim.rod(q+UP*.089,q+UP*3.872,.087,copper,8,.057)
                    trim.rod(q+UP*3.63,q+UP*3.864,.142,dark)
                    trim.rod(q+UP*3.86,q+UP*4.339,.153,self.taxi,8,.226)
                    trim.rod(q+UP*4.34,q+UP*4.59,.298,copper,8,.046)
        # Planted strips are cut at the three access paths.
        for a,b in [(-425,-389),(-384,-346),(-340,-301),(-273,-224),
                    (-191,-155),(-152,-137)]:
            line=[a+(b-a)*k/8 for k in range(9)]
            path=[(x,margin(x)+5.14) for x in line]
            garden=[(x,margin(x)+12.61+min(4.1,1.78*(1-cos((x-a)*pi*2/(b-a))))) for x in line]
            poly=path+garden[::-1]
            land.deck(poly,-.013,.147,self.sand)
            land.deck(poly,.147,.193,leaf,.955)
            for w in walls(path)[:-1]:
                w.ribbon(land,.063,.227,.171,.192,self.cement,.026)
                w.ribbon(land,.182,.214,.061,.047,self.amber,.012)
        # Curved loading/drop-off loop and low radial planters next to the
        # concert auditorium. Cut lawns follow the outer river walk.
        c=Vector((-299.1,-86.1,0))
        land.rod(c,c+UP*.064,14.638,pavement,32)
        land.rod(c+UP*.064,c+UP*.093,12.94,paver,32)
        land.rod(c+UP*.093,c+UP*.105,11.93,self.slate,32)
        land.rod(c+UP*.105,c+UP*.354,6.243,self.sand,32)
        land.rod(c+UP*.354,c+UP*.381,5.712,leaf,32)
        land.rod(c+UP*.381,c+UP*.55,2.072,self.cement,20)
        for k in range(14):
            d=k*pi/7
            p=c+Vector((cos(d),sin(d),0))*5.97
            land.rod(p+UP*.311,p+UP*.959,.106,self.iron,8)
            land.rod(p+UP*.854,p+UP*1.008,.121,self.taxi,8)
        for a,b in [((-299,-86),(-342,-18)),((-342,-18),(-348,50))]:
            w=Block(a,b)
            w.ribbon(land,0,.024,8.781,.051,self.iron,.82)
            for side in (-1,1):
                w.ribbon(land,4.58*side,.108,.543,.237,self.cement,.71)
            for k in range(round(w.size/4.)):
                w.part(land,k*4+.5,0,.057,1.81,.119,.013,self.white)
        plaza=[(-322.,-8.),(-274.,-1.),(-176.,7.),(-158.,32.),(-158.,46.),(-325.,46.)]
        land.deck(plaza,-.012,.083,paver)
        for j in range(12):
            land.block((-242.17,19.15+j*2.38,.092),(164.03,.084,.023),pavement)
        for j in range(39):
            land.block((-321.61+j*4.23,33.36,.095),(.087,25.131,.031),self.ochre)
        # Recessed pools of light under the raised planter lips.
        for j in range(3):
            for i in range(12):
                x=-317.+i*13.6
                if abs(x+265)<12.18:continue
                q=Vector((x,22.+j*8.7,0))
                land.rod(q+UP*.067,q+UP*.337,2.848,self.cement,12)
                land.rod(q+UP*.151,q+UP*.205,2.887,self.amber,12)
                land.rod(q+UP*.337,q+UP*.37,2.527,leaf,12)
                if j==2:
                    land.rod(q+UP*.29,q+UP*6.3,.116,dark,8,.081)
                    land.rod(q+UP*6.3,q+UP*6.82,.231,self.taxi,8,.327)
                    land.rod(q+UP*6.82,q+UP*7.121,.39,copper,8,.041)
        quay.finish()
        trim.finish()
        land.finish()


    def prepare(self):
        # Use only complete connected components. The former context model
        # batches many independent boxes in a common mesh.
        def prune(name,criterion,required=True):
            obj=self.scene.objects.get(name)
            if not obj and not required:
                return
            assert obj and obj.matrix_world==Matrix.Identity(4),name
            bm=bmesh.new()
            try:
                bm.from_mesh(obj.data)
                remove=[]
                for v in bm.verts:v.tag=False
                for v in bm.verts:
                    if v.tag:continue
                    component=[v]
                    v.tag=True
                    for vertex in component:
                        for edge in vertex.link_edges:
                            other=edge.other_vert(vertex)
                            if not other.tag:
                                other.tag=True
                                component.append(other)
                    p=sum((t.co for t in component),Vector((0,0,0)))/len(component)
                    if criterion(p.x,p.y,p.z,component):remove.extend(component)
                if required:
                    assert 0<len(remove)<len(bm.verts),(name,len(remove))
                if remove:
                    bmesh.ops.delete(bm,geom=remove,context='VERTS')
                    bm.to_mesh(obj.data)
                    obj.data.update()
                print('Water St   /',name,len(remove),'vertices retired')
            finally:
                bm.free()

        prune('West Bay | office district',lambda x,y,*r:-207<x<-144 and 78<y<150)
        prune('Water Street   |   sunshades and crowns',lambda x,y,*r:-246<x<-141 and 0<y<152)
        prune('West skyline • concrete catches and amber crowns',lambda x,y,*r:-241<x<-155 and 3<y<64)
        prune('Water Street   |   extension beyond the Landing',
              lambda x,y,*r:-349<x<-250 and -2<y<171)
        prune('West   |   disappearing city lights',lambda x,y,*r:x>-600 and y<209,False)
        prune('Street datum • Independent and Bay',lambda x,y,*r: -283.1<x<-266.9 and -91<y<48.6,False)
        prune('Street datum • gardens',lambda x,y,*r:-163<x<-137 and -66<y<41,False)
        # Stop the original floating wharf at the first viewing platform.
        # Preserve the pavilions and all parts of the access bridges.
        # The west lawn was initially a level rectangle. On the plan its
        # east corner crossed the bulkhead. Shear that one strip to follow
        # the shore, retaining a clear path between the lawn and the wall.
        green=self.scene.objects.get('Street datum • gardens')
        if green:
            pts=[v for v in green.data.vertices if
                 -509<v.co.x<-439 and -189<v.co.y<-177 and v.co.z<.2]
            assert len(pts)==8,len(pts)
            for v in pts:
                v.co.y+=margin(v.co.x)-margin(-474)
            assert min(v.co.y-margin(v.co.x) for v in pts)>4.91
            green.data.update()
        mooring=self.scene.objects.get('Floating dock • tide guide posts')
        if mooring:
            boundary=next(v.index for v in mooring.data.vertices if abs(v.co.z+2.31)<.0005)
            prune(mooring.name,lambda x,y,z,part:
                   x<-114.03 and part[0].index<boundary)
        prune('Riverwalk • promenade',lambda x,y,*r:(-135.05<x<-117.05 or
              -222.06<x<-198.06 or -294.06<x<-270.06) and y<margin(x)+2.3,False)
        # Move the displaced parking, including parked vehicles and lights.
        lots=[('(-296, 4.01)',-296,4.01,36.,35.87,-186.,-63.01),
              ('(-398, -20)',-398.,-20.,27.75,51.31,6.45,0.)]
        for suffix,cx,cy,w,h,u,v in lots:
            po=self.scene.objects.get('Paved parking • '+suffix)
            if po:
                po.location+=Vector((u,v,0))
                po['Lot centre in metres']=(cx+u,cy+v)
        # Re-aim the existing façade fixtures instead of cloning lights.
        lights=[
            ((-276.,-69.,5.6),(-284.,-80.,0.)),
            ((-243.,-70.4,5.1),(-240.,-76.,0.)),
            ((-165.,-42.3,5.3),(-165.,-47.,0.)),
            ((-135.,-10.,5.6),(-129.5,-11.,0.)),
            ((-243.,70.3,6.2),(-243.,66.4,0.)),
            ((-208.,70.3,6.2),(-208.,66.4,0.)),
            ((-157.5,87.5,7.1),(-150.,80.,0.)),
            ((-151.,111.2,7.1),(-145.,112.8,0.))]
        def point(o,p,target):
            o.location=vec(p)
            o.rotation_euler=(vec(target)-o.location).to_track_quat('-Z','Y').to_euler()
        rr=random.Random(5042017)
        lotcounts=[0,0]
        for o in sorted(self.scene.objects,key=lambda v:v.name):
            x,y,z=o.location
            if o.name.startswith(('Lot • flood','On the lot')):
                for i,(_,cx,cy,w,h,u,v) in enumerate(lots):
                    if abs(x-cx)<w and abs(y-cy)<h:
                        o.location+=Vector((u,v,0))
                        lotcounts[i]+=1
                        break
            elif o.name.startswith('Water Street • spill'):
                i=int(o.name.split('.')[-1]) if '.' in o.name else 0
                point(o,*lights[i])
                o.data.size=min(o.data.size,13.44)
            elif o.name.startswith('Sign • wall grazing') and -231<x<-171 and y<10.:
                w=Block((-388.95,-117.2),(-344.,-101.4))
                d=7.74 if x<-200 else 36.51
                point(o,w.p(d,3.21,65.42),w.p(d,.236,70.8))
                o.data.energy=706
            elif o.name.startswith('Pilot lamp • dock') and x<-114.:
                q=[(-125.71,-69.9),(-284.,-124.1),(-207.4,-97.5),(-202.3,-96.5)]
                a,b=q[int(round((x+135)/6))%4]
                o.location=(a,b,.654)
            elif o.name.startswith('Wharf • marker') and -295<x<-270:
                o.location=(-298,margin(-298)+1.48,4.139)
            elif o.name.startswith('Honey • acorns') and -135.05<x<-117.05:
                o.location=(-117,margin(-117)+1.12,4.063)
            elif o.name.startswith('Oak • '):
                if -163.<x<-138. and -39<y<28.:
                    o.location=Vector((x-rr.uniform(18.,123.),rr.uniform(34.,44.),.09))
                elif -261<x<-152 and 107<y<123:
                    o.location=(x,rr.uniform(157.,166.),0.)
                elif -295<x<-276 and -108<y<-89:
                    o.location=(-317.2,margin(-317.2)+9.28,0.)
            elif o.name.startswith('Palm • Promenade'):
                if -196<x<-160 and 70<y<142:
                    o.location=(x-13.,rr.uniform(153.,176.),.003)
                elif -223<x<-195 and -95<y<-66:
                    o.location=(x+17.6,margin(x+17.6)+5.78,.003)
                elif -296<x<-275 and -116<y<-91:
                    o.location=(x-18,margin(x-18)+5.95,.003)
        print('Water St   /   parking details',lotcounts,flush=True)


# Existing north-bank survey line, local subset. Z = 0 is the walk.
def margin(x):
    bank=[(-550,-230),(-464,-188),(-392,-154),(-316,-121),(-257,-96),
          (-180,-69),(-120,-51),(-95,-44),(-75,-39),(-51,-34.8),(-30,-31.8),
          (-12,-30.34),(2,-30.25),(42,-30.56),(123,-31.1),(165,-31.2),(300,-29.3),
          (398,-30),(629,-35),(920,-8),(1840,-4)]
    for (a,b),(A,B) in zip(bank,bank[1:]):
        if a<=x<=A:return b+(x-a)*(B-b)/(A-a)
    return -320. if x<-550 else -4.


def install(scene):
    before=len(scene.objects)
    builder=Quay(scene)
    builder.prepare()
    builder.railway()
    builder.theatre()
    builder.enterprise()
    builder.promenade()
    bpy.context.view_layer.update()
    scene['Water Street revision']='2017 aerial • 2018 reconstruction'
    print('Water St new objects',len(scene.objects)-before)
    check(scene)


def check(scene):
    group=scene.collection.children.get(NAME)
    assert group and scene.get('Water Street revision')
    assert len([o for o in group.objects if o.type=='FONT'])==2
    assert len([m for o in group.objects for m in o.modifiers if m.type=='ARRAY'])==3
    sign=group.objects['CSX']
    pos=sign.matrix_world.translation
    assert -369<pos.x<-348 and -116<pos.y<-91 and 68<pos.z<73,tuple(pos)
