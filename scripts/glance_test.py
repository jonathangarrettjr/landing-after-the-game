"""Test the three-stride turn from the evaluated heads in Blender.

The same face is evaluated twice, once without the extra turn. This removes
all speech, blinking and walking from the comparison. Recover the motion
from the cheekbones and check the rest of the face against that transform.
"""
from pathlib import Path
import numpy as np,bpy,sys,json,time
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from drape import coordinates
from sidefit import regions
import boardwalk
from boardwalk import BY_WATER
args=sys.argv[sys.argv.index('--')+1:]
scene=bpy.context.scene
label=next((v[4:] for v in args if v.startswith('out=')),'turns')
src=base/'work'/next((v for v in args if v.endswith('.blend')),'Performance Master.blend')
div=int(next((v[4:] for v in args if v.startswith('div=')),4))
assert src.is_file() and src.resolve().is_relative_to(base/'work') and Path(label).name==label and 1<=div<=8
with bpy.data.libraries.load(str(src),link=False) as (a,b):
    b.objects=[n for n in a.objects if n.startswith('Fan ') and n.split()[1].isnumeric() and int(n.split()[1]) in BY_WATER]
cast={}
def put(o):
    while o:
        if o.name not in scene.objects:scene.collection.objects.link(o)
        o=o.parent
for o in b.objects:put(o)
if 'trial' in args:
    import flexion
    flexion.finish(scene)
    boardwalk.apply(scene)
fixed,inv,blend=boardwalk.landmarks()
assert len(blend)==4524
class Turn:
    def __init__(self,o):
        self.o=o
        self.n=n=int(o.name.split()[1])
        self.track=m=o.modifiers['Look  |  three strides']
        self.neck=m.object
        assert self.neck.parent==o
        put(self.neck)
        self.stride=o['Gait period']*div
        self.span=3*self.stride
        assert o['Performance period']*div==self.span
        z=regions(o)
        face=np.flatnonzero(z=='Face')
        self.mid=np.flatnonzero(z=='Waist')
        # Check the eyes, teeth, brows, hairline and accessories along
        # with the skull and jaw. Exclude the free ends of longer hair.
        strand=np.flatnonzero(z=='Hair')
        high=strand[coordinates(o.data.vertices)[strand,2]>(o['Height m']*.921)]
        self.rigid=np.r_[face[:4524][blend==1.],face[4724:],np.flatnonzero(z=='Accessories'),high]
        self.anchors=face[fixed]
        self.hold=np.r_[face[4524:4724],np.flatnonzero(np.isin(z,['Shoe.L','Shoe.R']))]
        self.ids=np.r_[self.rigid,self.hold,self.anchors]
        self.raw=[]
        self.gap=[]
        self.foot=[]
        self.tilt=[]
        self.cap=[]
        self.track.show_viewport=False
    def visit(self,dg,k,basecase):
        o=self.o.evaluated_get(dg)
        p=coordinates(o.data.vertices)[self.ids].astype(float)
        if basecase:
            self.raw.append(p.astype('f'))
            return
        a=self.raw[k%self.stride].astype(float)
        u=a[-len(self.anchors):];v=p[-len(self.anchors):]
        uc=u.mean(0);vc=v.mean(0)
        X,y,Vt=np.linalg.svd((u-uc).T@(v-vc))
        Q=X@Vt
        assert np.linalg.det(Q)>.9999
        turn=np.degrees(np.arccos(np.clip((np.trace(Q)-1.)*.5,-1.,1.)))
        n=len(self.rigid)
        error=np.linalg.norm((a[:n]-uc)@Q+vc-p[:n],axis=1)
        gap=np.linalg.norm(a[n:n+len(self.hold)]-p[n:n+len(self.hold)],axis=1)
        self.gap.append(float(error.max()*1000.))
        self.foot.append(float(gap.max()*1000.))
        self.tilt.append(float(turn))
    def summary(self):
        return dict(samples=len(self.gap),points=len(self.rigid),max_deviation_mm=round(max(self.gap),6),first_peak=1+int(np.argmax(self.gap))/div,
                    fixed_mm=round(max(self.foot),6),peak_rotation_deg=round(max(self.tilt),3),max_degrees_per_frame=round(float(np.abs(np.diff(self.tilt)).max()*div),3))
