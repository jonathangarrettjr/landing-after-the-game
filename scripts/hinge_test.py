"""Trace the two segments of each arm in the animation.
The controls are estimated from the garment and the arm cross sections.
At the elbow we allow for the corner of the joint. Look for a second bend
in the middle of the upper arm or forearm. A folded short sleeve contributes
one cross section at its outer rim. On long sleeves the fabric is the surface.
"""
from pathlib import Path
import sys,time,json
import numpy as np
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from sidefit import regions,section,get_template,knots
from drape import unit,coordinates

@lru_cache(None)
def skin(key):
    with np.load(ROOT/'assets/portraits/grip.npz') as h:
        u=h[key+'u'][:372]
        v=h[key+'l'][:372]
        t=get_template(h,key)[:372]
    with np.load(ROOT/'assets/portraits/knuckles.npz') as g:
        wrist=np.flatnonzero(abs(g[key+'rest'][372:,2])<.009)
    return u,v,t,wrist

@lru_cache(None)
def patch(key,tag):
    u,v,t,wrist=skin(key)
    src=u if tag<1.05 else v
    # The vertices of an anatomical mesh are not spaced evenly. Regress
    # out their lateral offsets and the gradient along the arm to estimate
    # a centre without counting the inside of the elbow more than once.
    span=.073 if tag==1. else .093 if tag<=1.31 else .133
    ix=np.where(abs(t-tag)<span)[0]
    assert len(ix)>=12
    m=np.column_stack([src[ix,:2],t[ix]-tag,np.ones(len(ix))])
    w=np.linalg.pinv(m)[-1]
    assert np.linalg.norm(w)<1.25
    return ix,w
def trace(o,z,sl,xyz,side,key):
    j='RL'.index(side)
    shirt=sl[j]
    n=shirt.shape[1]
    size=o['Height m']/1.78
    scale=np.linalg.norm(np.diff(xyz[shirt].mean(1),axis=0),axis=1).sum()
    long=len(shirt)>16 or (len(shirt)==12 and scale>.36)
    t=(np.r_[knots(22,True)[:-1],1.766,1.78,1.817,1.827] if len(shirt)==25 else np.r_[knots(10,False)[:5],.474,.507,.54] if len(shirt)==8 else knots(len(shirt),long))
    hand=np.flatnonzero(z=='Fingers.'+side)
    arm=np.flatnonzero(z=='Arm.'+side)
    # A six-vertex plectrum follows the guitarist’s hand.
    full=len(hand) in (1649,1655)
    coat='long' if long else 'vest' if len(shirt)==2 else 'short'
    kind='mesh' if full else 'rings'
    ix=[]
    ctr=[]
    def point(indices,weight=None):
        if weight is None:weight=np.full(len(indices),1./len(indices))
        ix.append(indices)
        ctr.append(weight)
    point(shirt[0])
    if full:
        pos=hand[0]-372
        def at(tag):
            i,r=patch(key,tag)
            point(pos+i,r)
        def wrist():point(hand[skin(key)[3]])
    else:
        def wrist():point(hand[8:16] if len(hand)==140 else hand[:9])
    if long:
        def mid(t0):point(shirt[np.argmin(abs(t-t0))])
        for x in (.41,.55,.738,1.,1.23,1.4,1.55,1.73):mid(x)
        wrist()
    else:
        if full:
            if len(shirt)==2:
                cap=np.arange(arm[0],pos)
                assert len(cap)==5*n,(o.name,len(cap),n)
                ix[0]=cap.reshape(5,n)[1]
                point(cap.reshape(5,n)[-1])
            else:point(shirt[-1 if len(shirt)==8 else -3])
            for x in (.658,.798,1.,1.245,1.39,1.58,1.745):at(x)
            wrist()
        else:
            a=np.array([.431,.558,.785,.91,.956,1.,1.128,1.254,1.453,1.642,1.791,1.88])
            if n==12:a=a[[0,2,5,7,9,11]]
            if len(shirt)==2:a=np.r_[-.028,.018,.114,.249,a]
            else:a=np.r_[t[-3]-.131,a[a>t[-3]-.087]]
            ids=arm[:n*len(a)].reshape(len(a),n)
            def near(v):point(ids[np.argmin(abs(v-a))])
            if len(shirt)==2:
                ix[0]=ids[1]
                near(.43)
            else:point(shirt[-3])
            for x in (.57,.785,1.,1.254,1.45,1.638,1.805):near(x)
            wrist()
    assert len(ix)==10 and all(len(x) for x in ix)
    indices=np.unique(np.concatenate(ix))
    mat=np.zeros((10,len(indices)),dtype='f')
    for i,(a,v) in enumerate(zip(ix,ctr)):mat[i,np.searchsorted(indices,a)]=v
    assert np.allclose(mat.sum(1),1.,atol=.0002)
    return coat,kind,indices,mat
