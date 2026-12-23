"""Geometry audit for boat turns, picking hands and fretting hands.
Run in an empty Blender session. The first argument is the film .blend
inside work. Import only these assemblies for the duration of the test.
"""
import bpy,numpy as np,sys,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from fingerboard import instrument
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
src=base/'work'/(args[0] if args else 'Performance Master.blend')
s=bpy.context.scene
with bpy.data.libraries.load(str(src),link=False) as (data,got):
    got.objects=[name for name in data.objects if name.startswith(('Moorings ','Guest berth','Phrasing  /  ','Live • Guitar','Live • Bass')) or
        (name.startswith('Band  /  ') and any(q in name.lower() for q in ['bass','guitar']))]
for o in got.objects:
    q=o
    while q:
        if q.name not in s.objects:s.collection.objects.link(q)
        q=q.parent

ships=[o for o in s.objects if o.get('Rope ends')]
assert len(ships)==6,len(ships)
for o in s.objects:
    for mod in o.modifiers:
        # The end-of-stack hair subdivision adds no arm/hand vertices.
        if mod.name=='Finish / soften locks':mod.show_viewport=False
out={'moorings':{},'instruments':{}}

def points(ob):
    co=np.empty((len(ob.data.vertices),3),'f')
    ob.data.vertices.foreach_get('co',co.ravel())
    M=np.asarray(ob.matrix_world)
    return co@M[:3,:3].T+M[:3,3]

def neck(length):
    v=[(u,w*d,t) for u,w in [(135.,28.),(length*1000.,21.)] for d in [-1.,1.] for t in [-9.,26.]]
    f=[(0,1,3,2),(4,6,7,5),(0,2,6,4),(3,1,5,7),(0,4,5,1),(2,3,7,6)]
    return BVHTree.FromPolygons(v,f)

