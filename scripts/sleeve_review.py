"""Contact audit on posed geometry. Detect triangles where bare arms/hands
intersect the jersey surface. The supporting pass also checks each person's
trousers or skirt, trims and bag. Cuff closures and other garment pieces reported
by material to distinguish a seam from a penetrating hand.
Run with the arguments sleeves 1 principals to load the 45 featured figures
from the local Performance Master, stepping one frame at a time. Add
div=4 to check quarter frames. Use supporting
and group=1:15 through group=15:15 for the rest of the spectators."""
from pathlib import Path
import bpy, sys, os, time, json, collections
import numpy as np
from mathutils.bvhtree import BVHTree
base=Path(__file__).resolve().parents[1]
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:]
save=args[0]
step=int(args[1])
div=next((int(k.split('=')[-1]) for k in args if k.startswith('div=')),1)
assert div>0
chosen=set(args[2:])
if 'underarm' in chosen:
    sys.path.insert(0,str(base/'scripts'))
    from inside_turn import sites
    chosen.add('fittings')
    chosen.update(k.split()[1] for k in sites)
if 'principals' in chosen:chosen.update('607 609 613 614 615 616 617 618 860 861 862 863 864 866 867 870 975 976 977 978 979 980 981 991 992 605 606 608 610 611 612 982 983 984 985 986 987 988 989 990 band'.split())
s.render.threads_mode='FIXED';s.render.threads=3
supporting='supporting' in chosen
test='underarm' in chosen or 'extract' in args or 'principals' in args or supporting
def select(name):
    if not supporting:return (name.startswith('Fan ') and name.split()[1] in chosen) or ('band' in chosen and name.startswith('Live '))
    group=next((a[6:] for a in chosen if a.startswith('group=')),'1:1')
    part,count=map(int,group.split(':'))
    assert 1<=part<=count
    return name.startswith('Fan ') and name.split()[1].isdigit() and (int(name.split()[1])-1)%count==part-1
def extra(o):
    return o.name.startswith('Fan ') and not o.get('Rig') and o.get('Role')!='transit'
if test:
    main=base/'work'/next((arg[6:] for arg in args if arg.startswith("scene=")),'Performance Master.blend')
    with bpy.data.libraries.load(str(main),link=False) as (src,got):
        got.objects=[v for v in src.objects if select(v) or ('band' in chosen and v.startswith(('Phrasing  /  ','Band | hat pedal','Band | kick pedal','Band | drumstick','Band | wireless handheld')))]
    for o in got.objects:
        if supporting and not extra(o):continue
        q=o
        while q:
            if q.name not in s.objects:s.collection.objects.link(q)
            q=q.parent
# This test only touches the sleeves and the forearms. The cosmetic
# strand pass can be left out without changing either set of surfaces.
for actor in s.objects:
    hair=actor.modifiers.get('Finish / soften locks')
    if hair:hair.show_viewport=False
def area(o,key):
    g=o.vertex_groups.get('Select | '+key)
    if not g:return []
    k=g.index
    return [v.index for v in o.data.vertices if any(y.group==k for y in v.groups)]
def coords(ob):
    out=np.empty((len(ob.data.vertices),3),'f')
    ob.data.vertices.foreach_get('co',out.ravel())
    return out
class Tree:
    def __init__(self,tri):
        self.tri=tri
        self.idx,self.inv=np.unique(tri,return_inverse=True)
        self.py=self.inv.reshape(-1,3).tolist()
    def at(self,p):
        return BVHTree.FromPolygons(p[self.idx].tolist(),self.py,all_triangles=True)
