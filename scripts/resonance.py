"""A stage close-up. Warm indirect light inside the mouth.
The archived head mesh includes a return surface behind the lips and the
dental arch. Give those faces the same deep colour. Move the forward
part of the tongue with the jaw and the shapes of the vowels.
"""
from pathlib import Path
import numpy as np
from drape import coordinates,smooth
from encore import Features

def inner_surface(mesh,patch):
    """The box behind the lips also catches four little islands on the
    outer jaw. Only the continuous lining of the mouth belongs to this
    material. Resolve the cut on shared edges, ignoring corner touches."""
    by_edge={}
    for i in np.flatnonzero(patch):
        for edge in mesh.polygons[int(i)].edge_keys:
            by_edge.setdefault(edge,[]).append(int(i))
    pending=set(map(int,np.flatnonzero(patch)))
    parts=[]
    while pending:
        stack=[pending.pop()]
        joined=[]
        while stack:
            i=stack.pop()
            joined.append(i)
            for edge in mesh.polygons[i].edge_keys:
                for j in by_edge[edge]:
                    if j in pending:
                        pending.remove(j)
                        stack.append(j)
        parts.append(joined)
    keep=np.zeros_like(patch)
    assert sorted(map(len,parts))==[1,1,4,4,124]
    keep[max(parts,key=len)]=True
    return keep

def finish(scene):
    o=scene.objects.get('Live • Vocal')
    voice=scene.objects.get('Band | vocal articulation')
    if not voice or not o or o.get('Open notes'):return
    mesh=o.data
    with np.load(Path(__file__).resolve().parents[1]/'assets/Heads.npz') as H:
        src=H['caucasian-female-young'][:4388].astype(float)
        mark=Features(o,H)
    start=mark.start
    idx=next(i for i,m in enumerate(mesh.materials) if 'oral cavity' in m.name)
    inside=np.zeros(len(mesh.vertices),bool)
    x,y,z=src.T
    inside[start:start+len(x)]=(abs(x)<43.8)&(y>0.)&(y<79.1)&(z>-18.7)&(z<45.1)
    slot=np.empty(len(mesh.polygons),'i');mesh.polygons.foreach_get('material_index',slot)
    v=np.empty(len(mesh.loops),'i');mesh.loops.foreach_get('vertex_index',v)
    f=np.empty(len(slot),'i');mesh.polygons.foreach_get('loop_start',f)
    patch=(slot==mark.skin)&np.logical_and.reduceat(inside[v],f)
    patch=inner_surface(mesh,patch)
    slot[patch]=idx;mesh.polygons.foreach_set('material_index',slot)
    jaw=voice.data
    assert len(jaw.vertices)==432+19*36
    poses=[mesh.vertices]+[b.data for b in mesh.shape_keys.key_blocks]
    oral=[jaw.vertices]+[b.data for b in jaw.shape_keys.key_blocks]
    def coord(Q):return (Q-origin)@inv
    angles=[]
    for i,(s,t) in enumerate(zip(poses,oral,strict=True)):
        s.foreach_get('co',mark.p.ravel())
        origin,R=mark.basis()
        inv=np.linalg.inv(R)
        top=coord(mark.p[mark.enamel])
        pts=coordinates(t)
        q=coord(pts)
        accent=max(0.,i-1)*np.pi*2./(len(poses)-2.)
        centre=q[:432].mean(0)
        dist=(top[:,2].min()-centre[2]-2.)
        open_note=smooth((dist-7.)/14.5)
        part=q[432:].reshape(19,36,3)
        a=np.linspace(0.,1.,19)[:,None]
        height=smooth((part[:,:,2]-centre[2]+10.3)/9.)
        power=np.exp(-((a-.531)/.481)**2)
        depth=np.exp(-((part[:,:,0]-1.)/15.8)**2)
        accent_height=9.23+1.178*np.sin(6.*accent+.314)
        part[:,:,2]+=accent_height*(.009+.991*open_note)*(.24+.76*height)*power*(.32+.68*depth)
        pts[432:]=q[432:]@R+origin
        t.foreach_set('co',pts.ravel())
        angles.append((dist,open_note,float(part[:,:,2].max()-top[:,2].min())))
    mesh.update();jaw.update()
    o['Open notes']='Lip shade, reflected fill and independent tongue movement'
    print('Singing',int(patch.sum()),np.round(np.percentile(angles,[0,50,100],axis=0),2).tolist(),flush=True)
