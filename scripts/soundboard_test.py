"""Audit the picking sleeves, stand mics, switches and contact with strings.
The geometry includes every segment of the instrument, pedalboard, cable
and mic. Garment harnesses are attached to their strap buttons. The string,
tip and pick contacts are counted separately from hard-surface contacts.
"""
from pathlib import Path
import bpy,bmesh,sys,numpy as np,time,math,json
from mathutils.bvhtree import BVHTree
from mathutils import Vector
home=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(home/'scripts'))
from luthier import pieces,instrument
from sidefit import section,regions
from suede import anchors
args=sys.argv[sys.argv.index('--')+1:]
def option(k,d):
    return next((x.split('=',1)[1] for x in args if x.startswith(k+'=')),d)
s=bpy.context.scene;s.render.threads=2;s.render.threads_mode='FIXED'
src=home/option('scene','work/Performance Master.blend')
which=option('roles','guitar,bass').split(',')
with bpy.data.libraries.load(str(src),link=False) as (a,b):
    b.objects=[x for x in a.objects if x.startswith(('Phrasing  /  ','Live • Guitar','Live • Bass','Band  /  Electric guitar','Band  /  Bass','Band  /  Guitar','Stage dressing  |  Amp','Stage dressing  |  Scuffed'))]
for ob in b.objects:
    o=ob
    while o:
        if o.name not in s.objects:s.collection.objects.link(o)
        o=o.parent
for ob in s.objects:
    sub=ob.modifiers.get('Finish / soften locks')
    if sub and 'draft' in args:sub.show_viewport=False
t0=time.perf_counter()
if 'tailor' in args:
    import encore
    encore.finish(s)
if 'fit' in args:
    import soundboard
    soundboard.play(s)
s.frame_set(2689)
players={o['Role']:o for o in s.objects if o.get('Role') in which}

def points(o):
    p=np.empty((len(o.data.vertices),3),'f')
    o.data.vertices.foreach_get('co',p.ravel());M=np.asarray(o.matrix_world)
    return (p@M[:3,:3].T+M[:3,3])*1000.
def faces(me):
    a=np.empty((len(me.loop_triangles),3),'i')
    me.loop_triangles.foreach_get('vertices',a.ravel())
    return a
def material(me):
    a=np.empty(len(me.loop_triangles),'i');me.loop_triangles.foreach_get('material_index',a)
    return a,np.asarray([q.name for q in me.materials])

from collections import Counter
from soundboard import local
def tree(p,ix):
    v,re=np.unique(ix,return_inverse=True)
    return BVHTree.FromPolygons(p[v].tolist(),re.reshape(-1,3).tolist(),all_triangles=True)
def instrument_surface(ob,role):
    origin,ax=local(role)
    zero,rot,L=instrument(role);zero*=1000.
    p=points(ob)
    tri=faces(ob.data);mat,names=material(ob.data)
    wire=np.zeros(len(p),'?')
    if ob.name.startswith("Band  / ") and ob.get('Intonation') and not ob.get('Moving strings'):
        local_pos=(p-zero)@rot.T
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        for ix,m in pieces(bm):
            if not names[m].endswith('Chromed steel'):continue
            span=np.ptp(local_pos[ix],axis=0)
            if span[0]>1000.*L and span[2]<7.:
                wire[ix]=True
        bm.free()
        assert np.sum(wire)==(60 if role=='guitar' else 40)
    if ob.get('Courses'):wire[:]=True
    active=tri[:,0]
    w=wire[active]
    if ob.name.startswith('Stage dressing'):
        rel=(p-origin)@ax.T
        v=rel[tri]
        keep=(v.max(1)>[-810.,-739.,-79.]).all(1)&(v.min(1)<[810.,757.,180.]).all(1)
        tri=tri[keep];mat=mat[keep];w=w[keep]
    verts=p[tri].reshape(-1,3)
    return tree(p,tri), w, mat, names,verts.min(0)-3.,verts.max(0)+3.

