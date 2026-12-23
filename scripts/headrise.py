"""Carry a linked portrait with the part of a cheer driven by the feet.

A gallery head drives a hook on the neck edge and, when present, the
baseball cap. Those vertices must stay in their bind pose on all keys.
Apply the common translation to the head instead. The body and the hook
then move once together. Keep the original glance curves editable.
"""
import numpy as np
if __name__=='__main__':
    from pathlib import Path
    import sys
    home=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(home/'scripts'))
from drape import coordinates

def follow(head,move,period):
    assert head.delta_location.length<1.e-8
    action=head.animation_data.action
    assert action.users==1
    bag=action.layers[0].strips[0].channelbag(head.animation_data.action_slot)
    assert not any(c.data_path=='delta_location' for c in bag.fcurves)
    skip=period/(len(move)-1)
    for j,v in enumerate(move):
        head.delta_location=v
        head.keyframe_insert('delta_location',frame=1.+skip*j,group='Forefoot')
    cs=[c for c in bag.fcurves if c.data_path=='delta_location']
    assert len(cs)==3
    for c in cs:
        y=move[:,c.array_index]
        assert len(c.keyframe_points)==len(y)
        for j,p in enumerate(c.keyframe_points):
            # The absolute shape sequence uses a uniform Catmull-Rom spline.
            # Cubic Bezier segments reproduce it with handles at one third.
            x,v=p.co
            slope=.5*(y[min(j+1,len(y)-1)]-y[max(j-1,0)])
            p.interpolation='BEZIER'
            p.handle_left_type=p.handle_right_type='FREE'
            p.handle_left=(x-skip/3,v-slope/3)
            p.handle_right=(x+skip/3,v+slope/3)
        c.modifiers.new('CYCLES')
        c.update()
    head['Foot response']='Forefoot • follows the displacement of the body'

def sync(o):
    if not o.get('Heel rise'):return False
    hook=o.modifiers.get('Fitted to head')
    if not hook or hook.object.get('Foot response'):return False
    head=hook.object
    assert head.parent==o and head.get('Linked portrait')
    assert np.max(abs(np.array(head.matrix_parent_inverse)-np.eye(4)))<1.e-7
    ring=list(head.data['Neck join'])
    idx=o.vertex_groups['Select | Neck join'].index
    seam=np.array([v.index for v in o.data.vertices if any(g.group==idx for g in v.groups)],'i')
    bind=hook.matrix_inverse.inverted()
    ref=np.array([bind@head.data.vertices[j].co for j in ring],dtype=float)
    ids=np.array(hook.vertex_indices,dtype='i')
    assert len(seam)==len(ring) and np.array_equal(seam,ids[:len(ring)])
    keys=o.data.shape_keys.key_blocks
    assert all(k.interpolation=='KEY_CATMULL_ROM' for k in keys)
    raw=np.stack([coordinates(k.data) for k in keys])
    # The seam and the cap have a common rigid shift. Measure it in
    # actor coordinates, including the first key's ground correction.
    move=(raw[:,seam]-ref[None]).mean(1)
    assert np.max(abs(move[0]-move[-1]))<1.e-6
    fixed=raw[:,ids]-move[:,None]
    assert np.max(np.ptp(fixed,axis=0))<1.e-6
    assert np.max(abs(fixed[0,:len(seam)]-ref))<1.e-6
    raw[:,ids]=fixed[0]
    raw[:,seam]=ref
    for k,r in zip(keys,raw):k.data.foreach_set('co',r.ravel())
    o.data.vertices.foreach_set('co',raw[0].ravel())
    o.data.update()
    follow(head,move,float(o['Performance period']))
    return True

def finish(scene):
    fixed=[o.name for o in scene.objects if sync(o)]
    assert len(fixed)==34,len(fixed)
    print('Linked heads following the heel motion',len(fixed),flush=True)
    return fixed