def norm(P):return np.linalg.norm(P,axis=-1)
def deg(U,V):return np.degrees(np.arccos(np.clip(np.sum(unit(U)*unit(V),-1),-1.,1.)))
def measures(p):
    a,e,w=p[:,0],p[:,4],p[:,-1]
    x=e-a;y=w-e
    u=unit(x);v=unit(y)
    h=p[:,1:4]-a[:,None,:]
    l=p[:,5:-1]-e[:,None,:]
    bias=norm(np.cross(h,u[:,None,:]))
    low=norm(np.cross(l,v[:,None,:]))
    # A rounded elbow may fall inside the virtual corner. For the second
    # measurement stop before the joint on each side. Include the rim of a
    # short sleeve and use the shoulder cap for a sleeveless shirt.
    hi=unit(p[:,3]-a)
    lo=unit(w-p[:,5])
    bicep=norm(np.cross(h[:,:2],hi[:,None,:])).max(1)
    radius=norm(np.cross(p[:,6:9]-w[:,None,:],lo[:,None,:])).max(1)
    offset=norm(np.cross(p[:,1]-a,hi))
    miss=bias.max(1)
    trans=low.max(1)
    center=h[:,0]
    # Broad deflections measured on either side of the sleeve edge.
    turn=deg(center,x-center)
    mid=deg(l[:,1],y-l[:,1])
    # Peak instantaneous deviations. Adjacent sample locations on the
    # simplest sleeves can coincide, so we measure to the two landmarks.
    return dict(straight_upper_mm=bicep,straight_lower_mm=radius,outer_mm=offset,upper_mm=miss,forearm_mm=trans,cuff_mm=bias[:,0],skin_mm=bias[:,1:].max(1),
                cuff_degrees=turn,forearm_degrees=mid,elbow_degrees=deg(x,y),
                upper_length=norm(x),forearm_length=norm(y))
class Lines:
    def __init__(self,o,div,count):
        self.o=o;self.d=div;self.end=int(o.get('Fretwork cycle',o['Performance period']))*div
        self.ts=[i for i in range(0,self.end,count)]
        self.rows=np.empty((len(self.ts),2,10,3),'f')
        z=regions(o)
        _,sl=section(o.data,z=='Coat')
        src=coordinates(o.data.vertices)
        key='m' if any(m.name.startswith("Arm ") and " m" in m.name for m in o.data.materials) else 'f'
        self.arms=[trace(o,z,sl,src,side,key) for side in 'RL']
        self.scale=float(o['Height m'])/1.78
        self.hand=key
    def record(self,idx,dg):
        co=coordinates(self.o.evaluated_get(dg).data.vertices)
        for j,(coat,kind,indices,mat) in enumerate(self.arms):
            self.rows[idx,j]=mat@co[indices]
    def output(self):
        for j,(coat,kind,_,_) in enumerate(self.arms):
            p=self.rows[:,j].astype(float)*1000./self.scale
            assert np.isfinite(p).all()
            stats=measures(p)
            def extrema(v,mode):
                i=mode(v)
                return [round(float(v[i]),4),1+self.ts[i]/self.d]
            mx={k:extrema(v,np.argmax) for k,v in stats.items()}
            mn={k:extrema(v,np.argmin) for k,v in stats.items() if k.endswith('_length') or k=='elbow_degrees'}
            yield dict(name=self.o.name,side='RL'[j],role=self.o['Role'],cut=coat,style=kind,
                       samples=len(p),rig=bool(self.o.get('Rig')),sex=self.hand,maximum=mx,minimum=mn)
