"""Audit the floor inlays. Heights are bounds on shoe clearance over stone and brick."""
import bpy,sys,time,numpy as np,json
from pathlib import Path
base=Path(__file__).resolve().parents[1]
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
source=base/'work'/(args[0] if args else 'Performance Master.blend')
ids=[710,720,785,786,787,788,789,804,805,806,807,841,843,852,881,882]
s=bpy.context.scene
with bpy.data.libraries.load(str(source),link=False) as (src,got):
    got.objects=[o for o in src.objects if (o.startswith('Fan ') and int(o.split()[1]) in ids) or o.startswith('Fountain • inlaid plaza')]
actors={int(o.name.split()[1]):o for o in got.objects if o.name.startswith('Fan ')}
assert set(actors)==set(ids)
for a in got.objects:
    ob=a
    while ob:
        if ob.name not in s.objects:s.collection.objects.link(ob)
        ob=ob.parent
    ctrl=a.modifiers.get('Fitted to head')
    if ctrl and ctrl.object.name not in s.objects:s.collection.objects.link(ctrl.object)
s.frame_set(841)
def coords(ob,dg):
    e=ob.evaluated_get(dg)
    v=np.empty((len(e.data.vertices),3),'f')
    e.data.vertices.foreach_get('co',v.ravel())
    M=np.array(e.matrix_world)
    return v@M[:3,:3].T+M[:3,3]
stone=next(o for o in got.objects if o.get('Quay finish'))
p=coords(stone,bpy.context.evaluated_depsgraph_get())
surface=p[(abs(p[:,0])>10.2)&(p[:,1]>-28.75)&(p[:,1]<-27.04)]
assert len(surface)==112 and abs(surface[:,2].max()-.00089)<.000001
z=surface[:,2].max()
stats={}
counts={k:o.get('Performance period') for k,o in actors.items()}
for f in range(max(counts.values())):
    s.frame_set(841+f)
    g=bpy.context.evaluated_depsgraph_get()
    for n,o in actors.items():
        if f>=counts[n]:continue
        xyz=coords(o,g)
        stats.setdefault(n,[]).append(round(float(xyz[:,2].min())*1000,5))
print('Measurements',len(stats),sum(len(v) for v in stats.values()),'stone mm',round(1000*z,4),'min to brick mm',min(min(v) for v in stats.values()))
print('Lowest point range mm',{n:(min(v),max(v)) for n,v in stats.items()})
(base/'work/plaza-inlays.json').write_text(json.dumps({'stone':float(z)*1000,'shoes':stats}))


assert min(min(x) for x in stats.values())>1000*z
