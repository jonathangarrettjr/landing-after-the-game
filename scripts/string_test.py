"""Test the guitar and bass in a freshly loaded copy of the band.
In Blender background mode use -P scripts/string_test.py -- scene=FILE div=4
where FILE is absolute or relative to work. Quarter-frame checks include
fractional poses for motion blur, down to the actual wire surfaces. Units mm.
The hair-only subdivision is disabled for this test.
"""
from pathlib import Path
import bpy,sys,math,numpy as np,json
from mathutils import Vector,Matrix
studio=Path(__file__).resolve().parents[1]
work=studio/'work'
sys.path.insert(0,str(studio/'scripts'))
from string_links import binding
from fingerboard import instrument
import suede
args=sys.argv[sys.argv.index('--')+1:]

def option(name,default=None):
    return next((q[len(name)+1:] for q in args if q.startswith(name+'=')),default)
src=work/option('scene','Performance Master.blend')
folder=work/'string-tests'
folder.mkdir(exist_ok=True,parents=True)

def setframe(pos):
    scene.frame_set(math.floor(pos),subframe=float(pos%1))
    return bpy.context.evaluated_depsgraph_get()

def coords(o):
    v=np.empty((len(o.data.vertices),3),'f')
    o.data.vertices.foreach_get("co",v.ravel())
    m=np.array(o.matrix_world)
    return v@m[:3,:3].T+m[:3,3]

def norm(x):return x/np.maximum(1.e-9,np.linalg.norm(x,axis=-1,keepdims=True))

def angle(a,b):return float(np.degrees(np.arccos(np.clip(norm(a)@norm(b),-1.,1.))))
scene=bpy.context.scene
for o in list(scene.objects):scene.collection.objects.unlink(o) if o.name in scene.collection.objects else bpy.data.objects.remove(o,do_unlink=True)
roles=option('who','guitar,bass').split(',')
with bpy.data.libraries.load(str(src),link=False) as (data,got):
    got.objects=[name for name in data.objects if (name.startswith('Live • ') or (name.startswith('Phrasing  /  ')) or name.startswith('Band  /  '))and any(r in name.lower()for r in roles)]
for o in got.objects:
    p=o
    while p:
        if p.name not in scene.objects:scene.collection.objects.link(p)
        p=p.parent
artists={o['Role']:o for o in got.objects if o.get('Role') in roles}
assert set(artists)==set(roles)
from fretwork import template,paths,gauge,timeline,mechanics,GUITAR,BASS
from mathutils.bvhtree import BVHTree
import time

def rigattr(o,k,vals):
    me=o.data
    if vals.ndim==2:
        attr=me.attributes.new(k,'FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',vals.astype('f').ravel())
    else:
        attr=me.attributes.new(k,'FLOAT','POINT')
        attr.data.foreach_set('value',vals.astype('f'))

def fetch(me,k,vec=1):
    p=np.zeros((len(me.vertices),vec),'f')
    me.attributes[k].data.foreach_get('vector' if vec==3 else 'value',p.ravel())
    return p if vec==3 else p[:,0]

def tris(me):
    data=np.empty((len(me.loop_triangles),3),'i')
    me.loop_triangles.foreach_get('vertices',data.ravel())
    return data

def matching(q,mask):
    a=np.flatnonzero(mask)
    x=np.full(len(mask),-1,'i')
    x[a]=np.arange(len(a))
    a1=x[q]
    return a,a1[np.all(a1>=0,axis=1)]

def bvh(v,t):return BVHTree.FromPolygons(v.tolist(),t,all_triangles=True)

def divisions(p,tri,tree):
    a=tree.overlap(tree)
    if not a:return np.empty((0,2),'i')
    k=np.array(a)
    k=k[k[:,0]<k[:,1]]
    m=(tri[k[:,0],:,None]==tri[k[:,1],None,:]).any(axis=(1,2))
    return k[~m]

def tailor_tags(o):
    from sidefit import section,regions
    me=o.data
    mask=np.zeros(len(me.vertices))
    z=regions(o)
    body,sleeves=section(me,z=='Coat')
    for j,side in enumerate('RL'):
        sleeve=sleeves[j]
        sn=2*j-1
        mask[sleeve]=sn*(1.+np.arange(len(sleeve)))[:,None]
        hardware=np.flatnonzero(z=='Arm.'+side)[:-372]
        mask[hardware]=31*sn
    mask[body]=40.
    rigattr(o,'Seam check',mask)

