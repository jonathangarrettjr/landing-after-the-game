"""Measure the motion of the people who remain at a post.
Project the half-second displacement of mesh samples with one fixed lens
per interval. The camera flight itself therefore contributes no motion.
"""
from pathlib import Path
import bpy, sys, numpy as np, json
base=Path(__file__).resolve().parents[1]
floor=base/'work'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
file=floor/'Performance Master.blend'
first,last=1,936
name='promenade'
if args:
    name,src,first,last=args
    first,last=int(first),int(last)
    file=(base/src).resolve()
def read(label):
 return json.loads((floor/(label+'.json')).read_text(encoding='utf8'))
known=read('route-fixed')
cameras=np.array(read('camera-path'))
wanted={a[0].split()[1]:a for a,P in known if P[1]<-23.5 and -100<P[0]<105 and P[2]<5.}
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
with bpy.data.libraries.load(str(file),link=False) as (src,got):
    got.objects=[k for k in src.objects if k.startswith('Fan ') and k.split()[1] in wanted]
for o in got.objects:
    q=o
    while q:
        if q.name not in s.objects:s.collection.objects.link(q)
        q=q.parent
actors=[o for o in got.objects if o.get('Performance seed')]
print('Loaded',len(actors),'of',len(wanted),flush=True)
assert len(actors)==len(wanted)
records={o.name:dict(role=o['Role'],period=int(o.get('Performance period',o['Gait period'])),t=[]) for o in actors}
past={}
def sample(ob,dg):
    ev=ob.evaluated_get(dg)
    pts=np.empty((len(ev.data.vertices),3),'f')
    ev.data.vertices.foreach_get('co',pts.ravel())
    M=np.asarray(ev.matrix_world,dtype='f')
    # Cover arms, body, legs and head even if fingers are behind the torso.
    pts=pts[::max(1,len(pts)//550)]
    return pts@M[:3,:3].T+M[:3,3]
for f in range(first,last+1,12):
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    r=cameras[f-1];P=r[2:5];F=r[5:8]-P;F/=np.linalg.norm(F)
    R=np.cross(F,[0.,0.,1.]);R/=np.linalg.norm(R);U=np.cross(R,F)
    lens=r[8]*3840/36.
    def project(u):
        p=u-P
        z=p@F
        return (p@np.stack([R,U],1))*(lens/np.maximum(.01,z[:,None]))
    for o in actors:
        a=sample(o,dg)
        if f!=first:
            b=past[o.name]
            d=np.linalg.norm(a-b,axis=1)
            motion=float(d.max())
            cam=np.mean(a,axis=0)-P
            z=cam@F
            visible=False;reach=None;height=None
            if z>1. and abs(cam@R)/z<1920./lens+1./z and abs(cam@U)/z<1080./lens+1./z:
                p=project(a)
                height=float(np.ptp(p[:,1]))
                reach=float(np.linalg.norm(p-project(b),axis=1).max())
            records[o.name]['t'].append([f,round(motion*1000,2),round(height,2) if height is not None else None,round(reach,3) if reach is not None else None])
        past[o.name]=a
print('Amplitude mm, smallest per-person peak',min(max(w[1] for w in z['t']) for z in records.values()))
assert all(max(w[1] for w in z['t'])>1. for z in records.values())
(floor/(name+'.json')).write_text(json.dumps(records,ensure_ascii=False),encoding='utf8')
