"""Measure floor contact in the saved edition. Supply the path to the .blend after --.
Use the optional 'motion' or 'quarter' argument to sample the whole performance cycle.
All distances are in millimetres. This is a surface test, not a dynamics simulation.
"""
from pathlib import Path
import json, sys, time
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

scripts = Path(__file__).resolve().parent
sys.path.insert(0, str(scripts))
from soundboard import local

def load_scene(src):
    if bpy.data.filepath or not bpy.app.background:
        raise RuntimeError("Run with --background --factory-startup in a new process.")
    if src.suffix.lower() != '.blend' or not src.is_file():
        raise FileNotFoundError(src)
    # Read only the stage, moving players and their control meshes.
    select = ('Phrasing  /  ', 'Live • Guitar', 'Live • Bass',
              'Band  /  Bass,', 'Band  /  Electric guitar,',
              'Backline   /   Bass', 'Backline   /   Electric',
              'Sleiman  /  01', 'Stage dressing  |  Amp cabinets',
              'Backline  /  Monitor', 'Stage dressing  |  Scuffed')
    s = bpy.context.scene
    with bpy.data.libraries.load(str(src), link=False) as (before, after):
        after.objects = [n for n in before.objects if n.startswith(select)]
    for obj in after.objects:
        while obj is not None:
            if obj.name not in s.objects:
                s.collection.objects.link(obj)
            obj = obj.parent
    s.frame_set(2929)
    bpy.context.view_layer.update()
    return s

def vertices(obj, graph):
    ev = obj.evaluated_get(graph)
    p = np.empty((len(ev.data.vertices),3), 'f')
    ev.data.vertices.foreach_get('co', p.ravel())
    m = np.asarray(ev.matrix_world)
    return 1000. * (p @ m[:3,:3].T + m[:3,3])

def faces(obj, graph):
    data = obj.evaluated_get(graph).data
    t = np.empty((len(data.loop_triangles),3),'i')
    data.loop_triangles.foreach_get('vertices',t.ravel())
    return t

def tree(p,t):
    # Keeping only referenced vertices speeds up repeated overlap tests.
    a,b = np.unique(t, return_inverse=True)
    return BVHTree.FromPolygons(p[a], b.reshape(-1,3), all_triangles=True)

def inspect_floor(s):
    from mathutils.bvhtree import BVHTree
    result={}
    controls=sorted([o for o in s.objects if o.get('Board copy')],key=lambda o:o['Board copy'])
    assert len(controls)==2 and controls[0].data is controls[1].data
    graph=bpy.context.evaluated_depsgraph_get()
    stage=next(o for o in s.objects if o.name.startswith("Sleiman  /  01"))
    amp=next(o for o in s.objects if o.name.startswith("Stage dressing  |  Amp cabinets"))
    def extract(ob):return vertices(ob,graph),faces(ob,graph)
    floor=tree(*extract(stage))
    def grounding(world):
        start=Vector(world+[0,0,48])
        at,normal,index,h=floor.ray_cast(start,Vector((0,0,-1)),130.)
        return round(h-48,4)if at else None
    for ob in controls:
        name=ob['Board copy']
        p,t=extract(ob)
        data=ob.data
        assert not data.shape_keys and len(ob.vertex_groups)==7
        for v in data.vertices:
            assert len(v.groups)==1 and v.groups[0].weight==1.
        group=np.array([v.groups[0].group for v in data.vertices])
        assert not np.ptp(group[t],axis=1).any()
        assert np.min(p[:,2])>1149.98 and np.isfinite(p).all()
        origin,axes=local(name)
        bound,fc=extract(ob.parent)
        box,wire=(4528,10532) if name=='guitar' else (4284,10288)
        active=(bound-origin)@axes.T
        support=[]
        vv=active[box:box+8]
        assert np.max(abs(vv.mean(0)-[0,485,37.25]))<.008
        for v in bound[box:box+8]:
            if v[2]<1152.:support.append(grounding(v))
        for j in range(3):
            block=bound[box+344+j*50:box+378+j*50]
            assert np.sum(abs(block[:,2]-1150.)<.01)==9
            toe=block[abs(block[:,2]-1150.)<.01].mean(0)
            support.append(grounding(toe))
        assert len(support)==7 and all(u is not None and abs(u)<.01 for u in support),support
        # At both ends of the new flex, the 12-sided tube is captured by a fitting
        # or the existing cable. Check the actual mesh contact at those joins.
        leads=np.flatnonzero(group==6)
        assert len(leads)==1536
        flex=tree(p,t[group[t[:,0]]==6])
        plugs=tree(p,t[group[t[:,0]]==0])
        entry=[]
        for i,j in enumerate([box-70,wire]):
            test=fc[(fc.min(1)>=j)&(fc.max(1)<j+70)]
            last=bound[j+63:j+70].mean(0)
            tail=p[leads[768*i:768*i+12]].mean(0)
            offset=np.linalg.norm(last-tail)
            overlap=tree(bound,test).overlap(flex)
            assert overlap and 1.<offset<4.,(name,i,len(overlap),offset)
            entry.append([len(overlap),round(float(offset),4)])
        # Amp returns were part of the earlier set. Verify both enter the side rail.
        head,fp=extract(amp)
        box_tree=plugs
        h=(head-origin)@axes.T
        returns=[]
        for center in ([[-292,444,36.2],[-292,524.5,36.2]]if name=='guitar'else [[292,444,36.2],[292,524.5,36.2]]):
            mask=np.linalg.norm(h-center,axis=1)<11.
            assert mask.sum()==7,mask.sum()
            slots=fp[mask[fp].any(1)]
            ret=tree(head,slots)
            count=len(box_tree.overlap(ret))
            assert count>4
            assert len(flex.overlap(ret))==0
            returns.append(count)
        start=7320 if name=='guitar' else 16740
        def amp_line(i):
            a=start+252*i
            hit=fp[(fp.min(1)>=a)&(fp.max(1)<a+252)]
            return tree(head,hit)
        trunk,feed,other=map(amp_line,range(3))
        assert not feed.overlap(other),name
        assert trunk.overlap(feed) and trunk.overlap(other)
        assert not flex.overlap(feed) and not flex.overlap(other)
        assert not floor.overlap(feed) and not floor.overlap(other)
        boxes=next(p for p in s.objects if p.name.startswith('Backline  /  Monitor'))
        units=tree(*extract(boxes))
        assert trunk.overlap(units)
        # Check the fasteners and speaker trim as well as the flat floor.
        scuffs=next(p for p in s.objects if p.name.startswith('Stage dressing  |  Scuffed'))
        caps=tree(*extract(scuffs))
        rest=(fp.max(1)<start)|(fp.min(1)>=start+756)
        cabinet=tree(head,fp[rest])
        for test in (trunk,feed,other):
            assert not test.overlap(caps)
            assert not test.overlap(cabinet)
        assert not flex.overlap(caps)
        for seq in (1,2):
            q=head[start+seq*252:start+seq*252+252]
            h=float(q[:,2].min())-1150.
            assert .0<h<.011,h
        n=len(flex.overlap(plugs))
        assert n>5
        result[name]=dict(ordered_groups=[g.name for g in ob.vertex_groups],supports_mm=support,
            flex_entry=entry,connector_contacts=n,amp_contacts=returns,modified=int(ob.parent['Floor vertices']))
        print('Floor fittings',name,result[name],flush=True)
    return result