for o in b.objects:
    t=Turn(o);cast[t.n]=t
assert set(cast)==set(BY_WATER)
start=time.perf_counter()
for ref in (True,False):
    for t in cast.values():t.track.show_viewport=not ref
    for k in range(max(t.stride if ref else t.span for t in cast.values())):
        scene.frame_set(1+k//div,subframe=(k%div)/div)
        dg=bpy.context.evaluated_depsgraph_get()
        for n,t in cast.items():
            if k<(t.stride if ref else t.span):t.visit(dg,k,ref)
    print('Reference' if ref else 'Turns',round(time.perf_counter()-start,2),flush=True)
out={n:v.summary() for n,v in cast.items()}
print(out,flush=True)
(base/'work'/(label+'.json')).write_text(json.dumps(out,indent=2))
if 'require' in args:
    assert all(t['max_deviation_mm']<.05 and t['fixed_mm']<.05 and 5<t['peak_rotation_deg']<52 and t['max_degrees_per_frame']<9. for t in out.values())

# A complete upper-body gesture can take three repetitions of the legs.
# Verify both rhythms without deriving one from observations of the other.
if 'repeat' in args:
    from anklecheck import Socks
    measures={}
    windows={607:(553,840),609:(553,840),860:(841,936),861:(841,936),862:(1,840),863:(1,840)}
    for who,performer in cast.items():
        actor=performer.o
        start,stop=windows[who]
        lengths=performer.stride,performer.span
        step,turn=lengths
        assert step*3==turn
        parts=regions(actor)
        leg=np.flatnonzero(np.isin(parts,['Leg.L','Leg.R','Shoe.L','Shoe.R','Waist']))
        assert len(leg)>1000
        def ids(obj,text):
            return np.flatnonzero(parts==text[9:])
        feet=Socks(actor,ids) if actor.get('Ankle knit') else None
        row=dict(start=start,end=stop,leg_period=step//div,body_period=turn//div,
                 samples=0,leg_pairs=0,body_pairs=0,leg_mm=0.,whole_mm=0.,independent_mm=0.)
        first=[]
        for k in range((stop-start)*div+1):
            frame=start+k//div
            scene.frame_set(frame,subframe=(k%div)/div)
            dg=bpy.context.evaluated_depsgraph_get()
            current=actor.evaluated_get(dg)
            points=coordinates(current.data.vertices)
            assert len(points)==len(parts)
            if feet:feet.check(points,start+k/div)
            if k>=step:
                delta=np.linalg.norm(points-first[k%step],axis=1)*1000.
                row['leg_mm']=max(row['leg_mm'],float(delta[leg].max()))
                row['independent_mm']=max(row['independent_mm'],float(delta.max()))
                row['leg_pairs']+=1
            if k>=turn:
                mm=np.linalg.norm(points-first[k%turn],axis=1)*1000.
                row['whole_mm']=max(row['whole_mm'],float(mm.max()))
                row['body_pairs']+=1
            else:first.append(points)
            row['samples']+=1
        first.clear()
        row['knit']=feet.record() if feet else None
        print(who,row,flush=True)
        if 'require' in args:
            assert row['leg_pairs']==row['samples']-step and row['body_pairs']==row['samples']-turn>0
            assert row['leg_mm']<.02 and row['whole_mm']<.02 and row['independent_mm']>2.
            if feet:assert feet.contacts==2*row['samples'] and not feet.missed
        measures[who]=row
    (base/'work'/(label+'-repeat.json')).write_text(json.dumps(measures,indent=2),encoding='utf8')
