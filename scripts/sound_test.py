"""Inspect keyboard, handheld microphone and drumsticks in the final
animation. Use this in a fresh Blender process. Import only the specified
players and scenery. No changes are made to the .blend file on disk.
"""
from pathlib import Path
import json,sys,time,math,bpy
import numpy as np
from mathutils.bvhtree import BVHTree
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'scripts'))
from suede import tag
arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
source=base/'work'/(arg[0] if arg else 'Performance Master.blend')
s=bpy.context.scene
roles={'vocal':192,'drums':96,'keys':48}
prefix={'vocal':('Live • Vocal','Band | wireless handheld'),
        'drums':('Live • Drums','Band | drum','Band  /  Lathed cymbal','Band | hat pedal','Band | kick pedal'),
        'keys':('Live • Keys','Band | piano','Band  /  Stage piano','Band | performance keybed')}
which=[arg[1]] if len(arg)>1 and arg[1] in roles else list(roles)
step=int(next((t[4:] for t in arg if t.startswith('div=')),1))
assert 1<=step<=24
src=tuple(p for name in which for p in prefix[name])
with bpy.data.libraries.load(str(source),link=False) as (a,b):
    b.objects=[name for name in a.objects if name.startswith(src)]
for artist in b.objects:
    o=artist
    while o:
        if o.name not in s.objects:s.collection.objects.link(o)
        o=o.parent
s.frame_set(2689)
players={o['Role']:o for o in b.objects if o.get('Role') in which}
assert len(players)==len(which)
def coords(e):
    p=np.empty((len(e.data.vertices),3),'f')
    e.data.vertices.foreach_get('co',p.ravel())
    M=np.asarray(e.matrix_world)
    return (p@M[:3,:3].T+M[:3,3])*1000
def faces(e):
    tr=np.empty((len(e.data.loop_triangles),3),'i')
    e.data.loop_triangles.foreach_get('vertices',tr.ravel())
    return tr
def tree(v,t):
    return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
def normals(m):
    return m[:3,:3].T/np.linalg.norm(m[:3,:3].T,axis=1)[:,None]
def combine(objs,dg):
    parts=[];tris=[];k=0
    for o in objs:
        e=o.evaluated_get(dg)
        v=coords(e);parts.append(v)
        tris.append(faces(e)+k);k+=len(v)
    v=np.vstack(parts);tr=np.vstack(tris)
    return v,tr,tree(v,tr)

def view(o,dg):
    return o.evaluated_get(dg)

def min_gap(keybed,hand):
    near=hand[hand[:,2]<hand[:,2].min()+3.9]
    return min(keybed.find_nearest(p)[3] for p in near)

def test_frame(f):
    s.frame_set(int(f),subframe=f%1.)
    return bpy.context.evaluated_depsgraph_get()

class Hands:
    def __init__(self,ob,start):
        self.ob=ob
        self.orig=view(ob,start)
        self.flag=flag=tag(self.orig.data)
        self.f=faces(self.orig)
        self.id={};self.tri={}
        for key,sel in [('L',flag>1.45),('R',flag< -1.45),('Free',flag> -1.45)]:
            ids=np.flatnonzero(sel)
            lookup=np.full(len(flag),-1,'i')
            lookup[ids]=np.arange(len(ids))
            f=lookup[self.f]
            self.id[key]=ids;self.tri[key]=f[(f>=0).all(axis=1)]
        print(ob.name,len(flag),'vertices',flush=True)
    def sample(self,dg):
        q=view(self.ob,dg)
        assert len(q.data.vertices)==len(self.flag)
        self.p=coords(q)
    def body(self,k):
        return self.p[self.id[k]],self.tri[k]
    def grip(self,stick,dg,k,voice=False):
        rod=view(stick,dg)
        v=coords(rod);fc=faces(rod);pole=tree(v,fc)
        pos=np.array(rod.matrix_world)
        x=pos[:3,3]*1000.;d=pos[:3,2]
        hands,poly=self.body(k)
        hand=tree(hands,poly)
        u=(hands-x)@pos[:3,:3]
        r=np.hypot(u[:,0],u[:,1]);z=u[:,2]
        if voice:
            width=.842*(15.+6.5*(z+131.)/196.)
            width=np.maximum(width,np.where((z>=-33.)&(z<=-10.),20.6*.842,0.))
        else:
            width=.915*(8.3-1.1*(z+115.)/333.)
            width=np.maximum(width,np.where(((z>=-69.)&(z<=-65.))|((z>=-60.)&(z<=-56.)),8.5*.915,0.))
        result={'grip_contact':len(hand.overlap(pole))>0,'grip_max_mm':float(np.max(width-r))}
        if voice:
            # Check both the basket and the full stem against the rest of
            # the singer, including hair, face, other hand, sleeves and cuffs.
            rest,tri=self.body('Free')
            keep=((rest>=v.min(0)-95.)&(rest<=v.max(0)+95.)).all(1)
            near=tri[keep[tri].any(1)]
            idx,local=np.unique(near.ravel(),return_inverse=True)
            skin=tree(rest[idx],local.reshape(-1,3))
            result['body_crossings']=len(skin.overlap(pole))
            ctr=x+float(stick['Capsule height'])*1000.*d
            grille=v[(v-x)@d>=65.]
            radius=float(np.linalg.norm(grille-ctr,axis=1).max())
            result['basket_clearance_bound_mm']=skin.find_nearest(ctr)[3]-radius
        return result,v[(v-x)@d>276.]
