"""Re-cut the shirt trim around a common moving centre line.
The rows on both sides of a join share the same coordinate and tangent.
No change to vertex order, armature weights or animation channels.
"""
from pathlib import Path
import numpy as np,bpy
def unit(p):
    return p/np.maximum(1.e-11,np.linalg.norm(p,axis=-1,keepdims=True))
def trim(o):
    me=o.data
    role=o['Role']
    tokens={'guitar':'indigo serge','vocal':'cream silk','drums':'T-shirt binding'}
    if role not in tokens:return []
    key=next(i for i,m in enumerate(me.materials) if tokens[role] in m.name)
    vid=np.unique([v for p in me.polygons if p.material_index==key for v in p.vertices])
    pieces=vid.reshape(-1,2,7)
    assert len(pieces)==(24 if role=='drums' else 28)
    sets=[(pieces,role=='drums')]
    if role=='vocal':
        # A slim return under the silk facing, in warm brass.
        sets.append((pieces[:,0,0][:,None,None]+14+np.arange(8).reshape(1,2,4),False))
    return sets
def close(points,panels,closed):
    m,_,size=panels.shape
    old=points[panels].astype('d')
    cent=old.mean(2)
    delta=np.max(np.linalg.norm(cent[:-1,1]-cent[1:,0],axis=1))
    assert delta<.00012,delta
    if closed:
        knots=(cent[:,0]+np.roll(cent[:,1],1,axis=0))*.5
        leading=unit(knots-np.roll(knots,1,axis=0))
        trailing=np.roll(leading,-1,axis=0)
    else:
        knots=np.vstack([cent[0,0],(cent[:-1,1]+cent[1:,0])*.5,cent[-1,1]])
        run=unit(np.diff(knots,axis=0))
        leading=np.vstack([run[0],run])
        trailing=np.vstack([run,run[-1]])
    a=unit(leading+trailing)
    b=unit(np.cross(a,[0.,0.,1.]))
    c=np.cross(a,b)
    # Mitre in the bend plane while preserving the full outer diameter.
    phase=(np.arange(size)[None,:]+.236)*2.*np.pi/size
    radius=np.median(np.linalg.norm(old-cent[:,:,None,:],axis=-1))
    off=radius*(np.cos(phase)[:,:,None]*b[:,None]+np.sin(phase)[:,:,None]*c[:,None])
    diff=trailing-leading
    half=unit(diff)
    bend=1./np.maximum(.821,np.sum(a*leading,axis=1))-1.
    off+=half[:,None]*np.sum(off*half[:,None],axis=2,keepdims=True)*bend[:,None,None]
    rows=knots[:,None]+off
    if closed:rows=np.concatenate([rows,rows[:1]],axis=0)
    points[panels[:,0]]=rows[:-1]
    points[panels[:,1]]=rows[1:]
def join(s):
    for o in s.objects:
        if not o.get('Performance seed') or not o.name.startswith('Live ') or o.get('Trim rows'):continue
        panels=trim(o)
        if not panels:continue
        me=o.data
        p=np.empty((len(me.vertices),3),'f')
        keys=[me.vertices]+[k.data for k in me.shape_keys.key_blocks]
        for key in keys:
            key.foreach_get('co',p.ravel())
            for ids,closed in panels:close(p,ids,closed)
            key.foreach_set('co',p.ravel())
        arr=np.concatenate([q[0].ravel() for q in panels])
        inside=set(arr.tolist())
        for f in me.polygons:
            if f.vertices[0] in inside:
                f.use_smooth=len(f.vertices)==4
        o['Trim rows']=sum(len(w[0]) for w in panels)
        me.update()
        print('Joined',o.name,o['Trim rows'],len(keys),'pose blocks',flush=True)
