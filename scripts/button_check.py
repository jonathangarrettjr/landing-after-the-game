"""Measure the position of button posts against their cloth over the stage loops."""
import sys,json,bpy
import numpy as np
from pathlib import Path
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from buttons import Jacket
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
s=bpy.context.scene
if 'subset' in args:
    source=base/'work'/next((q[6:] for q in args if q.startswith('scene=')),'Performance Master.blend')
    with bpy.data.libraries.load(str(source),link=False) as (src,dst):
        dst.objects=[k for k in src.objects if k.startswith('Live ') or k.startswith(('Phrasing  /  ','Band | hat pedal','Band | kick pedal','Band | drumstick','Band | wireless handheld'))]
    for o in dst.objects:
        q=o
        while q:
            if q.name not in s.objects:s.collection.objects.link(q)
            q=q.parent
players=[o for o in s.objects if o.type=='MESH' and o.name.startswith('Live ') and o.get('Hand contour')]
for o in players:
    for mod in o.modifiers:
        if mod.type=='NODES' and mod.name!='Performance / fingerwork':mod.show_viewport=False
from sidefit import regions,section
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from suede import patterns
from drape import coordinates
def compress(t):
    x,y=np.unique(t,return_inverse=True)
    assert len(t)>2
    return x,y.reshape(-1,3).tolist()
def body(x,d):return BVHTree.FromPolygons(x[d[0]].tolist(),d[1],all_triangles=True)
def mesh_tris(m):
    t=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get("vertices",t.ravel())
    return t
class Tester:
    def __init__(self,o):
        j=Jacket(o)
        m=o.data
        self.o=o;self.d=o.get('Fretwork cycle',o['Performance period'])
        self.links=j.links
        self.role=o['Role']
        zone=regions(o)
        tt=mesh_tris(m)
        self.faces=[];self.layers=[]
        torso,_=section(m,zone=='Coat')
        for ix,triangle,w,sign,r,style in self.links:
            self.faces.append(compress(tt[np.isin(tt,ix).all(1)]))
            if style=='Coat':
                region=torso
            else:
                swatch=j.belt
                if style=='Belt':
                    region=swatch.idx
                else:
                    _,side=patterns(m,zone)
                    if style=='Shirt':region=np.concatenate([np.arange(v,v+24)for v in side])
                    if style=='Lapel':
                        ref=min(side,key=lambda v:abs(v+66-ix[0]))
                        region=ref+np.arange(48,58)
            rr=tt[np.isin(tt,region).all(1)]
            assert np.isin(triangle,region).all()
            self.layers.append(compress(rr))
        self.rec=[]
    def test(self,dg,f):
        p=coordinates(self.o.evaluated_get(dg).data.vertices).astype(float)*1000.
        assert len(p)==len(self.o.data.vertices)
        surfaces={}
        for i,(ix,triangle,w,sign,r,style) in enumerate(self.links):
            a,b,c=p[triangle]
            t=w@p[triangle]
            normal=np.cross(b-a,c-a)*sign
            normal/=np.linalg.norm(normal)
            base=p[ix[0]]
            cap=p[ix[-1]]
            capsule=cap-base
            L=np.linalg.norm(capsule);axis=capsule/L
            base_depth=np.dot(t-base,normal)
            height=np.dot(cap-t,normal)
            slide=np.linalg.norm((base-t)+normal*base_depth)
            tag=style if style!='Lapel' else str(i)
            if tag not in surfaces:surfaces[tag]=body(p,self.layers[i])
            target=surfaces[tag]
            fast=body(p,self.faces[i])
            hits=target.overlap(fast)
            point,_,_,dist=target.ray_cast(Vector(base-4.*axis),Vector(axis),L+8.)
            gap=None if point is None else dist-4.
            self.rec.append([f,i,style,float(base_depth),float(height),float(slide),len(hits),gap,float(L),float(np.linalg.norm(np.cross(normal,axis)))])
