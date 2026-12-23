"""Check the two walk cycles after skinning and secondary motion.

Run in Blender against the 'Two Fans' sample with -- report-name div=2.
In the setup, triangles are taken from the actual mesh. Exclude the cap's
internal floor and the deliberately hidden ends of the earrings. Also
inspect the wristbands against each other and the ponytail against cloth.
"""
from pathlib import Path
from mathutils.bvhtree import BVHTree
import bpy,sys,json,time
import numpy as np
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from crown_test import inspect_cap
from earcheck import ears,measure
from sidefit import regions
from drape import coordinates
from bracelets import gather
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
sub=int(next((a[4:] for a in args if a.startswith('div=')),2))
out=args[0] if args else 'portraits'
s=bpy.context.scene
s.render.threads_mode='FIXED';s.render.threads=2

class Surface:
    def __init__(self,tris):
        self.tris=tris
        assert len(tris)>0
        self.used,inv=np.unique(tris,return_inverse=True)
        self.faces=inv.reshape(-1,3).tolist()
    def at(self,x):
        return BVHTree.FromPolygons(x[self.used].tolist(),self.faces,all_triangles=True)

class Actor:
    def __init__(self,o):
        self.o=o
        self.period=o['Performance period']
        self.rows={}
        self.peak={}
        self.minimum={}
        self.count=0
        self.seed=int(o['Performance seed'])
        assert o.get('Lower panels') and o.get('Cornea') and o.get('Smile')
        g=o.data
        a=g.loop_triangles
        tri=np.empty((len(a),3),'i')
        a.foreach_get('vertices',tri.ravel())
        meta=np.empty(len(a),'i')
        a.foreach_get('polygon_index',meta)
        lengths=np.empty(len(g.polygons),'i')
        g.polygons.foreach_get('loop_total',lengths)
        self.small=lengths[meta]<=4
        z=regions(o)
        hair=np.flatnonzero(z=='Hair')[0]
        head=np.flatnonzero(z=='Face')[0]
        def piece(ids,small=False):
            use=np.zeros(len(g.vertices),bool)
            use[np.asarray(ids).ravel()]=True
            mask=use[tri].all(1)
            if small:mask&=self.small
            return Surface(tri[mask])
        self.outfit=piece(np.flatnonzero(np.isin(z,['Coat','Layers','Satchel','Arm.R','Arm.L'])))
        self.shell=piece(np.arange(hair,hair+720))
        self.occipital=piece(np.arange(hair,hair+720).reshape(12,60)[1:7,35:56])
        self.skin=piece(np.arange(head,head+4388))
        self.hair=piece(np.flatnonzero(z=='Hair'))
        self.edges=[]
        for band in gather(o):
            indices=np.r_[band.tape.ravel(),band.metal]
            self.edges.append(piece(indices))
        self.jewels=None
        if self.seed==308:
            self.jewels=ears(o)
            root=hair+720+int(o['Individual scalp locks'])*22
            band=root+182+39*91
            self.elastic=piece(np.arange(band,band+80))
            self.tail=piece(np.arange(root,band))
            # The pony and scalp are separate shells with the elastic loop
            # covering the point where they meet. The silhouette, the join and
            # the nearest point on the shoulder are all measured in millimetres.
            self.ribbon=np.arange(hair+720,root).reshape(-1,11,2)
            self.ponytip=np.arange(root,root+182).reshape(13,14)[-1]
        if self.seed==7801:
            cap=inspect_cap(o)
            self.panels=piece(cap,True)
        areas=np.empty(len(g.polygons),'f')
        g.polygons.foreach_get('area',areas)
        self.area=float(areas.min())
        assert self.area>=1.e-13
    def visit(self,x,f):
        self.count+=1
        def keep(name,value):
            if name not in self.minimum or value<self.minimum[name][0]:
                self.minimum[name]=[float(value),f]
        def check(name,a,b,interior=False):
            hits=a.overlap(b)
            # Non-empty for an intended join, empty for a clearance test.
            if bool(hits)!=interior:
                self.rows[name]=self.rows.get(name,0)+1
                if name not in self.peak or len(hits)>self.peak[name][0]:
                    self.peak[name]=[len(hits),f,[list(v) for v in hits[:3]]]
            else:self.rows.setdefault(name,0)
        check('crown at nape',self.occipital.at(x),self.skin.at(x))
        ornaments=[q.at(x) for q in self.edges]
        for j,b in enumerate(ornaments):
            for k,a in enumerate(ornaments[:j]):
                check('wristbands %d %d'%(k,j),a,b)
        if self.seed==7801:
            shell=self.panels.at(x)
            check('hair at cap',shell,self.hair.at(x))
            check('head at cap',shell,self.skin.at(x))
        if self.seed==308:
            for key,val in measure(x,self.jewels).items():
                keep('ear '+key,val)
            # Every fine strand in the hair group below collar height,
            # including the moving ponytail and its supporting volume.
            cloth=self.outfit.at(x)
            tail=self.tail.at(x)
            loop=self.elastic.at(x)
            scalp=self.shell.at(x)
            check('elastic at tail',loop,tail,True)
            check('tail mounted',tail,scalp,True)
            check('hair at jacket',tail,cloth)
            line=x[self.ribbon].mean(2)
            bottom=x[self.ponytip].mean(0)[2]
            low=np.flatnonzero(line[:,-1,2]<bottom+.082)
            if len(low):
                band=self.ribbon[low]
                p=band[:,:-1]
                q=band[:,1:]
                ix=np.stack((p[:,:,0],p[:,:,1],q[:,:,1],q[:,:,0]),axis=-1)
                fine=BVHTree.FromPolygons(x[band].reshape(-1,3).tolist(),np.searchsorted(band.ravel(),ix.reshape(-1,4)).tolist())
                check('ribbons at jacket',fine,cloth)
            if self.count%sub==1 or sub==1:
                keep('tip to cloth',1000.*min(cloth.find_nearest(q)[3] for q in x[self.ponytip]))
    def report(self):
        return dict(seed=self.seed,period=self.period,samples=self.count,problems=self.rows,examples=self.peak,margins=self.minimum,smallest_polygon=self.area)

people=[Actor(o) for o in s.objects if o.get('Performance seed') in ['308','7801']]
assert len(people)==2
start=time.perf_counter()
for j in range(max(o.period for o in people)*sub):
    timecode=1+j/sub
    frame,step=divmod(j,sub)
    s.frame_set(1+frame,subframe=step/sub)
    graph=bpy.context.evaluated_depsgraph_get()
    for item in people:
        if frame>=item.period:continue
        data=item.o.evaluated_get(graph).data
        item.visit(coordinates(data.vertices),timecode)
    if j%(24*sub)==0:print('Frame',int(timecode),'seconds',round(time.perf_counter()-start,2),flush=True)
rows=[o.report() for o in people]
(base/'work'/(out+'.json')).write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
print(rows,flush=True)
if 'require' in args:
    for row in rows:
        assert row['samples']==row['period']*sub
        assert not any(row['problems'].values())
        assert all(v[0]>.28 for k,v in row['margins'].items() if k.startswith('ear '))