def main():
    import bpy
    start=time.perf_counter()
    s=bpy.context.scene
    args=sys.argv[sys.argv.index('--')+1:]
    def option(q,default):return next((a.split('=',1)[1] for a in args if a.startswith(q+'=')),default)
    div=int(option('div',1))
    step=int(option('step',1))
    out=option('out','elbows')
    assert 1<=div<=8 and step>=1 and Path(out).name==out
    ids={int(v) for v in args if v.isnumeric()}
    group,total=map(int,option('group','1:1').split(':'))
    assert 1<=group<=total
    def include(n):
        if n.startswith('Live '):return ('band' in args or not ids) and group==1
        if 'live' in args:return False
        if not n.startswith('Fan ') or not n.split()[1].isnumeric():return False
        k=int(n.split()[1])
        return (k in ids if ids else True) and (k-6)%total==group-1
    path=(ROOT/'work'/option('scene','Performance Master.blend')).resolve()
    assert path.is_file() and path.is_relative_to(ROOT/'work')
    with bpy.data.libraries.load(str(path),link=False) as (src,got):
        got.objects=[n for n in src.objects if include(n) or n.startswith(('Phrasing  /  ','Band | hat pedal','Band | kick pedal','Band | drumstick','Band | wireless handheld'))]
    def link(p):
        while p:
            if p.name not in s.objects:s.collection.objects.link(p)
            p=p.parent
    actors=[]
    for o in got.objects:
        link(o)
        if o.get('Performance seed') is None:continue
        hook=o.modifiers.get('Fitted to head')
        if hook:link(hook.object)
        for label in ('Finish / soften locks','Finish / playing hands'):
            m=o.modifiers.get(label)
            if m:m.show_viewport=False
        actors.append(o)
    def say(*q):print(round(time.perf_counter()-start,1),*q,flush=True)
    say('Loaded',len(actors))
    if 'new' in args:
        import hinge
        for o in actors:hinge.refine(o)
    cast=[Lines(o,div,step) for o in actors]
    N=max(m.end for m in cast)
    say('Measuring',N)
    for ix,k in enumerate(range(0,N,step)):
        s.frame_set(1+k//div,subframe=(k%div)/div)
        dg=bpy.context.evaluated_depsgraph_get()
        for m in cast:
            if k<m.end:m.record(ix,dg)
        if ix%50==0:say('Frame',1+k/div)
    report=[r for m in cast for r in m.output()]
    assert len(report)==2*len(actors)
    if not ids and total==1:
        expected=10 if 'live' in args else 2242
        assert len(report)==expected,(len(report),expected)
    info={'subdivisions':div,'step':step,'arms':len(report),'samples':sum(x['samples'] for x in report),
          'limits':'Surface estimates in mm scaled to height 1.78 m. These are centre lines of sleeves and skin, not bone locations. The playing hands and strand finishing nodes are disabled. The wrist marks the end of the forearm. The straight part of each segment stops before the curvature at the elbow. Sleeveless upper measurements start on the exposed arm past the binding. The angle at the elbow measures the change in direction from upper arm to forearm.','data':report}
    (ROOT/'work'/(out+'.json')).write_text(json.dumps(info,ensure_ascii=False),encoding='utf8')
    for k in ('upper_mm','forearm_mm','cuff_degrees'):
        v=sorted(((r['maximum'][k],r['name'],r['side']) for r in report),reverse=True)
        say(k,v[:3])
    say('Measured',len(report),info['samples'])
if __name__=='__main__':main()
