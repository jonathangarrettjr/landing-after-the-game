"""Check the pierced point on both ears against the actual animated stud shells."""
import bpy,sys,json
import numpy as np
from mathutils import Vector
from pathlib import Path
home=Path(__file__).resolve().parents[1]
s=bpy.context.scene
def ears(body):
    data=body.data
    assert all(body.get('Lobe '+ear) for ear in 'RL')
    first=body['Lobe R'][1];last=sum(body['Lobe L'][1:])
    out={}
    for tag in ('R','L'):
        lobe,a,n=body['Lobe '+tag]
        shell=[list(t.vertices) for t in data.loop_triangles if a<=t.vertices[0]<a+n]
        shell=np.array(shell,dtype=int)
        assert shell.min()>=a and shell.max()<a+n
        out[tag]=(lobe,a,n,shell)
    return out
def measure(V,spec):
    margins={}
    for tag,(lobe,a,n,shell) in spec.items():
        pa,pb,pc=V[shell].transpose(1,0,2)
        centre=V[a:a+n].mean(axis=0)
        axis=np.cross(pb-pa,pc-pa)
        lengths=np.linalg.norm(axis,axis=1)
        keep=lengths>1.e-10
        axis/=np.maximum(1.e-12,lengths)[:,None]
        sign=lambda q: np.sum(axis*(pa-q),axis=1)
        interior=sign(V[lobe])*np.sign(sign(centre))
        margins[tag]=round(float(np.min(interior[keep])*1000),4)
    return margins
def worldpoints(body):
    ob=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    x=np.empty((len(ob.data.vertices),3),'f')
    ob.data.vertices.foreach_get('co',x.ravel())
    p=np.array(ob.matrix_world)
    return x@p[:3,:3].T+p[:3,3]
def proof():
    who=next(o for o in s.objects if o.get('Performance seed')=='308')
    for o in s.objects:
        if o.get('Performance seed'):o.hide_render=o!=who
    both=ears(who)
    rows=[]
    for f in range(1,who.get('Performance period',who['Gait period'])+1):
        s.frame_set(f)
        rows.append(measure(worldpoints(who),both))
    print('Frames',len(rows),'Minimum penetration in mm',*[k+': '+str(min(row[k] for row in rows)) for k in both],flush=True)
    assert all(min(row.values())>.28 for row in rows)
    (home/'work'/'studs.json').write_text(json.dumps(rows))
    s.frame_set(8)
    xy=worldpoints(who)
    r,l=(Vector(xy[both[k][0]]) for k in ('R','L'))
    side=(r-l).normalized()
    front=Vector((0,0,1)).cross(side).normalized()
    s.render.resolution_x=558;s.render.resolution_y=558
    s.render.resolution_percentage=100
    s.cycles.samples=18
    s.cycles.device='CPU'
    for j,(p,q) in enumerate([(r,1),(l,-1)]):
        target=p+front*.014+Vector((0,0,.003))
        s.camera.location=target+(front*.439+side*q-Vector((0,0,.173))).normalized()*.471
        s.camera.rotation_euler=(target-s.camera.location).to_track_quat('-Z','Y').to_euler()
        s.camera.data.lens=99
        s.render.filepath=str(home/'studies'/('FittingEar%d.png'%(j+1)))
        bpy.ops.render.render(write_still=True)
if __name__=='__main__':proof()
