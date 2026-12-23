"""Check the three buttons, front panel and folded collar of each polo.
Inspect actual skinning and interpolation, including the shirt fronts
and the seated right sleeve flagged by the early sparse-key check.
"""
from pathlib import Path
from collections import Counter
import numpy as np,sys,json,bpy,time
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from drape import Pattern,coordinates
from placket import parts,Surface,triangles,maybe
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:]
source=(root/'work'/args[0]).resolve()
assert source.is_relative_to(root/'work') and source.is_file() and Path(args[1]).name==args[1]
div=int(next((q[4:] for q in args if q.startswith('div=')),4))
assert div in (1,2,4,8)
# Numbers in the original Blender cast. Keeping them here allows the test to
# run with the other thousand figures unloaded. The build checks the count.
numbers={
    31,119,162,172,194,195,241,247,272,290,341,342,363,414,
    447,452,483,520,572,607,611,617,618,621,622,625,626,843,
    844,848,851,857,859,869,872,929,940,947,957,970,975,976,
    978,983,985,988,991,1023,1027,1034,1038,1069,1071,1092,1093}
with bpy.data.libraries.load(str(source),link=False) as (src,got):
    got.objects=[n for n in src.objects if n.startswith('Fan ') and n.split()[1].isdigit() and int(n.split()[1]) in numbers]
for o in got.objects:
    q=o
    while q:
        if q.name not in s.objects:s.collection.objects.link(q)
        q=q.parent
    hook=o.modifiers.get('Fitted to head')
    if hook and hook.object.name not in s.objects:s.collection.objects.link(hook.object)
class Fitting:
    def __init__(self,o):
        self.n=int(o.name.split()[1])
        self.o=o
        self.d=int(o['Performance period'])
        self.pattern=b=Pattern(o)
        self.tri=t=triangles(o.data)
        assert maybe(o) and o.get('Placket fitted')
        self.dots,self.fold=parts(o,b,coordinates(o.data.vertices))
        assert self.dots is not None
        self.torso=Surface(t,b.torso)
        self.front=Surface(t,self.fold[:,:6])
        self.flaps=[Surface(t,q[:6]) for q in self.fold]+[Surface(t,q[6:]) for q in self.fold]
        self.pearl=[Surface(t,q) for q in self.dots]
        self.span=[]
        self.frames=0
    def sample(self,dg,j):
        p=coordinates(self.o.evaluated_get(dg).data.vertices)
        torso=self.torso.tree(p)
        strip=self.front.tree(p)
        self.frames+=1
        def test(mesh,part):
            if not mesh.overlap(torso):errors.append([self.n,1+j/div,part])
        for edge,z in enumerate(self.flaps):
            test(z.tree(p),'band' + str(edge) if edge<2 else 'fold'+str(edge-2))
        for edge,shell in enumerate(self.pearl):
            mesh=shell.tree(p)
            test(mesh,'button'+str(edge))
            if not mesh.overlap(strip):errors.append([self.n,1+j/div,'tab'+str(edge)])
        if self.n==1027:
            a=p[self.pattern.sleeves[0,:8]]
            self.span.append(np.linalg.norm(np.diff(a,axis=0),axis=2)*1000)
cast=[Fitting(o) for o in got.objects]
assert {q.n for q in cast}==numbers and len(cast)==55
errors=[]
for i in range(div*max(q.d for q in cast)):
    s.frame_set(i//div+1,subframe=(i%div)/div)
    dg=bpy.context.evaluated_depsgraph_get()
    for actor in cast:
        if actor.d*div>i:actor.sample(dg,i)
    if i%(div*40)==0:print('Poses',sum(x.frames for x in cast),'warnings',len(errors),flush=True)
span=np.array(next(q.span for q in cast if q.n==1027))
peak=span.max(0)
median=np.sort(span,axis=0)[len(span)//2]
change=peak-median
height=int(((change>40.)&(peak>1.55*median)&(peak>76.)).sum())
poses=sum(q.frames for q in cast)
report={'shirts':len(cast),'subdivisions':div,'poses':poses,'buttons':len(cast)*3,'button_poses':3*poses,
        'unattached':errors,'sleeve':{'fan':1027,'poses':len(span),'maximum_edge_mm':round(float(peak.max()),3),
        'maximum_growth_mm':round(float(change.max()),3),'stretch_flags':height}}
(root/'work'/(args[1]+'.json')).write_text(json.dumps(report,indent=2))
print('Checked',poses,'button poses',3*poses,report['sleeve'],'warnings',len(errors),errors[:2])
if 'require' in args:assert not height and not errors

