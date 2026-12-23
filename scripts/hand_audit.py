"""Inspect the evaluated high-detail geometry after reopening the master.
All objects, including buried wrist boundaries and the forearm splice, are
read in deformed pose space. The tests never write to the loaded scene."""
from pathlib import Path
import bpy,numpy as np,time,json,sys,collections
from mathutils.bvhtree import BVHTree
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from drape import coordinates
from sidefit import regions,section
from fan_hands import HAND
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
s=bpy.context.scene
def arg(k,default):return next((a.split('=',1)[1] for a in args if a.startswith(k+'=')),default)
src=(base/'work'/arg('scene','Performance Master.blend')).resolve()
assert src.is_relative_to(base/'work')
name=arg('out','hands')
assert Path(name).name==name
div=int(arg('div','1'));steps=int(arg('steps','8'))
a,b=map(int,arg('group','1:1').split(':'))
wanted=set(map(int,[z for z in args if z.isnumeric()]))
def include(n):
    if not n.startswith('Fan ') or not n.split()[1].isnumeric():return False
    j=int(n.split()[1])
    if wanted:return j in wanted
    return (j-1)%b==a-1
start=time.perf_counter()
def log(*words):print(round(time.perf_counter()-start,1),*words,flush=True)
with bpy.data.libraries.load(str(src),link=False) as (source,dest):
    dest.objects=[n for n in source.objects if include(n)]
obs=[o for o in dest.objects if o.get('Performance seed') and any(m.name.startswith(HAND) for m in o.modifiers)]
links=set()
def add(o):
    while o and o.name not in links:
        s.collection.objects.link(o);links.add(o.name)
        o=o.parent
for o in obs:
    add(o)
    for mod in o.modifiers:
        if mod.type=='HOOK':add(mod.object)
        if mod.name.startswith(HAND):
            assert mod.show_render
            mod.show_viewport=True
        elif mod.name=='Finish / soften locks':mod.show_viewport=False
    q=o.data.attributes.new('Audit','INT','POINT')
    q.data.foreach_set('value',np.arange(1,len(o.data.vertices)+1,dtype='i'))
    o.data.update()
log('Loaded',len(obs),a,b)
assert obs,'No hands selected'
def field(m,key,prop='value'):
    d=np.empty(len(m.vertices),'i')
    m.attributes[key].data.foreach_get(prop,d)
    return d
def tris(m):
    t=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get('vertices',t.ravel())
    return t
def norm(q):return np.linalg.norm(q,axis=-1)
def box(P):return P.min(0),P.max(0)
def overlap(a,b):return bool(np.all(a[1]>=b[0]) and np.all(b[1]>=a[0]))
def tree(p,f):return BVHTree.FromPolygons(p.tolist(),f,all_triangles=True)
def verify_seam(p,tri,labels,closed):
    # Only test the skin join. The hidden sleeve end is an open ring.
    root=(labels>=1650)|((labels>=1)&(labels<50))
    k=tri[root[tri].any(1)]
    i=k.ravel();j=np.roll(k,-1,1).ravel()
    edges=np.stack([i,j],1)
    edges=edges[root[edges].any(1)]
    pair,count=np.unique(np.sort(edges,1),axis=0,return_counts=True)
    single,orient=np.unique(edges,axis=0,return_counts=True)
    assert not (orient>1).any()
    assert np.sum(count!=2)==closed,(count.min(),np.sum(count!=2),closed)
