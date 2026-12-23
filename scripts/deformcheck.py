"""Independent, evaluated-mesh check for one full period of every person.
Work from a saved Blender file, at integer output times. Track every vertex of
each skinned body, landmark distances, hair attachment, and loop closure. Report
outliers for inspection without hiding, resizing or modifying any mesh.
"""
import bpy,os,sys,json,time,math,numpy as np
from collections import Counter,defaultdict
from pathlib import Path
root=Path(__file__).resolve().parents[1]
arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
label=arg[0] if arg else 'deformation'
film=bpy.context.scene
tic=time.time()
sys.path.insert(0,str(root/'scripts'))
from earcheck import ears as pierced,measure as earring_seat
from crown_test import inspect_cap
from anklecheck import Socks
from eyeline import Alignment,tally
def points(block):
    v=np.empty((len(block),3),np.float32);block.foreach_get('co',v.ravel())
    return v
def group(ob,key):
    if key not in ob.vertex_groups:return np.array([],int)
    idx=ob.vertex_groups[key].index
    return np.fromiter((v.index for v in ob.data.vertices if any(g.group==idx for g in v.groups)),dtype=int)
def transform(p,m):return p@m[:3,:3].T+m[:3,3]
class Sample:
    def __init__(self,o):
        self.ob=o
        self.n=int(o.get('Fretwork cycle',o.get('Performance period',o['Gait period'])))
        self.liveHands=o.get('Hand contour');self.lookup=None
        self.a=None;self.b=None;self.s0=None;self.last=None
        self.head=next((q for q in o.children if q.get('Linked portrait')),None)
        self.title=o.name
        self.alignment=Alignment(o,self.head,group)
        self.face=0
        if self.head is None:
            self.face=int(group(o,'Select | Face')[0])
        self.ref=points(self.head.data.vertices) if self.head else None
        self.hair=group(o,'Select | Hair')
        self.role=o['Role']
        self.rig=bool(o.get('Rig'))
        self.ids=np.array([881,1664,1655,3805,1507,955,1111,3271],int)+self.face
        self.seam=0.
        if self.head and 'Measures' in self.head.data:
            self.ids=np.array(self.head.data['Measures'])
            self.bodyjoin=group(o,'Select | Neck join')
            self.headjoin=np.array(self.head.data['Neck join'])
        else:self.bodyjoin=None
        self.level=float(o['Height m'])
        self.tested=0
        self.rows=[]
        self.step=0.;self.part=None;self.f=0
        self.delta=0.;self.err=None;self.mid=0.;self.foot=[]
        self.wrap=None
        self.lastFeature=None
        self.studs=[]
        assert bool(o.get('Lobe L'))==bool(o.get('Lobe R')),o.name
        self.earspec=pierced(o) if o.get('Lobe L') else {}
        self.cap=inspect_cap(o)
        self.socks=Socks(o,group) if o.get("Ankle knit") else None
        self.arc=None
        self.contact=[]
        self.drift=0.
        self.boot=[group(o,'Select | Shoe.'+s) for s in ('L','R')] if o.get('Boot fastenings') else []

        self.absmax=0.
    def check(self,dg,frame):
        # Coordinates local to the actor so fast boat and camera movement
        # cannot be misreported as animation deformation.
        actor=self.ob.evaluated_get(dg)
        p=points(actor.data.vertices)
        assert np.isfinite(p).all(),(self.title,frame)
        posed=p
        if self.liveHands:
            # Record extrema and temporal continuity on every subdivided
            # vertex. Use the landmark map only for the unchanged regions.
            if self.lookup is None:
                from suede import anchors
                self.lookup,tags=anchors(self.ob,actor)
                self.hand_start=int(np.flatnonzero(tags!=0.).min())
                self.hand_end=int(np.flatnonzero(tags!=0.).max())+1
                assert self.hand_start in (0,len(p)-np.count_nonzero(tags))
            p=posed[self.lookup]
        if self.head:
            obj=self.head.evaluated_get(dg)
            assert obj.hide_render==actor.hide_render
            head=transform(self.ref[self.ids],np.array(obj.matrix_local))
            if self.bodyjoin is not None:
                link=transform(self.ref[self.headjoin],np.array(obj.matrix_local))
                gap=np.linalg.norm(p[self.bodyjoin]-link,axis=1).max()
                self.seam=max(self.seam,float(gap)*1000)
                assert np.isfinite(gap), (self.title,frame,'neck edge',gap)
        else:head=p[self.ids]
        self.alignment.measure(p,self.ref if self.head else p,np.array(obj.matrix_local) if self.head else None,head)
        if self.socks:self.socks.check(p,frame)
        if self.earspec:
            margins=earring_seat(p.astype(float,copy=False),self.earspec)
            self.contact.extend(margins.values())
        if self.cap is not None:
            visor=p[self.cap]
            arc=np.linalg.norm(visor-visor.mean(0),axis=1)
            if self.arc is None:self.arc=arc
            self.drift=max(self.drift,float(abs(arc-self.arc).max())*1000)
        for ids in self.boot:
            # Compare each stud centre with all 14 lengthwise edges on the shaft.
            shoe=p[ids].astype('float64')
            a=shoe[208:222]
            v=shoe[222:236]-a
            beads=shoe[264:306].reshape(3,14,3)
            middle=beads.mean(1)
            rhs=middle[:,None,:]-a
            t=np.clip((v*rhs).sum(2)/(v*v).sum(1),0.,1.)
            distance=np.linalg.norm(rhs-t[:,:,None]*v,axis=2).min(1)
            radius=np.linalg.norm(beads-middle[:,None,:],axis=2).min(1)
            assert np.all(distance<.8*radius),(self.title,frame,distance,radius)
            self.studs.extend(distance.tolist())
        self.tested+=len(posed)
        h=np.linalg.norm(head[0]-head[1])
        w=np.linalg.norm(head[2]-head[3])
        depth=np.linalg.norm(head[4]-head[5])
        eyes=np.linalg.norm(head[6]-head[7])
        assert h>0 and w>0 and eyes>0 and np.isfinite(head).all()
        # At least part of the scalp must cover the skull. Check relative drift.
        hair=p[self.hair]
        ds=hair-head[0]
        gap=np.sqrt(np.einsum('ij,ij->i',ds,ds).min())
        self.rows.append([h,w,depth,eyes,h/w,gap])
        p=posed
        assert len(p)>500
        if self.a is not None:
            diff=p-self.a
            dd=np.einsum('ij,ij->i',diff,diff)
            if dd.max()>self.step:
                self.step=float(dd.max())
                self.part=int(dd.argmax())
                self.f=frame
            delta=float(np.linalg.norm(head-self.lastFeature,axis=1).max())
            self.delta=max(self.delta,delta)
        else:
            self.s0=p;self.head0=head
        self.lastFeature=head
        self.a=p
        hi=np.max(abs(p))
        self.absmax=max(self.absmax,float(hi))
        if self.role=='transit':
            self.foot.append(float(p[:,2].min()))
        if frame==self.n+1:
            if self.ob.modifiers.get('Play / kick pedal'):
                # The torso cycle closes at 96 frames. The right foot
                # follows a 3,072 frame score, including irregular accents.
                moving=group(self.ob,'Shoe | kick pedal')
                if self.lookup is not None:moving=self.lookup[moving]
                strict=np.ones(len(p),bool);strict[moving]=False
                assert len(moving)>330 and strict.sum()>.68*len(p)
                self.upper_wrap=float(np.abs((p-self.s0)[strict]).max())
                assert self.upper_wrap<.001,(self.title,self.upper_wrap)
                self.a=None
            else:
                self.wrap=max(float(np.abs(p-self.s0).max()),float(np.abs(head-self.head0).max()))
                self.s0=self.a=None
    def score_loop(self,dg):
        now=points(self.ob.evaluated_get(dg).data.vertices)
        assert now.shape==self.s0.shape and np.isfinite(now).all()
        self.wrap=float(np.abs(now-self.s0).max())
        print('Score loop',self.title,'96 frame body',self.upper_wrap,'3072 frame performance',self.wrap,flush=True)
        self.s0=None
    def report(self):
        arr=np.asarray(self.rows,dtype=float)
        def vec(x):return np.round(x,6).tolist()
        note=[]
        label=self.part
        if self.liveHands and label is not None:
            idx=np.flatnonzero(self.lookup==label)
            label=int(idx[-1]) if len(idx) else None
            if self.hand_start<=self.part<self.hand_end:
                note=['Arm • hand • wrist','Subdivision and finish'];label=None
            elif label is None:note=['Select | Hair','Subdivision and finish']
        if label is not None and self.ob.get('Comb start') and label>=self.ob['Comb start']:
            note=['Select | Hair','Subdivision and finish']
        elif label is not None:
            note=[self.ob.vertex_groups[w.group].name for w in self.ob.data.vertices[label].groups]
        return dict(who=self.title,alignment=self.alignment.metrics(),seed=self.ob['Performance seed'],hair=self.ob.get('Hair'),rig=self.rig,linked=self.head is not None,
            sample_count=len(arr),body_vertices=self.tested,role=self.role,estimated_height=self.level,frame=self.f,worst_vertex=self.part,
            part=note,step=round(math.sqrt(self.step),7),extreme=round(self.absmax,5),head_step=round(self.delta,6),
            wrap=self.wrap,maximum=vec(arr.max(0)),minimum=vec(arr.min(0)),median=vec(np.median(arr,axis=0)),
            cap_drift_mm=round(self.drift,6) if self.cap is not None else None,
            edge_mm=round(self.seam,6) if self.bodyjoin is not None else None,
            ear_embed_mm=min(self.contact) if self.contact else None,ear_tests=len(self.contact),
            ankles=self.socks.record() if self.socks else None,
            sole=[min(self.foot),max(self.foot)] if self.foot else None)
