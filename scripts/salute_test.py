"""Check the animated skin and clothing on arms raised in the court.
Use Blender in background mode. Append only the selected fan meshes to
an empty scene. The input project is never changed. This reads sleeve
centres and finger surfaces from the evaluated geometry, after fitting.
"""
from pathlib import Path
import bpy,sys,numpy as np,json,time
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
import surface_index
from sidefit import section,regions
arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
name=next((x for x in arg if x.endswith('.blend')),'Performance Master.blend')
file=(base/'work'/name).resolve()
assert file.is_file() and file.is_relative_to((base/'work').resolve())
div=int(next((t[4:] for t in arg if t.startswith('div=')),4))
label=next((t[4:] for t in arg if t.startswith('out=')),'overhead')
assert 1<=div<=8 and Path(label).name==label
s=bpy.context.scene
start=time.perf_counter()
with bpy.data.libraries.load(str(file),link=False) as (src,got):
    got.objects=[n for n in src.objects if n.startswith('Fan ') and n.split()[-1] in ('Cheer','Dance','Phone')]
fans={int(o.name.split()[1]):o for o in got.objects}
assert len(fans)==len(got.objects) and len(fans)>280
for o in fans.values():
    surface_index.activate(o)
    p=o
    while p:
        if p.name not in s.objects:s.collection.objects.link(p)
        p=p.parent
    hook=o.modifiers.get('Fitted to head')
    if hook and hook.object.name not in s.objects:s.collection.objects.link(hook.object)
s.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
with np.load(base/'assets/portraits/knuckles.npz') as raw:
    palms={sex:np.flatnonzero((raw[sex+'rest'][372:,2]>.025)&(raw[sex+'rest'][372:,2]<.081)) for sex in ('m','f')}
arms=[]
class Body:
    def __init__(self,i,o):
        self.i=i
        self.o=o
        self.height=float(o['Height m'])
        self.frames=int(o['Performance period'])*div
        self.points=np.empty((self.frames+1,2,9))
        self.temp=np.empty((len(o.evaluated_get(dg).data.vertices),3),'f')
        self.groups=[]
        body=regions(o)
        _,sleeves=section(o.data,body=='Coat')
        old,digit=surface_index.labels(o,o.evaluated_get(dg))
        owner=np.full(len(body),-1,'i')
        use=digit==0
        owner[old[use]]=np.flatnonzero(use)
        assert self.height>1.4,(self.height,o.name)
        if o.get('Rig'):assert o.parent is not None and o.parent.name==o['Rig']
        for j,side in enumerate(('R','L')):
            ids=np.flatnonzero(body=='Fingers.'+side)
            if (digit==j+1).any():
                skin=np.flatnonzero(digit==j+1)[:1649]
                core=skin[palms['m']]
            elif len(ids)>=1649:
                sex='m' if any(m.name.startswith('Arm ') and ' m' in m.name for m in o.data.materials) else 'f'
                core=owner[ids[palms[sex]]]
                skin=owner[ids[:1649]]
            elif len(ids)==140:
                core=ids[8:24]
                skin=ids
            else:
                core=ids[:27]
                skin=ids
            assert len(core)>0
            ring=owner[sleeves[j,0]]
            assert min(ring.min(),core.min(),skin.min())>=0
            self.groups.append((ring,core,skin))
            arms.append((self,j))
    def read(self,k):
        ob=self.o.evaluated_get(dg)
        p=self.temp
        ob.data.vertices.foreach_get('co',p.ravel())
        for side,(ring,palm,skin) in enumerate(self.groups):
            joint=p[ring].mean(axis=0)
            hand=p[palm].mean(axis=0)
            length=np.sqrt(np.sum(np.square(p[skin]-joint),axis=1)).max()
            a=self.points[k,side]
            a[:3],a[3:6]=joint,hand
            a[6:]=[length,np.linalg.norm(hand-joint),p[skin,2].max()-joint[2]]
bodies=[Body(n,o) for n,o in sorted(fans.items())]
print('Players',len(bodies),'arms',len(arms),flush=True)
for k in range(max(b.frames for b in bodies)+1):
    s.frame_set(1+k//div,subframe=(k%div)/div)
    dg=bpy.context.evaluated_depsgraph_get()
    for b in bodies:
        if k<=b.frames:b.read(k)
    if not k%(24*div):print('Sample',k,'elapsed',round(time.perf_counter()-start,1),flush=True)
def summary(bunch):
    def identify(op):
        def entry(b,j):
            data=op(b,b.points[:,j])
            i=int(np.argmax(data))
            return float(data[i]),b.i,'RL'[j],1+i/div
        v=sorted([entry(b,j) for b,j in bunch],reverse=True)
        q=[i[0] for i in v]
        return dict(maximum=round(q[0],6),median=round(float(np.median(q)),6),
                    upper_examples=[(round(x,6),n,side,frame) for x,n,side,frame in v[:6]])
    return dict(people=len(bunch)//2,arms=len(bunch),arm_samples=sum(b.frames+1 for b,j in bunch),
        furthest_surface_over_height=identify(lambda b,x:x[:,6]/b.height),
        palm_reach_over_height=identify(lambda b,x:x[:,7]/b.height),
        hand_above_shoulder_m=identify(lambda b,x:x[:,8]),
        palm_speed_m_s=identify(lambda b,x:np.linalg.norm(np.diff(x[:,3:6],axis=0),axis=-1)*div*24.),
        relative_palm_speed_m_s=identify(lambda b,x:np.linalg.norm(np.diff(x[:,3:6]-x[:,:3],axis=0),axis=-1)*div*24.),
        hand_loop_difference_mm=identify(lambda b,x:np.linalg.norm(x[:1,3:6]-x[-1:,3:6],axis=-1)*1000.))
results={'samples_per_frame':div,
    'method':'Animated arm surfaces in Blender. The centre of the first sleeve ring estimates the shoulder. A group of palm vertices estimates hand position. Surface reach uses the furthest finger mesh vertex, divided by the height assigned to the actor. This is a screen for excessive reach, not a bone measurement. Speeds include the dance and jump. Times start at frame 1 of the repeating performance.'}
for role in ('cheer','dance','phone'):
    r=results[role]=summary([(b,j) for b,j in arms if b.o['Role']==role])
    print(role,r['people'],r['arm_samples'],[(k,v['maximum']) for k,v in r.items() if isinstance(v,dict)],flush=True)
assert all(np.isfinite(b.points).all() for b in bodies)
(base/'work'/(label+'.json')).write_text(json.dumps(results,indent=2),encoding='utf-8')
