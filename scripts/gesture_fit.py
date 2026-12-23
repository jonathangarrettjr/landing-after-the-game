"""Check a raised hand or forearm against its owner's head or opposite arm.
Include the held device, frames of glasses, cap, wristbands and the linked head
when present. Test the material surfaces in Blender during a full gesture.
"""
from pathlib import Path
import bpy,sys,numpy as np,json,time
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from sidefit import regions,section
import surface_index
from mathutils.bvhtree import BVHTree
from collections import Counter
import math
arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
name=next((x for x in arg if x.endswith('.blend')),'Performance Master.blend')
file=(base/'work'/name).resolve()
assert file.is_file() and file.is_relative_to((base/'work').resolve())
div=int(next((t[4:] for t in arg if t.startswith('div=')),4))
label=next((t[4:] for t in arg if t.startswith('out=')),'hand_clearance')
assert 1<=div<=8 and Path(label).name==label
s=bpy.context.scene
start=time.perf_counter()
wanted=next((t[4:] for t in arg if t.startswith('ids=')),'')
subset={int(q) for q in wanted.split(',') if q}
with bpy.data.libraries.load(str(file),link=False) as (src,got):
    got.objects=[n for n in src.objects if n.startswith('Fan ') and n.split()[1].isdigit() and (not subset or int(n.split()[1]) in subset) and ('all' in arg or n.split()[-1] in ('Cheer','Dance','Phone'))]
fans={int(o.name.split()[1]):o for o in got.objects}
assert len(fans)==len(got.objects) and (len(fans)>280 if not subset else len(fans)==len(subset))
for o in fans.values():
    p=o
    while p:
        if p.name not in s.objects:s.collection.objects.link(p)
        p=p.parent
    hook=o.modifiers.get('Fitted to head')
    if hook and hook.object.name not in s.objects:s.collection.objects.link(hook.object)
if 'tailor' in arg:
    import fall
    fall.finish(s,False)
for o in fans.values():surface_index.activate(o)
s.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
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

