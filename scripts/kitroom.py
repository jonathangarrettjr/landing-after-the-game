"""Riser fitting. Shell depth, throne and folding hardware; two real
heel pivots for the player, and a felt beater driven from the score.
Geometry in the functions below is in millimetres in the drummer's axes.
"""
import bpy,bmesh,numpy as np
from math import sin,cos,tau,pi
from mathutils import Vector, Matrix
from soundboard import lines,world,edit,smooth
from soundcheck import points,Workshop,soften
from downbeats import hits

D=np.array([-625.,-16047.,1433.])
ORIGIN=D+[0.,-6260.,0.]
Y=426.
HEIGHT=16.25
FEET={'hat':-227.,'kick':215.}
HINGE=(28.,767.,129.)

def rotate(q,angle):
    return q@np.array([[cos(angle),sin(angle)],[-sin(angle),cos(angle)]])

def shells(o,centre):
    pieces=lines(o)
    assert len(pieces)==124 and len(o.data.vertices)==2908
    p=world(o)-centre
    # Shallow bass drum. The front head, legs, mic and rack remain fixed.
    for j in [0,1,*range(4,20,2)]:
        ix=pieces[j][0]
        row=ix[p[ix,1]<714.]
        p[row,1]+=163.
    # A piccolo snare. Leave enough space for the knees, including the
    # protruding hoop. Keep the strike surface at its original elevation.
    for j in [73,74,*range(77,93,2)]:
        ix=pieces[j][0]
        row=ix[p[ix,2]<583.]
        p[row,2]+=58.5
    ax=pieces[65][0]
    p[ax[p[ax,2]>510],2]+=51.
    # Give the left boot a clear line through the tripod.
    ix=np.concatenate([q[0] for q in pieces[117:123]])
    p[ix,:2]=rotate(p[ix,:2]-[-454.,521.],pi/3.)+[-454.,521.]
    edit(o,p+centre)
    o['Riser service']='Piccolo snare • offset pedal • 319 mm kick shell'
    o['Strike surface (mm)']=693.

def seat(o,centre):
    data=lines(o);p=world(o)-centre
    assert len(data)==13
    top=data[4][0]
    p[top[p[top,2]>300.],2]=364.
    # The pad includes 4.5 mm of extra foam under the fitted trousers.
    pad=data[12][0]
    p[pad,2]=np.where(p[pad,2]>400.,403.5,336.)
    edit(o,p+centre)
    # The sewn side of the cushion is one strip. Keep the top and
    # bottom surfaces flat and use radial shading around the perimeter.
    side=[f for f in o.data.polygons if len(f.vertices)==4 and min(f.vertices)>=214]
    assert len(side)==24
    for face in side:face.use_smooth=True
    o.data.update()
    o['Seat']='403.5 mm at playing height'

class Metal(Workshop):
    def tube(self,u,v,r,mat,n=18,r2=None):
        u=np.asarray(u,dtype=float);v=np.asarray(v,dtype=float)
        d=v-u;d/=np.linalg.norm(d)
        a=np.cross(d,[0.,0.,1.] if abs(d[2])<.95 else [1.,0.,0.]);a/=np.linalg.norm(a)
        b=np.cross(d,a);k=len(self.v)
        for pos,size in [(u,r),(v,r2 if r2 is not None else r)]:
            for i in range(n):
                t=i*tau/n
                self.v.append(tuple(pos+size*(cos(t)*a+sin(t)*b)))
        self.face(reversed(range(k,k+n)),mat)
        self.face(range(k+n,k+2*n),mat)
        for i in range(n):
            l=k+i;h=k+(i+1)%n
            self.face((l,h,h+n,l+n),mat)
    def conduit(self,nodes,r=3.2,mat='cord'):
        for a,b in zip(nodes,nodes[1:]):self.tube(a,b,r,mat,12)
    def around(self,y,z,R,y2,r,key,n=48):
        a=np.arange(n)*tau/n
        i=len(self.v)
        for h,s in [(y,R),(y2,R),(y2,r),(y,r)]:
            self.v.extend(zip(s*np.cos(a),np.full(n,h),z+s*np.sin(a)))
        for j in range(4):
            k=i+n*j;h=i+n*((j+1)%4)
            for j0 in range(n):
                j1=(j0+1)%n
                self.face((k+j0,k+j1,h+j1,h+j0),key)

