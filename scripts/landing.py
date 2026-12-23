import bpy, os, sys, random, time, math
from math import *
from mathutils import Vector
from pathlib import Path
scripts=Path(__file__).resolve().parent
root=scripts.parent
os.chdir(root)
for d in ('work','work/logs','studies','renders'):(root/d).mkdir(exist_ok=True,parents=True)
arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
rough='block' in arg
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name='The Landing  |  October 27, 2018'
s.render.engine='CYCLES'
p=bpy.context.preferences.addons['cycles'].preferences
# Building the editable scene needs no CUDA or OptiX runtime.
s.cycles.device='GPU' if 'cpu' not in arg else 'CPU'
s.cycles.samples=6 if rough else 18
s.cycles.use_denoising=True
s.cycles.max_bounces=4
s.cycles.diffuse_bounces=1
s.cycles.glossy_bounces=3
s.cycles.sample_clamp_indirect=5
s.cycles.transparent_max_bounces=8
s.render.resolution_percentage=100
s.render.resolution_x=800
s.render.resolution_y=450
s.render.fps=24
s.render.compositor_device='GPU'
s.render.use_sequencer=False
s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=.39
random.seed(20181027)
def rgb(h):
    if not isinstance(h,str):return tuple(h)[:3]
    h=h.strip('#')
    return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in [0,2,4])
def mat(name,hexcolor,rough=.48,metal=0,emit=0):
    if name in bpy.data.materials:return bpy.data.materials[name]
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    c=(*rgb(hexcolor),1)
    m.diffuse_color=c
    b=m.node_tree.nodes.get('Principled BSDF')
    for k,v in [('Base Color',c),('Roughness',rough),('Metallic',metal),('Emission Color',c),('Emission Strength',emit)]:b.inputs[k].default_value=v
    return m
def node(t,typ,x,y):
    n=t.nodes.new(typ);n.location=x,y;return n
def link(t,src,out,dst,inp):t.links.new(src.outputs[out],dst.inputs[inp])
def ramp(n,cols):
    r=n.color_ramp;r.elements.remove(r.elements[1])
    for i,(pos,col) in enumerate(cols):
        e=r.elements.new(pos) if i else r.elements[0];e.position=pos;e.color=(*rgb(col),1)
world=s.world=bpy.data.worlds.new('Indigo • St. Johns')
world.use_nodes=True
t=world.node_tree
b=t.nodes.get('Background')
tc=node(t,'ShaderNodeTexCoord',-960,180)
sp=node(t,'ShaderNodeSeparateXYZ',-760,200); link(t,tc,'Generated',sp,0)
ma=node(t,'ShaderNodeMath',-580,240);ma.operation='MULTIPLY_ADD';ma.inputs[1].default_value=-1;ma.inputs[2].default_value=.13
link(t,sp,2,ma,0)
cr=node(t,'ShaderNodeValToRGB',-340,240);ramp(cr,[(0,'#0e1a36'),(.135,'#40457a'),(.21,'#152e67'),(.39,'#08173b'),(.7,'#020817')])
link(t,ma,0,cr,0);link(t,cr,0,b,0)
b.inputs[1].default_value=.82
# soft blue skylight for architecture
path=node(t,'ShaderNodeLightPath',-540,-80)
add=node(t,'ShaderNodeMath',-320,-50);add.operation='MAXIMUM'
link(t,path,0,add,0);link(t,path,'Is Glossy Ray',add,1)
mix=node(t,'ShaderNodeMixRGB',-10,100);mix.inputs[1].default_value=(*rgb('#536692'),1)
link(t,add,0,mix,0);link(t,cr,0,mix,2);link(t,mix,0,b,0);b.location=220,0
t.nodes.get('World Output').location=460,0
com=bpy.data.node_groups.new('Halation | river lights','CompositorNodeTree')
s.compositing_node_group=com
com.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
rl=node(com,'CompositorNodeRLayers',-360,0)
gl=node(com,'CompositorNodeGlare',-120,0);print('GLOW',[(q.name,str(getattr(q,'default_value',''))) for q in gl.inputs],flush=True)
if 'Type' in gl.inputs: gl.inputs['Type'].default_value='Fog Glow'
for key,val in [('Threshold',1.35),('Strength',.43),('Size',.72)]:
    if key in gl.inputs:gl.inputs[key].default_value=val
out=node(com,'NodeGroupOutput',180,0);link(com,rl,'Image',gl,0);link(com,gl,0,out,0)
vs=[];fs=[];ms=[];sm=[];mats={}
def flush():
    if not fs:return
    me=bpy.data.meshes.new(gname)
    me.from_pydata(vs,[],fs)
    for m in mats:me.materials.append(m)
    me.polygons.foreach_set('material_index',ms)
    me.polygons.foreach_set('use_smooth',sm)
    ob=bpy.data.objects.new(gname,me);coll.objects.link(ob)
    vs.clear();fs.clear();ms.clear();sm.clear();mats.clear()
    return ob
