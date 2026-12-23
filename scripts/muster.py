"""Look for unusual reach and lower-shirt silhouettes on the moving meshes.

These are surface measurements after dressing. Use them to choose people and
frames to look at. The elbow centre and wrist crease are approximate, especially
inside loose sleeves. One person's two sides use the same unit of height.
"""
from pathlib import Path
from collections import Counter
import bpy, numpy as np, sys, time, json
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
import drape, sidefit
args=sys.argv[sys.argv.index('--')+1:]
def option(key,default):
    return next((v.split('=',1)[1] for v in args if v.startswith(key+'=')),default)
source=base/'work'/next((v for v in args if v.endswith('.blend')),'Performance Master.blend')
out=option('out','wardrobe')
step=int(option('step',1))
div=int(option('div',1))
group,total=map(int,option('group','1:1').split(':'))
assert source.is_file() and source.resolve().is_relative_to(base/'work')
assert 1<=group<=total and Path(out).name==out and step>0 and div>0
s=bpy.context.scene
start=time.perf_counter()
say=lambda *vals:print(round(time.perf_counter()-start,2),*vals,flush=True)
def use(n):
    return n.startswith('Fan ') and n.split()[1].isnumeric() and (int(n.split()[1])-1)%total+1==group
with bpy.data.libraries.load(str(source),link=False) as (src,got):
    got.objects=[n for n in src.objects if use(n)]
people={int(o.name.split()[1]):o for o in got.objects}
assert len(people)==len(got.objects) and len(people)>0
for obj in people.values():
    p=obj
    while p:
        if p.name not in s.objects:s.collection.objects.link(p)
        p=p.parent
    hook=obj.modifiers.get('Fitted to head')
    if hook and hook.object.name not in s.objects:s.collection.objects.link(hook.object)
if 'tailor' in args:
    import fall
    fall.finish(s,False)
with np.load(base/'assets/portraits/knuckles.npz') as raw:
    crease={sex:np.flatnonzero(np.abs(raw[sex+'rest'][372:,2])<.009) for sex in ('m','f')}
with np.load(base/'assets/portraits/grip.npz') as data:
    near={sex:np.flatnonzero(np.abs(sidefit.get_template(data,sex)-1.)<.04) for sex in ('m','f')}
def arm(o,b,j):
    side=('R','L')[j]
    z=b.z
    fingers=np.flatnonzero(z=='Fingers.'+side)
    forearm=np.flatnonzero(z=='Arm.'+side)
    sleeve=b.sleeves[j]
    cuff=sleeve[0]
    n=sleeve.shape[1]
    if len(fingers)>=1649:
        sex='m' if any(m.name.startswith('Arm ') and ' m' in m.name for m in o.data.materials) else 'f'
        return cuff,fingers[0]-372+near[sex],fingers[crease[sex]],fingers[:1649]
    wrist=fingers[8:16] if len(fingers)==140 else fingers[:9]
    # Long sleeves may have no visible arm mesh between cuff and hand.
    test=drape.coordinates(o.data.vertices)
    width=np.linalg.norm(np.diff(test[sleeve].mean(1),axis=0),axis=1).sum()
    long=len(sleeve)>16 or (len(sleeve)==12 and width>.36)
    t=sidefit.knots(len(sleeve),long)
    if long:
        elbow=sleeve[np.argmin(abs(t-1.))]
    else:
        ring=np.array([.431,.558,.785,.91,.956,1.,1.128,1.254,1.453,1.642,1.791,1.88])
        if n==12:ring=ring[[0,2,5,7,9,11]]
        if len(sleeve)==2:ring=np.r_[-.028,.018,.114,.249,ring]
        else:ring=np.r_[t[-3]-.131,ring[ring>t[-3]-.087]]
        k=int(np.argmin(abs(ring-1.)))
        elbow=forearm[k*n:(k+1)*n]
        assert len(elbow)==n,(o.name,side,len(sleeve),n,len(forearm),k)
    assert len(wrist) and len(fingers)
    return cuff,elbow,wrist,fingers