def sleeve(o,side,role):
    sn=1. if side=='L' else -1.
    v=fetch(o.data,'Seam check')*sn
    inds,fac=matching(tris(o.data),(v>.5)&(v<28.))
    studs=[]
    if role=='guitar':
        beads=np.flatnonzero(np.abs(v-31.)<.1)
        assert len(beads)==102
        faces=tris(o.data)
        for bead in beads.reshape(3,34):
            subset=faces[np.isin(faces,bead).all(1)]
            loc=np.searchsorted(bead,subset)
            assert len(subset)==64
            studs.append((bead,loc.tolist()))
    return inds,fac,fac.tolist(),v[inds],studs

def fitted(p,prox,skin,cloth):
    ids,fac,faces,rings,studs=cloth
    ps=p[ids]
    bt=bvh(ps,faces)
    hits=divisions(ps,fac,bt)
    def label(pos):
        if not len(pos):return []
        idx=np.unique(fac[np.asarray(pos).ravel()])
        return [int(len(pos)),int(round(min(rings[idx]))),int(round(max(rings[idx]))),ps[idx].mean(0).round(1).tolist()]
    self_cloth=label(hits)
    arm=label([a for a,b in bt.overlap(skin)])
    intr=label([a for surface in prox[1:3]for a,b in bt.overlap(surface[1])])
    loose=[]
    for j,(bead,polys) in enumerate(studs):
        trim=bvh(p[bead],polys)
        if not trim.overlap(bt) or trim.overlap(skin):loose.append(j+1)
    return dict(cut=self_cloth,cuff=arm,tailoring=intr,loose=loose)

def attributes(o,role):
    tailor_tags(o)
    key='m' if role=='guitar' else 'f'
    rest,w=template(key)
    T=suede.tag(o.data)
    ref=np.zeros((len(T),3))
    fingers=np.zeros((len(T),5));tip=fingers.copy()
    for sign in [1.,-1.]:
        ref[T*sign>.5]=rest
        fingers[T*sign>1.45]=w.sum(2)
        tip[T*sign>1.45]=w[:,:,2]
    rigattr(o,'Study origin',ref)
    for j in range(5):
        rigattr(o,'Part'+str(j),fingers[:,j])
        rigattr(o,'Pad'+str(j),tip[:,j])

def style(ob,role,side):
    me=ob.data
    t=suede.tag(me)
    inds,fc=matching(tris(me),t*(1 if side=='L' else -1)>.5)
    xyz=fetch(me,'Study origin',3)[inds].astype(float)
    finger=np.stack([fetch(me,'Part'+str(j))[inds] for j in range(5)],1)
    pads=np.stack([fetch(me,'Pad'+str(j))[inds] for j in range(5)],1)
    x,y,z=xyz.T
    shaft=(z<62)&(z>27)&(finger.sum(1)<.01)
    palm=np.linalg.pinv(np.column_stack((xyz[shaft],np.ones(shaft.sum()))))
    cuff=(z<=-26.)&(z>-80.)
    center=np.linalg.pinv(np.column_stack((xyz[cuff],np.ones(cuff.sum()))))
    point=(z>-9.)&(z<9.)
    return inds,fc,fc.tolist(),xyz,pads,finger,shaft,palm,point,cuff,center,sleeve(ob,side,role)

def width(q):
    x=q-q.mean(0)
    _,s,axes=np.linalg.svd(x,full_matrices=False)
    return np.ptp(x@axes.T,axis=0).round(3).tolist()

