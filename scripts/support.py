"""Measure contact in the standing pose and at the ends of the planted foot.
Z is measured against actual collision triangles from the architecture. Sign is + for air.
"""
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import numpy as np,bpy,sys,json
from collections import Counter
from pathlib import Path
root=Path(__file__).resolve().parents[1]
s=bpy.context.scene
label=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'stance'
sys.path.insert(0,str(root/'scripts'))
from pavement import verts,world,trace
results=[]
for o in s.objects:
    if o.get('Performance seed') is None or o.get('Role')=='transit':continue
    if o.hide_render:continue
    pts=verts(o.data)
    if 'Rig rest' in o:pass
    floor=pts[:,2].min()
    if floor>.006:
        for k in o.data.shape_keys.key_blocks:
            v=np.empty_like(pts);k.data.foreach_get('co',v.ravel())
            if v[:,2].min()<floor:pts=v;floor=v[:,2].min()
    soles=world(pts[pts[:,2]<floor+.0016],o)
    if not len(soles):continue
    mid=soles.mean(axis=0)
    x,y,z=mid
    # Do not count jump poses when the rest of the loop is on the ground.
    d0,g0=trace(*mid)
    under=[]
    for a in np.split(soles,2) if len(soles)%2==0 and len(soles)>4 else [soles]:
        tests=[trace(*q)[0] for q in a]
        under.append([round(float(u),4) for u in [min(tests),np.median(tests),max(tests)]])
    med=[q[1] for q in under]
    results.append(dict(actor=o.name,id=o['Performance seed'],role=o['Role'],zone=o.users_collection[0].name,
        p=np.round(mid,3).tolist(),z0=round(float(o.matrix_world.translation.z),4),base=round(float(floor),4),
        support=g0,dz=round(float(d0),4),under=under,step=round(max(abs(q) for q in med),4)))
(root/'work'/(label+'.json')).write_text(json.dumps(results,ensure_ascii=False),encoding='utf8')
print('Subjects',len(results),'two-foot medians',[(t,sum(x['step']>t for x in results)) for t in [.007,.012,.02,.05,.095,.15,.22,.4,2.]])
print('By support',Counter(x['support'] for x in results if x['step']>.025).most_common(20))
for x in sorted(results,key=lambda r:-r['step'])[:5]:
    print(x['actor'],x['id'],x['p'],x['support'],x['dz'],x['under'])