schedules=[]
for o in list(film.objects):
    if o.get('Performance seed') is None:continue
    if 'rigs' in arg and not o.get('Rig'):continue
    if 'gallery' in arg and o.get('Rig'):continue
    # Release copies mirror hide_render to hide_viewport. Test the dormant poses too.
    for here in [o,o.parent,*o.children]:
        if here is None:continue
        a=here.animation_data
        if a and a.action:
            for fc in a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves:
                if fc.data_path=='hide_viewport':fc.mute=True
        here.hide_viewport=False
    schedules.append(Sample(o))
print('Cast',len(schedules),'ready in',round(time.time()-tic,2),flush=True)
for f in range(1,2+max(q.n for q in schedules)):
    film.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    jobs=0
    for q in schedules:
        if f<=q.n+1:
            q.check(dg,f);jobs+=1
    if f%10==0:print('Loop',f,'active',jobs,round(time.time()-tic,2),flush=True)
scored=[q for q in schedules if q.ob.modifiers.get('Play / kick pedal')]
if scored:
    assert len(scored)==1
    film.frame_set(3073)
    dg=bpy.context.evaluated_depsgraph_get()
    scored[0].score_loop(dg)
stats=[q.report() for q in schedules]
bead_error=[v for q in schedules for v in q.studs]
if bead_error:print('Stud attachments',len(bead_error),'tested. Maximum centre to shaft edge distance',round(max(bead_error)*1000,4),'mm.')
print('Subjects',len(stats),'evaluations',sum(r['sample_count'] for r in stats),'body vertices',sum(r['body_vertices'] for r in stats),flush=True)
for key in ['wrap','step','extreme','head_step']:
    print(key,sorted([(round(r[key],7),r['who'],r['frame']) for r in stats],reverse=True)[:3],flush=True)
