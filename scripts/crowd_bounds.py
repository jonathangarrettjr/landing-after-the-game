"""Broad phase for the court. Split the fitted meshes at the two sleeves,
the hands, the head and the rest of the body. Include every corner of a
boundary polygon in its neighbouring regions. A separating plane for two
regions rules out collisions even if one mesh is inside the other's box.
Only surviving candidates require a per-triangle test in Blender.
"""
from pathlib import Path
import bpy, numpy as np, sys, time, math, json
from collections import Counter
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
import sidefit,surface_index
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
source=root/'work'/next((a for a in args if a.endswith('.blend')),'Performance Master.blend')
walking='walking' in args
gestures='gestures' in args
assert not (walking and gestures)
if gestures:
    import math
    from railspace import FINGERTIPS_MM
    neighbours=((26,369),(209,458),(823,825))
    selected={n for a,b in neighbours for n in (a,b)}
    assert selected==set(FINGERTIPS_MM)
label='crowd-routes' if walking else 'crowd-floor'
start=time.perf_counter()
say=lambda *a:print(round(time.perf_counter()-start,1),*a,flush=True)
assert source.is_file() and source.resolve().is_relative_to(root/'work')
assert source.is_file()
out=root/'work'
s=bpy.context.scene
def is_walker(tag):
    return tag.endswith('Transit') or 993<=int(tag.split()[1])<=998 or 1112<=int(tag.split()[1])<=1121
def load():
    global s
    if not walking and not gestures:
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
        s=bpy.context.scene
        return {int(o.name.split()[1]):o for o in s.objects if o.name.startswith('Fan ') and o.get('Performance seed') is not None and not is_walker(o.name)}
    with bpy.data.libraries.load(str(source),link=False) as (src,got):
        got.objects=[n for n in src.objects if n.startswith('Fan ') and n.split()[1].isnumeric() and is_walker(n)==walking and (not gestures or int(n.split()[1]) in selected)]
    result={}
    for o in got.objects:
        n=int(o.name.split()[1])
        assert n not in result and o.get('Performance seed')
        result[n]=o
        p=o
        while p:
            if p.name not in s.objects:s.collection.objects.link(p)
            p=p.parent
        hook=o.modifiers.get('Fitted to head')
        if hook and hook.object.name not in s.objects:s.collection.objects.link(hook.object)
    return result
def axes():
    q=[[0.,0.,1.]]
    for i in range(8):
        t=i*math.pi/8
        for z in ((0.,.64,-.64,1.56,-1.56) if i%2==0 else (0.,)):
            q.append([math.cos(t),math.sin(t),z])
    a=np.asarray(q,dtype='f')
    a/=np.linalg.norm(a,axis=1)[:,None]
    return a
directions=axes()
def coords(o,v):
    p=np.empty((len(o.data.vertices),3),'f')
    o.data.vertices.foreach_get('co',p.ravel())
    M=np.asarray(o.matrix_world,dtype='f')
    v[:]=p@M[:3,:3].T+M[:3,3]
def groups(o,head,ev):
    me=o.data
    z=sidefit.regions(o)
    v=np.zeros(len(me.vertices),'i')
    _,sl=sidefit.section(me,z=='Coat')
    for j,t in enumerate(('R','L')):
        v[z=='Arm.'+t]=j*2+2
        v[sl[j].ravel()]=j*2+2
        extra=o.get('Sleeve bend.'+t)
        if extra:v[extra[0]:extra[0]+extra[1]]=j*2+2
        v[z=='Fingers.'+t]=j*2+3
    v[np.isin(z,['Head','Face','Hair','Eyes','Hairstyle'])]=1
    idx,digit=surface_index.labels(o,ev)
    v=v[idx]
    for j in (1,2):v[digit==j]=j*2+1
    me=ev.data
    links=np.empty(len(me.loops),'i')
    me.loops.foreach_get('vertex_index',links)
    first=np.empty(len(me.polygons),'i')
    me.polygons.foreach_get('loop_start',first)
    sizes=np.diff(np.r_[first,len(links)])
    codes=v[links]
    cross=np.nonzero(np.minimum.reduceat(codes,first)!=np.maximum.reduceat(codes,first))[0]
    result=[]
    for i in range(6):
        inset=v==i
        for poly in cross:
            ids=links[first[poly]:first[poly]+sizes[poly]]
            if (v[ids]==i).any():inset[ids]=True
        indices=np.flatnonzero(inset)
        if i==1 and head:
            indices=np.r_[indices,np.arange(len(me.vertices),len(me.vertices)+head)]
        result.append(indices)
    return result
