"""Measure each leg in Blender's evaluated performance, including the frames
between the authored poses. Compare the mean radius over the thigh, the
largest diameter across it and the position of the skin at the shorts hem.
Use group=1:8 through group=8:8 to work in smaller blocks.
"""
from pathlib import Path
import bpy, time, sys, json, numpy as np
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from leg_fit import cm,unit,dot,radii,length,index_leg
from sidefit import regions
from drape import coordinates
from suede import anchors
t0=time.perf_counter()
opts=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def arg(name,default):
    return next((v.split('=',1)[1] for v in opts if v.startswith(name+'=')),default)
src=base/'work'/arg('scene','Performance Master.blend')
num,count=map(int,arg('group','1:1').split(':'))
dest=base/'work'/(arg('out','thigh-motion-'+str(num))+'.json')
div=int(arg('div','4'))
assert 1<=div<=8 and 1<=num<=count<=1121
assert all(p.resolve().is_relative_to((base/'work').resolve()) for p in (src,dest))
select={int(v) for v in opts if v.isnumeric()}
part=arg('part','cycle')
assert part in ('cycle','entrance','encore')
if part!='cycle':
    assert not select and count==num==1
    select=set(range(975,980)) if part=='entrance' else {0}
def choose(n):
    if n.startswith('Live '):
        return (0 in select) if select else num==1
    if n.startswith('Fan ') and n.split()[1].isnumeric():
        label=int(n.split()[1])
        return label in select if select else (label-6)%count==num-1
    return False
def log(*q):
    print(*q,'elapsed',round(time.perf_counter()-t0,2),flush=True)
s=bpy.context.scene
with bpy.data.libraries.load(str(src),link=False) as (a,b):
    b.objects=[name for name in a.objects if choose(name)]
people=[o for o in b.objects if o and o.get('Performance seed')]
assert people
log('Reading',len(people),part)
start_frame=1.
end_frame=None
if part=='entrance':
    assert len(people)==5
    step=[(o.parent['Stair contacts'],int(o['Performance period']))for o in people]
    start_frame=float(np.floor(min(x[0]-n for x,n in step)))
    end_frame=float(np.ceil(max(x[2]+n for x,n in step)))
if part=='encore':
    assert len(people)==5
    start_frame,end_frame=2689.,3072.
