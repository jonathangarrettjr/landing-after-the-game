"""Measure the width of each thigh in each distinct keyed pose.

Run in an empty Blender process from a source build. Restrict to one or
more fan numbers to run a faster check. Measures a geometric tendency.
It does not determine whether the silhouette reads well in an image.
"""
from pathlib import Path
import sys,bpy,numpy as np,json
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from leg_fit import cm,unit,dot,radii,length,index_leg
from drape import coordinates
from sidefit import regions
from joint_space import Dressing,garment_period
opts=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def arg(name,default):
    return next((v.split('=',1)[1] for v in opts if v.startswith(name+'=')),default)
src=base/'work'/arg('scene','Performance Master.blend')
dest=base/'work'/(arg('out','thighs')+'.json')
assert all(p.resolve().is_relative_to((base/'work').resolve()) for p in (src,dest))
select={int(v) for v in opts if v.isnumeric()}
def choose(name):
    if name.startswith('Live '):return not select or 0 in select
    return name.startswith('Fan ') and name.split()[1].isnumeric() and (not select or int(name.split()[1]) in select)
print('Leg measurements',src.name,flush=True)
with bpy.data.libraries.load(str(src),link=False) as (a,b):
    b.objects=[n for n in a.objects if choose(n)]
people=[o for o in b.objects if o and o.get('Performance seed')]
assert people and (select or len(people)==1121)
print('Cast',len(people),flush=True)
def leg_checks(d,p,s):
    main,c,k=index_leg(d,s)
    rad=radii(p[:,c]).mean(-1)
    test=rad[:,2:min(k+1,len(c))]
    swell=(test-np.minimum.accumulate(test,axis=1)).max(1)*1e3
    if d['cut']!='shorts':return np.column_stack([swell])
    n=c.shape[-1];I=c[-1,-1]+1+np.arange(n*3).reshape(-1,n)
    X=p[:,I];q=p[:,c[-1]]
    U=cm(q)[:,None]
    v=q-U
    edges=np.roll(v,-1,1)-v
    normal=unit(np.cross(v,edges).sum(1,keepdims=True))
    out=unit(np.cross(edges,normal))
    normal=np.where(dot(cm(q)-cm(p[:,c[-3]]),normal[:,0])[:,None]>0,normal,-normal)
    B=X[:,0]-U
    hidden=dot(v,normal)[...,0].min(1)-dot(B,normal)[...,0].max(1)
    side=(dot(v,out)[...,0]-(B@out.swapaxes(1,2)).max(1)).min(1)
    start=X[:,1]-U;run=X[:,2]-X[:,1]
    t=-dot(start,normal)/np.maximum(dot(run,normal),1e-7)
    span=start+run*np.clip(t,0.,1.)
    clearance=(dot(v,out)[...,0]-(span@out.swapaxes(1,2)).max(1)).min(1)
    return np.column_stack([swell,1e3*hidden,1e3*side,1e3*clearance,1e2*length(span).mean(1)/rad[:,-1]])

def capture(o):
    z=regions(o)
    left,right=[np.flatnonzero(z=='Leg.'+t) for t in 'LR']
    ix=np.r_[right,left]
    me=o.data
    keys=list(me.shape_keys.key_blocks) if me.shape_keys else []
    q=np.array([coordinates(block.data)[ix] for block in keys[:-1]] or [coordinates(me.vertices)[ix]])
    if o.get('Rig'):
        dressed=Dressing(o,ix)
        for k,pose in enumerate(q):
            at=1.+garment_period(o)*k/len(q)
            m=dressed.blend(dressed.skin(at))[dressed.map]
            pose[:]=np.einsum('nij,nj->ni',m[:,:3,:3],pose)+m[:,:3,3]
    data=dict(role=o['Role'],cut=o.get('Bottom cut','other'),detail=o['Detail'],
        rig=bool(o.get('Rig')),r=len(left),l=len(right))
    number=0 if o.name.startswith('Live ') else int(o.name.split()[1])
    return str(number)+data['role'],data,q.astype(float)/(o['Height m']/1.78)
def measure():
    values={}
    for j,o in enumerate(sorted(people,key=lambda o:o.name)):
        if not j%100:print('Checked',j,flush=True)
        key,data,p=capture(o)
        fit=data['cut'] in ('shorts','jeans') or data['role']=='drums'
        if 'require' in opts:assert bool(o.get('Thigh fit'))==fit,o.name
        kind=data['cut'] if data['cut'] in ('shorts','jeans') else ('drums' if fit else 'other')
        for s in 'RL':
            if fit:
                v=leg_checks(data,p,s)
            else:
                # Above the knee on a leg visible below a skirt
                rings,cloth,k=index_leg(data,s)
                r=radii(p[:,rings[:k+1]]).mean(-1)
                v=(r-np.minimum.accumulate(r,axis=1)).max(1)[:,None]*1000.
            values[key+s]=[kind,data['role'],v]
    result={}
    for k in ['shorts','jeans','drums','other']:
        sel=[(n,v) for n,(kind,role,v) in values.items() if kind==k]
        if not sel:continue
        v=np.vstack([vv for n,vv in sel])
        assert np.all(np.isfinite(v))
        row={'legs':len(sel),'total':len(v),'swell_mm':np.round(np.percentile(v[:,0],[0,50,95,99,100]),4).tolist(),
             'max_leg':max(sel,key=lambda t:t[1][:,0].max())[0]}
        for group in ('sit','dance','step','walk'):
            subset=[values[n][2] for n,vals in sel if values[n][1]==group]
            if subset:
                vv=np.vstack(subset)[:,0]
                row[group]=[len(subset),len(vv),round(float(vv.max()),4)]
        if k=='shorts':
            row.update(min_at_opening=np.min(v[:,1:4],axis=0).round(5).tolist(),diameter_pct=np.round(np.percentile(v[:,-1],[0,50,100]),3).tolist())
        result[k]=row
    return result

report=measure()
dest.write_text(json.dumps(report,indent=1),encoding='utf-8')
for k,r in report.items():print(k,r['legs'],r['total'],r['swell_mm'],r['max_leg'],flush=True)
if 'require' in opts and not select:
    assert sum(r['legs'] for r in report.values())==2242
    assert report['shorts']['swell_mm'][-1]<4.5 and min(report['shorts']['min_at_opening'])>4.5
    assert report['jeans']['swell_mm'][-1]<1. and report['drums']['swell_mm'][-1]<2.1
    assert report['other']['swell_mm'][-1]<4.