def stats(a,p,v,f,r,k,base,prox):
    inds,fc,polys,Q,pads,digits,shaft,palm,point,cuff,center,cloth=a
    x,y,z=Q.T
    pt=p[inds]
    tree=bvh(pt,polys)
    hits=divisions(pt,fc,tree)
    def classify(h):
        indices=fc[h].ravel()
        m=z[indices].max()
        return 'elbow' if m<-149 else 'forearm' if m<-16 else 'carpus' if m<25 else 'thumb' if digits[indices,0].max()>.2 else 'fingers'
    groups={}
    for h0 in hits:
        label=classify(h0);groups[label]=groups.get(label,0)+1
    T=palm@pt[shaft]
    B=center@pt[cuff]
    fa=pt[point].mean(0)-v
    ang=angle(fa,T[2])
    locs=[]
    if len(hits):
        m=fc[hits.ravel()].ravel()
        samples=np.unique(m)
        locs=[Q[samples].min(0).round(2).tolist(),Q[samples].max(0).round(2).tolist(),pt[samples].mean(0).round(2).tolist()]
    g=r=='guitar'
    u,d,t=pt.T
    L=754. if g else 897.
    info=dict(f=f,angle=round(ang,2),axis=round(angle(B[2],T[2]),2),turn=round(angle(fa,pt[shaft].mean(0)-pt[point].mean(0)),2),wrist=pt[point].mean(0).round(2).tolist(),width=width(pt[point]),groups=groups,self_count=len(hits),self_bounds=locs)
    if k=='L':
        # Profile of the real taper, back, and strings.
        span=28.-7.*(u-135.)/(L-135.)
        proxy=np.minimum.reduce([span-abs(d),t+9.,26.-t,u-135.,L-u])
        i=int(np.argmax(proxy))
        thumb=np.flatnonzero((pads[:,0]>.44)&(abs(d)<span))
        tip=thumb[np.argmax(t[thumb])] if len(thumb) else int(np.argmax(pads[:,0]))
        info.update(neck_depth=round(float(proxy[i]),3),where=pt[i].round(2).tolist(),thumbgap=round(float(-9.-t[tip]),3),thumb=pt[tip].round(2).tolist())
    middles=[pt[pads[:,j]>.52].mean(0) for j in range(5)]
    info.update(knuckles=np.round(middles,3).tolist(),elbow=v.round(3).tolist())
    info.update(fitted(p,prox,tree,cloth))
    info.update(physical(p,prox,pt,fc,tree,pads,digits,f,r,k))
    return info

def wires(role,f,side,pts,tree,tri,weights,precise=True,positions=None):
    if positions is None:positions=paths(role,f)
    # Use the centre line, accounting for the outer radius of each winding.
    relevant=pts[(pts[:,2]>23.)&(pts[:,2]<48.)&(np.abs(pts[:,1])<34.)]
    u0,u1=(relevant[:,0].min()-3.,relevant[:,0].max()+3.) if len(relevant) else (0.,1.)
    u0=max(u0,170. if side=='L' else -80.)
    u1=min(u1,910. if side=='L' else 125.)
    (s,i,j,u,v),power,bend=mechanics(role,f)
    ans=[]
    g=role=='guitar'
    q0=np.arange(u0,u1,.86 if precise else 1.92)
    for a,route in enumerate(positions):
        def lookup(us):
            return np.stack([us,np.interp(us,route[:,0],route[:,1]),np.interp(us,route[:,0],route[:,2])],1)
        sr=gauge(role,a)
        near=sr+8.8;ident=0;pt=[0.,0.,0.];probe=[0.,0.,0.]
        def attempt(p):
            nonlocal near,ident,pt,probe
            for z in p.tolist():
                hit,n,k,d=tree.find_nearest(z,near)
                if k is None:continue
                if d<near:
                    near=d;pt=np.array(hit);probe=z
                    val=weights[tri[k]].sum(0)
                    ident=int(np.argmax(val)) if val.max()>.4 else -1
        attempt(lookup(q0))
        if near<sr+3.:
            attempt(lookup(probe[0]+np.arange(-1.94,1.95,.085)))
        ans.append([round(near-sr,4),ident,*np.round(pt,3).tolist(),round(probe[0],2)])
    return dict(which=[s,i,j],target=[round(u,3),round(v+bend,3)],depth=round(power,4),wire=ans)

def checked_pick(o):
    me=o.data
    idx=next(i for i,m in enumerate(me.materials) if m.name.startswith('Instruments | ivory plectrum'))
    tri=tris(me)
    mi=np.zeros(len(tri),'i')
    me.loop_triangles.foreach_get('material_index',mi)
    sel=tri[mi==idx]
    picked,local=np.unique(sel,return_inverse=True)
    assert len(picked)==6
    return picked,local.reshape(-1,3)

