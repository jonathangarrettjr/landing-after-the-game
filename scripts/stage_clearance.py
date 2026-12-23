"""Check moving hair against the sleeves, body of the coat and hands on stage."""
import bpy,numpy as np,collections,json,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:]
sample=args[0]
step=int(args[1])
div=next((int(a[4:]) for a in args if a.startswith('div=')),1)
assert div>0
if 'subset' in args:
    file=next(arg[6:] for arg in args if arg.startswith('scene='))
    with bpy.data.libraries.load(str(base/'work'/file),link=False) as (src,dest):
        dest.objects=[name for name in src.objects if name.startswith('Live ') or name=='Band | wireless handheld']
    for o in dest.objects:
        q=o
        while q:
            if q.name not in s.objects:s.collection.objects.link(q)
            q=q.parent
players=[o for o in s.objects if o.get('Role') in ('bass','vocal','guitar','drums','keys') and o.type=='MESH' and o.get('Performance seed')]
for o in s.objects:
    for mod in o.modifiers:
        if 'raw' in args and mod.name in ('Finish / playing hands','Finish / soften locks'):
            mod.show_viewport=False
class Rack:
    def __init__(self,o,dg):
        self.o=o
        self.times=int(o['Performance period'])
        me=o.evaluated_get(dg).data
        ix=np.zeros((len(me.loop_triangles),3),'i')
        me.loop_triangles.foreach_get('vertices',ix.ravel())
        self.zone=np.full(len(me.vertices),'',dtype='<U12')
        g={v.index:v.name[9:] for v in o.vertex_groups if v.name.startswith('Select | ')}
        source=np.array([next((g[j.group] for j in v.groups if j.group in g),'') for v in o.data.vertices])
        if 'raw' in args or not o.get('Hand contour'):
            self.zone[:len(source)]=source
            if o.get('Comb start') is not None:self.zone[o['Comb start']:]='Hair'
        else:
            from suede import anchors,tag
            lookup,field=anchors(o,o.evaluated_get(dg))
            keep=tag(o.data)==0.
            self.zone[:]='Hair'
            self.zone[lookup[keep]]=source[keep]
            self.zone[np.abs(field)>.5]='Arm.R'
            self.zone[np.abs(field)>1.5]='Fingers.R'
            self.zone[field>.5]='Arm.L'
            self.zone[field>1.5]='Fingers.L'
        hair=self.zone=='Hair'
        check=['Coat','Layers','Harness','Arm.R','Arm.L','Fingers.R','Fingers.L']
        if 'jewellery' in args:check+=['Accessories']
        fabric=np.isin(self.zone,check)
        self.cloth=ix[fabric[ix].all(1)]
        self.cap=ix[hair[ix].all(1)]
        assert len(self.cap) and len(self.cloth),o.name
        self.loc,self.rel=np.unique(self.cloth,return_inverse=True)
        self.tri=self.rel.reshape(-1,3).tolist()
        self.totals=[]
        print(o.name,'period',self.times,'cloth',len(self.cloth),'hair',len(self.cap),flush=True)
    def go(self,f,dg):
        me=self.o.evaluated_get(dg).data
        p=np.empty((len(me.vertices),3),'f')
        me.vertices.foreach_get('co',p.ravel())
        C=BVHTree.FromPolygons(p[self.loc].tolist(),self.tri,all_triangles=True)
        ids=self.cap[np.min(p[self.cap,2],axis=1)<p[self.loc,2].max()+.002]
        if not len(ids):return
        idx,t=np.unique(ids,return_inverse=True)
        H=BVHTree.FromPolygons(p[idx].tolist(),t.reshape(-1,3).tolist(),all_triangles=True)
        hits=H.overlap(C)
        if not hits:return
        a,b=np.array(hits).T;ix=self.cloth[b]
        tri=ids[a]
        pt=p[tri].mean(1)*1000
        sums={}
        for k in np.unique(self.zone[ix[:,0]]):
            sel=self.zone[ix[:,0]]==k
            q=pt[sel]
            vi=np.unique(tri[sel])
            sums[k]=[int(len(q)),q.min(0).round(2).tolist(),q.max(0).round(2).tolist(),int(vi.min()),int(vi.max())]
        self.totals.append((f,sums))
s.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
racks=[Rack(o,dg) for o in players]
assert len(racks)==5
for sample_id in range(0,max(w.times for w in racks)*div,step):
    i=1+sample_id/div
    s.frame_set(int(i),subframe=i%1)
    dg=bpy.context.evaluated_depsgraph_get()
    for a in racks:
        if i<a.times+1:a.go(i,dg)
    if i%24==1:print('checked',i,flush=True)
result={}
for a in racks:
    result[a.o['Role']]=[a.times,a.totals]
    print(a.o.name,len(a.totals),str(a.totals[:1])[:303],flush=True)
(base/'work'/(sample+'.json')).write_text(json.dumps(result),encoding='utf8')
assert all(not hits for period,hits in result.values()),'Review moving locks against the cuffs.'
