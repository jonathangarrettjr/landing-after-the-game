"""Measure foot planting on the six riverfront walks, one output frame at a time.
Blender background. A shoe is counted as down while its sole is within 3 mm
of the current local ground over three frames. Omit swing, strike and lift.
Motion uses world-space X/Y including the characters' animated parents.
"""
import sys, bpy, json
import numpy as np
from pathlib import Path
base=Path(__file__).resolve().parents[1]
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
source=base/'work'/(args[0] if args else 'Performance Master.blend')
s=bpy.context.scene
s.render.threads_mode='FIXED'
s.render.threads=3
intervals={607:(553,840),609:(553,840),860:(841,936),861:(841,936),862:(1,840),863:(1,840)}
close='close' in args[1:]
if close:
    # At least two complete cycles in each segment. Check the full level
    # walk with the pair on the quay and the six court performers.
    intervals={i:span for ids,span in [
        ([613,614,615,617],(2041,2664)), ([616],(2041,2640)), ([618],(2041,2616)),
        ([980,981,982,983,987,988,989,990],(1081,1581)),
        ([991,992],(1081,1296)), ([860,861],(841,936))] for i in ids}
def select(v):
    a=v.split()
    return len(a)>2 and a[0]=='Fan' and a[1].isdigit() and int(a[1]) in intervals
with bpy.data.libraries.load(str(source),link=False) as (src,got):
    got.objects=[v for v in src.objects if select(v)]
people={int(o.name.split()[1]):o for o in got.objects if o.get('Performance seed')}
assert sorted(people)==sorted(intervals)
for o in people.values():
    q=o
    while q:
        if q.name not in s.objects:s.collection.objects.link(q)
        q=q.parent
    for m in o.modifiers:
        if m.name=='Finish / soften locks':m.show_viewport=False
def region(o,name):
    j=o.vertex_groups['Select | '+name].index
    return np.array([v.index for v in o.data.vertices if any(g.group==j for g in v.groups)])
feet={i:[region(o,'Shoe'+side) for side in ['.L','.R']] for i,o in people.items()}
track={i:[[],[]] for i in people}
for i,o in people.items():
    print(i,o.name,o.get('Gait period'),o.get('Cloth'),*[len(v) for v in feet[i]],flush=True)
if close:assert all(o.get('Shoe planting') for o in people.values())
frames=sorted({f for a,b in intervals.values() for f in range(a,b+1)})
for f in frames:
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    for i,o in people.items():
        if not intervals[i][0]<=f<=intervals[i][1]:continue
        q=o.evaluated_get(dg)
        M=np.array(q.matrix_world)
        v=np.empty((len(q.data.vertices),3),'f')
        q.data.vertices.foreach_get('co',v.ravel())
        assert np.isfinite(v).all() and not q.hide_render
        for j,ix in enumerate(feet[i]):
            p=v[ix]@M[:3,:3].T
            track[i][j].append([f,p[:,2].min()*1000.,*(p[:,:2].mean(axis=0)+M[:2,3])])
    if f%120==0:print(f,flush=True)
report={}
for i,o in people.items():
    A=np.array(track[i])
    contact=np.min(A[:,:,1],axis=0)
    lines=[]
    for k,foot in enumerate(A):
        down=foot[:,1]<3.
        m=down[1:-1]&down[:-2]&down[2:]
        d=np.linalg.norm(foot[1:,2:]-foot[:-1,2:],axis=1)*1000.
        dt=d[:-1][m]
        assert len(dt)
        fs=foot[1:-1,0][m]
        spans=[part for part in np.split(np.where(m)[0]+1,np.where(np.diff(np.where(m)[0])>1)[0]+1) if len(part)>=4]
        sweep=[np.linalg.norm(foot[t,2:]-foot[t[0],2:],axis=1).max()*1e3 for t in spans]
        lines.append(dict(tested=len(dt),stances=len(spans),
            median_mm=round(float(np.median(dt)),4),
            p95_mm=round(float(np.percentile(dt,95)),4),
            max_mm=round(float(dt.max()),4),at=int(fs[dt.argmax()]),
            max_excursion_mm=round(float(max(sweep)),4),
            max_swing_mm=round(float(d.max()),4)))
    report[str(i)]=dict(frames=list(intervals[i]),feet=lines,
        local_sole_min_mm=round(float(np.min(contact)),4),
        local_sole_max_mm=round(float(np.max(contact)),4))
    print(i,report[str(i)],flush=True)
(base/'work'/('close-feet.json' if close else 'river-feet.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