assert end_frame is None or 1<=start_frame<end_frame<=3072
def pose(t):
    now=t+int(start_frame)*div
    s.frame_set(now//div,subframe=now%div/div)

links=set()
def join(q):
    while q and q.name not in links:
        s.collection.objects.link(q);links.add(q.name)
        q.hide_viewport=False
        if q.animation_data and q.animation_data.action:
            act=q.animation_data
            for fc in act.action.layers[0].strips[0].channelbag(act.action_slot).fcurves:
                if fc.data_path=='hide_viewport':fc.mute=True
        q=q.parent
for o in people:
    join(o)
    for m in o.modifiers:
        if m.type=='HOOK':join(m.object)
        if m.name.startswith(('Finish / fingers.','Finish / playing hands','Finish / case radius','Finish / soften')):m.show_viewport=False


def leg_checks(d,p,s):
    main,c,k=index_leg(d,s)
    rad=radii(p[:,c]).mean(-1)
    test=rad[:,2:min(k+1,len(c))]
    swell=(test-np.minimum.accumulate(test,axis=1)).max(1)*1e3
    if d['cut']!='shorts':return np.column_stack([swell])
    n=c.shape[-1];I=c[-1,-1]+1+np.arange(n*3).reshape(-1,n)
    X=p[:,I];q=p[:,c[-1]]
    U=cm(q)[:,None]
    v=q-U
    edges=np.roll(v,-1,1)-v
    normal=unit(np.cross(v,edges).sum(1,keepdims=True))
    out=unit(np.cross(edges,normal))
    normal=np.where(dot(cm(q)-cm(p[:,c[-3]]),normal[:,0])[:,None]>0,normal,-normal)
    B=X[:,0]-U
    hidden=dot(v,normal)[...,0].min(1)-dot(B,normal)[...,0].max(1)
    side=(dot(v,out)[...,0]-(B@out.swapaxes(1,2)).max(1)).min(1)
    start=X[:,1]-U;run=X[:,2]-X[:,1]
    t=-dot(start,normal)/np.maximum(dot(run,normal),1e-7)
    span=start+run*np.clip(t,0.,1.)
    clearance=(dot(v,out)[...,0]-(span@out.swapaxes(1,2)).max(1)).min(1)
    return np.column_stack([swell,1e3*hidden,1e3*side,1e3*clearance,1e2*length(span).mean(1)/rad[:,-1]])


def evaluate(d,p,s):
    main,cloth,k=index_leg(d,s)
    if d['kind']=='other':
        block=p[:,main[:k+1]]
        r=radii(block).mean(-1)
        m=(r-np.minimum.accumulate(r,axis=1)).max(1)[:,None]*1.e3
    else:
        block=p[:,cloth[2:k+1]]
        m=leg_checks(d,p,s)
    assert np.isfinite(m).all() and np.isfinite(block).all()
    rad=radii(block).mean(-1)*1.e3
    opposite=np.roll(block,block.shape[2]//2,axis=2)
    diam=length(block-opposite).max(2)*1.e3
    major=(diam-np.minimum.accumulate(diam,axis=1)).max(1)
    change=np.abs(np.diff(rad,axis=0)).max(1)*div
    def peak(x,offset=0):
        j=int(x.argmax())
        return [round(float(x[j]),5),start_frame+(j+offset)/div]
    stats=dict(samples=len(p),cycle=(len(p)-1)/div,radius_mm=peak(m[:,0]),diameter_mm=peak(major),
               max_mm_per_frame=peak(change,1))
    if d['kind']=='shorts':
        stats['opening_mm']=[[round(float(x.min()),5),start_frame+int(x.argmin())/div] for x in m[:,1:4].T]
    return stats

class Legs:
    def __init__(self,o):
        self.o=o
        self.size=1.78/o['Height m']
        z=regions(o)
        L,R=[np.flatnonzero(z=='Leg.'+t) for t in 'LR']
        self.idx=np.r_[R,L]
        self.n=len(z)
        self.period=int(o['Performance period'])
        self.frames=(self.period if end_frame is None else int(end_frame-start_frame))*div+1
        kind=o.get('Bottom cut','other')
        if kind not in ('jeans','shorts'):kind='drums' if o['Role']=='drums' else 'other'
        self.record=dict(kind=kind,cut=o.get('Bottom cut','other'),detail=o['Detail'],
                     role=o['Role'],l=len(R),r=len(L),rig=bool(o.get('Rig')))
        assert bool(o.get('Thigh fit'))==(kind!='other')
        self.lookup=None
        self.poses=[]
        self.runs=[]
        self.finished=0
    def point(self,dg):
        ev=self.o.evaluated_get(dg)
        co=coordinates(ev.data.vertices)
        if self.lookup is None:
            self.lookup=self.idx if len(co)==self.n else anchors(self.o,ev)[0][self.idx]
        self.poses.append(co[self.lookup])
        if len(self.poses)>=48:self.flush()
    def flush(self):
        if len(self.poses)<2:return
        q=np.stack(self.poses).astype(float)*self.size
        self.runs.append((self.finished*1./div,{s:evaluate(self.record,q,s) for s in 'RL'}))
        self.finished+=len(self.poses)-1
        self.poses=self.poses[-1:]
    def finish(self):
        self.flush()
        assert self.frames==self.finished+1
        both={}
        for side in 'RL':
            runs=[(offset,info[side])for offset,info in self.runs]
            item=dict(samples=self.frames,cycle=self.period,first=start_frame,last=start_frame+(self.frames-1)/div)
            for k in ['radius_mm','diameter_mm','max_mm_per_frame']:
                options=[(v[k][0],x+v[k][1])for x,v in runs]
                item[k]=max(options,key=lambda a:a[0])
            if self.record['kind']=='shorts':
                item['opening_mm']=[min((v['opening_mm'][i][0],x+v['opening_mm'][i][1]) for x,v in runs)for i in range(3)]
            both[side]=item
        return dict(**self.record,legs=both)
pose(0)
actors=[Legs(o) for o in people]
log('Starting',sum(m.frames for m in actors))
for step in range(max(m.frames for m in actors)):
    pose(step)
    dg=bpy.context.evaluated_depsgraph_get()
    for m in actors:
        if step<m.frames:m.point(dg)
    if step%(24*div)==0:log('Frame',start_frame+step/div)
rows={m.o.name:m.finish()for m in actors}
report=dict(part=part,group=num,groups=count,subdivisions=div,people=rows)
dest.write_text(json.dumps(report,ensure_ascii=False,indent=1),encoding='utf-8')
for kind in ['shorts','jeans','drums','other']:
    cases=[(leg["radius_mm"][0],n,s,leg["radius_mm"][1],leg["samples"]) for n,d in rows.items() if d['kind']==kind for s,leg in d['legs'].items()]
    if cases:log(kind,len(cases),sum(x[-1]for x in cases),max(cases)[:-1])
log('Finished')