class Limb:
    def __init__(self,n,o):
        self.o=o
        self.id=n
        self.frames=int(o['Performance period'])*div
        hook=o.modifiers.get('Fitted to head')
        self.head=hook.object if hook and hook.object.type=='MESH' else None
        count=len(self.head.evaluated_get(dg).data.vertices) if self.head else 0
        z=regions(o)
        _,sleeves=section(o.data,z=='Coat')
        self.codes=np.full(len(z),-1,'i')
        self.codes[np.isin(z,['Head','Face','Hair','Eyes','Hairstyle','Portrait','Accessories'])]=0
        for idx,part in enumerate(('Arm.R','Fingers.R','Arm.L','Fingers.L'),1):
            self.codes[z==part]=idx
        # Include fabric outside the shoulder cap. On the lightest
        # long sleeves there need not be any separate skin below it.
        for j,arm in enumerate(sleeves):
            self.codes[arm[5:].ravel()]=1+2*j
            extra=o.get('Sleeve bend.'+'RL'[j])
            if extra:self.codes[extra[0]:extra[0]+extra[1]]=1+2*j
        # Use the render-time palm and finger shapes. Preserve the coded
        # forearm and sleeve from the original topology after cuff welding.
        ev=o.evaluated_get(dg)
        owner,digit=surface_index.labels(o,ev)
        self.codes=self.codes[owner]
        z=z[owner]
        self.hands=0
        for j,side in enumerate(('R','L'),1):
            if np.any(digit==j):
                self.codes[digit==j]=2*j
                z[digit==j]='Fingers.'+side
                self.hands+=1
        if count:
            z=np.concatenate([z,np.full(count,'Portrait')])
            self.codes=np.r_[self.codes,np.zeros(count,'i')]
        self.names=z
        # Expand each projection over faces that bridge two zones.
        me=ev.data
        poly=np.empty(len(me.polygons),'i')
        me.polygons.foreach_get('loop_start',poly)
        vid=np.empty(len(me.loops),'i')
        me.loops.foreach_get('vertex_index',vid)
        stop=np.r_[poly[1:],len(vid)]
        c=self.codes[vid]
        joins=np.flatnonzero(np.maximum.reduceat(c,poly)!=np.minimum.reduceat(c,poly))
        self.indices=[]
        for i in range(5):
            mask=self.codes==i
            for j in joins:
                ids=vid[poly[j]:stop[j]]
                if (self.codes[ids]==i).any():mask[ids]=True
            self.indices.append(np.flatnonzero(mask))
        assert all(len(arr) for arr in self.indices),(n,Counter(z))
        self.n=len(me.vertices)
        self.p=np.zeros((self.n+count,3),'f')
    def shape(self,objs):
        sets=[]
        start=0
        for ev in objs:
            m=ev.data
            m.calc_loop_triangles()
            t=np.empty((len(m.loop_triangles),3),'i')
            m.loop_triangles.foreach_get('vertices',t.ravel())
            sets.append(t+start)
            start+=len(m.vertices)
        return np.concatenate(sets)
    def check(self,f,dg):
        ev=self.o.evaluated_get(dg)
        objs=[ev]
        p=self.p
        coords(ev,p[:self.n])
        if self.head:
            objs.append(self.head.evaluated_get(dg))
            coords(objs[-1],p[self.n:])
        bounds=np.full((5,2,len(directions)),-np.inf,'f')
        for k,i in enumerate(self.indices):
            if not len(i):continue
            d=directions@p[i].T
            bounds[k,0]=d.max(1)
            bounds[k,1]=-d.min(1)
        pending=np.flatnonzero((bounds[A]+bounds[B,::-1,:]).min((1,2))>=-.00015)
        if not len(pending):return 0
        tri=self.shape(objs)
        codes=self.codes[tri]
        cache={}
        def mesh(n):
            if n in cache:return cache[n]
            t=tri[(codes==n).any(1)]
            u,r=np.unique(t,return_inverse=True)
            cached=BVHTree.FromPolygons(p[u].tolist(),r.reshape(-1,3).tolist(),all_triangles=True),t
            cache[n]=cached
            return cached
        for q in pending:
            a,b=A[q],B[q]
            first,x=mesh(a)
            second,y=mesh(b)
            touches=first.overlap(second)
            if not touches:continue
            i,j=np.array(touches).T
            labels=Counter((str(self.names[x[u,0]]),str(self.names[y[v,0]])) for u,v in touches)
            span=np.round(p[x[i].ravel()].mean(0).astype(float),4).tolist()
            contacts.setdefault(self.id,[]).append([f,len(touches),labels.most_common(3),span])
        return len(pending)
A,B=np.array([(0,i) for i in range(1,5)]+[(a,b) for a in (1,2) for b in (3,4)]).T
contacts={}
models=[Limb(n,o) for n,o in fans.items() if not subset or n in subset]
print('Loaded',len(models),round(time.perf_counter()-start,2),flush=True)
samples,active=0,0
for z in range(max(q.frames for q in models)):
    s.frame_set(1+z//div,subframe=z%div/div)
    dg=bpy.context.evaluated_depsgraph_get()
    for model in models:
        if model.frames>z:
            active+=model.check(1+z/div,dg)
            samples+=1
    if z%(20*div)==0:print('Frame',1+z/div,samples,active,len(contacts),round(time.perf_counter()-start,2),flush=True)
data={'live_hands':sum(m.hands for m in models),'characters':len(models),'subdivisions':div,'poses':samples,'pairs':samples*len(A),'triangles_tested_for':active,'contacts':contacts}
for n,rows in contacts.items():print('Check',n,len(rows),max(rows,key=lambda w:w[1]),flush=True)
(base/'work'/(label+'.json')).write_text(json.dumps(data,indent=1))
print('Poses',samples,'mesh pairs',active,'review',len(contacts),flush=True)
if 'require' in arg:
    assert not contacts
    if not subset and 'all' in arg:assert data['live_hands']==1452
