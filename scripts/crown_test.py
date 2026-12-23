"""Check the geometry of the cap, including the joint at the visor."""
from collections import Counter
import numpy as np
def inspect_cap(ob):
    if ob.get('Cap F') is None:return
    m=ob.data
    i=ob['Cap base']
    faces=[tuple(m.polygons[k].vertices) for k in range(i,i+ob['Cap F'])]
    edges=Counter((a,b) for f in faces for a,b in zip(f,f[1:]+f[:1]))
    vertices=set(i for f in faces for i in f)
    assert min(vertices)==ob['Cap start'] and len(vertices)==ob['Cap V']
    assert len(vertices)-len(edges)//2+len(faces)==2
    assert all(edges[a,b]==edges[b,a]==1 for a,b in edges)
    # Rule out disconnected ornaments and single-vertex links at the junction.
    group={v:set() for v in vertices}
    for a,b in edges:group[a].add(b)
    found=set()
    pending=[min(vertices)]
    while pending:
        v=pending.pop()
        if v not in found:
            found.add(v)
            pending.extend(group[v]-found)
    assert found==vertices,ob.name
    print(ob.name,'closed shell',ob['Crown seam'],'v/e/f',len(vertices),len(edges)//2,len(faces))
    return np.array(sorted(vertices))
