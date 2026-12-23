"""Validate the saved armatures against original pose samples, in world metres."""
import sys,bpy,math,json,numpy as np
from pathlib import Path
from collections import defaultdict
root=Path(__file__).resolve().parents[1]
src=json.loads((root/'work'/'skin-validation.json').read_text(encoding='utf8'))
s=bpy.context.scene
tests=defaultdict(list)
for o,v in src.items():
    for f,points in v.items():tests[float(f)].append((o,*points))
fail=[]
errors=[]
for frame,checks in sorted(tests.items()):
    s.frame_set(int(frame),subframe=frame%1.)
    graph=bpy.context.evaluated_depsgraph_get()
    for name,index,want in checks:
        actor=s.objects[name]
        ob=actor.evaluated_get(graph)
        points=np.empty((len(ob.data.vertices),3),'f')
        ob.data.vertices.foreach_get('co',points.ravel())
        error=np.linalg.norm(np.array(want)-points[index],axis=1)
        row=[float(error.max()),name,frame,float(error.mean())]
        errors.append(row)
        if row[0]>.0001:fail.append(row)
print('Worst errors',sorted(errors,reverse=True)[:5])
print('Rig tests',len(errors),'points tested',211*len(errors),'outliers',len(fail),'absolute limit 0.1 mm',flush=True)
(root/'work'/'rig-check.json').write_text(json.dumps(errors,indent=1),encoding='utf8')
assert not fail,fail[:4]
