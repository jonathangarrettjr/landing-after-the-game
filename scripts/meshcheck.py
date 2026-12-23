"""Scan triangle areas, detached construction points and motion across every shipped pose.
A flag is a request for visual review. A limb can legitimately fold or hide a small seam.
"""
from pathlib import Path
import sys,json
from collections import Counter
from mathutils import Matrix,Quaternion,Vector
import bpy,numpy as np
root=Path(__file__).resolve().parents[1]
label=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'meshcheck'
s=bpy.context.scene
seen=set()
counts=Counter()
gov=[]
bends={}
shell={}
areas=[]
actors=[]
def coord(block,n):
    p=np.empty((n,3),'f')
    block.foreach_get('co',p.ravel())
    assert np.isfinite(p).all()
    return p
for ob in s.objects:
    if ob.type!='MESH' or ob.data in seen:continue
    m=ob.data
    seen.add(m)
    n=len(m.vertices)
    if not n:
        counts['empty']+=1
        continue
    pts=coord(m.vertices,n)
    used=np.zeros(n,'?')
    ids=np.empty(len(m.loops),'i')
    m.loops.foreach_get('vertex_index',ids);used[ids]=1
    if ob.name in ('Phrasing  /  Guitar • arm offsets','Phrasing  /  Bass • arm offsets'):
        # These point attributes are read explicitly by Sample Index.
        sys.path.insert(0,str(root/'scripts'))
        from string_links import binding
        player=s.objects[ob['Player']]
        points=binding(s,player['Role'])
        used[points]=True
        counts['indexed_arm_offsets']+=len(points)
        counts['live_phrase_controls']+=1
    ar=np.empty(len(m.polygons),'f')
    m.polygons.foreach_get('area',ar)
    zeros=int((ar<1.e-13).sum())
    if zeros or not used.all():
        areas.append([zeros,int((~used).sum()),ob.name])
        counts['zero_area']+=zeros;counts['unused']+=int((~used).sum())
    counts['unique_meshes']+=1
    if ob.get('Performance seed') is None:continue
    counts['people']+=1
    keys=m.shape_keys
    assert keys and keys.animation_data and keys.animation_data.action and not keys.use_relative
    assert len(keys.key_blocks)>3
    edges=np.empty((len(m.edges),2),'i');m.edges.foreach_get('vertices',edges.ravel())
    cur=np.empty((len(keys.key_blocks),len(m.edges)),'f')
    jump=0;index_jump=0
    hook=ob.modifiers.get('Fitted to head')
    if hook:
        h=hook.object
        act=h.animation_data
        curves=act.action.layers[0].strips[0].channelbag(act.action_slot).fcurves
        lookup={(c.data_path,c.array_index):c for c in curves}
        seam=np.array(hook.vertex_indices,int)
        if len(seam)==0:
            group=ob.vertex_groups[hook.vertex_group].index
            seam=np.array([v.index for v in ob.data.vertices if any(g.group==group for g in v.groups)])
        def deform(q,k):
            # Reapply the actual head control at the time of this pose. The
            # hooked row stays in rest coordinates in the key blocks.
            t=1.+(ob['Gait period'] if ob.get('Quay pace') else ob['Performance period'])*k/(len(keys.key_blocks)-1)
            loc=Vector([lookup['location',i].evaluate(t) for i in range(3)])
            # A forefoot lift is a second translation on the linked head.
            # Ignoring this layer would stretch the neck in the test alone.
            if ('delta_location',0) in lookup:
                loc+=Vector([lookup['delta_location',i].evaluate(t) for i in range(3)])
            rot=Quaternion([lookup['rotation_quaternion',i].evaluate(t) for i in range(4)]).normalized()
            m=np.array(Matrix.LocRotScale(loc,rot,h.scale)@hook.matrix_inverse)
            q[seam]=q[seam]@m[:3,:3].T+m[:3,3]
        counts['live_head_controls']+=1
    # Under a rig the key data is a secondary correction, expressed in rest space.
    for i,k in enumerate(keys.key_blocks):
        q=coord(k.data,n)
        if i==0:
            # Check the underlying bind pose independently. A live hook
            # can legitimately translate the neck on the first frame.
            initial_error=float(np.linalg.norm(q-pts,axis=1).max())
        if hook:deform(q,i)
        if i==0:first_pose=q.copy()
        counts['shape_keys']+=1;counts['vertices_checked']+=n
        if i:
            diff=np.linalg.norm(q-prev,axis=1)
            peak=diff.max()
            if peak>jump:jump=peak;index_jump=int(diff.argmax())
        dd=q[edges[:,0]]-q[edges[:,1]]
        cur[i]=np.sqrt(np.einsum('ij,ij->i',dd,dd))
        prev=q
    loop=max(initial_error,float(np.linalg.norm(prev-first_pose,axis=1).max()))
    if loop>1.e-4:counts['loop_delta']+=1
    amin,amax=cur.min(0),cur.max(0)
    med=np.sort(cur,axis=0)[len(cur)//2]
    spike=amax-med
    sel=(spike>.040)&(amax>med*1.55)&(amax>.076)
    nflag=int(sel.sum())
    flags=edges[sel]
    def regions(ix):
        return [ob.vertex_groups[t.group].name for t in ob.data.vertices[ix].groups if t.weight>.1]
    max_motion=int(spike.argmax())
    row=dict(name=ob.name,seed=ob['Performance seed'],rig=bool(ob.get('Rig')),wrap=float(loop),v=n,flagged=nflag,
        jump=round(float(jump),5),jump_region=regions(index_jump),worst=int(cur[:,max_motion].argmax()),
        spike=round(float(spike[max_motion]),5),longest=round(float(amax.max()),5),hair=ob.get('Hair','?'),
        spike_region=regions(int(edges[max_motion,0])),relief=ob.get('Shoulder relief',''))
    actors.append(row)
    if nflag:
        regions0=Counter()
        for a,b in flags:regions0.update(regions(int(a)))
        gov.append([nflag,ob.name,regions0.most_common(5)])
        # Record which surfaces were involved. Upper panels have their own
        # check at the shoulder. The rig residual test applies to legs only.
        body_parts={k:set(regions(int(k))) for k in np.unique(flags)}
        legs=[]
        rows=[]
        for j in np.flatnonzero(sel):
            a,b=map(int,edges[j]);joint=body_parts[a]|body_parts[b]
            pair=[a,b,int(cur[:,j].argmax()),round(float(amin[j]),6),
                  round(float(med[j]),6),round(float(amax[j]),6)]
            if joint.intersection({'Select | Leg.L','Select | Leg.R'}):
                legs.append(pair)
            else:
                parts=[sorted(t[9:] for t in body_parts[k] if t.startswith('Select | ')) for k in (a,b)]
                rows.append([*pair,parts])
        assert len(legs)+len(rows)==nflag
        if legs:bends[ob.name]=legs
        if rows:shell[ob.name]=rows
    if counts['people']%200==0:print('Checked',counts['people'],flush=True)
report=dict(counts=counts,areas=areas,people=actors,flags=gov,legs=bends,other=shell)
print('Leg panels',len(bends),'additional reviews',len(shell),flush=True)
(root/'work'/(label+'.json')).write_text(json.dumps(report,ensure_ascii=False),encoding='utf8')
print('Stats',dict(counts),'flagged meshes',len(gov),flush=True)
print('Largest flags',sorted(gov,reverse=True)[:4])
print('Small faces',sorted(areas,reverse=True)[:4])
print('Greatest displacements',[(r['name'],r['jump'],r['jump_region']) for r in sorted(actors,key=lambda r:-r['jump'])[:4]])
