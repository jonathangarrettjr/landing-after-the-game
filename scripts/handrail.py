"""Check the Riverwalk and upper gallery against nearby fittings.

Run each batch from a fresh Blender session to keep peak memory small.
Static fittings are read in world space, with arrays evaluated. For each
person, sample the visible body, shoes, outfit, fingers and hand props.
Portraits attached as separate objects and most floor surfaces are
outside this test. The switchback stairs include all treads.
This test samples a selection of fixtures and people.
"""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import time, json, sys, bpy
import numpy as np
from collections import Counter,defaultdict
here=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(here/'scripts'))
import sidefit,surface_index
root=here/'work'
args=sys.argv[sys.argv.index('--')+1:]
s=bpy.context.scene
s.render.threads_mode='FIXED';s.render.threads=2
index=int(args[0])
source=root/(args[1] if len(args)>1 else 'Performance Master.blend')
out=(args[2] if len(args)>2 else 'rail')+f'-{index:02d}'
periods={607:(553,840),609:(553,840),860:(841,936),861:(841,936),862:(1,840),863:(1,840)}
still=list(range(625,860))+list(range(864,885))
selection=[still[a:a+36] for a in range(0,len(still),36)]
selection.insert(0,list(periods))
selection.append(list(range(1039,1068)))
selection.append(list(range(1081,1091))+list(range(1098,1112)))
selection.append([66,115,143,157,162,182,202,231,400,425,432,459,490,503])
if index>=len(selection):raise ValueError(index)
cast=set(selection[index])
if 'limit' in args:cast={int(v) for v in args[args.index('limit')+1:] if v.isnumeric()}
started=time.monotonic()
def fixture(v):
    return v.startswith(('Rail  |  ', 'Column  |  market hall', 'Riverwalk • ',
        'West promenade  |  menu easels', 'West riverwalk  |  table service',
        'Patio gallery • ', 'Scissor stair ', 'Restaurant • main rooms ',
        'Ring deck • radial beams', 'Cafe  |  ', 'Palm • Lantern court',
        'Sleiman  /  03   River flagstaffs', 'High tops • phone and drinks',
        'Sleiman  /  01   Rolling deck', 'Market stands • game night'))
def figure(v):return v.startswith('Fan ') and v.split()[1].isnumeric() and int(v.split()[1]) in cast
with bpy.data.libraries.load(str(source),link=False) as (a,b):
    b.objects=[v for v in a.objects if fixture(v) or figure(v)]
actors={}
architecture=[]
def attach(q):
    while q:
        if q.name not in s.objects:s.collection.objects.link(q)
        q=q.parent
for o in b.objects:
    if o.get('Performance seed') is not None:
        actors[int(o.name.split()[1])]=o
        surface_index.activate(o)
        head=o.modifiers.get('Fitted to head')
        if head:attach(head.object)
    elif o.type=='MESH':architecture.append(o)
    attach(o)
assert set(actors)==cast
if 'adapt' in args:
    import matchday
    matchday.fit(s)
    import railspace
    railspace.position(s,subset=True)
class Wall:
    def __init__(self,o,dg):
        self.o=o
        self.alive=False
        e=o.evaluated_get(dg)
        m=e.data
        if not m.loop_triangles or e.hide_render:return
        M=np.array(e.matrix_world,dtype=np.float32)
        box=np.array(e.bound_box)@M[:3,:3].T+M[:3,3]
        self.lo=box.min(0);self.hi=box.max(0)
        self.alive=self.lo[2]<=7.6 and self.hi[2]>.02 and self.lo[1]<51 and self.hi[1]>-42
        self.data=None
    def nearby(self,lo,hi):
        if not self.alive or np.any(self.lo>hi) or np.any(self.hi<lo):return
        if self.data is None:
            e=self.o.evaluated_get(dg)
            p,tri=mesh(e)
            box=p[tri]
            self.data=p,tri,box.min(1),box.max(1)
        p,tri,low,high=self.data
        ids=tri[((low<=hi)&(high>=lo)).all(1)]
        if not len(ids):return
        used,new=np.unique(ids.ravel(),return_inverse=True)
        return p[used],new.reshape(-1,3)
def mesh(e):
    M=np.array(e.matrix_world,dtype=np.float32)
    m=e.data
    p=np.empty((len(m.vertices),3),'f')
    m.vertices.foreach_get('co',p.ravel())
    t=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get('vertices',t.ravel())
    return p@M[:3,:3].T+M[:3,3],t
rate=16 if 'fine' in args else 4 if 'quarter' in args else 1
ranges={}
zones={}
plan=defaultdict(list)
for n,o in actors.items():
    z=int(o.get('Performance period',0))
    assert z
    ranges[n]=periods.get(n,(841,840+z))
    zones[n]=sidefit.regions(o)
    if 'trace' in args:print(n,o.name,len(zones[n]),[(m.name,m.show_viewport) for m in o.modifiers],flush=True)
    for i in range(ranges[n][0]*rate,(ranges[n][1]+1)*rate):plan[i].append(n)
samples=defaultdict(list)
for n,dates in ranges.items():
    for f in (np.linspace(*dates,14,dtype=int) if n in periods else [dates[0]]):
        samples[int(f)].append(n)