class Fit:
    def __init__(self,n,o):
        self.id=n
        self.o=o
        self.d=int(o['Performance period'])
        self.height=float(o['Height m'])
        self.scale=self.height/1.78
        b=drape.Pattern(o)
        self.info={'role':o['Role'],'tier':o['Detail'],'number':n,'period':self.d,'scale':round(self.height,3),
                   'top':b.class_name,'bottom':o.get('Bottom cut','skirt'),'rig':bool(o.get('Rig'))}
        self.arms=[arm(o,b,j) for j in (0,1)]
        self.shirt=b.rows
        self.shoe=[np.flatnonzero(b.z=='Shoe.'+side) for side in ('R','L')]
        self.legs=[np.flatnonzero(b.z=='Leg.'+side) for side in ('R','L')]
        self.seat=b.belt[0]
        self.frames=[]
        self.data=[]
    def visit(self,dg,t):
        p=drape.coordinates(self.o.evaluated_get(dg).data.vertices)
        z=p[self.shirt]
        n=z.shape[1]//2
        half=np.linalg.norm(z[:,:n,:2]-z[:,n:,:2],axis=-1)*(.5/self.scale)
        w=half[:,0]
        v=half[:,n//2]
        cx=z.mean(1)
        rise=(cx[:,2]-cx[0,2])/self.scale
        k=np.argmin(abs(rise-.159))
        assert k>0
        # The crest is the largest local deviation above the line from the
        # lower edge to the middle of the garment. Measure depth as well.
        t0=np.clip(rise[:k+1]/max(1.e-5,rise[k]),0.,1.)
        curve=half[:k+1]-half[0:1]-(half[k:k+1]-half[0:1])*t0[:,None]
        val=[w[0],w[k],w[-1],v[0],v[k],v[-1],w[0]-w[k],v[0]-v[k],np.max(curve),np.max(half[0]-half[k])]
        hip=p[self.seat].mean(0)
        for j,(cuff,elbow,wrist,fingers) in enumerate(self.arms):
            a,b,c=[p[i].mean(0) for i in (cuff,elbow,wrist)]
            side=np.linalg.norm(np.diff(np.stack([a,b,c]),axis=0),axis=1)/self.height
            reach=np.linalg.norm(p[fingers]-a,axis=1).max()/self.height
            sole=p[self.shoe[j]]
            leg=p[self.legs[j]]
            length=np.linalg.norm(hip-sole.mean(0))/self.height
            span=np.linalg.norm(np.ptp(leg,0))/self.height
            val.extend([side[0],side[1],side.sum(),reach,length,span])
        self.frames.append(t)
        self.data.append(val)
    def result(self):
        a=np.asarray(self.data,dtype=float)
        a[:,:10]*=1000
        assert np.isfinite(a).all()
        peaks=np.argmax(a,axis=0)
        low=np.argmin(a,axis=0)
        return {**self.info,'samples':len(a),'low':np.round(a.min(0),5).tolist(),
                'high':np.round(a.max(0),5).tolist(),'peak_at':[self.frames[i] for i in peaks],
                'low_at':[self.frames[i] for i in low]}
headers=['hem_width','mid_width','rib_width','hem_depth','mid_depth','rib_depth','outer_drop','front_drop','ridge','flare']
for side in ('R','L'):
    headers.extend([name+'.'+side for name in ('upper','forearm','arm','reach','hip_to_shoe','leg_box')])
models=[Fit(n,o) for n,o in sorted(people.items())]
say('Prepared',len(models),Counter(t.info['role'] for t in models))
for k in range(0,max(t.d for t in models)*div,step):
    s.frame_set(1+k//div,subframe=(k%div)/div)
    dg=bpy.context.evaluated_depsgraph_get()
    for t in models:
        if k<div*t.d:t.visit(dg,1+k/div)
    if k%(20*div)==0:say('Visit',1+k/div)
data=[q.result() for q in models]
if total==1:assert len(data)==1116
report={'units':'Shirt half widths and half depths in mm at nominal height 1780 mm. Limb dimensions as fractions of height.',
        'columns':headers,'people':data,'samples':sum(len(q.frames) for q in models)}
(base/'work'/(out+'.json')).write_text(json.dumps(report))
say('People',len(data),'poses',report['samples'])