def verify(source,wd,number,parts=4):
    """Compare the two edges of the animated head join and every point
    driven by the head, including the caps and newly fitted short cuts.
    Use one group at a time to limit memory. No scene data are saved.
    """
    import json,time,bpy
    from sidefit import regions
    import surface_index
    s=bpy.context.scene
    assert source.is_file() and source.suffix.lower()=='.blend' and 0<=number<parts and parts in (4,8,16,32)
    assert not any(o.get('Performance seed') for o in s.objects), 'Use a fresh Blender process'
    def include(name):
        return (name.startswith('Fan ') and name.split()[1].isnumeric()
                and int(name.split()[1])%parts==number)
    with bpy.data.libraries.load(str(source),link=False) as (a,b):
        b.objects=[n for n in a.objects if include(n)]
    def attach(o):
        while o:
            if o.name not in s.objects:s.collection.objects.link(o)
            o=o.parent
    records={}
    def capture(o):
        h=o.modifiers.get('Fitted to head')
        assert h and h.show_render and h.show_viewport
        assert h.object.parent==o
        z=regions(o)
        attach(h.object)
        seam=np.flatnonzero(z=='Neck join')
        topo=np.array(h.object.data['Neck join'])
        row=coordinates(h.object.data.vertices)[topo].astype(float)
        ids=np.array(h.vertex_indices)
        assert np.array_equal(seam,ids[:len(row)])
        M=np.array(h.matrix_inverse)
        base=coordinates(o.data.vertices)[ids]
        local=base@M[:3,:3].T+M[:3,3]
        assert len(seam)==len(row)>0
        count=int(o['Performance period'])*4
        assert count>0
        c=bool(o.get('Short cut'))
        if c:assert np.array_equal(np.flatnonzero(z=='Hair'),ids[len(row):])
        # The packed version shows the case bevels and articulated fingers.
        # Tag the original vertices in this disposable test copy and follow
        # them through the active modifier stack, even if indices change.
        surface_index.activate(o)
        report=dict(samples=0,period=count//4,short=c,tracked=len(ids),neck_mm=0.,control_mm=0.,worst_frame=1.)
        records[o.name]=report
        return o,h.object,row,ids,local,count,report
    work=[capture(v) for v in b.objects if v.get('Detail')=='Gallery']
    assert work
    print(len(work),'controls',flush=True)
    tic=time.perf_counter()
    for j in range(max(e[-2] for e in work)):
        s.frame_set(1+j//4,subframe=.25*(j%4))
        dg=bpy.context.evaluated_depsgraph_get()
        for actor,head,row,ids,ref,n,log in work:
            if j>=n:continue
            ev=actor.evaluated_get(dg)
            if ev.data.attributes.get(surface_index.LABEL) is None:
                assert not actor.data.attributes.get(surface_index.LABEL)
                assert len(ev.data.vertices)==len(actor.data.vertices)
                slots=ids
            else:
                source_ids,digits=surface_index.labels(actor,ev)
                keep=np.flatnonzero(digits==0)
                native=source_ids[keep]
                count=np.bincount(native,minlength=len(actor.data.vertices))
                assert np.all(count[ids]==1),(actor.name,j)
                positions=np.full(len(count),-1,dtype='i')
                positions[native]=keep
                slots=positions[ids]
                assert np.array_equal(source_ids[slots],ids) and not digits[slots].any()
            current=coordinates(ev.data.vertices)[slots]
            linked=head.evaluated_get(dg)
            T=np.array(linked.matrix_local)
            def error(a,b):
                return float(np.max(np.linalg.norm(a-(b@T[:3,:3].T+T[:3,3]),axis=1))*1000)
            delta=error(current[:len(row)],row)
            rigid=error(current,ref)
            if rigid>log['control_mm']:log['worst_frame']=1.+j*.25
            log['neck_mm']=max(log['neck_mm'],delta)
            log['control_mm']=max(log['control_mm'],rigid)
            log['samples']+=1
        if not j%96:print(j//4,round(time.perf_counter()-tic,2),flush=True)
    (wd/('head-track-'+('' if parts==4 else str(parts)+'-')+str(number)+'.json')).write_text(json.dumps(records,ensure_ascii=False),encoding='utf8')
    print('Total pose samples',sum(v['samples'] for v in records.values()),flush=True)
    for k in ('neck_mm','control_mm'):
        print(k,sorted([(d[k],name) for name,d in records.items()],reverse=True)[:2],flush=True)
        assert max(q[k] for q in records.values())<.02

if __name__=='__main__':
    name,group,*sub=sys.argv[sys.argv.index('--')+1:]
    assert len(sub)<=1
    work=home/'work'
    work.mkdir(exist_ok=True)
    verify(work/name,work,int(group),int(sub[0]) if sub else 4)