positions=defaultdict(list)
for f,cluster in sorted(samples.items()):
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    for n in cluster:
        origin=actors[n].evaluated_get(dg).matrix_world.translation[:]
        positions[n].append(origin)
walls=[Wall(o,dg) for o in architecture]
boxes={}
candidates={}
for n,points in positions.items():
    lo=np.min(points,0)+[-1.15,-1.15,.036]
    hi=np.max(points,0)+[1.15,1.15,2.4]
    xyz=[];tris=[];names=[]
    for wall in walls:
        piece=wall.nearby(lo,hi)
        if piece is None:continue
        v,t=piece
        tris.extend((t+len(xyz)).tolist())
        xyz.extend(v.tolist())
        names.extend([wall.o.name]*len(t))
    candidates[n]=len(tris)
    if 'trace' in args:
        print('POINT',n,np.round(np.mean(points,0),2),len(tris),Counter(names).most_common(4),flush=True)
    if not tris:continue
    p=np.array(xyz)
    boxes[n]=BVHTree.FromPolygons(xyz,tris,all_triangles=True),names,p.min(0),p.max(0)
del walls
print('Fixtures',len(architecture),'visitors',len(actors),'nearby',len(boxes),round(time.monotonic()-started,2),flush=True)
import treads
stance={}
for n,o in actors.items():
    if 'Tread stance' in o:
        centre,up,top=treads.station(o)
        stance[n]={'centre':centre,'up':up,'top':top,'fit':list(o['Tread stance']),'samples':0,
                   'min_clearance':10.,'sole_low':10.,'sole_high':-10.,'crossings':0}
visits=Counter();overlap=Counter();contacts=defaultdict(list)
for frame,cluster in sorted(plan.items()):
    s.frame_set(frame//rate,subframe=(frame%rate)/rate)
    dg=bpy.context.evaluated_depsgraph_get()
    for n in cluster:
        e=actors[n].evaluated_get(dg)
        if e.hide_render:continue
        visits[n]+=1
        if n not in boxes:continue
        wall,names,lo,hi=boxes[n]
        p,tri=mesh(e)
        loc=surface_index.zones(actors[n],e,zones[n])
        assert len(loc)==len(p)
        if n in stance:
            measures=stance[n]
            shoes=[]
            for foot in ('R','L'):
                used=loc=='Shoe.'+foot
                contact=float(p[used,2].min()-measures['top'])
                measures['sole_low']=min(measures['sole_low'],contact)
                measures['sole_high']=max(measures['sole_high'],contact)
                depth=measures['up']*(p[used,0]-measures['centre'])
                gap=min(5.62/32-.049/2-depth.max(),depth.min()+5.62/32)
                measures['min_clearance']=min(measures['min_clearance'],float(gap))
                shoes.append((float(p[used,0].min()),float(p[used,0].max())))
            # Both shoes can project to the same part of the X axis when
            # the toes turn in. In that case test their full triangles.
            if shoes[0][1]>=shoes[1][0]:
                def foot_tree(side):
                    select=loc[tri[:,0]]=='Shoe.'+side
                    idx=tri[select]
                    use,local=np.unique(idx.ravel(),return_inverse=True)
                    return BVHTree.FromPolygons(p[use].tolist(),local.reshape(-1,3).tolist(),all_triangles=True)
                if foot_tree('R').overlap(foot_tree('L')):
                    measures['crossings']+=1
            measures['samples']+=1
        if np.any(p.min(0)>hi) or np.any(p.max(0)<lo):continue
        overlap[n]+=1
        # Keep every face whose own bounds overlap the fixture bounds,
        # including triangles with no vertex strictly inside.
        w=p[tri]
        keep=((w.max(1)>=lo)&(w.min(1)<=hi)).all(1)
        t=tri[keep]
        if not len(t):continue
        used,idx=np.unique(t.ravel(),return_inverse=True)
        body=BVHTree.FromPolygons(p[used].tolist(),idx.reshape(-1,3).tolist(),all_triangles=True)
        hit=body.overlap(wall)
        if not hit:continue
        a,c=np.array(hit).T
        at=p[t[a].ravel()].mean(0)
        count=Counter((names[j],str(loc[t[i,0]])) for i,j in hit)
        contacts[n].append([frame/rate,len(hit),count.most_common(5),np.round(at.astype(float),4).tolist()])
for n,entry in sorted(contacts.items()):print('Inspect',n,len(entry),max(entry,key=lambda x:x[1]),flush=True)
report=dict(finished_hands=True,subdivisions=rate,stance=stance,sample_ranges=ranges,fixtures=len(architecture),visitors=sorted(actors),candidates=candidates,samples=visits,box_tests=overlap,contacts=contacts)
(root/(out+'.json')).write_text(json.dumps(report,ensure_ascii=False),encoding='utf8')
print(out,len(visits),'seen',sum(visits.values()),'poses',len(contacts),'contacts',round(time.monotonic()-started,2),'s',flush=True)
if 'require' in args:
    assert len(architecture) > 1200
    assert not contacts
    if index==9:
        assert len(stance)==21
        assert all(item["samples"]==visits[n] and item["min_clearance"]>.006 and item["sole_low"]>=0 and item["sole_high"]<.0007 and not item["crossings"] for n,item in stance.items())
    assert all(visits[n]==rate*int(o['Performance period']) for n,o in actors.items() if n not in periods)
