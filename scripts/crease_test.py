"""Independent intersections around moving arms and sleeve rims."""
import sys,bpy,numpy as np,time,json,collections
from pathlib import Path
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from drape import Pattern,coordinates
from sidefit import skin_vertices
from hinge_test import trace,measures,skin,knots
from deltoid import loops
args=sys.argv[sys.argv.index('--')+1:]
tic=time.perf_counter()
ids={int(n) for n in args if n.isnumeric()}
s=bpy.context.scene
div=int(next((i.split('=')[1] for i in args if i.startswith('div=')),1))
step=int(next((i.split('=')[1] for i in args if i.startswith('step=')),1))
class Part:
 def __init__(self,f):
    self.f=f
    self.ids,ix=np.unique(f,return_inverse=True)
    self.t=ix.reshape(-1,3).tolist()
 def at(self,p):
    return BVHTree.FromPolygons(p[self.ids].tolist(),self.t,all_triangles=True)
def overlap(a,b,ta,tb):
    hits=ta.overlap(tb)
    if not hits:return []
    q=np.asarray(hits)
    fa=a.f[q[:,0]];fb=b.f[q[:,1]]
    keep=(fa[:,:,None]!=fb[:,None,:]).all((1,2))
    if a is b:keep&=q[:,0]<q[:,1]
    return [[a.f[i].tolist(),b.f[j].tolist()] for i,j in q[keep]]
class Joint:
 def __init__(self,o,p,b,tag):
    self.o=o
    self.id=int(o.name.split()[1]) if o.name.startswith('Fan ') else o['Role']
    self.side=tag
    j='RL'.index(tag)
    m=o.data
    tri=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get('vertices',tri.ravel())
    mat=np.empty(len(tri),'i');m.loop_triangles.foreach_get('material_index',mat)
    poly=np.empty(len(tri),'i');m.loop_triangles.foreach_get('polygon_index',poly)
    count=np.empty(len(m.polygons),'i');m.polygons.foreach_get('loop_total',count)
    t=b.z[tri]
    sl=b.sleeves[j]
    self.sl=sl
    extra=o.get("Sleeve bend."+tag)
    seam=np.arange(extra[0],extra[0]+extra[1],dtype=int) if extra else np.empty(0,dtype=int)
    if len(seam):assert (b.z[seam]=="Coat").all() and len(seam)==48
    mask=np.isin(tri,np.concatenate((sl.ravel(),seam)))
    cloth=mask.any(1)&(count[poly]==4)
    self.lines=Part(tri[cloth])
    self.body=Part(tri[(t=='Coat').all(1)&~mask.any(1)])
    palm=np.flatnonzero(b.z=='Fingers.'+tag)
    f=skin_vertices(o,b.z,tri,mat)
    fore=(b.z=='Arm.'+tag)&f
    complete=(np.isin(b.z,['Arm.'+tag,'Fingers.'+tag])&f)
    key='m' if any(m.name.startswith('Arm ') and ' m' in m.name for m in m.materials) else 'f'
    self.cut,self.kind,self.idx,self.mat=trace(o,b.z,b.sleeves,p,tag,key)
    self.hits=collections.defaultdict(list)
    self.s=b.s
    self.boundary=None
    arm=np.flatnonzero(b.z=='Arm.'+tag)
    if self.cut!='long':
        self.boundary=palm[0]-372+np.flatnonzero(loops()[0][:372]==0) if self.kind=='mesh' and len(sl)>2 else arm[:sl.shape[1]]
    self.short=Part(tri[fore[tri].all(1)]) if fore.any() else None
    self.full=Part(tri[complete[tri].all(1)])
    self.positions=[]
    self.margins=[]
    self.peak=[]
    self.loc=sl[0,0]
    self.width=sl.shape[1]
    self.mode=o['Role']
    zone=np.full(len(b.z),-1.)
    if self.cut=='long':
        t=knots(22,True) if len(sl)==25 else knots(len(sl),True)
        zone[sl[:len(t)]]=t[:,None]
        zone[seam]=1.
        area=(zone>.405)&(zone<1.66)
    elif self.kind=='mesh':
        zone[palm[0]-372:palm[0]]=skin(key)[2]
        area=(zone>.445)&(zone<1.736)
    else:
        area=fore
    self.bend=Part(tri[area[tri].all(1)])
    self.idx0=int(arm[0]) if len(arm) else 0
    self.end=int(o.get('Fretwork cycle',o['Performance period']))*div
    self.sampled=[]
 def sample(self,p,k):
    t=1+k/div
    self.positions.append(self.mat@p[self.idx])
    self.sampled.append(t)
    if 'crease' in args:
        region=self.bend
        tree=region.at(p)
        q=overlap(region,region,tree,tree)
        if q:self.hits['flex'].append([t,len(q),q[0]])
        return
    if self.boundary is not None:
        rim=p[self.sl[-1]]
        q=rim-rim.mean(0)
        d=np.roll(q,-1,axis=0)-q
        axis=unit(np.cross(q,d).sum(0))
        norm=unit(np.cross(d,axis))
        if (rim.mean(0)-p[self.sl[0]].mean(0))@axis<0:axis=-axis
        pt=p[self.boundary]-rim.mean(0)
        self.margins.append([(np.min(q@axis)-np.max(pt@axis))*1000,((q*norm).sum(1)-(pt@norm.T).max(0)).min()*1000])
    if 'measure' in args:return
    lines=self.lines.at(p)
    body=self.body.at(p)
    skin=self.full.at(p)
    def test(name,q):
        if q:self.hits[name].append([t,len(q),q[0]])
    test('cuff',overlap(self.lines,self.lines,lines,lines))
    test('seam',overlap(self.lines,self.body,lines,body))
    if self.short is not None and len(self.short.t) and self.cut!='long':
        arm=self.short.at(p)
        test('elbow',overlap(self.short,self.short,arm,arm))
    test('cloth',overlap(self.full,self.lines,skin,lines))
    test('body',overlap(self.full,self.body,skin,body))
 def summary(self):
    line=np.array(self.positions,dtype=float)*1000/self.s
    q=measures(line)
    mx={k:[round(float(v.max()),3),self.sampled[np.argmax(v)]] for k,v in q.items()}
    margin=np.round(np.min(self.margins,axis=0),3).tolist() if self.margins else []
    return dict(id=self.id,role=self.mode,base=int(self.loc),width=self.width,index=self.idx0,side=self.side,cut=self.cut,style=self.kind,values=mx,edge=margin,hits=self.hits,poses=len(line))
