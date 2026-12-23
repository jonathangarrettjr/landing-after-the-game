"""Proof the trouser-to-boot fit in the five stage rigs.
Test the visible boot shaft walls, the band around each ankle and the
leather uppers, leaving the closing faces over the openings out of the test.
"""
from pathlib import Path
import bpy,numpy as np,sys,time,json
from mathutils.bvhtree import BVHTree
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from sidefit import regions
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def opt(k,d):
    return next((x.split('=',1)[1] for x in args if x.startswith(k+'=')),d)
s.render.threads=2;s.render.threads_mode='FIXED'
src=base/opt('scene','work/Performance Master.blend')
with bpy.data.libraries.load(str(src),link=False) as (inventory,loaded):
    loaded.objects=[n for n in inventory.objects if n.startswith(('Live • ','Band  /  Drum riser','Band | drum shells','Backline  |  Riser textile','Band | hat pedal','Band | kick pedal','Band  /  Pedal','Band | felt beater','Band | foot'))]
for actor in loaded.objects:
    o=actor
    while o:
        if o.name not in s.objects:s.collection.objects.link(o)
        o=o.parent
players=[o for o in s.objects if o.name.startswith('Live • ') and o.get('Performance seed')]
assert len(players)==5
for o in players:
    # Preserve the whole leg rig and all foot controllers. Only disable
    # hand and hair detail nodes in this independent test process.
    for m in o.modifiers:
        if m.type=='NODES':m.show_viewport=False
if 'hem' in args:
    import welt
    welt.tailor(s)
if 'fit' in args:
    import kitroom
    kitroom.setup(s)
def coords(o):
    p=np.empty((len(o.data.vertices),3),'f')
    o.data.vertices.foreach_get('co',p.ravel())
    return p*1000.
def tree(p,faces):
    v,re=np.unique(faces,return_inverse=True)
    return BVHTree.FromPolygons(p[v].tolist(),re.reshape(-1,3).tolist(),all_triangles=True)
s.frame_set(2689)
players.sort(key=lambda o:o['Role'])
summary={}
ready={}
for o in players:
    zone=regions(o)
    me=o.data
    pol=np.empty(len(me.loop_triangles),'i')
    me.loop_triangles.foreach_get('polygon_index',pol)
    loops=np.empty(len(me.polygons),'i');me.polygons.foreach_get('loop_total',loops)
    f=np.empty((len(pol),3),'i');me.loop_triangles.foreach_get('vertices',f.ravel())
    f=f[loops[pol]<=4]
    ix=[]
    for suffix in ('.L','.R'):
        leg=np.flatnonzero(zone=='Leg'+suffix)
        shoe=np.flatnonzero(zone=='Shoe'+suffix)
        assert len(shoe) in (306,338) and len(leg) in (440,762)
        outer=[('vamp',80,180),('shaft',180,236),('strap',236,264)]
        jeans=f[(zone[f[:,0]]=='Leg'+suffix)&(f[:,0]>leg[-1]-271)]
        for name,i,j in outer:
            faces=f[(f[:,0]>=shoe[i])&(f[:,0]<shoe[j])]
            assert len(faces)
            ix.append((name+suffix,jeans,faces,leg,shoe))
    ready[o]=ix
    div=int(o['Performance period'])
    summary[o['Role']]={'period':div,'poses':0,'hits':{},'worst':{},'rows':{}}
def observe(o,dg,now):
    r=summary[o['Role']];r['poses']+=1
    p=coords(o.evaluated_get(dg))
    last=None
    for k,leg,surface,ids,shoe in ready[o]:
        if leg is not last:
            last=leg;denim=tree(p,leg)
        wall=tree(p,surface)
        pairs=denim.overlap(wall)
        if pairs:
            r['hits'][k]=r['hits'].get(k,0)+1
            if k not in r['worst'] or len(pairs)>r['worst'][k][0]:
                segment=np.unique(leg[[i for i,j in pairs]])
                side=np.unique(surface[[j for i,j in pairs]])
                k0=int(ids[-1]+1) if len(ids)==762 else int(ids[-41]+1)
                # Denote hem as row 1. A value of 0 is the tape on the seam.
                rows=sorted(set(int(v) for v in np.maximum(0,(k0-1-segment)//20+1)))
                r['worst'][k]=[len(pairs),now,rows,[int(side[0]-shoe[0]),int(side[-1]-shoe[0])]]
                r['rows'][k]=[p[segment].min(0).round(2).tolist(),p[segment].max(0).round(2).tolist()]
div=int(opt('div','1'));skip=int(opt('step','1'))
t0=time.perf_counter()
duration=384
for t in range(0,duration*div,skip):
    s.frame_set(2689+t//div,subframe=(t%div)/div)
    dg=bpy.context.evaluated_depsgraph_get()
    for o in players:
        if o['Role']=='drums' or t<div*summary[o['Role']]['period']:observe(o,dg,2689+t/div)
    if t%(48*div)==0:print('Envelope',t,round(time.perf_counter()-t0,2),flush=True)
print('Poses',sum(x['poses'] for x in summary.values()),'with contacts',sum(sum(x['hits'].values()) for x in summary.values()),flush=True)
(base/'work'/opt('label','welt.json')).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
if 'require' in args:assert all(not x['hits'] for x in summary.values())