def collect(actor):
    role=actor['Role']
    origin,ax=local(role)
    name='Electric guitar' if role=='guitar' else 'Bass'
    main=s.objects['Band  /  '+name+', strap and patch cable']
    detail=s.objects['Band  /  '+role.title()+' • fine hardware']
    cables=next(o for o in s.objects if o.name.startswith('Stage dressing  |  Amp cabinets'))
    parts=[instrument_surface(x,role) for x in (main,detail,cables)]
    s.frame_set(2689)
    e=actor.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=e.data
    tri=faces(me);mat,names=material(me)
    # The guitar hangs on a strap. Exclude its stitched attachments.
    omit=[x for x,n in enumerate(names) if n.endswith(('tanned harness','burnished leather','saddle stitch'))]
    assert len(omit)==3
    keep=~np.isin(mat,omit)
    tri=tri[keep];mat=mat[keep]
    upper=np.isin(mat,[i for i,n in enumerate(names) if 'Dermis' in n or 'Soft shadows' in n or 'oral cavity' in n or 'enamel' in n or 'Brushed hair' in n])
    instruments=np.isin(mat,[i for i,n in enumerate(names) if ' Arm •' in n or 'lacquer' in n or 'plectrum' in n or 'Nail ' in n])
    dx,dz=main.get('Boom adjustment mm',[0.,0.])
    station=origin+np.array([-58.,190.+dx,(1544. if role=='guitar' else 1512.)+dz])@ax
    outer=np.linalg.norm(points(main)-station,axis=1)
    assert np.count_nonzero(outer<33.5)>4000
    periods=int(actor.get('Fretwork cycle',actor['Performance period']))
    moving=s.objects[main['Moving strings']] if main.get('Moving strings') else None
    div=int(option('div','1'))
    assert 1<=div<=12
    counter=Counter();contacts=Counter()
    minimum=1.e6;positions=[]
    n=len(me.vertices)
    early=len(tri)
    for key in range(div*periods):
        f=2689+key//div
        s.frame_set(f,subframe=(key%div)/div)
        p=points(actor.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        assert n==len(p) and early==len(tri)
        # Search the visible surfaces nearest the basket. Use a conservative
        # radius covering the basket including its raised grille.
        near=(np.abs(p-station)<119.).all(1)
        select=near[tri].any(1)&upper
        if np.any(select):
            distance=tree(p,tri[select]).find_nearest(Vector(station))[3]
            minimum=min(minimum,distance-33.5)
        x=p[tri];lo=x.min(1);hi=x.max(1)
        shapes=parts
        if moving:
            curved=moving.evaluated_get(bpy.context.evaluated_depsgraph_get())
            shapes=parts+[instrument_surface(curved,role)]
        for stage,(obj,wire,tone,slots,mn,mx) in enumerate(shapes):
            use=np.flatnonzero((hi>=mn).all(1)&(lo<=mx).all(1))
            if not len(use):continue
            pairs=tree(p,tri[use]).overlap(obj)
            if not pairs:continue
            combined=Counter()
            for j,other in pairs:
                i=use[j]
                if wire[other] and instruments[i]:
                    contacts[names[mat[i]].split(' / ')[-1]]+=1
                    continue
                item=(names[mat[i]],str(stage),slots[tone[other]],'string' if wire[other] else 'solid')
                combined[item]+=1
                if len(positions)<38:positions.append([float(2689+key/div),*item,p[tri[i]].mean(0).round(3).tolist()])
            counter.update(combined.keys())
        if key%(div*12)==0:print(role,key,round(time.perf_counter()-t0,2),len(counter),round(minimum,3),flush=True)
    summary=dict(poses=div*periods,substeps=div,cycle=periods,
               mic_sphere_clearance_mm=round(minimum,4),wire_triangle_pairs=dict(contacts),
               contacts=[list(k)+[v] for k,v in counter.items()],examples=positions)
    print('Audit',role,summary['poses'],round(minimum,2),counter.most_common(4),flush=True)
    return summary
out={k:collect(v) for k,v in players.items()}
assert set(out)==set(which)
path=home/'work'/option('label','guitar-check.json')
path.write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding='utf-8')
assert all(data['mic_sphere_clearance_mm']>2. and not data['contacts'] for data in out.values())
print('Soundboard',sum(x['poses'] for x in out.values()),flush=True)
