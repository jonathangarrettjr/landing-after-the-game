"""Sampled contact tests for the camera route.

An entry [a,b,ranges,height] identifies two fan numbers and a set of
review frames. Ranges include the final value, with an optional stride.
Height is a rough projection in pixels of a standing person at 2160p.
The list includes pairs near the camera and selected background groups
irrespective of architectural occlusion. The test measures intersections
of the evaluated mesh surfaces on the two actors. It does not model
soft contact, separate props, shoes against the ground, or the band.
"""
from pathlib import Path
from mathutils.bvhtree import BVHTree
from collections import defaultdict,Counter
import bpy, sys, numpy as np, json, time
home=Path(__file__).resolve().parents[1]
s=bpy.context.scene
sys.path.insert(0,str(home/'scripts'))
import sidefit,surface_index
args=sys.argv[sys.argv.index('--')+1:]
manifest=json.loads((home/'scripts/neighbours.json').read_text(encoding='utf-8-sig'))
index=int(args[0])
# These gestures were refitted after changing the cup grip. Keep this
# continuous test separate from the camera-selected samples above.
sweep='sweep' in args
timeline='timeline' in args
if timeline:
    assert index==1 and not sweep
    # Each explicit time survived the group and temporal bounds.
    # Keep the integer frame numbers distinct from compact range notation.
    timeline_plan=json.loads((home/'work'/'crowd-pairs.json').read_text(encoding='utf-8'))
    manifest=[timeline_plan['candidates']]
risks=[(13,483),(658,659),(659,660)]
if sweep:
    assert index==1
    local=risks+[(483,b) for b in (29,408,181,114,473,124,507)]
    local.extend([(660,661),(659,661),(657,659),(658,660),(660,662)])
    manifest=[[[a,b,[[1,3072]],0] for a,b in local]]
assert 1<=index<=len(manifest)
def series(items):
    for item in items:
        if isinstance(item,int):yield item
        else:
            a,b,*step=item
            yield from range(a,b+1,*step)
plan=[(a,b,list(series(times)),height) for a,b,times,height in manifest[index-1]]
label='crowd-contacts' if timeline else 'passing-sweep' if sweep else f'passing-{index:02d}'
start=time.perf_counter()
wanted={i for row in plan for i in row[:2]}
tasks=defaultdict(list)
for a,b,t,h in plan:
    for f in t:tasks[f].append((a,b,h))
file=home/'work'/(args[1] if len(args)>1 else 'Performance Master.blend')
assert file.is_file() and file.resolve().parent==(home/'work').resolve()
with bpy.data.libraries.load(str(file),link=False) as (src,got):
 got.objects=[o for o in src.objects if o.startswith('Fan ') and int(o.split()[1]) in wanted]
actors={int(o.name.split()[1]):o for o in got.objects}
assert set(actors)==wanted
for n,ob in actors.items():
 surface_index.activate(ob)
 q=ob
 while q:
    if q.name not in s.objects:s.collection.objects.link(q)
    q=q.parent
 hook=ob.modifiers.get('Fitted to head')
 if hook and hook.object.name not in s.objects:s.collection.objects.link(hook.object)
s.render.threads_mode='FIXED';s.render.threads=2
print('Ready',len(tasks),'times',len(plan),'pairs',len(wanted),flush=True)
zones={}
def prepare(v,dg):
    o=actors[v]
    ev=o.evaluated_get(dg)
    if ev.hide_render:return
    models=[ev]
    hook=o.modifiers.get('Fitted to head')
    if hook and hook.object.type=='MESH':
        assert hook.object.get('Linked portrait') and hook.object.parent==o
        models.append(hook.object.evaluated_get(dg))
    if v not in zones:
        regions=[surface_index.zones(o,ev,sidefit.regions(o))]
        if len(models)>1:
            regions.append(np.full(len(models[1].data.vertices),'Portrait'))
        zones[v]=np.concatenate(regions)
    sets=[]
    for actor in models:
        p=np.empty((len(actor.data.vertices),3),'f')
        actor.data.vertices.foreach_get('co',p.ravel())
        M=np.asarray(actor.matrix_world,dtype=np.float32)
        sets.append(p@M[:3,:3].T+M[:3,3])
    p=np.concatenate(sets) if len(sets)>1 else sets[0]
    assert len(p)==len(zones[v]),v
    return [p,p.min(0),p.max(0),[a.data for a in models],None]