def ferrules(objects,centre,m):
    # Rubber feet load the surface of the 3 mm thick rug. The original
    # stands were formed with rounded tips; press the lowest ring flat.
    count=0;plugs=0
    for ob in objects:
        data=lines(ob);p=world(ob)-centre
        for i,(ix,name) in enumerate(data):
            lo,hi=p[ix,2].min(),p[ix,2].max()
            if len(ix)==34 and name.endswith('Cables and grille') and abs(lo-9.)<.07 and abs(hi-41.)<.07:
                p[ix,2]=np.interp(p[ix,2],[9.,12.1,20.1,29.9,41.],[2.49,2.81,8.72,23.34,34.21])
                count+=1
            if ob.name.startswith('Backline') and len(ix)==34 and name.endswith('Cables and grille') and abs(lo+7.)<.12:
                p[ix,2]=np.interp(p[ix,2],[-7.,-2.99,7.5,20.5,35.],[2.44,2.728,6.813,22.13,35.])
                count+=1
            if (ob.name.startswith('Band | drum shells') and i in (21,43,113,114,115)) or (ob.name.startswith('Backline') and i in (306,307,308)):
                q=p[ix]
                x,y,z=q[q[:,2]<39.].mean(0)
                assert 10.<z<25.
                wide=abs(x)>300 and y>800 and y<1100
                m.round(x,y,5.35,19.88 if wide else 15.44,5.4,'cord')
                m.tube((x,y,7.9),(x,y,23.),19.3 if wide else 15.,'cord',20,16.8 if wide else 11.5)
                plugs+=1
        edit(ob,p+centre)
    assert count==24 and plugs==8,(count,plugs)

def frame_parts(m):
    # Angled T-rods and lugs are already on the shells. Complete the
    # batter side with a head, a wear patch and a thin chrome return.
    m.tube((0,801.5,321),(0,806.,321),285.,'head',64)
    m.around(800.,321.,300.,806.3,281.,'metal',64)
    m.tube((28,800.65,321),(28,802.,321),44.,'tin',40)
    m.tube((28,800.5,321),(28,800.91,321),36.,'head',40)
    # Rod under the snare and three adjustable basket arms.
    for i in range(3):
        a=pi/2.+tau*i/3
        m.tube((0,423.,576.),(126*cos(a),423+126*sin(a),609.),6.,'metal')
    m.round(0,423.,576.,22.,32.,'tin')
    # The bass shaft passes across to the playing foot, as on a double
    # pedal. A separate control line serves the off-axis hat stand.
    m.tube((1,767,129),(275,767,129),7.,'metal')
    for x in [25.,87.,157.,215.,264.]:
        m.tube((x-14.,767.,129.),(x+14.,767.,129.),10.5,'tin',10)
        m.tube((x+6.,767.,129.),(x+8.,767.,129.),11.5,'cord',18)
    for x in [4.,49.,161.,269.]:
        m.box(x,766.,70.,15.,14.,120.,'tin')
        m.tube((x-10.,767.,129.),(x+10.,767.,129.),18.,'metal',24)
        m.tube((x-11.,767.,129.),(x+11.,767.,129.),11.5,'cord',18)
        m.box(x,771.,9.,37.,53.,12.,'metal')
        for y in (752.,789.):m.round(x,y,17.,4.9,6.,'cord',6)
    m.box(28.,776.,6.5,79.,46.,7.,'cord')
    m.box(-454.,521.,11.3,71.,82.,16.6,'cord')
    m.round(-454.,521.,36.,29.,41.,'tin')
    m.box(-259.,758.,43.,39.,35.,80.,'metal')
    m.conduit([(-259.,758.,55.),(-314.,746.,42.),(-353.,719.,27.),(-384.,681.,12.),
               (-403.,627.,8.),(-412.,566.,16.),(-432.,536.,32.),(-454.,521.,38.)],5.4)
    for side,x in FEET.items():
        # Receiver for the variable-height linkage at the end of the blade.
        off=0. if side=='kick' else -31.
        t=x+off
        m.box(t,762.,9.,88.,49.,11.,'cord')
        m.box(t,779.,47.,44.,13.,83.,'tin')
        m.box(t,758.,87.,43.,46.,14.,'cord')
        m.box(t,755.,90.,28.,32.,29.,'tin')
        if side=='kick':
            m.round(t,763.,114.,8.,34.,'metal')
            m.tube((t-10.,767.,129.),(t+10.,767.,129.),22.,'cord',28)
        # Heel stop and pivot bearings set on the rug.
        left=x+(-3. if side=='kick' else 28.)
        m.box(left,444.,6.6,96.,67.,7.2,'cord')
        m.tube((left-49.,426.,12.),(left+49.,426.,12.),4.5,'metal')
        for z in (-1,1):
            a=left+z*43.
            m.box(a,426.,11.,10.,19.,11.,'tin')
            m.tube((a,426.,12.),(a+z*7.5,426.,12.),3.8,'cord',6)
        for sign in (-1.,1.):
            m.tube((left+sign*33.,454.,6.1),(t+sign*37.,747.,6.1),3.,'metal')