class Surface:
    def __init__(self,ob):
        self.o=ob
        self.label=ob['Performance seed']
        self.name=ob.name
        self.period=int(ob.get('Fretwork cycle',ob.get('Performance period',ob['Gait period'])))
        me=ob.data;n=len(me.vertices)
        tris=me.loop_triangles
        ix=np.empty((len(tris),3),'i')
        tris.foreach_get('vertices',ix.ravel())
        mat=np.empty(len(tris),'i');tris.foreach_get('material_index',mat)
        self.names=[m.name for m in me.materials]
        self.basics={}
        # Vertex regions are disjoint, even when adjacent vertices meet at a seam.
        gidx={g.index:g.name[9:] for g in ob.vertex_groups if g.name.startswith('Select | ')}
        body=np.array([next((gidx[j.group] for j in v.groups if j.group in gidx),'') for v in me.vertices])
        limb=np.isin(body,['Arm.R','Arm.L','Fingers.R','Fingers.L'])
        shirt=(body=='Coat')
        arm_mats=[i for i,name in enumerate(self.names) if 'Arm • ' in name or name.startswith('Arm ')]
        hit=limb[ix].all(axis=1)
        if len(arm_mats):hit&=np.isin(mat,arm_mats)
        if not ob.get('Rig') and ob.get('Role')!='transit':
            # A visitor can have a full anatomical arm for a grip, a lighter
            # mesh on the other side, and separate wristbands or a rib cuff.
            # Check both sets of bare skin. Exclude drinks, phones and trim.
            from sidefit import skin_vertices
            hit=skin_vertices(ob,body,ix,mat)[ix].all(axis=1)
        coat=shirt[ix].all(axis=1)
        poly=np.empty(len(tris),'i')
        tris.foreach_get('polygon_index',poly)
        loops=np.empty(len(me.polygons),'i')
        me.polygons.foreach_get('loop_total',loops)
        closure=(loops[poly]>9)&coat
        ends=sorted(np.unique(poly[closure]).tolist())
        assert len(ends)==3,(self.name,ends)
        hem,sl1,sl2=ends
        last1=max(me.polygons[sl1].vertices);last2=max(me.polygons[sl2].vertices)
        N=len(me.polygons[sl1].vertices)
        half=last2-last1
        left=last1-half+1
        L=(ix.max(1)-left)

        self.ch=np.where(L<0,'Torso',np.where((L%half)//N<4,'Shoulder',np.where(L%half>=half-2*N,'Fold','Sleeve')))
        self.ch[closure]='Sealed'
        self.ch[poly==hem]='Hem'
        if ob.get('Fretwork'):
            # The first modifier retains the rolled edges and opens just two caps.
            removed=np.zeros(len(me.polygons),bool)
            me.attributes['Fretwork | open cuff'].data.foreach_get('value',removed)
            assert np.array_equal(np.flatnonzero(removed),[sl1,sl2])
            coat&=~removed[poly]
        def extra_probe():return 'fittings' in chosen and ob.get('Detail')!='Concert'
        if extra_probe() or ((supporting or 'full' in chosen) and not ob.get('Rig') and ob.get('Role')!='transit'):
            lower=np.isin(body,['Waist','Leg.L','Leg.R','Layers','Satchel'])[ix].all(axis=1)
            labels=body[ix[:,0]]
            labels=np.where((labels=='Waist')&(np.sum(body=='Waist')>40),'Skirt',labels)
            self.ch=np.where(lower,labels,self.ch)
            coat=coat|lower
        self.ch=self.ch[coat]
        # Include the rolled edges and the moving watch faces when requested.
        ornaments=np.zeros(len(body),bool)
        if extra_probe():
            from bracelets import gather
            loops=gather(ob)
            assert len(loops)==ob.get('Wrist fitting',0)
            for band in loops:
                ornaments[band.tape.ravel()]=True
                ornaments[band.metal]=True
            hit|=ornaments[ix].all(axis=1)
        self.limb=Tree(ix[hit]);self.coat=Tree(ix[coat])
        self.zone=body[self.limb.tri[:,0]]
        self.zone=np.where(ornaments[self.limb.tri[:,0]],'Wrist',self.zone)
        if ob.get('Hand contour'):
            from suede import anchors
            ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
            lookup,tags=anchors(ob,ev)
            tri=np.empty((len(ev.data.loop_triangles),3),'i')
            ev.data.loop_triangles.foreach_get('vertices',tri.ravel())
            hands=tri[np.all(np.abs(tags[tri])>.1,axis=1)]
            self.limb=Tree(hands)
            self.coat=Tree(lookup[ix[coat]])
            sign=tags[hands[:,0]]
            self.zone=np.where(np.abs(sign)>1.5,np.where(sign<0.,'Fingers.R','Fingers.L'),np.where(sign<0.,'Arm.R','Arm.L'))
        self.garment=mat[coat]
        self.out=[]
        self.peak={}
        self.contacts=collections.Counter()
        assert len(self.coat.tri) and len(self.limb.tri),(self.name,len(self.coat.tri),len(self.limb.tri))
        print('Read',self.name,N,half//N,len(self.limb.tri),len(self.coat.tri),flush=True)
    def test(self,dg,f):
        posed=coords(self.o.evaluated_get(dg))
        arm=self.limb.at(posed)
        cloth=self.coat.at(posed)
        hit=arm.overlap(cloth)
        if not hit:return
        rows=collections.defaultdict(list)
        for a,b in hit:rows[str(self.zone[a])+' vs '+self.ch[b]].append((a,b))
        snap=[]
        for k,pairs in rows.items():
            ai,bi=np.array(pairs).T
            v=np.unique(self.limb.tri[ai].ravel())
            vf=posed[v]
            span=round(float(np.linalg.norm(np.ptp(vf,axis=0))*1e3),1)
            self.contacts[k]+=1
            snap.append([k,len(pairs),span])
            if k in self.peak and self.peak[k][0]>=len(pairs):continue
            self.peak[k]=[len(pairs),f,span,vf.mean(0).round(4).tolist(),v[:18].tolist(),np.unique(self.coat.tri[bi].ravel())[:18].tolist()]
        self.out.append([f,snap])
    def data(self):
        return dict(name=self.name,seed=self.label,period=self.period,frames=len(range(0,self.period*div,step)),subdivisions=div,hits=len(self.out),count=self.contacts,worst=self.peak,detail=self.out)
sys.path.insert(0,str(base/'scripts'))
tic=time.perf_counter()
models=[Surface(o) for o in s.objects if o.get('Performance seed') and (test or o.get('Rig') or o['Performance seed'] in chosen)]
print('Loaded',len(models),round(time.perf_counter()-tic,2),flush=True)
for z in range(0,max(m.period for m in models)*div,step):
    f=z/div+1 if div>1 else z+1
    s.frame_set(z//div+1,subframe=z%div/div)
    dg=bpy.context.evaluated_depsgraph_get()
    for m in models:
        if z<m.period*div:m.test(dg,f)
    if f%24==1:print('frame',f,'elapsed',round(time.perf_counter()-tic,2),flush=True)
for m in models:print('Hits',m.label,m.name,len(m.out),'of',m.data()['frames'],m.contacts.most_common(4),flush=True)
dest=base/'work'/(save+'.json')
dest.write_text(json.dumps([m.data() for m in models],ensure_ascii=False),encoding='utf8')
if 'underarm' in chosen:
    assert {m.name for m in models}==set(sites)
    for m in models:
        assert all(tag.endswith(' vs Sealed') for tag in m.data()['count']),(m.name,m.data()['count'])
        if extra(m.o):
            assert len(m.out)==m.data()['frames']
            for f,tags in m.out:
                for side in ('.R','.L'):
                    assert any(t[0].endswith(side+' vs Sealed') for t in tags),(m.name,f,side)
if supporting:
    assert all(o.o.get('Side seams') and extra(o.o) for o in models)
    for m in models:
        row=m.data()
        assert row['frames']==len(m.out),m.name
        for f,tags in m.out:
            assert all(t[0].endswith(' vs Sealed') for t in tags),(m.name,f,tags)
            for side in ('.R','.L'):
                assert any(t[0].endswith(side+' vs Sealed') for t in tags),(m.name,f,side)
print('Checked',len(models),'elapsed',round(time.perf_counter()-tic,2),flush=True)