def legs(s,role,graph):
    """Build the static test volume once. Exclude the moving instrument above it."""
    live = s.objects['Live • '+role.title()]
    board, = [o for o in s.objects if o.get('Board copy') == role]
    core = board.parent
    pose = vertices(live,graph)
    low = pose[:,2] < 1800.
    triangles = faces(live,graph)
    test = triangles[low[triangles].any(1)]
    origin,axes = local(role)
    base = vertices(board,graph)
    body = vertices(core,graph)
    body_faces = faces(core,graph)
    deck = (body - origin) @ axes.T
    under = np.min(deck[body_faces,2],axis=1) < 300.
    lead = next(o for o in s.objects if o.name.startswith('Stage dressing  |  Amp cabinets'))
    amp = vertices(lead,graph)
    ip = faces(lead,graph)
    entry = 7320 if role == 'guitar' else 16740
    run = ip[(ip.min(1)>=entry)&(ip.max(1)<entry+756)]
    feed = run[(amp[run]-origin)[...,2].min(1)<400.]
    target = tree(np.vstack([base,body,amp]),
                  np.vstack([faces(board,graph),body_faces[under]+len(base),feed+len(base)+len(body)]))
    assert int(live['Fretwork cycle']) == 672 and len(test)>260
    def sample():
        v = vertices(live,graph)
        assert len(v)==len(pose) and np.min(v[~low,2])>1605.
        leg = (v[low]-origin) @ axes.T
        toe = leg[leg[:,2]<145.]
        assert len(toe)>10
        hits = tree(v,test).overlap(target)
        return [float(toe[:,1].max()),float(toe[:,2].min()),float(abs(toe[:,0]).max()),len(hits)]
    return sample

def check_movement(s,div):
    # Sample both players together to evaluate the animated scene only once per pose.
    s.frame_set(2689)
    graph = bpy.context.evaluated_depsgraph_get()
    probes = {r:legs(s,r,graph) for r in ('guitar','bass')}
    data = {r:[] for r in probes}
    start = time.perf_counter()
    for k in range(672*div):
        s.frame_set(2401+k//div,subframe=(k%div)/div)
        for role,probe in probes.items():
            data[role].append(probe())
        if k%(96*div)==0:
            print('Cycle',k,'of',672*div,round(time.perf_counter()-start,2),'s',flush=True)
    report = {}
    for role,points in data.items():
        v = np.array(points)
        hits = np.flatnonzero(v[:,3]>0)
        report[role] = dict(poses=len(v),maximum_toe_y_mm=round(float(v[:,0].max()),3),
            minimum_tread_mm=round(float(v[:,1].min()),3),
            maximum_low_width_mm=round(float(v[:,2].max()),3),
            contact_count=len(hits),contact_frames=(2401+hits/div).tolist())
    return report

def main(args):
    src = Path(args[0]).resolve()
    div = {'static':0,'motion':1,'quarter':4}[args[1] if len(args)>1 else 'static']
    s = load_scene(src)
    result = dict(version=bpy.app.version_string,fittings=inspect_floor(s))
    if div:
        result['samples_per_frame']=div
        result['players']=check_movement(s,div)
    print('PEDAL_REPORT',json.dumps(result,ensure_ascii=True,sort_keys=True),flush=True)
    if div:
        assert all(x['poses']==672*div and x['contact_count']==0 for x in result['players'].values())
    print('Both pedalboards checked',flush=True)

if __name__=='__main__':main(sys.argv[sys.argv.index('--')+1:])