print('Crown-chin, cheek width, nose-depth, outer canthi, ratio, nearest hair')
print('Minimum',np.min([r['minimum'] for r in stats],axis=0))
print('Maximum',np.max([r['maximum'] for r in stats],axis=0))
report=dict(stud_tests=len(bead_error),stud_error=max(bead_error,default=0.),persons=len(stats),frame_pose_tests=sum(r['sample_count'] for r in stats),
    body_vertex_tests=sum(r['body_vertices'] for r in stats),seconds=round(time.time()-tic,3),actors=stats)
caps=[x for x in stats if x['cap_drift_mm'] is not None]
pairs=[x for x in stats if x['ear_embed_mm'] is not None]
joined=[r for r in stats if r['edge_mm'] is not None]
if scored:report['scored_kick']={'period':3072,'closure_m':scored[0].wrap,'body_period':scored[0].n,'body_closure_m':scored[0].upper_wrap}
report.update(matched=len(joined),joined_pose_count=sum(r['sample_count'] for r in joined),
              peak_gap_mm=max((r['edge_mm'] for r in joined),default=0.))
knit=[r for r in stats if r['ankles']]
if knit:
    report.update(sock_pairs=len(knit),ankle_tests=sum(i['ankles']['contact_tests'] for i in knit),
        min_denim_tuck_mm=min(i['ankles']['min_tuck_mm'] for i in knit),
        gap_flags=sum(len(i['ankles']['misses']) for i in knit))
    print("Knit",report["sock_pairs"],"shoe contacts",report["ankle_tests"],"flags",report["gap_flags"])
print('Matched edges',len(joined),'worst gap mm',report['peak_gap_mm'])
report.update(caps=len(caps),ear_pairs=len(pairs),cap_pose_count=sum(r['sample_count'] for r in caps),
              peak_cap_drift_mm=max([r['cap_drift_mm'] for r in caps],default=None),
              stud_pose_count=sum(r['ear_tests'] for r in pairs),
              minimum_ear_contact_mm=min([r['ear_embed_mm'] for r in pairs],default=None))
print('Caps',len(caps),'peak radial change mm',report['peak_cap_drift_mm'],'pierced pairs',len(pairs),'minimum inset mm',report['minimum_ear_contact_mm'],flush=True)
report['alignment']=tally(stats)
print('Eye and hem tests',report['alignment'],flush=True)
(root/'work'/(label+'.json')).write_text(json.dumps(report,ensure_ascii=False),encoding='utf8')
assert report['peak_gap_mm']<.02,sorted((q['edge_mm'],q['who']) for q in joined)[-8:]
assert all(r['wrap']<.001 for r in stats)
assert all(r['extreme']<2.681 for r in stats)
assert all(r['maximum'][0]<.31 and r['minimum'][0]>.147 and r['maximum'][5]<.075 for r in stats)
assert all(r['ear_embed_mm']>.22 for r in pairs)
assert all(r['cap_drift_mm']<2. for r in caps)
assert not report.get('gap_flags'),[(k['who'],k['ankles']['misses'][:2]) for k in knit if k['ankles']['misses']][:5]
a=report['alignment']
assert a['eye_pairs']==report['frame_pose_tests']
assert a['max_pupil_offset_mm']<4. and a['max_eye_to_corner_variation_mm']<1.2,a
assert 8.<a['eye_to_corner_mm'][0]<=a['eye_to_corner_mm'][1]<24.,a
assert 39.<a['interocular_mm'][0]<=a['interocular_mm'][1]<80.,a
if a['skirts']:assert a['smallest_skirt_motion_mm']>.02 and a['max_skirt_wrap_mm']<.65,a
print('PASS',label)
