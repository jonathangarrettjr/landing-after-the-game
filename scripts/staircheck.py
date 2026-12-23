"""Re-open the film, evaluate every shoe through the ascent and report tread contacts."""
import bpy,sys,numpy as np,pathlib,json,time
root=pathlib.Path(__file__).resolve().parents[1]
if '--' in sys.argv and 'fit' in sys.argv:exec((root/'scripts/ascent.py').read_text(encoding='utf-8-sig'))
s=bpy.context.scene
actors=[o for o in s.objects if o.type=='MESH' and o.parent and 'Stair contacts' in o.parent]
assert len(actors)==5
trial=bpy.data.scenes.new('Stair detail')
seen=set()
for o in actors:
    while o and o not in seen:
        seen.add(o)
        trial.collection.objects.link(o)
        o=o.parent
bpy.context.window.scene=trial
def shoe(o,tag):
    idx=o.vertex_groups['Foot'+tag].index
    return np.array([v.index for v in o.data.vertices if any(g.group==idx for g in v.groups)])
def profile(xyz):
    r=np.linalg.norm(xyz[:,:2],axis=1)
    height=np.where(r>80.656,0,np.where(r>80.237,.148,np.where(r>79.817,.296,.444)))
    for i in range(3):height=np.where(abs(r-(80.658-.42*i))<.058,.148*(i+1)+.011,height)
    return xyz[:,2]-height
out={}
for o in actors:
    start,middle,end=o.parent['Stair contacts']
    n=o['Gait period']
    feet=[shoe(o,side) for side in ['.L','.R']]
    maximum=[];gap=[];slip=[];body=[];previous=None;probes=[]
    for f in range(round(middle)-4*n,round(middle)+4*n+1):
        trial.frame_set(f)
        ob=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        p=np.zeros((len(ob.data.vertices),3),np.float32);ob.data.vertices.foreach_get('co',p.ravel())
        M=np.array(ob.matrix_world)
        p=p@M[:3,:3].T+M[:3,3]
        assert np.isfinite(p).all()
        h=[profile(p[ids]).min() for ids in feet]
        gap.append((round(float(min(h))*1e3,2),f))
        phase=((f-1+int(o['Performance seed'])*7)%n)/n
        i=int(phase<.5)
        if previous is not None:
            delta=p-previous
            maximum.append((np.linalg.norm(delta,axis=1).max(),f,int(np.linalg.norm(delta,axis=1).argmax())))
            if .05<phase%.5<.48:slip.append((np.linalg.norm(delta[feet[i],:2].mean(axis=0)),f))
        probes.append([f,[round(float(t),4) for t in h],round(float(p[:,2].max()),4)])
        previous=p
    print('Soles',o.name,'min,max mm',min(gap),max(gap),'p95',round(np.percentile([g[0] for g in gap],95),2),'step',max(maximum),'slip',max(slip),flush=True)
    assert min(gap)[0]>-6 and max(gap)[0]<6 and max(maximum)[0]<.21
    out[o.name]=dict(probes=probes,contacts=[start,middle,end])
(root/'work'/'ascents.json').write_text(json.dumps(out),encoding='utf8')
