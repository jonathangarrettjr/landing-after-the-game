"""Measure leg panels and knit linings on the moving skeletons. Read the actual motion, including
quarter frames and changing foot angles on the entrance steps. A rest-space key
on a rig is an inverse-skinning correction, not the final animated shape."""
import sys,bpy,json
from pathlib import Path
import numpy as np
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from anklecheck import Socks
folder=base/'work'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
master=args[0] if args else 'Performance Master.blend'
input_name=args[1] if len(args)>1 else 'geometry.json'
output_name=args[2] if len(args)>2 else 'cuffs.json'
assert all(Path(n).name==n for n in (master,input_name,output_name))
assert input_name.endswith('.json') and output_name.endswith('.json') and master.endswith('.blend')
geom=json.loads((folder/input_name).read_text(encoding='utf8'))
report={'bodies':{},'frames':0,'ankles':0,'max_edge_change_mm':0.,'flagged':0,'lining_misses':0}
labels=[r['name'] for r in geom['people'] if r['rig'] and not r['name'].startswith('Live')]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
with bpy.data.libraries.load(str(folder/master),link=False) as (src,dst):
    dst.objects=labels
def attribute(ob,q):
    idx=ob.vertex_groups[q].index
    return np.array([v.index for v in ob.data.vertices if any(g.group==idx for g in v.groups)],int)
def raw(data):
    v=np.zeros((len(data),3),'f')
    data.foreach_get('co',v.ravel())
    return v
def distance(data,edge):
    v=raw(data)
    return np.linalg.norm(v[edge[:,0]]-v[edge[:,1]],axis=1)
def stats(table):
    lengths=np.asarray(table)
    small=lengths.min(0);big=lengths.max(0)
    typical=np.sort(lengths,axis=0)[len(lengths)//2]
    peak=big-typical
    k=int(np.argmax(peak))
    flags=((peak>.040)&(big>typical*1.55)&(big>.076))
    return dict(flagged=int(flags.sum()),max_growth_mm=round(float(1000*peak[k]),4),
       longest_mm=round(float(big.max()*1000),4),range_mm=[round(float(v[k]*1000),4) for v in (small,typical,big)])
for ob in dst.objects:
    if not ob.get('Centre seam'):continue
    chain=[ob];p=ob.parent
    while p is not None:
        chain.append(p);p=p.parent
    for z in chain:
        if z.name not in sc.objects:sc.collection.objects.link(z)
        a=z.animation_data
        if a and a.action:
            for fc in a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves:
                if fc.data_path=='hide_viewport':fc.mute=True
        z.hide_viewport=False
    probes=Socks(ob,attribute) if ob.get('Ankle knit') else None
    assert not ob.get('Hand contour')
    count=ob.get('Ankle knit',0)*3
    e=np.empty((len(ob.data.edges),2),'i')
    ob.data.edges.foreach_get('vertices',e.ravel())
    # Jeans, inside seams, knit lining, and all joins at the hips.
    # Include both end points of any edge meeting either leg.
    leg=np.zeros(len(ob.data.vertices),bool)
    knit=np.zeros_like(leg)
    for side in ('.L','.R'):
        indices=attribute(ob,"Select | Leg"+side)
        leg[indices]=True
        if count:knit[indices[-count:]]=True
    leg_edges=e[leg[e].any(axis=1)]
    tucked=knit[leg_edges].all(axis=1)
    assert len(leg_edges) and (not count or tucked.any())
    keys=[distance(q.data,leg_edges) for q in ob.data.shape_keys.key_blocks]
    block=stats(keys)
    raw_knit=stats(np.asarray(keys)[:,tucked]) if count else None
    n=int(ob.get('Performance period',ob['Gait period']))
    times=list(range(4,4*n+5))
    if 'Stair contacts' in ob.parent:
        a,b,c=ob.parent['Stair contacts']
        times.extend(range(int(a*4)-4*ob['Gait period'],int(c*4)+4*ob['Gait period']+1))
    dg=bpy.context.evaluated_depsgraph_get()
    lengths=[]
    for t in times:
        sc.frame_set(t//4,subframe=(t%4)/4.)
        mesh=ob.evaluated_get(dg).data
        pts=raw(mesh.vertices)
        lengths.append(np.linalg.norm(pts[leg_edges[:,0]]-pts[leg_edges[:,1]],axis=1))
        if count:probes.check(pts,t/4.)
    moving=stats(lengths)
    garment=probes.record() if count else None
    knit_motion=stats(np.asarray(lengths)[:,tucked]) if count else None
    report['bodies'][ob.name]={'residual':block,'motion':moving,'knit_residual':raw_knit,'knit_motion':knit_motion,'edges':len(leg_edges),'samples':len(lengths),'socks':garment}
    report['frames']+=len(times)
    if count:report['ankles']+=probes.contacts
    report['max_edge_change_mm']=max(moving['max_growth_mm'],report['max_edge_change_mm'])
    report['flagged']+=moving['flagged']
    if count:report['lining_misses']+=len(probes.missed)
    print(ob.name,'residual',block,'animated',moving,'knit',garment['min_tuck_mm'] if count else 'n/a',flush=True)
    for z in chain:sc.collection.objects.unlink(z)
(folder/output_name).write_text(json.dumps(report,indent=2),encoding='utf8')
print('Tally',{k:v for k,v in report.items() if k!='bodies'})
assert sum(len(v) for part in ("legs","other") for v in geom[part].values())==sum(i for i,_,_ in geom["flags"])
for label,rows in geom["legs"].items():
    n=len(rows)
    assert label in report["bodies"] and report["bodies"][label]["residual"]["flagged"]==n,(label,n)
assert not report['flagged'] and not report['lining_misses']
