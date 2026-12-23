"""Draw a profile and a reach study of 80 numbered visitors in Blender.
Run muster.py first to find the peak frames. Use a fresh background
session for each page. The last page contains 76 figures."""
from pathlib import Path
from collections import defaultdict
from time import perf_counter
from math import pi, atan2, cos, sin
from mathutils import Vector,Matrix
import bpy,numpy as np,json,sys
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
import drape
s=bpy.context.scene
k=int(sys.argv[sys.argv.index('--')+1])
if k not in range(1,15):
    raise ValueError("Choose a sheet from 1 to 14.")
start=perf_counter()
page=base/'work'/'lineup'
page.mkdir(exist_ok=True)
def say(*a):print(round(perf_counter()-start,2),*a,flush=True)
for o in list(s.objects):bpy.data.objects.remove(o,do_unlink=True)
roll=json.loads((base/'work/wardrobe.json').read_text(encoding='utf-8-sig'))
cols=roll['columns']
count=80
people={q['number']:q for q in roll['people'][(k-1)*count:k*count]}
p=next(iter(people))
assert all(r==p+i for i,r in enumerate(people)) and p==6+(k-1)*count
srcfile=base/'work/Performance Master.blend'
with bpy.data.libraries.load(str(srcfile),link=False) as (src,got):
    got.objects=[n for n in src.objects if n.startswith("Fan ") and n.split()[1].isnumeric() and int(n.split()[1]) in people]
fans={int(o.name.split()[1]):o for o in got.objects}
assert set(people)==set(fans)
for n,o in fans.items():
    g=o
    while g:
        if g.name not in s.objects:s.collection.objects.link(g)
        g=g.parent
    for hook in o.modifiers:
        if hook.type=='HOOK' and hook.object and hook.object.name not in s.objects:
            s.collection.objects.link(hook.object)
say('Linked',len(fans))
pick=defaultdict(list)
report={}
patterns={}
for n in people:
    q=people[n];high=q['high'];at=q['peak_at']
    i=cols.index('ridge') if high[cols.index('ridge')]>.01 else cols.index('flare')
    j=max((cols.index(z) for z in ['reach.R','reach.L']),key=lambda idx:high[idx])
    items=[]
    for chance,x in enumerate((i,j)):
        frame=int(at[x])
        assert frame==at[x]
        pick[frame].append((chance,n))
        items.append([cols[x],frame,high[x]])
    patterns[n]=drape.Pattern(fans[n])
    report[str(n)]={'name':fans[n].name,'tests':items}
records={}
def positions(displayed):
    raw=drape.coordinates(displayed.data.vertices)
    m=np.array(displayed.matrix_world,dtype='f')
    return raw@m[:3,:3].T+m[:3,3]