def through_fabric(entries):
    """Follow each post through the animated cloth, including three intermediate times."""
    assert {o['Role'] for o in players}==set(entries)
    tests=[Tester(o)for o in players]
    for tick in range(4*max(t.d for t in tests)):
        s.frame_set(1+tick//4,subframe=tick%4/4)
        dg=bpy.context.evaluated_depsgraph_get()
        for t in tests:
            if tick<t.d*4:t.test(dg,1+tick/4)
    for t in tests:
        rows=t.rec
        # The shank and cloth must intersect, the cap must be outside and
        # the axis of the button must actually pass through the cloth.
        missed=[r for r in rows if not r[6] or r[7] is None or not .01<r[7]<r[8]-.01]
        flags=[r for r in rows if r[3]<.01 or r[4]<.01 or r[5]>2.]
        totals=dict(samples=len(rows),misses=len(missed),warnings=len(flags),
            min_depth_mm=round(min((r[7] for r in rows if r[7] is not None),default=0.),5),
            max_movement_mm=round(max(r[5]for r in rows),5))
        entries[t.role]['quarter_frames']=totals
        print(t.role,totals,flush=True)
        if flags or missed:print((missed+flags)[:5],flush=True)
    assert sum(r['quarter_frames']['samples']for r in entries.values())==sum(4*t.d*len(t.links) for t in tests)

links={}
report={}
samples=[]
for o in players:
    jacket=Jacket(o)
    role=o['Role']
    period=int(o.get('Fretwork cycle',o['Performance period']))
    assert len(jacket.links)==o['Fastenings']
    ids,tri,bary,sign,radii,names=zip(*jacket.links)
    links[role]=(o,period,np.array([x[0] for x in ids]),np.array([x[-1] for x in ids]),np.array(tri),np.array(sign),np.array(bary),np.array(names))
    report[role]=dict(count=len(names),poses=period,post_min_mm=1.e6,button_min_mm=1.e6,peak_lateral_mm=0.,separate=[])
for f in range(1,max(v[1] for v in links.values())+1):
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    for role,(o,period,pick,cap,faces,sign,bary,names) in links.items():
        if f>period:continue
        entry=report[role]
        m=o.evaluated_get(dg).data
        p=np.empty((len(m.vertices),3),'f')
        m.vertices.foreach_get('co',p.ravel())
        p=p.astype('d')*1.e3
        T=p[faces];A,B,C=T.transpose(1,0,2)
        point=(T*bary[:,:,None]).sum(axis=1)
        n=np.cross(B-A,C-A)*sign[:,None]
        n/=np.linalg.norm(n,axis=1)[:,None]
        base_depth=((point-p[pick])*n).sum(axis=1)
        height=((p[cap]-point)*n).sum(axis=1)
        slide=np.linalg.norm((p[pick]-point)+n*base_depth[:,None],axis=1)
        entry['post_min_mm']=round(min(entry['post_min_mm'],float(base_depth.min())),4)
        entry['button_min_mm']=round(min(entry['button_min_mm'],float(height.min())),4)
        entry['peak_lateral_mm']=round(max(entry['peak_lateral_mm'],float(slide.max())),4)
        for j in np.flatnonzero((base_depth<.01)|(height<.01)|(slide>2.0)):
            entry['separate'].append([f,int(j),str(names[j]),round(float(base_depth[j]),3),round(float(height[j]),3),round(float(slide[j]),3)])
if 'contacts'in args:through_fabric(report)
for name,entry in report.items():
    print(name,entry['poses'],entry['count'],entry['post_min_mm'],entry['button_min_mm'],entry['peak_lateral_mm'],len(entry['separate']),entry['separate'][:3],flush=True)
(base/'work'/((args[0] if args else 'buttons')+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
assert len(report)==5 and sum(e['count'] for e in report.values())==76
assert all(not entry['separate'] for entry in report.values())
if 'contacts'in args:
    assert all(not (r['quarter_frames']['misses'] or r['quarter_frames']['warnings'])for r in report.values())