class Hand:
    def __init__(self,o):
        self.o=o;self.n=int(o.name.split()[1])
        self.period=int(o['Performance period']);V=regions(o)
        self.steps=steps or self.period*div
        self.parts=[]
        self.faces=tris(o.data)
        self.v=V
        self.rows=[]
        _,sl=section(o.data,V=='Coat')
        self.longs=0
        pp=coordinates(o.data.vertices)
        for j,side in enumerate('RL'):
            mod=o.modifiers.get(HAND+side)
            if not mod:continue
            slot=next(i.identifier for i in mod.node_group.interface.items_tree if i.name=='Gesture')
            ob=mod.properties.inputs[slot]['value']
            assert ob and ob['Gesture']
            f=np.flatnonzero(V=='Fingers.'+side)
            n=12 if len(f)==140 else 16
            if not o.vertex_groups.get('Cuff seam.'+side):self.longs+=n
            self.parts.append([side,f,n,ob['Gesture'],sl[j,-1]])
        self.ready=False;self.flags=collections.Counter()
        self.past=None
    def setup(self,ev,p):
        m=ev.data
        label=field(m,'Palm reference')
        tag=field(m,'Audit')-1
        roots=np.flatnonzero(label==1);assert len(roots)==len(self.parts),(self.o.name,len(roots))
        tri=tris(m)
        verify_seam(p,tri,label,self.longs)
        primary=np.flatnonzero((tag>=0)&(label==0))
        assert len(primary)==len(np.unique(tag[primary])),(self.o.name, len(primary),len(np.unique(tag[primary])))
        self.back=tag[primary];self.old=primary
        self.original=np.zeros(len(self.v),bool)
        self.original[self.back]=True
        self.zones=[]
        areas=self.v[self.faces[:,0]]
        self.idx=[]
        self.selftest=[]
        for k,(side,f,n,kind,rim) in enumerate(self.parts):
            # The last ring is welded when skin continues up the arm.
            # Both remain on a wrist entering a long sleeve.
            width=1649+n if self.o.vertex_groups.get('Cuff seam.'+side) else 1649+2*n
            source=roots[k]+np.arange(width)
            assert np.array_equal(label[source],np.arange(1,width+1)),(self.o.name,k,label[source[:3]])
            local=tri[((tri>=source[0])&(tri<=source[-1])).all(1)]-source[0]
            on=np.where((local<1649).all(1))[0]
            assert len(on)==3276,(self.o.name,len(on))
            self.idx.append((source,local.tolist(),local))
            # Exclude the owner's wrist bands, forearm and garment opening.
            # Test the remaining body, the opposite arm, cups, phones and gear.
            good=self.original[self.faces].all(1)
            good&=~np.isin(areas,['Arm.'+side,'Fingers.'+side])
            if self.longs:
                coat=self.v=='Coat'
                _,S=section(self.o.data,coat)
                good&=~np.isin(self.faces,S['RL'.index(side),-5:].ravel()).any(1)
            t=self.faces[good]
            ind,inv=np.unique(t,return_inverse=True)
            self.zones.append((ind,inv.reshape(-1,3).tolist(),self.v[t[:,0]],t))
            self.rows.append(dict(side=side,kind=kind,length=0.,maxstep=0.,first=None,contacts={},cases=0,arm=0.))
        self.ready=True
    def check(self,dg,u):
        ev=self.o.evaluated_get(dg);me=ev.data
        p=coordinates(me.vertices)
        if not self.ready:self.setup(ev,p)
        if 'every' in args:
            label=field(me,'Palm reference')
            assert all(np.array_equal(label[i],np.arange(1,len(i)+1)) for i,_,_ in self.idx)
            verify_seam(p,tris(me),label,self.longs)
        q=np.zeros((len(self.v),3),'f');q[self.back]=p[self.old]
        new=[]
        for l,(source,tri,loc) in enumerate(self.idx):
            row=self.rows[l];X=p[source]
            Y=X[1649:1649+self.parts[l][2]].mean(0)
            size=norm(X-Y).max()
            if size>row['length']:row['length']=float(size)
            row['cases']+=1
            a,b,z,src=self.zones[l]
            bound=box(X)
            if row['first'] is None:row['first']=u
            if self.past is not None:row['maxstep']=max(row['maxstep'],float(norm(self.past[l]-X).max()))
            new.append(X)
            if 'cross' in args or ('initial' in args and row['cases']==1):
                # Ignore triangle pairs sharing an edge or vertex.
                bvh=tree(X,tri)
                hits=[(i,j) for i,j in bvh.overlap(bvh) if i<j and set(tri[i]).isdisjoint(tri[j])]
                if hits:
                    r=row['contacts'].setdefault('self',[u,0,0,u])
                    r[1]+=1;r[2]=max(len(hits),r[2])
            if 'nocontact' in args:continue
            # Reject distant triangles before constructing a tree.
            F=q[src]
            good=((F.max(1)>=bound[0])&(F.min(1)<=bound[1])).all(1)
            if good.any():
                use=np.flatnonzero(good)
                idx,inv=np.unique(src[good],return_inverse=True)
                own=tree(q[idx],inv.reshape(-1,3).tolist())
                hand=tree(X,tri)
                hits=hand.overlap(own)
                if hits:
                    for zone in set(str(z[use[j]]) for i,j in hits):
                        r=row['contacts'].setdefault(zone,[u,0,0,0])
                        r[1]+=1
                        taken=[i for i,j in hits if str(z[use[j]])==zone]
                        if len(taken)>r[2]:
                            r[2]=len(taken);r[3]=u
            if l and overlap(bound,box(new[0])):
                other=tree(new[0],self.idx[0][1])
                hits=other.overlap(tree(X,tri))
                if hits:
                    r=row['contacts'].setdefault('second hand',[u,0,0,u])
                    r[1]+=1;r[2]=max(len(hits),r[2])
        self.past=new
    def record(self):return {str(self.n)+r['side']:r for r in self.rows}
s.frame_set(1)
actors=[Hand(o) for o in obs]
d={}
for i in range(max(q.steps for q in actors)):
    t=1+i/div if not steps else 1+i*(8./div)
    s.frame_set(int(t),subframe=t-int(t));dg=bpy.context.evaluated_depsgraph_get()
    for actor in actors:
        if i<actor.steps:actor.check(dg,t)
    if i%10==0:log('Pose',i)
for actor in actors:d.update(actor.record())
cases=sum(r['cases'] for r in d.values())
issues={k:r['contacts'] for k,r in d.items() if r['contacts']}
log('Hands',len(d),'measurements',cases,'contacts',len(issues))
log('Contacts',str(issues)[:312])
log('Longest',sorted([(r['length'],k) for k,r in d.items()],reverse=True)[:4])
(base/'work'/(name+'.json')).write_text(json.dumps(d),encoding='utf-8')
if 'require' in args:assert not issues