def blade(m,side):
    hat=side=='hat'
    # Wide ribbed board. Origin is the heel axis. The boot sole sits
    # on the high spots on the top links, including in-between frames.
    def off(y):return 28.-.18*y if hat else -5.+.032*y
    ys=[-5.,11.,60.,155.,219.,268.,309.,331.,338.]
    ws=[25.,36.,38.,48.,51.,46.,30.,18.,12.]
    border=[(off(y)+w,y) for y,w in zip(ys,ws)]+[(off(y)-w,y) for y,w in zip(ys[::-1],ws[::-1])]
    m.profile(border,-6.55,-1.4,'tin')
    m.profile([(x*.938,y) for x,y in border],-1.6,-.42,'cord')
    for y in range(12,303,13):
        w=np.interp(y,ys,ws)-5.
        m.box(off(y),y,-.27,w*2.,2.3,.54,'metal')
    for y in (23.,292.):
        for sign in [-1,1]:m.round(off(y)+sign*19.,y,-.44,3.6,.87,'tin',6)
    # A sliding link passes into the receiver at every pedal position.
    tip=-31. if hat else 5.5
    m.box(tip,327.,2.1,26.,16.,13.,'metal')
    m.tube((tip,327.,3.),(tip,327.,69.),6.,'metal',12)
    for i in range(7):m.tube((tip,327.,8.+i*8.),(tip,327.,11.+i*8.),6.85,'cord',16)

def beater(m):
    m.tube((0,0,-37.),(0,0,192.),4.7,'metal',16)
    m.tube((0,0,12.),(0,0,48.),7.8,'tin',6)
    m.tube((0,0,144.),(0,0,167.),6.8,'cord',24)
    m.tube((0,-19.,192.),(0,12.,192.),23.8,'cord',24)
    m.tube((0,-22.,192.),(0,-18.,192.),19.8,'metal',24)
    m.tube((0,11.,192.),(0,26.,192.),23.6,'head',24)
    m.tube((0,26.,192.),(0,33.45,192.),23.6,'head',24,15.3)
    m.tube((-10.,0.,0.),(10.,0.,0.),19.,'cord',28)

def sequence():
    # The right foot plays the score, including the two syncopations
    # over the drum shot. Use a quicker downstroke than release.
    pattern=np.asarray(hits())
    p=[(1.,.33),(62.,.533)]
    for j,k in enumerate(pattern):
        gap=(k-pattern[j-1]) if j else 35
        amp=min(1.,.33+.079*gap)
        lead=min(4.25,gap*.423)
        if gap>10:p.append((float(k-7),.51+.051*cos(j*.91)))
        p.append((k-lead,amp))
        p.append((k-lead*.58,amp*.708))
        p.append((float(k),0.))
        p.append((float(k)+.625,.076))
        p.append((float(k)+min(3.66,.41*(pattern[j+1]-k if j+1<len(pattern) else 20)),.46))
    p.append((3073.,.33))
    assert all(x[0]<y[0] for x,y in zip(p,p[1:]))
    return p

def action(o,q):
    o.animation_data_create()
    a=o.animation_data
    a.action=bpy.data.actions.new('Stage | '+o.name)
    a.action_slot=a.action.slots.new(id_type='OBJECT',name=o.name)
    fc=a.action.fcurve_ensure_for_datablock(o,'rotation_euler',index=0)
    parts=fc.keyframe_points
    parts.add(len(q));parts.foreach_set('co',np.array(q,'f').ravel())
    for k in parts:
        k.interpolation='BEZIER'
        k.handle_left_type='AUTO_CLAMPED';k.handle_right_type='AUTO_CLAMPED'
    fc.modifiers.new('CYCLES')
    fc.update()