class Wrist:
    """Check the microphone hand where the palm bends over the ulna.
    Carry the rest coordinate through the detailed hand modifiers.
    """
    def __init__(self,o):
        a=np.full(len(o.data.vertices),-1000.,'f')
        ids=np.flatnonzero(tag(o.data)<-.5)
        with np.load(base/'assets/portraits/knuckles.npz') as k:
            a[ids]=k['frest'][:,2]*1000.
        self.track='Measure | Neutral wrist'
        signal=o.data.attributes.new(name=self.track,type='FLOAT',domain='POINT')
        signal.data.foreach_set('value',a)
        o.data.update()

    def bind(self,body):
        v=np.zeros(len(body.flag),'f')
        body.orig.data.attributes[self.track].data.foreach_get('value',v)
        t=body.f
        self.part=t[(v[t].min(1)>-58.)&(v[t].max(1)<44.)]
        assert len(self.part)>1200
        self.ids,idx=np.unique(self.part.ravel(),return_inverse=True)
        self.map=idx.reshape(-1,3)
        self.section=np.flatnonzero(np.abs(v+4.)<3.5)
        assert len(self.section)>16

    def measure(self,p):
        t=self.map
        q=p[self.ids]
        b=tree(q,t)
        hit=sum(1 for i,j in b.overlap(b) if j>i and set(t[i]).isdisjoint(t[j]))
        a,c,d=q[t].transpose(1,0,2)
        area=.5*np.min(np.linalg.norm(np.cross(c-a,d-a),axis=1))
        h=p[self.section]
        _,_,basis=np.linalg.svd(h-h.mean(0),full_matrices=False)
        diam=np.ptp(h@basis.T,axis=0)
        return dict(skin_crossings=hit,wrist_area=float(area),span=sorted(diam.tolist(),reverse=True)[:2])

class StickFit:
    """Carry neutral coordinates through hand subdivision in this session only."""
    def __init__(self,ob):
        me=ob.data
        rest=np.zeros((len(me.vertices),3),'f')
        pads=np.zeros((len(rest),3),'f')
        t=tag(me)
        with np.load(base/'assets/portraits/knuckles.npz') as lib:
            x=lib['mrest']*1000.
            w=lib['mbind'][:,:60].reshape(-1,5,3,4)[:,:,:,2:].sum((2,3))
        for sign in (-1.,1.):
            rest[t*sign>.5]=x
            pads[t*sign>1.45,:2]=w[:,:2]
            pads[t*sign>1.45,2]=w.sum(1)
        for k,v in [('Chart',rest),('Fulcrum',pads)]:
            a=me.attributes.new('Check '+k,'FLOAT_VECTOR','POINT')
            a.data.foreach_set('vector',v.ravel())
    def bind(self,person):
        t=person.flag
        v=person.orig.data
        self.sides={}
        x=np.empty((len(t),3),'f')
        w=x.copy()
        v.attributes['Check Chart'].data.foreach_get('vector',x.ravel())
        v.attributes['Check Fulcrum'].data.foreach_get('vector',w.ravel())
        for name,sign in [('L',1.),('R',-1.)]:
            ix=np.flatnonzero(t*sign>.5)
            m=np.full(len(t),-1,'i')
            m[ix]=np.arange(len(ix))
            fc=m[person.f]
            tri=fc[(fc>=0).all(1)]
            z=x[ix,2]
            def fit(lo,hi,palm=False):
                keep=(z>lo)&(z<hi)
                if palm:keep&=w[ix,2]<.01
                return keep,np.linalg.pinv(np.column_stack((x[ix][keep],np.ones(keep.sum()))))
            self.sides[name]=ix,tri,fit(-145.,-45.),fit(27.,62.,True),w[ix,:2]
    def measure(self,person,stick,k,dg):
        ix,tri,fore,palm,w=self.sides[k]
        p=person.p[ix]
        mesh=tree(p,tri)
        pairs=np.array([(i,j)for i,j in mesh.overlap(mesh) if i<j]).reshape(-1,2)
        shared=(tri[pairs[:,0],:,None]==tri[pairs[:,1],None,:]).any(axis=(1,2)) if len(pairs) else np.ones(0,bool)
        def direction(fit):
            a=(fit[1]@p[fit[0]])[2]
            return a/np.linalg.norm(a)
        bend=float(np.degrees(np.arccos(np.clip(direction(fore)@direction(palm),-1.,1.))))
        rod=view(stick,dg)
        coll=mesh.overlap(tree(coords(rod),faces(rod)))
        parts=w[tri[[i for i,j in coll]]].reshape(-1,2)
        pads=(np.max(parts,axis=0)>.24).astype(int).tolist() if len(parts) else [0,0]
        return dict(bend=bend,skin_pairs=int(sum(~shared)),contacts=pads)

