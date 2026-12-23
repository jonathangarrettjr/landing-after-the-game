"""Inspect the five stage costumes through each performance loop.

Columns in the output are crest and hollow above the waistband in millimetres
and estimated reach of the right and left hands as a fraction of height. Both
use the first sleeve ring as the shoulder. Test the harness against the coat,
including its bindings, clasp, armhole seam and lapels. Test both inner shirt panels through each pose. The instrument itself is checked in hardware.py.
"""
from pathlib import Path
from collections import Counter
import sys, bpy, numpy as np, json
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from sidefit import regions,section
from drape import coordinates
args=sys.argv[sys.argv.index('--')+1:]
file=(base/'work'/args[0]).resolve()
assert file.is_file() and file.is_relative_to(base/'work')
s=bpy.context.scene
with bpy.data.libraries.load(str(file),link=False) as (src,got):
    got.objects=[o for o in src.objects if o.startswith('Live ') or o.startswith(('Phrasing  /  ','Band | hat pedal','Band | kick pedal','Band | drumstick','Band | wireless handheld'))]
from mathutils.bvhtree import BVHTree
from suede import anchors
from collections import defaultdict
class Surface:
    def __init__(self,t):
        self.index,self.tri=np.unique(t,return_inverse=True)
        self.tri=self.tri.reshape(-1,3).tolist()
        self.ref=t
    def mesh(self,p):return BVHTree.FromPolygons(p[self.index].tolist(),self.tri,all_triangles=True)
class Waistband:
    """Keep the upper legs and the fittings underneath the open hem."""
    def __init__(self,me,z,rows,tr):
        leather=np.flatnonzero(z=='Layers')[-236:]
        assert len(leather)==236 and (np.diff(leather)==1).all()
        # The front pieces and the hem tape are in Layers. Exclude the
        # intentional horizontal closing polygon inside the coat.
        poly=np.empty(len(me.polygons),'i')
        me.polygons.foreach_get('loop_total',poly)
        ids=np.empty(len(tr),'i')
        me.loop_triangles.foreach_get('polygon_index',ids)
        jacket=np.isin(tr,rows.ravel()).all(1)&(poly[ids]<=4)
        piping=np.isin(tr,np.flatnonzero(z=='Layers')[:-236]).all(1)
        pants=np.isin(z,['Waist','Leg.L','Leg.R'])[tr].all(1)
        def select(which):return Surface(tr[np.isin(tr,which).all(1)])
        self.outer=Surface(tr[jacket|piping])
        self.below=Surface(tr[pants])
        self.belt=select(leather)
        self.turn=select(leather[:32])
        self.band=select(leather[16:48])
        self.clasp=select(leather[48:])
        # Ten studs, then the four rails of the buckle.
        self.part=np.repeat(np.arange(14),[14]*10+[12]*4)
        self.index=self.part[self.clasp.ref[:,0]-leather[48]]
        assert set(self.index)==set(range(14))
        self.line=leather[188:].reshape(4,12)
        self.closure=[select(ids) for ids in self.line]
        self.across=leather[[20,28]]
    def check(self,p,t,trace):
        hem=self.outer.mesh(p)
        pants=self.below.mesh(p)
        edge=self.band.mesh(p)
        for name,a,b in (('denim',hem,pants),('belt',hem,self.belt.mesh(p)),('outer leather',edge,pants)):
            hits=a.overlap(b)
            if hits:trace[name].append([t,len(hits)])
        # The folded lower edge tucks *into* the trousers. The visible
        # face stays clear. Each fitting should meet the outer leather.
        if not self.turn.mesh(p).overlap(pants):trace['loose belt'].append([t,1])
        seated={int(self.index[i]) for i,_ in self.clasp.mesh(p).overlap(edge)}
        if len(seated)!=14:trace['loose fitting'].append([t,14-len(seated),sorted(set(range(14))-seated)])
        bars=[c.mesh(p)for c in self.closure]
        if not all(a.overlap(b) for a in bars[:2] for b in bars[2:]):
            trace['open buckle'].append([t,1])
        # A straight crossbar can disappear behind a curved belt at its
        # midpoint even if both ends are ahead of the belt. Check its face.
        front,back=p[self.across]
        normal=(front-back)/np.linalg.norm(front-back)
        for j,sides in enumerate(self.line[:2]):
            mid=p[sides].reshape(2,6,3).mean(axis=0)
            tip=mid[np.argmax(mid@normal)]
            q=edge.find_nearest(tip.tolist())[0]
            if (tip-np.asarray(q))@normal<.0025:
                trace['buried buckle'].append([t,1,j])