def foot(player,o,side):
    from sidefit import regions
    z=regions(player)
    local=points(player.data)
    right=side=='kick'
    suffix='.R' if right else '.L'
    weight=(z=='Leg'+suffix)*(1.-smooth((local[:,2]-152.)/281.))
    shoe=z=='Shoe'+suffix
    assert sum(shoe)==338 and np.all(local[shoe,0]*(1 if right else -1)>100.)
    # Counter-motion on the shin can leave the foot a fraction of a mm
    # off the plate between keys. Resolve both Foot bones in armature
    # space before the pedal transform. These constraints are editable.
    rig=player.parent
    foot=rig.pose.bones['Foot'+suffix]
    rest=foot.bone.matrix_local
    assert not foot.constraints
    for kind,target in [('LOCATION',rest.to_translation()),('ROTATION',rest.to_euler()),('SCALE',(1.,1.,1.))]:
        limiter=foot.constraints.new('LIMIT_'+kind)
        limiter.name='Hold on the board / '+kind.lower()
        limiter.owner_space='POSE'
        if kind=='ROTATION':limiter.euler_order='XYZ'
        for letter,value in zip('xyz',target):
            if kind=='ROTATION':setattr(limiter,'use_limit_'+letter,True)
            for end in ('min_','max_'):
                if kind!='ROTATION':setattr(limiter,'use_'+end+letter,True)
                setattr(limiter,end+letter,float(value))
    weight[shoe]=1.
    vg=player.vertex_groups.new(name='Shoe | '+side+' pedal')
    for value in np.unique(weight):
        if value>.00001:vg.add(np.flatnonzero(weight==value).tolist(),float(value),'REPLACE')
    # The two controller geometries ARE the heels' live transforms.
    # Keep a tiny air gap to avoid coincident faces in the boot tread.
    a=player.modifiers.new('Play / '+side+' pedal','HOOK')
    a.vertex_group=vg.name;a.object=o
    a.falloff_type='NONE';a.strength=1.
    a.matrix_inverse=Matrix.Translation(Vector((-FEET[side]*.001,-Y*.001,-.00130)))
    a.center=Vector((FEET[side]*.001,Y*.001,.00135))

def setup(s):
    kit=s.objects.get('Band | drum shells, cymbals and stands')
    if not kit or kit.get('Riser service'):return
    at=s.frame_current
    player=s.objects['Live • Drums']
    seatbox=s.objects['Band  /  Drum riser, five-piece kit and brass']
    s.frame_set(2689)
    stage=kit.parent
    assert stage and seatbox.parent==stage
    centre=np.asarray(player.matrix_world.translation)*1000.
    assert np.linalg.norm(centre-ORIGIN)<.18,centre
    shells(kit,centre)
    seat(seatbox,centre)
    row=[o for o in s.objects if o.name.startswith('Band  /  Pedal coupling')]
    duplicate=next(o for o in row if len(o.data.vertices)==96 and o.name.endswith('locks'))
    old=next(o for o in row if len(o.data.vertices)==366)
    # The original hat pedal was directly below the bell. Retain the
    # existing clutch and remove just the short footplate under the stand.
    cuts=lines(old)
    indices=np.concatenate([v for v,name in cuts[6:15]])
    assert len(indices)==72
    body=bmesh.new();body.from_mesh(old.data);body.verts.ensure_lookup_table()
    bmesh.ops.delete(body,geom=[body.verts[int(i)] for i in indices],context='VERTS')
    body.to_mesh(old.data);body.free();old.data.update()
    slot={m.name:m for o in [kit,seatbox,old] for m in o.data.materials}
    mats={k:slot["Stage | "+v] for k,v in zip(["cord","head","metal","tin"],
          ["Cables and grille","Ivory","Chromed steel","Aluminium"])}
    m=Metal();frame_parts(m)
    back=next(o for o in s.objects if o.name.startswith('Backline  |  Riser textile'))
    ferrules([kit,seatbox,back]+[q for q in row if q!=duplicate],centre,m)
    duplicate.name='Band | foot linkage and basket'
    duplicate.location=D*.001
    m.blend(duplicate,mats,True)
    soften(duplicate,.42,2)
    group=kit.users_collection[0]
    def make(label,origin,m,points):
        o=bpy.data.objects.new(label,bpy.data.meshes.new(label))
        group.objects.link(o);o.parent=stage
        o.location=(D+np.asarray(origin))*.001
        m.blend(o,mats,True)
        soften(o,.26,2);action(o,points)
        return o
    rhythm=sequence()
    for side,x in FEET.items():
        plate=Metal()
        blade(plate,side)
        if side=='kick':
            data=[(a,h*.0928) for a,h in rhythm]
        else:
            data=[(1.+t*.5,.015*(1.-cos(tau*t/12.))) for t in range(13)]
        o=make('Band | '+side+' pedal',(x,Y,HEIGHT),plate,data)
        o['Drive']=side
        foot(player,o,side)
    m=Metal()
    beater(m)
    k=make('Band | felt beater',HINGE,m,[(a,h*.585) for a,h in rhythm])
    k['Drive']='beater';k['Attacks']=len(hits())
    s.frame_set(at)
    print('Riser fitted',len(hits()),'kick strokes. Heel pivots',FEET,flush=True)