class Visitor:
    def __init__(self,n,o,dg):
        self.i=n
        self.o=o
        hook=o.modifiers.get('Fitted to head')
        self.head=hook.object if hook and hook.object.type=='MESH' else None
        count=len(self.head.evaluated_get(dg).data.vertices) if self.head else 0
        ev=o.evaluated_get(dg)
        self.indices=groups(o,count,ev)
        self.n=len(ev.data.vertices)
        self.work=np.zeros((self.n+count,3),'f')
        self.role=o['Role']
        self.d=int(o['Performance period'])
        self.val=[]
        self.frames=[]
        assert walking==is_walker(o.name)
    def capture(self,dg,f):
        ev=self.o.evaluated_get(dg)
        if ev.hide_render:
            assert walking,(self.i,f)
            return
        coords(ev,self.work[:self.n])
        if self.head:
            coords(self.head.evaluated_get(dg),self.work[self.n:])
        h=np.full((6,2,len(directions)),-np.inf,'f')
        for j,ids in enumerate(self.indices):
            if not len(ids):continue
            a=directions@self.work[ids].T
            h[j,0]=a.max(1)
            h[j,1]=-a.min(1)
        self.val.append(h)
        self.frames.append(f)
def save():
    people=load()
    for o in people.values():surface_index.activate(o)
    say('Loaded',len(people),'walking',walking)
    s.frame_set(1)
    dg=bpy.context.evaluated_depsgraph_get()
    bodies=[Visitor(i,o,dg) for i,o in sorted(people.items())]
    say('Prepared',Counter(x.role for x in bodies))
    for f in range(1,1+(3072 if walking else max(x.d for x in bodies))):
        s.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        for x in bodies:
            if walking or f<=x.d:x.capture(dg,f)
        if f%(480 if walking else 16)==0:say('frame',f)
    if not walking:
        # Include frame numbers well beyond the first performance cycle.
        # A late override, a nonrepeating driver or a shifted parent must
        # not silently take a stationary person out of their motion bounds.
        for f in (109,641,1089,1383,1804,1903,2253,2441,2871,3072):
            s.frame_set(f)
            dg=bpy.context.evaluated_depsgraph_get()
            worst=(0.,0)
            for x in bodies:
                x.capture(dg,f)
                last=x.val.pop()
                x.frames.pop()
                repeat=x.val[(f-1)%x.d]
                mask=np.isfinite(last)
                assert np.array_equal(mask,np.isfinite(repeat))
                gap=np.abs(last[mask]-repeat[mask]).max()
                if gap>worst[0]:worst=(float(gap),x.i)
            say('Cycle probe',f,worst)
            assert worst[0]<.00045,(f,worst)
    data={}
    meta={}
    for x in bodies:
        if not x.frames:
            assert walking
            continue
        assert np.all(np.diff(x.frames)>0),x.i
        if not walking:assert len(x.frames)==x.d
        meta[x.i]=[x.role,x.d,x.frames[0],x.frames[-1]]
        sample=np.asarray(x.val)
        if not np.all(np.diff(x.frames)==1):
            # A returning passer-by may appear in two different shots.
            # Empty bounds suppress the interval when the actor is hidden.
            assert walking
            filled=np.full((x.frames[-1]-x.frames[0]+1,)+sample.shape[1:],-np.inf,'f')
            filled[np.asarray(x.frames)-x.frames[0]]=sample
            sample=filled
            say('Separate appearances',x.i,len(x.frames),len(sample))
        data['f'+str(x.i)]=sample
    assert len(meta)==(52 if walking else 1064)
    np.savez(out/(label+'.npz'),axis=directions,labels=np.array(json.dumps(meta)),**data)
    say('Saved',label,len(data))
def moving_space():
    """Look between frames where a gesture once reached a neighbour.
    A gap along ANY one tested direction separates two sets of triangles.
    The result gives a lower bound at those instants, not the exact distance.
    """
    div=16
    people=load()
    assert set(people)==selected
    for o in people.values():surface_index.activate(o)
    s.frame_set(1)
    dg=bpy.context.evaluated_depsgraph_get()
    bodies={i:Visitor(i,o,dg) for i,o in people.items()}
    for j in range(max(x.d for x in bodies.values())*div):
        s.frame_set(j//div+1,subframe=(j%div)/div)
        dg=bpy.context.evaluated_depsgraph_get()
        for b in bodies.values():
            if j<b.d*div:b.capture(dg,1+j/div)
    report={}
    for a,b in neighbours:
        u,v=bodies[a],bodies[b]
        A,B=np.array(u.val),np.array(v.val)
        steps=np.arange(div*min(3072,math.lcm(u.d,v.d)))
        assert len(A)==u.d*div and len(B)==v.d*div
        left,right=steps%len(A),steps%len(B)
        worst=np.full(len(steps),-.110)
        # Region pairs always more than 110 mm apart need no finer test.
        broad=A.max(0)[:,None]+B.max(0)[None,:,::-1]
        for i,k in zip(*np.where(broad.min((-2,-1))>-.110)):
            gap=A[left,i]+B[right,k,::-1]
            worst=np.maximum(worst,gap.min((-2,-1)))
        tick=int(worst.argmax())
        report[f'{a} {b}']=dict(samples=len(steps),closest_sample=1+tick/div,
            separation_mm=math.floor(-1.e6*float(worst[tick]))/1000)
    say('Pairs',report)
    path=out/'gesture-space.json'
    path.write_text(json.dumps(dict(subdivisions=div,results=report),indent=2))
    if 'require' in args:assert min(q['separation_mm'] for q in report.values())>10.
if __name__=='__main__':
    if gestures:moving_space()
    else:save()