def check_pick(a,p,rig,points,tri,W,bt,side,f):
    ids,faces=rig
    box=p[ids]
    surfaces=bvh(box,faces.tolist())
    # Distances from vertices on each half of the closed grip.
    result=[]
    for j in [0,1]:
        ix=np.flatnonzero(W[:,j]>.61)
        group=points[ix]
        g=999.
        for q in group.tolist():
            v,n,k,d=surfaces.find_nearest(q,g)
            if v is not None:g=d
        result.append(round(g,3))
    face=box[:3].mean(0)-box[3:].mean(0)
    N=norm(face)
    # Signed distance to the two planes within the edges of the plectrum.
    core=box.mean(0)
    whole=box[:3]-face*.5
    D=np.stack((whole[1]-whole[0],whole[2]-whole[0]))
    uv=(points-whole[0])@np.linalg.pinv(D)
    on=(uv.min(1)>-.001)&(uv.sum(1)<1.001)
    z=(points-core)@N
    pen=[]
    for j in [0,1]:
        side0=1. if np.mean(z[W[:,j]>.91])>=0 else -1.
        pen.append(round(float(np.min((z*side0)[on&(W[:,j]>.61)])-np.linalg.norm(face)/2.),4))
    low=np.argsort(box[:,2])[:2]
    x=box[low].mean(0)
    y=side
    u,v,t=x
    curve=a[y]
    gap=np.hypot(np.interp(u,curve[:,0],curve[:,1])-v,np.interp(u,curve[:,0],curve[:,2])-t)-gauge("guitar",y)
    return dict(grip=result,plane=pen,blade_hits=len(surfaces.overlap(bt)),pick=round(float(gap),3),tip=x.round(2).tolist())

def physical(played,prox,skin,tri,tree,pads,weight,f,role,k):
    data=wires(role,timeline(f),k,skin,tree,tri,weight,precise=False,positions=prox[3])
    wire_tree,main,hardware,wire,pick,alignment=prox
    data['string_error']=round(alignment,6)
    data['wire_hits']=len(wire_tree.overlap(tree))
    mm={}
    for obj in [main,hardware]:
        label,surf=obj
        hits=tree.overlap(surf)
        if not hits:continue
        place=skin[tri[np.unique([x for x,y in hits])].ravel()]
        mm[label]=[len(hits),place.min(0).round(2).tolist(),place.max(0).round(2).tolist()]
    data.update(overlap=mm)
    if k=='R' and role=='bass':
        # Probe the actual pickup geometry under the pad.
        pts=skin[pads[:,0]>.45]
        min_gap=np.inf
        for pt in pts.tolist():
            nearest,normal,index,d=hardware[1].find_nearest(pt)
            if d<min_gap:
                min_gap=d;near=pt
        data.update(anchor=round(min_gap,3),anchor_point=np.round(near,2).tolist())
    if k=='R' and role=='guitar':
        data.update(check_pick(wire,played,pick,skin,tri,weight,tree,data['which'][0],f))
        blade=bvh(played[pick[0]],pick[1].tolist())
        data.update(blade_wire=len(blade.overlap(wire_tree)),blade_hardware=len(blade.overlap(main[1]))+len(blade.overlap(hardware[1])))
    return data

def parts(role,og):
    origin,A,L=instrument(role)
    group={}
    for o in got.objects:
        if o.name.startswith('Band  /  ') and role in o.name.lower():
            if o.get('Courses'):
                group['strings']=o
                continue
            p=(coords(o)-origin)@A.T*1000.
            tri=tris(o.data)
            name='hardware' if 'fine hardware' in o.name else 'body'
            group[name]=(name,bvh(p,tri.tolist()))
    return (group['body'],group['hardware'],group['strings'],checked_pick(og) if role=='guitar' else None)

