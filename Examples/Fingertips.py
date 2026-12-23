"""Measure the pads of a spectator's four fingers against the back of the phone.
The thumb hovers over the glass. The central planes exclude the bevelled rim.
Distances in millimetres. Negative values indicate compression into the plane.
See gallery/Phones.md for instructions, examples and limits.
"""
import numpy as np, bpy, sys, json, time
from pathlib import Path

base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from drape import coordinates
import contact_fit as grip

args=sys.argv[sys.argv.index('--')+1:] if '--'in sys.argv else []
def arg(k,d):
    return next((v.split('=',1)[1]for v in args if v.startswith(k+'=')),d)
assert not bpy.data.filepath,'Start with an empty background session'
candidate=base/'work/Performance Master.blend'
if not candidate.exists():candidate=base.parent/'The Landing After the Game.blend'
src=Path(arg('source',str(candidate))).resolve()
assert src.is_file() and src.suffix.lower()=='.blend'
work=base/'work'
folder=work/'phone_study'
assert folder.resolve().is_relative_to(base) and not folder.is_symlink()
folder.mkdir(exist_ok=True,parents=True)
out=arg('out','fingertips')
assert out.isalnum()
report=folder/(out+'.json')
assert not report.is_symlink() and report.resolve().parent==folder.resolve()
only={int(x)for x in args if x.isnumeric()}
div=int(arg('div',4))
assert div in (1,2,4,8)
group,nsets=map(int,arg('set','1/1').split('/'))
assert 1<=group<=nsets
s=bpy.context.scene
s.render.fps=24
s.frame_end=3072
start=time.perf_counter()
kn=grip.knuckle
def wanted(name):
    if not name.startswith('Fan ')or not name.endswith('Phone'):return False
    n=int(name.split()[1])
    return (not only or n in only)and (n-1)%nsets==group-1
with bpy.data.libraries.load(str(src),link=False) as (a,b):
    b.objects=[k for k in a.objects if wanted(k)]
def link(ob):
    while ob:
        if ob.name not in s.objects:s.collection.objects.link(ob)
        ob=ob.parent
for o in b.objects:
    link(o)
    # The packed project has viewport visibility keys for the four
    # escalator passengers. Wake them for a complete gesture even if the
    # main movie camera would not see them at the sampled instant.
    active=o
    while active:
        act=active.animation_data
        if act and act.action:
            for layer in act.action.layers:
                for strip in layer.strips:
                    ch=strip.channelbag(act.action_slot)
                    if ch:
                        for fc in ch.fcurves:
                            if fc.data_path=='hide_viewport':fc.mute=True
        active.hide_viewport=False
        active=active.parent
    for m in o.modifiers:
        if m.type=='HOOK'and m.object:link(m.object)
        if m.type in ('BEVEL','NODES'):m.show_viewport=False


def direction(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-12)
def describe(vals):
    flat=np.asarray(vals)
    assert np.isfinite(flat).all()
    return [[round(float(c),6) for c in np.atleast_1d(f)] for f in [flat.min(0),flat.max(0)]]