def unit(p):return p/np.maximum(np.linalg.norm(p,axis=-1,keepdims=True),1.e-10)
def option(q,default):return next((a.split('=',1)[1] for a in args if a.startswith(q+'=')),default)
div=int(option('div',1))
step=int(option('step',1))
out=option('out','elbows')
assert 1<=div<=8 and step>=1 and Path(out).name==out
ids={int(v) for v in args if v.isnumeric()}
group,total=map(int,option('group','1:1').split(':'))
assert 1<=group<=total
def include(n):
    if n.startswith('Live '):return ('band' in args or not ids) and group==1
    if 'live' in args:return False
    if not n.startswith('Fan ') or not n.split()[1].isnumeric():return False
    k=int(n.split()[1])
    return (k in ids if ids else True) and (k-6)%total==group-1
path=(root/'work'/option('scene','Performance Master.blend')).resolve()
assert path.is_file() and path.is_relative_to(root/'work')
with bpy.data.libraries.load(str(path),link=False) as (src,got):
    got.objects=[n for n in src.objects if include(n) or n.startswith(('Phrasing  /  ','Band | hat pedal','Band | kick pedal','Band | drumstick','Band | wireless handheld'))]
def link(p):
    while p:
        if p.name not in s.objects:s.collection.objects.link(p)
        p=p.parent
actors=[]
for o in got.objects:
    link(o)
    if o.get('Performance seed') is None:continue
    hook=o.modifiers.get('Fitted to head')
    if hook:link(hook.object)
    for label in ('Finish / soften locks','Finish / playing hands'):
        m=o.modifiers.get(label)
        if m:m.show_viewport=False
    actors.append(o)

people={}
for o in actors:
    if 'new' in args:
        import flexion,hinge
        hinge.refine(o)
        flexion.refine(o)
    from types import SimpleNamespace
    from sidefit import regions,section
    z=regions(o)
    b=SimpleNamespace(z=z,sleeves=section(o.data,z=='Coat')[1],s=o['Height m']/1.78)
    p=coordinates(o.data.vertices)
    people[o]=[Joint(o,p,b,tag) for tag in 'RL']
print('Ready',len(people),round(time.perf_counter()-tic,2),flush=True)
for k in range(0,max(j.end for y in people.values() for j in y),step):
    s.frame_set(k//div+1,subframe=k%div/div)
    dg=bpy.context.evaluated_depsgraph_get()
    for o,joints in people.items():
        if k>=joints[0].end:continue
        p=coordinates(o.evaluated_get(dg).data.vertices)
        for j in joints:j.sample(p,k)
    if k%(20*div)==0:print('At',k,round(time.perf_counter()-tic,2),flush=True)
results=[q.summary() for p in people.values() for q in p]
for m in results:
    if not m['hits']:continue
    print(m['id'],m['side'],m['cut'],m['style'],[round(m['values'][k][0],2) for k in ('upper_mm','forearm_mm','cuff_degrees')],m['edge'],[(k,len(v),v[0]) for k,v in m['hits'].items()],flush=True)
assert Path(args[0]).name==args[0]
(root/'work'/(args[0]+'.json')).write_text(json.dumps(results))
print('Recorded',len(results),'arms',sum(i['poses'] for i in results),round(time.perf_counter()-tic,1))
if 'require' in args:
    assert 'crease' in args and 'measure' not in args
    assert not any(r['hits'] for r in results)
