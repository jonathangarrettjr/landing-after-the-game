"""Check both edges of the instrument strap as a player moves.
Test each body separately, eight samples per frame. The leather,
stitching and four rails of the buckle are all included. Hand and hair
finishing are omitted. The fingers, hair and instrument hardware have
separate tests.
"""
from pathlib import Path
import sys,bpy,numpy as np,json,time
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from sidefit import regions,section
from drape import coordinates
from mathutils.bvhtree import BVHTree
import overcoat
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
role=args[0] if args else 'bass'
assert role in ('bass','guitar')
file=(base/'work'/(args[1] if len(args)>1 else 'Performance Master.blend')).resolve()
dest=(base/'work'/((args[2] if len(args)>2 else 'strap-'+role)+'.json')).resolve()
assert all(x.is_relative_to((base/'work').resolve()) for x in (file,dest)) and file.is_file()
t0=time.perf_counter()
def log(*items):print(*items,round(time.perf_counter()-t0,2),flush=True)
s=bpy.context.scene
with bpy.data.libraries.load(str(file),link=False) as (src,got):
    got.objects=[o for o in src.objects if o.startswith('Live ') and role==o.lower().split()[-1]]
o,=got.objects
if o.get('Fretwork'):
    offset=next(n for n in o.modifiers['Performance / fingerwork'].node_group.nodes if n.bl_idname=='GeometryNodeObjectInfo')
    s.collection.objects.link(offset.inputs['Object'].default_value)
def link(o):
    while o and o.name not in s.objects:
        s.collection.objects.link(o);o.hide_viewport=False
        if o.animation_data and o.animation_data.action:
            act=o.animation_data
            for fc in act.action.layers[0].strips[0].channelbag(act.action_slot).fcurves:
                if fc.data_path=='hide_viewport':fc.mute=True
        o=o.parent
link(o)
for m in o.modifiers:
    if m.type=='HOOK':link(m.object)
    if m.type=='NODES' and m.name.startswith('Finish /'):m.show_viewport=False
z=regions(o)
t,sleeves=section(o.data,z=='Coat')
strap=np.flatnonzero(z=='Harness')
d=int(o.get('Fretwork cycle',o['Performance period']))
assert len(strap)==1908
log('Loaded',o.name,d,sleeves.shape)
me=o.data
tr=np.empty((len(me.loop_triangles),3),'i')
me.loop_triangles.foreach_get('vertices',tr.ravel())
def surface(q,faces):
    return BVHTree.FromPolygons(q.tolist(),faces,all_triangles=True)
def surface_pts(sel):
    matter=tr[np.isin(tr,sel).all(axis=1)]
    keys=np.unique(matter)
    ids=np.searchsorted(keys,matter).tolist()
    return matter,lambda x:surface(x[keys],ids)
T,band=surface_pts(strap)
test=[(k,surface_pts(np.flatnonzero(np.isin(z,areas)))) for k,areas in [('coat',['Coat']),('layers',['Layers']),('arms',['Arm.L','Arm.R'])]]
ix=overcoat.points()
# Look for air under the top arc as well as penetration of the coat.
# Work on the finished leather and binding, including the two outer rolls.
support=strap[(ix>=18)&(ix<=24)]
settled=[]
hits=[]
for j in range(8,8*d+8):
    s.frame_set(j//8,subframe=j%8/8)
    dg=bpy.context.evaluated_depsgraph_get()
    p=coordinates(o.evaluated_get(dg).data.vertices)
    assert len(p)==len(me.vertices)
    A=band(p)
    for key,(t,fn) in test:
        garment=fn(p)
        if key=='coat' and o.get('Harness fit'):
            nearest=min(garment.find_nearest(v)[3] for v in p[support].tolist())
            settled.append(nearest*1000.)
        q=A.overlap(garment)
        if not q:continue
        t1,t2=np.array(q).T
        rows=np.unique(ix[np.searchsorted(strap,T[t1])])
        hits.append([j/8,key,len(q),rows.tolist()])
    if j%192==0:log('Checked',j,len(hits))
report={'performer':role,'samples':8*d,'contacts':hits,'subdivisions':8,'areas':[k for k,_ in test]}
if settled:
    assert len(settled)==8*d
    report['support_mm']=np.percentile(settled,[0.,50.,100.]).round(3).tolist()
    report['top_arc_vertices']=len(support)
    log('Underside to shoulder in mm',report['support_mm'])
log('Finished',8*d,role,'total cases',len(hits))
if hits:print(hits[0],max(hits,key=lambda h:h[2]))
dest.write_text(json.dumps(report,indent=1))
if 'require' in args:
    assert not hits
    if o.get('Fretwork'):
        assert len(settled)==8*d and max(settled)<1.6,(role,report.get('support_mm'))