def group(name):
    global gname
    flush();gname=name
def collection(name):
    global coll
    group(name);coll=bpy.data.collections.new(name);s.collection.children.link(coll)
    print('BUILD',name,flush=True)
def mesh(verts,faces,m,smooth=False):
    i=len(vs);vs.extend(verts)
    fs.extend([tuple(j+i for j in f) for f in faces]);ms.extend([mats.setdefault(m,len(mats))]*len(faces));sm.extend([smooth]*len(faces))
def poly(points,m):mesh(points,[tuple(range(len(points)))],m)
cube=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def box(center,size,m,a=0):
    x,y,z=center;w,d,h=[i*.5 for i in size];u,v=cos(a),sin(a)
    mesh([(x+i*u-j*v,y+i*v+j*u,z+k) for k in (-h,h) for i,j in ((-w,-d),(w,-d),(w,d),(-w,d))],cube,m)
def rod(start,end,r,m,n=8,r2=None):
    a=Vector(start);b=Vector(end);w=(b-a).normalized()
    u=w.orthogonal().normalized();v=w.cross(u)
    ring=[u*cos(t*tau/n)+v*sin(t*tau/n) for t in range(n)]
    mesh([a+r*p for p in ring]+[b+(r if r2==None else r2)*p for p in ring], [tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m)
def ball(center,r,m,n=8,rings=5,a=0):
    x,y,z=center;w,d,h=(r,r,r) if isinstance(r,(int,float)) else r
    co,si=cos(a),sin(a)
    vv=[(x,y,z-h)]
    for j in range(1,rings):
        t=pi*(j/rings-.5)
        for i in range(n):
            u,v=w*cos(i*tau/n)*cos(t),d*sin(i*tau/n)*cos(t)
            vv.append((x+u*co-v*si,y+u*si+v*co,z+h*sin(t)))
    vv.append((x,y,z+h))
    ff=[]
    for i in range(n):
        p=i+1;q=(i+1)%n+1
        ff.append((0,q,p))
        for j in range(rings-2):
            ff.append((p,q,q+n,p+n));p+=n;q+=n
        ff.append((p,q,len(vv)-1))
    mesh(vv,ff,m,True)
def obj(name,data,loc):
    ob=bpy.data.objects.new(name,data);coll.objects.link(ob);ob.location=loc;return ob
def aim(ob,pt):ob.rotation_euler=(Vector(pt)-ob.location).to_track_quat('-Z','Y').to_euler()
def light(name,loc,color,power,size=.3,target=None,angle=50):
    ld=bpy.data.lights.new(name,'SPOT' if target!=None else 'POINT')
    ld.color=rgb(color);ld.energy=power;ld.shadow_soft_size=size
    ob=obj(name,ld,loc)
    if target!=None:aim(ob,target);ld.spot_size=radians(angle);ld.spot_blend=.72
    return ob
def area(name,loc,target,color,power,width,height):
    d=bpy.data.lights.new(name,'AREA');d.shape='RECTANGLE';d.size=width;d.size_y=height;d.energy=power;d.color=rgb(color)
    ob=obj(name,d,loc);aim(ob,target);return ob
fonts={}
def label(body,center,width,m,a=0,font='arialbd'):
    f=bpy.data.curves.new(body,'FONT')
    if font not in fonts:
        signs={'georgiab':'CrimsonText-Bold','timesbd':'CrimsonText-Bold','arial':'Lato-Regular','arialbd':'Lato-Bold','impact':'Anton-Regular'}
        face=signs[font]
        fonts[font]=bpy.data.fonts.load(str(root/'assets'/'fonts'/(face+'.ttf')),check_existing=True)
    f.font=fonts[font];f.body=body;f.align_x='CENTER';f.align_y='CENTER';f.resolution_u=6;f.extrude=.018;f.bevel_depth=.004
    f.materials.append(m)
    ob=obj(body,f,center);ob.rotation_euler=(pi/2,0,a)
    ob.scale=(width/max(.001,ob.dimensions.x),)*3
    return ob
def loadfile(name):exec(compile((scripts/name).read_text(encoding='utf-8-sig'),name,'exec'),globals())
def camera(name,loc,target,lens):
    cam=obj(name,bpy.data.cameras.new(name),loc);cam.data.lens=lens;cam.data.clip_end=2700;cam.data.passepartout_alpha=1;aim(cam,target);return cam
# Local X and Y follow the waterfront and Laura Street. Coordinates in metres.
loadfile('architecture.py')
loadfile('site.py')
if 'tabletop' not in arg:loadfile('motion.py')
loadfile('details.py')
loadfile('landscape.py')
if 'tabletop' in arg:loadfile('tabletop.py')
else:loadfile('rehearsal.py' if 'rehearse' in arg else 'fitting_room.py' if 'portrait' in arg else 'finish.py')