def normalise(views,beltset,a):
    belt=views[0][0][beltset]
    x,y,z=belt[0]-belt[len(belt)//2]
    center=belt.mean(0)
    angle=-atan2(y,x)+a
    rot=np.array([[cos(angle),-sin(angle),0],[sin(angle),cos(angle),0],[0,0,1]],'f')
    xyz=np.concatenate([(part[0]-center)@rot.T for part in views])
    lo,hi=xyz.min(0),xyz.max(0)
    assert hi[2]-lo[2]<2.8,(n,lo,hi)
    width=float(hi[0]-lo[0])
    scale=min(1.,1.48/max(.01,width),2.26/(hi[2]-lo[2]))
    # Fit in a cell by uniform scale. Neither arm length nor shirt shape is changed.
    return center,rot,(hi+lo)*.5,float(scale),width
for frame in sorted(pick):
    s.frame_set(frame)
    dg=bpy.context.evaluated_depsgraph_get()
    for chance,n in pick[frame]:
        o=fans[n];pat=patterns[n]
        objs=[o]
        h=o.modifiers.get('Fitted to head')
        if h and h.object.type=='MESH':objs.append(h.object)
        parts=[]
        for j,b in enumerate(objs):
            x=b.evaluated_get(dg)
            pt=positions(x)
            mesh=x.data
            tri=np.empty((len(mesh.loop_triangles),3),'i')
            mesh.loop_triangles.foreach_get('vertices',tri.ravel())
            group=np.zeros(len(tri),'i')
            if not j:
                z=pat.z
                assert len(pt)==len(z)
                label=z[tri[:,0]]
                for m,mask in [(1,['Coat','Layers']),(2,['Leg.R','Leg.L','Waist']),(3,['Shoe.R','Shoe.L']),
                       (4,['Arm.R','Arm.L','Fingers.R','Fingers.L']),(5,['Satchel'])]:
                    group[np.isin(label,mask)]=m
            parts.append([pt,tri,group])
        if chance==0:
            # Look across the waist from the side that hides less of the hem.
            def blocked(a):
                center,rot,_,_,_=normalise(parts,pat.belt[0],a)
                xyz=(parts[0][0]-center)@rot.T
                region=(xyz[:,2]>.002)&(xyz[:,2]<.172)&(xyz[:,1]>0)&(np.abs(xyz[:,0])<.148)
                return np.count_nonzero(region&np.isin(pat.z,['Fingers.R','Fingers.L','Arm.R','Arm.L','Satchel']))
            a=min((1.36,-1.36),key=blocked)
        else:
            # A slight turn prevents overlap of the wrists in conversation.
            a=max((.37,-.37),key=lambda r:normalise(parts,pat.belt[0],r)[4])
        center,rot,offset,scale,width=normalise(parts,pat.belt[0],a)
        report[str(n)]['tests'][chance].extend([a,round(scale,5)])
        i=n-p
        h=float(4.5-i%10)*1.6
        v=float(3.5-i//10)*2.4
        transformed=[]
        for xyz,tri,group in parts:
            coord=((xyz-center)@rot.T-offset)*scale+[h,0,v]
            transformed.append((coord.astype('f'),tri,group))
        records[chance,n]=transformed
assert len(records)==len(fans)*2
say('Sampled',len(records))
for o in list(s.objects):o.hide_render=True
def paint(tint):
    m=bpy.data.materials.new('Fit test')
    m.use_nodes=True
    ns=m.node_tree.nodes;link=m.node_tree.links.new
    ns.clear()
    geo=ns.new('ShaderNodeNewGeometry')
    dot=ns.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT'
    link(geo.outputs['Normal'],dot.inputs[0])
    dot.inputs[1].default_value=Vector((-.55,.72,.63)).normalized()
    val=ns.new('ShaderNodeMath');val.operation='MULTIPLY_ADD'
    link(dot.outputs['Value'],val.inputs[0]);val.inputs[1].default_value=.62;val.inputs[2].default_value=.57
    em=ns.new('ShaderNodeEmission')
    em.inputs[0].default_value=(*tint,1.)
    link(val.outputs[0],em.inputs[1])
    out=ns.new('ShaderNodeOutputMaterial');link(em.outputs['Emission'],out.inputs[0])
    return m
colors=[paint(c) for c in [(.59,.62,.68),(.94,.37,.12),(.115,.38,.72),(.24,.27,.34),(.89,.82,.67),(.12,.09,.14)]]
cam=bpy.data.objects.new('Orthographic',bpy.data.cameras.new('Orthographic'))
s.collection.objects.link(cam);s.camera=cam
cam.data.type='ORTHO';cam.data.ortho_scale=19.2
cam.location=(0,10,0)
cam.rotation_euler=Vector((0,-1,0)).to_track_quat('-Z','Y').to_euler()
s.render.engine='CYCLES'
s.cycles.device='CPU'
s.cycles.samples=3;s.cycles.use_denoising=False
s.cycles.max_bounces=0
s.render.resolution_x=1600;s.render.resolution_y=1920;s.render.resolution_percentage=100
s.render.use_compositing=False
s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Cool surround')
s.world.color=(.012,.018,.039)
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
for chance in [0,1]:
    xyz=[];tris=[];idx=[];mv=0
    for n in people:
        for v,t,g in records[chance,n]:
            xyz.append(v)
            tris.append(t+mv);idx.append(g)
            mv+=len(v)
    xyz=np.concatenate(xyz);tris=np.concatenate(tris);idx=np.concatenate(idx)
    me=bpy.data.meshes.new('Temporary')
    for m in colors:me.materials.append(m)
    me.vertices.add(len(xyz));me.vertices.foreach_set('co',xyz.ravel())
    me.loops.add(tris.size);me.loops.foreach_set('vertex_index',tris.ravel())
    me.polygons.add(len(tris));me.polygons.foreach_set("loop_start",np.arange(0,tris.size,3,dtype='i'))
    me.polygons.foreach_set('material_index',idx)
    me.update(calc_edges=True)
    o=bpy.data.objects.new('Study',me)
    s.collection.objects.link(o)
    s.render.filepath=str(page/f'group_{k:02}_{chance}.png')
    say('Rendering',chance,mv)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.meshes.remove(me)
(page/f'group_{k:02}.json').write_text(json.dumps(report),encoding='utf8')
say('Done',k,len(report))
