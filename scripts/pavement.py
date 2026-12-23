"""Measure the walkable surfaces of the building and waterfront.
Z is measured against actual collision triangles from the architecture. Sign is + for air.
"""
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import numpy as np,bpy,sys,json
from collections import Counter
from pathlib import Path
root=Path(__file__).resolve().parents[1]
s=bpy.context.scene

def verts(mesh):
    v=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',v.ravel())
    return v
def world(v,o):
    M=np.array(o.matrix_world)
    return v@M[:3,:3].T+M[:3,3]
def surfaces():
    source=[]
    p=[];ix=[];n=0
    for o in s.objects:
        if o.type!='MESH' or o.get('Role') or o.get('Linked portrait') or o.hide_render:continue
        if o.users_collection[0].name[:2] not in ['01','03','04','05','06','07','08','10','11','18']:continue
        if o.name.startswith(('Palm','Canary','River breeze','High tops')):continue
        m=o.data;v=world(verts(m),o)
        if not len(v) or v[:,2].min()>7 or v[:,2].max()<-1.5:continue
        ids=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',ids.ravel())
        pt=v[ids]
        dz=pt[:,:,2].mean(axis=1)
        cross=np.cross(pt[:,1]-pt[:,0],pt[:,2]-pt[:,0])
        test=(np.abs(cross[:,2])>.00075)&(abs(cross[:,2])>.72*np.linalg.norm(cross,axis=1))
        tri=ids[test&(dz>-1.65)&(dz<6.5)]
        if not len(tri):continue
        compact,inv=np.unique(tri.ravel(),return_inverse=True)
        p.append(v[compact]);ix.append(n+inv.reshape(-1,3))
        source.extend([o.name]*len(tri));n+=len(compact)
    print('Floor selection',n,len(source),flush=True)
    return BVHTree.FromPolygons(np.vstack(p).tolist(),np.vstack(ix).tolist(),all_triangles=True),source
tree,src=surfaces()
def trace(x,y,z):
    pos=Vector((x,y,z+.271));d=Vector((0.,0.,-1.))
    hits=[]
    for a in range(20):
        pt,n,i,w=tree.ray_cast(pos,d,.631)
        if pt is None:break
        hits.append((z-pt.z,src[i]))
        if z>pt.z+.005:break
        pos=pt+d*.002
    return min(hits,key=lambda h:abs(h[0])) if hits else (99.,'Void')
