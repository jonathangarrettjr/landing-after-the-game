"""Compare timed projection bounds, then emit the exact times that still
require surface testing. Whole-frame comparisons use periodicity on the
stationary spectators only. Moving routes use Blender's actual frame index.
"""
import numpy as np,json,math,time
from pathlib import Path
base=Path(__file__).resolve().parents[1]/'work'
start=time.perf_counter()
def say(*a):print(round(time.perf_counter()-start,2),*a,flush=True)
class Series:
    def __init__(self,n,meta,v,walker):
        self.n=n
        role,p,self.a,self.b=meta
        self.role=role
        self.walker=walker
        self.period=None if walker else int(p)
        self.c=np.asarray(v,dtype='f')
        self.m=self.c.max(0)
        self.h=self.m.max(0)
def load(tag,walker):
    with np.load(base/(tag+'.npz')) as d:
        v={int(n):Series(int(n),vals,d['f'+n],walker) for n,vals in json.loads(str(d['labels'])).items()}
        ax=d['axis']
    return v,ax
def search():
    data,ax=load('crowd-floor',False)
    stationary=len(data)
    dyn,dx=load('crowd-routes',True)
    assert np.array_equal(dx,ax) and not set(data).intersection(dyn)
    moving=len(dyn)
    data.update(dyn)
    say('Sizes',len(data),stationary,moving)
    actors=list(data.values())
    active=actors
    high=np.stack([v.h for v in actors])[:,::-1,:]
    assert len(active)==1116 and stationary==1064 and moving==52
    margin=.001
    left=[]
    number=0;possible=0;totals=0;records=[]
    for a in active:
        keep=((a.h+high).min((1,2))>=-margin)
        for ib in np.flatnonzero(keep):
            b=actors[ib]
            if b.n<=a.n:continue
            # Refine whole-body bounds using separate volumes around each arm,
            # each hand, the head and the rest of the body.
            number+=1
            g=a.m[:,None,:,:]+b.m[None,:,::-1,:]
            z=g.min((-1,-2))
            if z.max() < -margin:continue
            possible+=1
            activeparts=np.where(z>=-margin)
            if a.walker or b.walker:
                seq=[w for w in (a,b) if w.walker]
                times=np.arange(max(w.a for w in seq)-1,min(w.b for w in seq))
                if not len(times):continue
            else:times=np.arange(min(3072,math.lcm(a.period,b.period)))
            ia=(times-a.a+1) if a.walker else times%a.period
            ix=(times-b.a+1) if b.walker else times%b.period
            valid=np.zeros(len(times),bool)
            for u,v in zip(*activeparts):
                k=np.flatnonzero(~valid)
                if not len(k):break
                f=a.c[ia[k],u]+b.c[ix[k],v,::-1,:]
                valid[k[f.min((1,2))>=-margin]]=True
            selected=(times[valid]+1).tolist()
            if selected:
                left.append([a.n,b.n,selected,0])
                totals+=len(selected)
                records.append([len(selected),a.n,a.role,b.n,b.role,selected[:2]])
    say('Whole-body candidates',number,'part bounds',possible,'pairs with times',len(left),'poses',totals)
    say('Most',*sorted(records,reverse=True)[:8])
    print('walker pairs',sum(r[4]=='transit' for r in records))
    obj={'stationary':stationary,'moving':moving,'primary':len(active),'considered':len(active)*(len(data)-len(active))+len(active)*(len(active)-1)//2,
         'broad':number,'parts':possible,'narrow':len(left),'planned':totals,'candidates':left}
    (base/'crowd-pairs.json').write_text(json.dumps(obj))
if __name__=='__main__':search()