def assembly(role,dg,f,parts):
    origin,A,L=instrument(role)
    m,h,s,pick=parts
    c=coords(s.evaluated_get(dg))
    n=s['Courses'];width=s['Section points']
    q=(c-origin)@A.T*1000.
    actual=q.reshape(n,width,-1,3).mean(2)
    x=timeline(f);fac=(f%1)
    err=np.abs(actual-((1-fac)*paths(role,x)+fac*paths(role,timeline(f+1)))).max()
    if err>.048:
        print('Wire error',role,f,err,'time',s.data.shape_keys.eval_time,flush=True)
    assert err<.12,(f,role,'string timing',err)
    wire_tree=bvh(q,tris(s.data).tolist())
    return wire_tree,m,h,actual,pick,float(err)

def continuous(rows,side,div):
    """Audit full pressure, releases and the cycle join independently of the attacks.

    Fractional samples inherit the left key's cue label. Only count them
    as full pressure if both integer samples use the same fully seated pad.
    A release or travel to the next note is checked by the contact tests.
    """
    if len(rows)!=672*div:return {}
    time=np.array([v['f'] for v in rows])
    if not np.allclose(time,np.arange(len(rows))/div+2401.,atol=.0001,rtol=0.):return {}
    report={}
    # These distances are local to the instrument. Include the return
    # from the last frame to the first in the editable loop.
    motion={}
    for tag in ('wrist','elbow','knuckles'):
        x=np.array([r[tag]for r in rows],float)
        def advance(v):
            step=np.linalg.norm(np.roll(v,-1,axis=0)-v,axis=-1)
            return step.max(axis=1) if step.ndim>1 else step
        step=advance(x[::div])
        micro=advance(x)
        motion[tag]=dict(largest_frame_step_mm=round(float(step.max()),4),
                         start_frame=int(2401+step.argmax()),
                         cycle_step_mm=round(float(step[-1]),4),
                         largest_substep_mm=round(float(micro.max()),4))
    report['motion']=motion
    if side=='L':
        pressure=[]
        misses=[]
        for i,r in enumerate(rows):
            if r['depth']<.9999:continue
            if i%div:
                after=rows[((i//div+1)*div)%len(rows)]
                if after['depth']<.9999 or after['which']!=r['which']:continue
            course,fret,finger=r['which']
            distance,digit=r['wire'][course][:2]
            pressure.append(distance)
            if digit!=finger:misses.append(r['f'])
        if pressure:
            report['full_pressure']=dict(samples=len(pressure),
                         signed_gap_mm=[min(pressure),max(pressure)],wrong_finger=misses)
    return report

def test():
    tick=time.time()
    for role,o in artists.items():
        binding(scene,role)
        attributes(o,role)
        for m in o.modifiers:
            if m.name=='Finish / soften locks':m.show_viewport=False
    configs={};static={}
    div=int(option('div','1'))
    step=int(option('step','1'))
    data={name:{side:[]for side in 'LR'}for name in artists}
    frames=option('positions','')
    for index in (list(map(float,frames.split(','))) if frames else np.arange(int(option('start','2401')),1+int(option('end','3072')),step/div)):
        f=float(index)
        dg=setframe(f)
        for r,o in artists.items():
            if 'testnotes' in args and f not in dict(GUITAR if r=='guitar' else BASS):continue
            og=o.evaluated_get(dg)
            origin,A,L=instrument(r)
            p=(coords(og)-origin)@A.T*1000.
            if r not in static:static[r]=parts(r,og)
            prox=assembly(r,dg,f,static[r])
            rig=o.parent.evaluated_get(dg)
            for side in 'LR':
                key=r+side
                if key not in configs:configs[key]=style(og,r,side)
                elbow=(np.array(rig.matrix_world@rig.pose.bones['Forearm.'+side].head)-origin)@A.T*1000.
                d=stats(configs[key],p,elbow,f,r,side,origin,prox)
                u,e,w=[np.array(rig.matrix_world@rig.pose.bones[tag+'.'+side].head) for tag in ('Upper arm','Forearm','Hand')]
                d.update(lengths=np.round([1000.*np.linalg.norm(u-e),1000.*np.linalg.norm(w-e)],4).tolist(),flex=round(angle(e-u,w-e),3))
                data[r][side].append(d)
        if (f-1.)%24==0.:print('Tested',f,round(time.time()-tick,1),flush=True)

    summary={}
    for name,player in data.items():
        events=dict(GUITAR if name=='guitar' else BASS)
        keys=list(events)
        for side,rows in player.items():
            if not rows:continue
            def span(values):
                return [round(float(fn(values)),5) for fn in (min,max)]
            out={}
            summary[name+' '+side]=out
            cues=[];diff=[];mistakes=[];locations=[]
            for row in rows:
                t=row['f']
                if t not in events:continue
                s,i,j=row['which']
                hit=row['wire'][s]
                expected=j if side=='L' else 1+keys.index(t)%2
                blade=side=='R' and name=='guitar'
                if not blade and hit[1]!=expected:mistakes.append(t)
                if side=='L':
                    locations.append(float(np.linalg.norm(np.array(hit[2:4])-row['target'])))
                gap=row['pick'] if blade else hit[0]
                cues.append([t,events[t],s+1,i,'pick' if blade else expected,round(gap,4)])
                diff.append(gap)
            if locations:out['max_fret_position_error_mm']=round(max(locations),4)
            out['samples']=len(rows)
            out['onsets']=len(cues)
            out['wrong_digit']=mistakes
            out['pad_or_pick_mm']=span(diff) if diff else []
            out['max_string_error_mm']=max(r['string_error'] for r in rows)
            out['arm_lengths_mm']=[span([r['lengths'][k]for r in rows]) for k in range(2)]
            out['wrist_angle_deg']=span([r['angle']for r in rows])
            out['elbow_deg']=span([r['flex']for r in rows])
            for key in ('anchor','thumbgap','neck_depth','turn'):
                if key in rows[0]:out[key]=span([r[key] for r in rows])
            if 'grip' in rows[0]:
                out['pick_grip_mm']=[span([r['grip'][k]for r in rows])for k in [0,1]]
            if name=='guitar':out['cuff_studs']=len(rows)*3
            checks=['loose','self_count','overlap','cut','cuff','tailoring','blade_hits','blade_hardware','blade_wire','wire_hits']
            out['contacts']={key:[row['f'] for row in rows if row.get(key)]for key in checks}
            out['notes']=cues
            out.update(continuous(rows,side,div))
            print(name,side,len(rows),'onsets',len(cues),'pad or pick',out['pad_or_pick_mm'],'wrong finger',mistakes,
                  'contacts',{k:len(v) for k,v in out['contacts'].items() if v},flush=True)
    label=option('label','strings')
    assert Path(label).name==label
    (folder/(label+'.json')).write_text(json.dumps(summary,indent=1),encoding='utf8')
    if 'detail' in args:
        (folder/(label+'_audit.json')).write_text(json.dumps(data),encoding='utf8')
    if 'require' in args:
        validate(summary,div)

def validate(summary,div):
    assert len(summary)==4
    for who,row in summary.items():
        role,side=who.split()
        assert row['samples']==672*div
        assert row['onsets']==(67 if role=='guitar' else 70) and not row['wrong_digit']
        assert max(map(abs,row['pad_or_pick_mm']))<.2,(who,row['pad_or_pick_mm'])
        if side=='L':assert row['max_fret_position_error_mm']<2.,who
        assert row['max_string_error_mm']<.12
        if side=='L':
            contact=row['full_pressure']
            assert contact['samples']>=row['onsets'] and not contact['wrong_finger']
            assert max(map(abs,contact['signed_gap_mm']))<.3,(who,contact)
        for region,stat in row['motion'].items():
            # 3 cm per frame is a regression threshold for this passage.
            assert stat['largest_frame_step_mm']<30.,(who,region,stat)
            assert stat['largest_substep_mm']*div<32.,(who,region,stat)
        assert row['wrist_angle_deg'][1]<40.
        for lo,hi in row['arm_lengths_mm']:assert hi-lo<1.,(who,lo,hi)
        if role=='guitar':assert row['cuff_studs']==row['samples']*3
        for key,frames in row['contacts'].items():assert not frames,(who,key,frames[:10])
        for k in ['thumbgap','anchor']:
            if k in row:assert 0<row[k][0]<=row[k][1]<.5,(who,k,row[k])
        if 'pick_grip_mm' in row:
            for lo,hi in row['pick_grip_mm']:assert 0<lo<=hi<.3
    print('Checked 137 onsets and',div*672,'samples of each hand.',flush=True)

if __name__=='__main__':test()