class Phone:
    def __init__(self,o):
        self.o=o
        self.n=int(o.name.split()[1])
        self.duration=int(o['Performance period'])
        self.side,arm,screen,self.key=grip.device(o)
        self.ix=arm[372:]
        self.s=screen
        self.h=float(o['Height m'])/1.78
        self.q=[]
        self.phone=[]
        self.t=[]
        assert not o.modifiers.get('Finish / fingers.'+self.side)
        assert len(self.ix)==1649
        z=kn[self.key+'rest'][372:,2]*1000.
        W=grip.weights(self.key)
        self.idx=[np.flatnonzero((W[:,j]>.45)&(z>(53. if j==0 else 90.))) for j in range(5)]
        assert all(len(v)>15 for v in self.idx),[len(v)for v in self.idx]
        keep=np.unique(np.concatenate(self.idx))
        self.ix=self.ix[keep]
        self.idx=[np.searchsorted(keep,a)for a in self.idx]
    def test(self,f,graph):
        ob=self.o.evaluated_get(graph)
        xyz=coordinates(ob.data.vertices)
        assert len(xyz)==len(self.o.data.vertices)
        self.phone.append(xyz[self.s])
        self.q.append(xyz[self.ix])
        self.t.append(f)
    def result(self):
        p=np.array(self.phone,dtype=float)*1000.
        fingers=np.array(self.q,dtype=float)*1000.
        assert len(p)==len(self.t)
        zones=p[:,[2,3,6,7]]
        face=p[:,[8,9,12,13]]
        def trial(block,back):
            # Project to the interior of the case's flat back or the display.
            centre=block.mean(1)
            axisX=block[:,1]-block[:,0]
            axisZ=block[:,2]-block[:,0]
            x=direction(axisX)
            z=direction(axisZ)
            front=direction(np.cross(z,x))
            n=front*np.sign(np.sum(front*(centre-p[:,:8].mean(1)),axis=-1,keepdims=True))
            w=np.linalg.norm(axisX,axis=-1)*.5
            h=np.linalg.norm(axisZ,axis=-1)*.5
            limits=np.stack((w,h),axis=-1)-(4.0 if back else 1.5)*self.h
            out=[]
            for j in ((1,2,3,4)if back else (0,)):
                offset=fingers[:,self.idx[j]]-centre[:,None]
                coords=offset@np.stack([x,z,n],axis=-1)
                inside=np.all(np.abs(coords[:,:,:2])<limits[:,None],axis=-1)
                take=inside&(coords[:,:,2]>-6.*self.h)
                exact=np.where(take,coords[:,:,2],np.inf).min(1)
                if np.any(~np.isfinite(exact)):
                    print('No pad',self.n,j,np.flatnonzero(~np.isfinite(exact))[:4],flush=True)
                out.append(exact)
            edge=np.abs(((block-centre[:,None])*n[:,None,:]).sum(2)).max()
            return np.stack(out,axis=-1),float(edge)
        gaps,residue=trial(zones,True)
        hover,glass=trial(face,False)
        vec=np.stack([p[:,1]-p[:,0],p[:,2]-p[:,1],p[:,4]-p[:,0]],1)
        sizes=np.linalg.norm(vec,axis=-1)
        B=direction(vec)
        ortho=np.degrees(np.arcsin(np.max(np.abs(B@B.transpose(0,2,1)-np.eye(3)),axis=(1,2))))
        return dict(samples=len(p),back_mm=describe(gaps),glass_mm=describe(hover),back_flatness=round(residue,6),glass_flatness=round(glass,6),skew=round(float(ortho.max()),6),case_mm=describe(sizes),worst_times=[float(self.t[i])for i in np.argmax(np.abs(gaps),0)])
tests=[Phone(o)for o in b.objects]
assert tests
if only and nsets==1:assert {t.n for t in tests}==only
print(len(tests),'phones to measure',flush=True)
for i in range(0,div*max(t.duration for t in tests)):
    f=1+i/div;s.frame_set(int(f),subframe=f%1)
    graph=bpy.context.evaluated_depsgraph_get()
    for t in tests:
        if i<t.duration*div:t.test(f,graph)
    if not i%120:print(i,sum(map(lambda t:len(t.t),tests)),'samples',round(time.perf_counter()-start,3),flush=True)
rows={}
for t in tests:
    r=t.result();rows[str(t.n)]=r
    print(t.n,t.side,len(t.t),min(r['back_mm'][0]),max(r['back_mm'][1]),'thumb',np.round(np.ravel(r['glass_mm']),5),r['skew'],flush=True)
report.write_text(json.dumps(rows,indent=1),encoding='utf-8')

peak=max((max(abs(v)for g in d['back_mm']for v in g),n)for n,d in rows.items())
print('Count',len(tests),sum(d['samples']for d in rows.values()),'largest back-plane deviation, fan',peak,flush=True)
if 'require'in args:
    assert all(rows[str(t.n)]['samples']==t.duration*div for t in tests)
    assert peak[0]<.5
    assert all(2.<r['glass_mm'][0][0]<=r['glass_mm'][1][0]<3.5 for r in rows.values())
    assert all(r['skew']<.06 and np.ptp(r['case_mm'],axis=0).max()<.15 for r in rows.values())