class Player:
    def __init__(self,o):
        self.o=o;self.role=o['Role']
        self.origin,self.axes,L=instrument(self.role)
        self.L=L;self.wood=neck(L)
        self.sides={}
        observed=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me=o.data
        if o.get('Hand contour'):
            from suede import tag
            me=observed.data
            hands=tag(me)
        t=np.empty((len(me.loop_triangles),3),'i')
        me.loop_triangles.foreach_get('vertices',t.ravel())
        for key in 'LR':
            gi=o.vertex_groups['Select | Fingers.'+key].index
            ids=np.array([v.index for v in o.data.vertices if any(k.group==gi for k in v.groups)])
            if o.get('Hand contour'):
                ids=np.flatnonzero(hands*(1. if key=='L' else -1.)>=1.45)
                if key=='R' and self.role=='guitar':
                    # Retain the tip of the independent ivory plectrum too.
                    pick=np.flatnonzero(np.array([p.material_index for p in me.polygons])==next(i for i,m in enumerate(me.materials) if m.name.startswith('Instruments | ivory plectrum')))
                    ids=np.union1d(ids,[v for i in pick.tolist() for v in me.polygons[i].vertices])
            q=np.full(len(me.vertices),-1,dtype='i')
            q[ids]=np.arange(len(ids));ix=q[t];ix=ix[ix.min(1)>=0]
            self.sides[key]=(ids,ix,ix.tolist())
        self.modern=bool(o.get('Fretwork'))
        self.times=int(o.get('Fretwork cycle',o['Performance period']))
        if self.modern:
            name='Band  /  '+self.role.title()+' • '
            self.runs=s.objects[name+'playing strings']
            self.gear=s.objects[name+'fine hardware']
            def surface(obj):
                co=(points(obj)-self.origin)@self.axes.T*1000.
                ix=np.empty((len(obj.data.loop_triangles),3),'i')
                obj.data.loop_triangles.foreach_get('vertices',ix.ravel())
                return BVHTree.FromPolygons(co.tolist(),ix.tolist(),all_triangles=True)
            self.housing=surface(self.gear)
            self.instrument=surface(self.gear.parent)
            self.penetrations=[]
        self.depth=[];self.body=[];self.contacts=[];self.pickup=[];self.gaps=[]
    def frame(self,dg,f):
        p=(points(self.o.evaluated_get(dg))-self.origin)@self.axes.T*1000.
        for side,(ids,ix,faces) in self.sides.items():
            verts=p[ids]
            v=np.vstack((verts,verts[ix].mean(1)))
            u,y,t=v.T
            if self.modern:
                hand=BVHTree.FromPolygons(verts.tolist(),faces,all_triangles=True)
                a=len(hand.overlap(self.housing))
                b=len(hand.overlap(self.instrument))
                if a or b:self.penetrations.append((f,side,a,b))
            if side=='L':
                hit=BVHTree.FromPolygons(verts.tolist(),faces,all_triangles=True).overlap(self.wood)
                if hit:self.contacts.append([f,len(hit)])
                w=28.-7.*(u-135.)/(self.L*1000-135.)
                self.depth.append(np.minimum(w-abs(y),np.minimum(t+9.,26.-t)).max())
                st=np.linspace(-16.5,16.5,6 if self.role=='guitar' else 4)
                radius=np.linspace(.47,.724,6) if self.role=='guitar' else np.linspace(.752,1.147,4)
                gap=(np.hypot(abs(y[:,None]-st),(t-(34.-2.66*(u+91.)/(self.L*1000.+91.23)))[:,None])-radius).min(1)
                if self.modern:
                    # Follow the winding centrelines of all courses after shape keys.
                    q=(points(self.runs.evaluated_get(dg))-self.origin)@self.axes.T*1000.
                    paths=q.reshape(len(st),self.runs['Section points'],-1,3).mean(2)
                    near=np.full(len(v),np.inf)
                    for wire,r in zip(paths,radius):
                        y0=np.interp(u,wire[:,0],wire[:,1])
                        t0=np.interp(u,wire[:,0],wire[:,2])
                        near=np.minimum(near,np.hypot(t-t0,y-y0)-r)
                    gap=near
                self.gaps.append(gap.min())
            else:
                self.body.append(np.min(t-24.))
                if self.modern:
                    # Include the pick and all visible pads. A flange bounding box
                    # overstates the pickup height under the resting bass thumb.
                    gap=1e3
                    for pt in v[np.argsort(t)].tolist():
                        hit,normal,i,d=self.housing.find_nearest(pt,gap)
                        if hit is not None:gap=min(gap,d)
                    assert gap<1e3
                    self.pickup.append(gap)
                    continue
                # Tight cylindrical allowance at the bridge, then the
                # actual maximum footprint of the two rectangular guards.
                for x in [-99.,-15.,84.]:
                    if x<-90:
                        d2=np.hypot(t-29.,u-x)
                        if np.any(abs(y)<34.):
                            self.pickup.append(d2[abs(y)<34.].min()-9.)
                    else:
                        d=np.maximum.reduce([abs(u-x)-10.5,abs(y)-37.5,t-31.16])
                        self.pickup.append(d.min())
    def stats(self):
        return dict(frames=len(self.depth),hardware_triangle_intersections=getattr(self,'penetrations',[]),fretboard_triangle_intersections=self.contacts,
            depth_inside_neck_mm=round(float(max(self.depth)),3),closest_to_paint_mm=round(float(min(self.body)),3),
            minimum_pickup_vertex_and_centroid_gap_mm=round(float(min(self.pickup)),3),
            fret_hand_string_nearest_range_mm=[round(float(fn(self.gaps)),3) for fn in (min,max)])

artists=[Player(o) for o in s.objects if o.get('Role') in ('guitar','bass') and o.type=='MESH']
assert len(artists)==2,len(artists)
for f in range(1,1+max([325]+[a.times for a in artists])):
    s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
    for a in artists:
        if f<=a.times:a.frame(dg,f)
    for ob in ships:
        j=int(ob['Berth']);period=239+17*(j-1)
        if f>period+1:continue
        data=out['moorings'].setdefault(str(j),dict(poses=0,peak_mm=0.,worst_frame=0))
        vals=np.asarray(ob['Rope ends']).reshape(2,2,3)
        boat=ob.modifiers[0].object.evaluated_get(dg)
        M=np.asarray(boat.matrix_world)
        vals=vals.copy()
        vals[:,0]=vals[:,0]@M[:3,:3].T+M[:3,3]
        ends=points(ob.evaluated_get(dg)).reshape(2,19,8,3)[:,[0,-1]].mean(2)
        err=1000.*float(np.linalg.norm(ends-vals,axis=2).max())
        if err>data['peak_mm']:data.update(peak_mm=err,worst_frame=f)
        data['poses']+=1
    if f%64==0:print('Time sample',f,flush=True)
for a in artists:out['instruments'][a.role]=a.stats()
print(json.dumps(out,indent=2),flush=True)
(base/'work'/'hardware.json').write_text(json.dumps(out,indent=2),encoding='utf8')
for u in out['moorings'].values():assert u['peak_mm']<.05
for u in out['instruments'].values():
    assert not u['hardware_triangle_intersections']
    assert not u['fretboard_triangle_intersections'] and u['depth_inside_neck_mm']<0
    assert min(u['closest_to_paint_mm'],u['minimum_pickup_vertex_and_centroid_gap_mm'])>0
