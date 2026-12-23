"""Conservative sightline study for motion-blur sampling. Blender background.
Opaque structural triangles only. Keep cameras, animated visitors, and props
outside this calculation. Recompute after layout changes. Never save hiding
flags on Blender objects or remove people from either scene.
"""
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy,numpy as np, json,sys,math,collections,time
folder=Path(__file__).resolve().parents[1]/'work'
view=np.array(json.loads((folder/'camera-path.json').read_text()))
s=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
def opaque(m):
    if not m or not m.node_tree:return False
    if any(w in m.name.lower() for w in ['glass','clear','window','pane','crystal','mirror','sheer','water','glaz','tint','acrylic','screen']):return False
    bs=m.node_tree.nodes.get('Principled BSDF')
    if not bs or not bs.outputs[0].is_linked:return False
    return all(bs.inputs[k].default_value==n and not bs.inputs[k].is_linked for k,n in [('Alpha',1.),('Transmission Weight',0.)]) and not any(node.type in ('BSDF_GLASS','BSDF_TRANSPARENT','MIX_SHADER','BSDF_REFRACTION','BSDF_TRANSLUCENT') for node in m.node_tree.nodes)
def hull():
    data=[];faces=[];j=0
    mats=collections.Counter()
    for o in s.objects:
        if o.type!='MESH' or not o.users_collection or o.users_collection[0].name[:2] not in ('02','03','04','05','06','07'):continue
        if o.hide_render or o.get('Performance seed') or o.animation_data or o.data.shape_keys or not o.visible_camera:continue
        if o.name.startswith(('Rail','Column','Cafe','Moving','Chair','Shop window','Standing seams','Rivalry banners')):continue
        if o.parent and o.parent.animation_data:continue
        u=o.evaluated_get(dg)
        if max(u.dimensions)<1.1:continue
        me=u.data
        M=np.array(u.matrix_world,dtype='f')
        ok=np.array([opaque(m) for m in me.materials],dtype=bool)
        if not ok.any():continue
        p=np.empty((len(me.vertices),3),'f')
        me.vertices.foreach_get('co',p.ravel())
        p=p@M[:3,:3].T+M[:3,3]
        tris=me.loop_triangles
        idx=np.empty((len(tris),3),'i');mat=np.empty(len(tris),'i')
        tris.foreach_get('vertices',idx.ravel());tris.foreach_get('material_index',mat)
        A,B,C=[p[y] for y in idx.T]
        area=np.linalg.norm(np.cross(B-A,C-A),axis=1)*.5
        keep=ok[mat]&(area>.385)&(A[:,2]<15.5)
        if not keep.any():continue
        for i in set(mat[keep]):
            mats[me.materials[i].name]+=int(np.sum(keep&(mat==i)))
        ids,local=np.unique(idx[keep].ravel(),return_inverse=True)
        data.append(p[ids]);faces.extend((j+local.reshape(-1,3)).tolist());j+=len(ids)
    print('Walls',len(faces),'triangles',mats.most_common(14),flush=True)
    return BVHTree.FromPolygons(np.vstack(data).tolist(),faces,all_triangles=True)
people=[o for o in s.objects if o.type=='MESH' and o.get('Performance seed') and not o.get('Rig') and not o.animation_data and not (o.parent and o.parent.animation_data) and not o.hide_render]
positions=np.array([p.matrix_world.translation[:] for p in people])
seeds=[str(o['Performance seed']) for o in people]
ctr=positions+[0.,0.,1.03]
tree=hull()
t0=time.monotonic()
def subset(first,last,step=4):
    # A two-metre high standing figure can reach above its head.
    # Each bundle covers a wider envelope than the silhouette being tested.
    keep=np.zeros(len(people),bool)
    frustum=keep.copy()
    for i in list(range(first,last+1,step))+[last]:
        r=view[i-1];eye=r[2:5];D=r[5:8]-eye;D/=np.linalg.norm(D)
        R=np.cross(D,[0.,0.,1.]);R/=np.linalg.norm(R)
        U=np.cross(R,D)
        V=ctr-eye;z=V@D
        dist=np.linalg.norm(V,axis=1)
        w=18./r[8];h=w*9./16
        within=(z>-5.83)&(np.abs(V@R)<w*z+5.83*math.hypot(w,1.))&(np.abs(V@U)<h*z+5.83*math.hypot(h,1.))
        within|=dist<12.7
        frustum|=within
        keep|=within&(dist<23.4)
        relevant=np.nonzero(within&~keep)[0].tolist()
        origin=Vector(eye)
        offsets=[Vector((0.,0.,1.1))]
        for y in [1.78,.233,2.51,.78,1.27]:
            for x in [0.,.94,-.94]:offsets.append(Vector((x*R[0],x*R[1],y)))
        for k in relevant:
            p=Vector(positions[k])-origin
            for off in offsets:
                q=p+off
                hit=tree.ray_cast(origin,q.normalized(),q.length-3.0)
                if hit[0] is None or hit[3]<1.52:
                    keep[k]=True;break
    # Retain neighbours of anyone with a direct line to the camera. They may
    # cast a shadow onto the group. Keep the first row on both sides of a wall.
    expanded=keep.copy()
    for p in ctr[keep]:
        d=ctr-p
        expanded|=np.einsum('ij,ij->i',d,d)<3.2**2
    print('Frames',first,last,'view',frustum.sum(),'seen',keep.sum(),'buffered',expanded.sum(),'out of',len(people),'elapsed',round(time.monotonic()-t0,2),flush=True)
    return [q for q,on in zip(seeds,expanded) if not on]
data={}
for sid in range(7,20):
    sl=view[view[:,1]==sid]
    first,last=int(sl[0,0]),int(sl[-1,0])
    a=first-20 if sid in (8,9,14,15) else first
    b=last+20 if sid in (7,8,13,14) else last
    data[str(sid)]={'interval':[first,last],'sample':[a,b],'masked':subset(a,b)}
src=Path(bpy.data.filepath).stat()
(folder/'sightlines.json').write_text(json.dumps({'master':[src.st_size,src.st_mtime_ns],'shots':data},indent=2),encoding='utf8')