def shape(obj,v,lo,hi):
    p=obj[0]
    if obj[4] is None:
        # Evaluate triangulation again for nonplanar deforming patches.
        tris=[]
        start=0
        for me in obj[3]:
            me.calc_loop_triangles()
            t=np.empty((len(me.loop_triangles),3),'i')
            me.loop_triangles.foreach_get('vertices',t.ravel())
            if start:t+=start
            tris.append(t)
            start+=len(me.vertices)
        obj[4]=np.concatenate(tris) if len(tris)>1 else tris[0]
    tri=obj[4]
    # Retain triangles crossing the box even with all three corners
    # outside. Reject only triangles entirely behind one of its planes.
    bits=np.zeros(len(p),np.uint8)
    for axis in range(3):
        bits[p[:,axis]<lo[axis]]|=1<<(2*axis)
        bits[p[:,axis]>hi[axis]]|=2<<(2*axis)
    tri=tri[(bits[tri[:,0]]&bits[tri[:,1]]&bits[tri[:,2]])==0]
    if not len(tri):return None,None
    u=np.unique(tri)
    q=np.empty(len(p),'i');q[u]=np.arange(len(u))
    r=q[tri]
    return BVHTree.FromPolygons(p[u].tolist(),r.tolist(),all_triangles=True),tri
def test(a,b,A,B):
    lo=np.maximum(A[1],B[1]);hi=np.minimum(A[2],B[2])
    if np.any(hi<lo):return
    aa,at=shape(A,a,lo-.002,hi+.002)
    if aa is None:return
    bb,bt=shape(B,b,lo-.002,hi+.002)
    if bb is None:return
    hits=aa.overlap(bb)
    if not hits:return
    ii,jj=np.asarray(hits).T
    z=Counter([str(x)+' x '+str(y) for x,y in zip(zones[a][at[ii,0]],zones[b][bt[jj,0]])])
    pt=A[0][at[ii].ravel()].mean(0)
    return [len(hits),pt.round(3).tolist(),z.most_common(4)]
def clearance():
    """Measure separation along one fixed axis for each of three pairs.

    A positive separation means that for all tested poses a vertical
    plane between the two figures separates their entire surfaces,
    including the cup. Each person can be at ANY sampled time. Take
    samples at quarter frames over one complete loop per figure.
    """
    s.frame_set(1)
    group=sorted({i for pair in risks for i in pair})
    assert all(actors[v].parent is None and actors[v].animation_data is None for v in group)
    steps={i:4*int(actors[i]['Performance period']) for i in group}
    centres={k:np.array(actors[k].matrix_world.translation)[:2] for k in group}
    direction={}
    for a,b in risks:
        d=centres[b]-centres[a]
        direction[a,b]=d/np.linalg.norm(d)
        direction[b,a]=-direction[a,b]
    extent={k:-np.inf for k in direction}
    for tick in range(max(steps.values())):
        s.frame_set(1+tick//4,subframe=(tick%4)*.25)
        dg=bpy.context.evaluated_depsgraph_get()
        for v in group:
            if tick>=steps[v]:continue
            obj=prepare(v,dg)
            assert obj is not None
            p=obj[0]
            for (a,b),u in direction.items():
                if a==v:
                    extent[a,b]=max(extent[a,b],float((p[:,0]*u[0]+p[:,1]*u[1]).max()))
    return dict(samples=steps, clearance_mm={f'{a} {b}':round(-1000.*(extent[a,b]+extent[b,a]),3) for a,b in risks})

output={};counts=0
for j,f in enumerate(sorted(tasks)):
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    cache={}
    for a,b,h in tasks[f]:
        for v in (a,b):
            if v not in cache:cache[v]=prepare(v,dg)
        if any(cache[v] is None for v in (a,b)):continue
        counts+=1
        contact=test(a,b,cache[a],cache[b])
        if not contact:continue
        key=str(a)+' '+str(b)
        q=output.setdefault(key,{'height':h,'actions':[actors[a].get('Role'),actors[b].get('Role')],'hits':[]})
        q['hits'].append([f,*contact])
    if j%60==0:print('Tested',j,f,counts,len(output),round(time.perf_counter()-start,2),flush=True)
print('Checked',counts,'samples',len(output),'pairs to review',round(time.perf_counter()-start,3),flush=True)
report=dict(pairs=len(plan),checked=counts,planned=sum(len(t) for a,b,t,h in plan),contacts=output)
if timeline:
    assert counts==timeline_plan['planned']==report['planned']
    report['pair_search']={k:v for k,v in timeline_plan.items() if k!='candidates'}
if sweep:
    report.update(clearance())
    print('Selected minimum projected gaps in mm',report['clearance_mm'],flush=True)
(home/'work'/(label+'.json')).write_text(json.dumps(report),encoding='utf8')
if 'require' in args:
    assert not output
    if sweep:
        assert report['planned']==counts==46080
        assert min(report['clearance_mm'].values())>10.