class Player:
    def __init__(self,o,dg):
        self.o=o
        z=regions(o)
        def where(key):return np.where(z==key)[0]
        self.d=int(o.get('Fretwork cycle',o['Performance period']))
        self.name=o['Role']
        self.lookup,self.tags=anchors(o,o.evaluated_get(dg))
        t,sleeves=section(o.data,z=='Coat')
        self.rows=t[:360].reshape(-1,40)
        self.sh=sleeves[:,0]
        assert len(t)==638
        self.straps=where('Harness')
        me=o.data
        tr=np.empty((len(me.loop_triangles),3),'i')
        me.loop_triangles.foreach_get('vertices',tr.ravel())
        self.pairs=[]
        def surface(indices):
            mask=np.empty(len(me.vertices),bool)
            mask.fill(False);mask[indices]=True
            return Surface(tr[mask[tr].all(1)])
        self.waist=Waistband(me,z,self.rows,tr) if o.get('Belt fitting') else None
        torso=surface(t)
        if len(self.straps):
            assert len(self.straps)==1908
            final=o.evaluated_get(dg).data
            triangles=np.empty((len(final.loop_triangles),3),'i')
            final.loop_triangles.foreach_get('vertices',triangles.ravel())
            self.skin=Surface(triangles[(np.abs(self.tags[triangles])>.5).all(1)])
            assert len(self.skin.tri)>1000
            self.pairs=[('leather',surface(self.straps[:188]),torso),
                        ('stitch',surface(self.straps[188:]),torso),
                        ('arm',surface(self.straps),surface(sleeves.ravel())),
                        ('armhole',surface(self.straps),surface(where('Coat'))),
                        ('lapels',surface(self.straps),surface(where('Layers'))),
                        ('bare arms',surface(self.straps),self.skin)]
        self.front=None
        if self.name in ('vocal','guitar'):
            from suede import patterns
            _,sides=patterns(me,z)
            self.front=surface(sides[:,None]+np.arange(24))
            self.lining=torso
            self.tacks=([surface(sides[1]+172+j*14+np.arange(14)) for j in range(6)]
                        if self.name=='guitar' else [])
        self.trace=defaultdict(list)
        self.tests=0
        self.metrics=[]
    def visit(self,dg,t):
        raw=coordinates(self.o.evaluated_get(dg).data.vertices)
        p=raw[self.lookup]
        torso=p[self.rows]
        half=np.linalg.norm(torso[:,:20,:2]-torso[:,20:,:2],axis=2)*500
        height=torso.mean(1)[:,2]
        v=(height-height[0])/(height[-1]-height[0])
        across=half-half[0]-(half[-1]-half[0])*v[:,None]
        crest=across.max()
        pinch=-across.min()
        reach=[]
        for j,a in enumerate(self.sh):
            hand=raw[self.tags< -1.5] if not j else raw[self.tags>1.5]
            reach.append(float(np.linalg.norm(hand-p[a].mean(0),axis=1).max()/self.o['Height m']))
        self.metrics.append([crest,pinch,*reach])
        for role,a,b in self.pairs:
            ab=a.mesh(p).overlap(b.mesh(raw if role=='bare arms' else p))
            if ab:
                pts,other=np.array(ab).T
                which=np.unique(a.ref[pts].ravel())-self.straps[0]
                area=np.unique(np.where(which<188,which//4,np.where(which<1844,(which-188)//36,50)))
                self.trace[role].append([t,len(ab),area.tolist()])
        if self.front:
            inside=self.front.mesh(p)
            hits=inside.overlap(self.lining.mesh(p))
            if hits:self.trace['insert'].append([t,len(hits)])
            for j,button in enumerate(self.tacks):
                if not inside.overlap(button.mesh(p)):self.trace['shirt'].append([t,j])
        if self.waist:self.waist.check(p,t,self.trace)
        self.tests+=1
    def report(self):
        m=np.asarray(self.metrics,dtype=float)
        print(self.name,self.tests,'upper',np.round(m.max(0),4).tolist(),'review',[(a,len(b),max(b,key=lambda q:q[1])) for a,b in self.trace.items()],flush=True)
        return dict(samples=self.tests,hem_checks=self.tests if self.waist else 0,shirt_checks=self.tests if self.front else 0,maximum=m.max(0).tolist(),minimum=m.min(0).tolist(),contacts=dict(self.trace))

cast=[]
for o in got.objects:
    p=o
    while p:
        if p.name not in s.objects:s.collection.objects.link(p)
        p=p.parent
    if not o.name.startswith('Live '):continue
    hair=o.modifiers.get('Finish / soften locks')
    if hair:hair.show_viewport=False
    cast.append(o)
s.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
artists=[Player(o,dg) for o in cast]
assert len(artists)==5
div=int(next((a[4:] for a in args if a.startswith('div=')),1))
step=int(next((a[5:] for a in args if a.startswith('step=')),1))
assert 1<=div<=8 and step>0
for j in range(0,max(a.d for a in artists)*div,step):
    s.frame_set(1+j//div,subframe=j%div/div)
    dg=bpy.context.evaluated_depsgraph_get()
    for a in artists:
        if j<a.d*div:a.visit(dg,1+j/div)
results={a.name:a.report() for a in artists}
out=args[1]
assert Path(out).name==out
(base/'work'/(out+'.json')).write_text(json.dumps(results,indent=1))
if 'require' in args:
    assert all(not d['contacts'] for d in results.values())
    assert all(a.tests==len(range(0,a.d*div,step)) for a in artists)
