"""Export the selected footsteps from the animation, with a quarter-frame
timebase. Uses evaluated, skinned shoes, moving parent transforms, stair
geometry and the lens track. Run in Blender after the camera-path audit.
The audio renderer can also use the distributed cue sheet.
"""
from pathlib import Path
import bpy,sys,time,json,math
import numpy as np
start=time.monotonic()
base=Path(__file__).resolve().parents[1]
work=base/'work'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
source=work/(args[0] if args else "Performance Master.blend")
out=args[1] if len(args)>1 else 'heel-marks'
camera=np.array(json.loads((work/'camera-path.json').read_text('utf8')))
assert camera.shape==(3072,9)
s=bpy.context.scene
s.render.threads_mode='FIXED';s.render.threads=2
sections={
    'promenade':([860,861],841,936),
    'stairs':([975,976,977,978,979],1081,1492),
    'arcade':([980,981,982,983,987,988,989,990,991,992],1081,1581),
    'court':([613,614,615,616,617,618],2041,2664)
}
if len(args)>2:sections={k:sections[k] for k in args[2:]}
limits={i:(a,b) for who,a,b in sections.values() for i in who}
def choose(key):
    bits=key.split()
    return len(bits)>2 and bits[0]=='Fan' and bits[1].isdigit() and int(bits[1]) in limits
with bpy.data.libraries.load(str(source),link=False) as (lib,dst):
    dst.objects=[key for key in lib.objects if choose(key)]
actors={int(o.name.split()[1]):o for o in dst.objects}
assert set(actors)==set(limits)
for n,obj in actors.items():
    t=obj
    while t:
        if t.name not in s.objects:s.collection.objects.link(t)
        t=t.parent
    for mod in obj.modifiers:
        if mod.name=='Finish / soften locks':mod.show_viewport=False
    if n in range(975,980):
        assert obj.parent.get("Stair contacts")
    else:assert obj.get("Shoe planting")
def sole(o,tag):
    iv=o.vertex_groups['Select | Shoe.'+tag].index
    return np.fromiter((v.index for v in o.data.vertices if any(g.group==iv for g in v.groups)),int)
ids={n:[sole(o,tag) for tag in 'LR'] for n,o in actors.items()}
tracks={i:[[],[]] for i in actors}
def height(profile):
    r=np.linalg.norm(profile[:,:2],axis=1)
    h=np.select([r>80.656,r>80.237,r>79.817],[0.,.148,.296],.444)
    for j in range(3):h=np.where(abs(r-(80.658-.42*j))<.058,.148*(1+j)+.011,h)
    return profile[:,2]-h
# Find candidate heel strikes at output cadence. Resample just those
# intervals, including the approach and the first part of stance.
def read(numbers,frame):
    lo=math.floor(frame)
    s.frame_set(lo,subframe=frame-lo)
    dg=bpy.context.evaluated_depsgraph_get()
    for n in numbers:
        obj=actors[n].evaluated_get(dg)
        if obj.hide_render:continue
        a=np.empty((len(obj.data.vertices),3),'f')
        obj.data.vertices.foreach_get('co',a.ravel())
        M=np.asarray(obj.matrix_world)
        for side,ix in enumerate(ids[n]):
            local=a[ix]@M[:3,:3].T
            world=local+M[:3,3]
            gap=height(world) if n in range(975,980) else local[:,2]
            tracks[n][side].append([frame,1000.*np.min(gap),*world.mean(0)])
for frame in sorted({f for a,b in limits.values() for f in range(a,b+1)}):
    read([n for n,(a,b) in limits.items() if a<=frame<=b],frame)
    if frame%120==0:print(frame,round(time.monotonic()-start,2),flush=True)
def candidates(t,n):
    t=np.array(t)
    if len(t)<6:return []
    thr=5. if n in range(975,980) else 3.
    hit=t[:,1]<=thr
    j=np.flatnonzero(~hit[:-1]&hit[1:])+1
    lst=[]
    for i in j:
        if i<2 or i>len(t)-3:continue
        if t[i,0]-t[i-2,0]>2.01:continue
        if t[max(0,i-4):i,1].max()<11.:continue
        if not hit[i+1] or not hit[i+2]:continue
        lst.append((t[i,0],t[i,2:]))
    return lst
def field(t,q):
    # Report lateral position from the camera's orientation at the strike.
    k=min(len(camera)-2,int(t-1))
    a,b=camera[k],camera[k+1]
    u=(t-1-k) if a[1]==b[1] else 0.
    m=a*(1.-u)+b*u
    front=m[5:8]-m[2:5]
    front/=np.linalg.norm(front)
    side=np.array([front[1],-front[0],0.])
    side/=np.linalg.norm(side)
    d=q-m[2:5]
    distance=np.linalg.norm(d)
    x=d@side
    z=d@front
    y=d@np.cross(side,front)
    sx=m[8]*x/max(.001,18.*z)
    sy=m[8]*y/max(.001,10.125*z)
    return distance,x/distance,z,sx,sy,int(m[1])
need={}
for n,tracks2 in tracks.items():
    for t in tracks2:
        for f,q in candidates(t,n):
            dist,pan,depth,sx,sy,take=field(f,q)
            if dist>10.5 or depth<-.43:continue
            for df in (-.75,-.5,-.25):need.setdefault(f+df,set()).add(n)
for f,numbers in sorted(need.items()):read(numbers,f)
rows=[]
for n,tracks2 in sorted(tracks.items()):
    for side,t in zip('LR',tracks2):
        raw=[v for v in t if v[0]==int(v[0])]
        for f,q in candidates(raw,n):
            if f-.5 not in need or n not in need[f-.5]:continue
            bound=5. if 975<=n<=979 else 3.
            bracket=sorted([r for r in t if f-1.<=r[0]<=f])
            assert len(bracket)==5,(n,f,len(bracket))
            first=next(k for k,r in enumerate(bracket) if r[1]<=bound)
            step=bracket[first]
            when=step[0]
            q=np.array(step[2:])
            dist,pan,z,sx,sy,cut=field(when,q)
            if dist>9. or z<-.25:continue
            radius=float(np.linalg.norm(q[:2]))
            surface='brick'
            if cut in [7,8,9]:surface='tile' if radius<=79.5 else 'steps' if radius<=81. else 'brick'
            rows.append(dict(frame=when,id=n,side=side,take=cut,surface=surface,
                gap_mm=round(float(step[1]),2),approach_mm=round(float(bracket[0][1]),2),
                metres=round(float(dist),3),lateral=round(float(pan),4),
                direct=round(float(z/dist),4),in_frame=bool(abs(sx)<1. and abs(sy)<1. and z>0)))
rows.sort(key=lambda d:(d['frame'],d['id'],d['side']))
print('Marks',len(rows),'close',sum(t['metres']<=5. for t in rows),'in picture',sum(t['in_frame'] for t in rows),round(time.monotonic()-start,2),flush=True)
assert rows and all(abs(t['lateral'])<=1. for t in rows)
(work/(out+'.json')).write_text(json.dumps(rows,indent=1)+'\n',encoding='utf8')