def audit(role):
    start=time.perf_counter()
    if role=='vocal':wrist=Wrist(players[role])
    rod_test=role=='drums' and 'rebound' in arg
    if rod_test:wood=StickFit(players[role])
    person=Hands(players[role],test_frame(2689))
    if rod_test:wood.bind(person)
    if role=='vocal':wrist.bind(person)
    info={'poses':roles[role]*step,'period':roles[role],'steps_per_frame':step}
    rows=[]
    if role=='keys':
        action=[o for o in s.objects if o.name.startswith(prefix['keys'][1:])]
        assert sum(bool(o.get('Key action')) for o in action)==24
    if role=='drums':
        dr=s.objects['Band | drum shells, cymbals and stands']
        hat=s.objects['Band  /  Lathed cymbal 0']
        kit=combine([dr],bpy.context.evaluated_depsgraph_get())[2]
    for frame in range(info['poses']):
        f=2689+frame/step
        dg=test_frame(f)
        person.sample(dg)
        if role=='vocal':
            r,tip=person.grip(s.objects['Band | wireless handheld'],dg,'R',True)
            r.update(wrist.measure(person.p))
            rows.append(r)
        if role=='keys':
            surface=combine(action,dg)[2]
            data={}
            for j,k in enumerate(['R','L']):
                v,t=person.body(k)
                data[k+'_crossings']=len(tree(v,t).overlap(surface))
                if (f-2689.)%12.==j*6:
                    data['strike_clearance_mm']=min_gap(surface,v)
            rows.append(data)
        if role=='drums':
            for tip_name,k,period,beat in [('snare','R',24,12),('hi-hat','L',6,0)]:
                stats,tip=person.grip(s.objects['Band | drumstick '+tip_name],dg,k)
                stats['surface']=tip_name
                if rod_test:stats.update(wood.measure(person,s.objects['Band | drumstick '+tip_name],k,dg))
                if (f-2689.)%period==beat:
                    head=kit if k=='R' else combine([hat],dg)[2]
                    stats['tip_clearance_mm']=min(head.find_nearest(x)[3] for x in tip)
                rows.append(stats)
        if frame%(24*step)==0:print(role,f,round(time.perf_counter()-start,2),flush=True)
    if role=='keys':
        hits=sum(t['R_crossings']+t['L_crossings'] for t in rows)
        strikes=[t['strike_clearance_mm'] for t in rows if 'strike_clearance_mm' in t]
        info.update(intersections=hits,strikes=len(strikes),max_strike_gap_mm=max(strikes))
    if role=='vocal':
        spans=np.asarray([r['span'] for r in rows])
        info['wrist']={'triangles':len(wrist.map),'crossings':sum(r['skin_crossings'] for r in rows),
           'min_triangle_mm2':min(r['wrist_area'] for r in rows),
           'min_principal_spans_mm':spans.min(0).tolist(),'max_principal_spans_mm':spans.max(0).tolist()}
        info.update(body_crossings=sum(r['body_crossings'] for r in rows),
                    min_clearance_bound_mm=min(r['basket_clearance_bound_mm'] for r in rows))
    if role=='drums':
        for name in ('hi-hat','snare'):
            strikes=[r['tip_clearance_mm'] for r in rows if 'tip_clearance_mm' in r and r['surface']==name]
            info[name]={'hits':len(strikes),'max_tip_gap_mm':max(strikes)}
            if rod_test:
                poses=[r for r in rows if r['surface']==name]
                pads=np.array([r['contacts']for r in poses])
                info[name].update(arm_crossings=sum(r['skin_pairs']for r in poses),
                                  max_bend_degrees=round(max(r['bend']for r in poses),2),
                                  thumb_contact=int(pads[:,0].sum()),index_contact=int(pads[:,1].sum()))
    if role!='keys':
        info.update(grip_poses=len(rows),grips_in_contact=sum(r['grip_contact'] for r in rows),
             peak_grip_compression_mm=max(q['grip_max_mm'] for q in rows))
    print(role,info,flush=True)
    return info

report={r:audit(r) for r in which}
dest=base/'work'/next((x[6:] for x in arg if x.startswith('label=')),'soundcheck.json')
dest.write_text(json.dumps(report,indent=2),encoding='utf-8')
for role,x in report.items():
    if role=='keys':
        assert x['intersections']==0 and x['strikes']==8 and x['max_strike_gap_mm']<.8
    if role=='vocal':
        assert x['wrist']['crossings']==0 and x['wrist']['min_triangle_mm2']>.05
        assert x['body_crossings']==0 and x['min_clearance_bound_mm']>1.
    if role=='drums':
        for surface in ('snare','hi-hat'):assert x[surface]['max_tip_gap_mm']<2.
        if 'rebound' in arg:
            for name in ('snare','hi-hat'):
                assert x[name]['arm_crossings']==0 and x[name]['max_bend_degrees']<35.
    if role!='keys':
        assert x['peak_grip_compression_mm']<1.2
        assert x['grips_in_contact']==x['grip_poses']
print('Verified',sum(r['poses'] for r in report.values()),'performed poses')
