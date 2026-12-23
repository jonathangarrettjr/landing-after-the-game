"""Forefoot contact, tread height and heel travel on the plaza."""
from pathlib import Path
import bpy,sys,numpy as np,time,json
home=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(home/'scripts'))
from sidefit import regions
from anklecheck import Socks
from drape import coordinates
import heelrise as push
scene=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:]
label=args[0]
div=int(next((a[4:] for a in args if a.startswith('div=')),4))
file=home/'work'/args[1]
assert 1<=div<=8 and Path(label).name==label and file.resolve().is_relative_to(home/'work')
with bpy.data.libraries.load(str(file),link=False) as (a,b):
    b.objects=[n for n in a.objects if n.startswith('Fan ') and n.endswith(' Cheer') and n.split()[1].isnumeric()]
for o in b.objects:
    q=o
    while q:
        if q.name not in scene.objects:scene.collection.objects.link(q)
        q=q.parent
def tag(o):return int(o.name.split()[1])
class Stance:
    def __init__(self,o):
        self.o=o
        self.d=div*o['Performance period']
        z=regions(o)
        p=coordinates(o.data.vertices)
        self.tracks=[push.Sole(o,z,s,p,0.) for s in 'RL']
        self.log=[]
        self.h=o['Height m']/1.78
        self.tuck=Socks(o,lambda a,b:np.flatnonzero(z==b[9:])) if o.get('Ankle knit') else None
        e=np.empty((len(o.data.edges),2),'i')
        o.data.edges.foreach_get('vertices',e.ravel())
        t=np.flatnonzero(np.isin(z,['Shoe.L','Shoe.R']))
        self.edges=e[np.isin(e,t).all(1)]
        self.lengths=[]
        self.legs=[]
        self.ankles=e[(np.isin(z[e],['Leg.L','Leg.R']).all(1))&(p[e,2].max(1)<.233*self.h)]
    def visit(self,dg):
        q=coordinates(self.o.evaluated_get(dg).data.vertices)
        pairs=[]
        if self.tuck:self.tuck.check(q,1+len(self.log)/div)
        for ids,measure in ((self.edges,self.lengths),(self.ankles,self.legs)):
            measure.append(np.linalg.norm(q[ids[:,0]]-q[ids[:,1]],axis=1))
        for f in self.tracks:
            p=q[f.rim]
            n=len(p)
            a=q[f.shoe]
            pairs.append([a[:,2].min(),p[n//4-1:n//4+2,2].min(),p[3*n//4,2],*p[n//4]])
        self.log.append(pairs)
    def describe(self):
        line=np.array(self.log,dtype=float)
        floor=line[:,:,0]*1000
        toe=line[:,:,3:]
        drift=np.linalg.norm(toe-toe[0],axis=2)*1000
        rise=(line[:,:,2]-line[:,:,0])*1000
        max_speed=np.linalg.norm(np.diff(toe,axis=0),axis=2).max()*24*div
        return {'frames':len(floor),'lowest_mm':float(floor.min()),'highest_mm':float(floor.max()),
            'max_toe_motion_mm':float(drift.max()),'max_heel_rise_mm':float(rise.max()),
            'min_heel_rise_mm':float(rise.min()),'toe_speed':float(max_speed),
            'sock':self.tuck.record() if self.tuck else None,
            'shoe_edge_change_mm':float(np.ptp(self.lengths,axis=0).max()*1000.),
            'ankle_edge_change_mm':float(np.ptp(self.legs,axis=0).max()*1000.)}
group=[Stance(o) for o in b.objects if o.get('Heel rise')]
assert len(group)==52
for k in range(max(o.d for o in group)):
    scene.frame_set(k//div+1,subframe=(k%div)/div)
    dg=bpy.context.evaluated_depsgraph_get()
    for a in group:
        if k<a.d:a.visit(dg)
    if k%(div*20)==0:print('Time',k,flush=True)
d={tag(o.o):o.describe() for o in group}
(home/'work'/(label+'.json')).write_text(json.dumps(d,indent=2))
for k in next(iter(d.values())):
    if k=='sock':
        socks=[v[k] for v in d.values() if v[k]]
        print('Ankle support',sum(s['contact_tests'] for s in socks),'missed',sum(len(s['misses']) for s in socks))
        continue
    a=[(q[k],n) for n,q in d.items()];print(k, min(a),max(a))

if 'require' in args:
    assert div==4
    assert not any(s['misses'] for s in socks)
    for x in d.values():
        assert 0.<x['lowest_mm']<=x['highest_mm']<1.7 and x['max_toe_motion_mm']<.01
        assert x['max_heel_rise_mm']<51. and x['max_heel_rise_mm']-x['min_heel_rise_mm']>18.
