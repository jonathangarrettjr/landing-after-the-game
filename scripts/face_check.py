"""Check the materials on the jaw and face for every figure in the scene.

Compare the actual mesh assignment to the anatomical face chart. Keep the
ear, lip return and dental arch separate. Account for the shared portrait
meshes and omit the four rows handed off to their animated necks.
"""
from pathlib import Path
import numpy as np
import bpy,sys,json,collections
base=Path(__file__).resolve().parents[1]
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
out=next((i[4:] for i in args if i.startswith('out=')),'cheeks')
assert out.replace('_','').isalnum()
s=bpy.context.scene
with np.load(base/'assets'/'Heads.npz') as h:
    p=h['caucasian-female-young']
    F=h['faces']
    reg=h['regions']
# Use the same indexing as the full face. The lower seam of a linked
# portrait is connected to the moving figure in its own mesh.
skin=F[reg<4]
edges=np.stack([skin,np.roll(skin,-1,axis=1)],axis=-1).reshape(-1,2)
u,n=np.unique(np.sort(edges,axis=1),return_counts=True,axis=0)
edge=np.unique(u[n==1])
assert len(edge)==50
whole=F[reg!=4]
cut=np.zeros(len(whole),bool)
for _ in range(4):
    cut|=np.any(np.isin(whole,edge),axis=1)
    edge=np.intersect1d(whole[cut],whole[~cut])
x,y,z=p.T
inner=(abs(x)<43.8)&(y>0.)&(y<79.1)&(z>-18.7)&(z<45.1)
selected=(reg<2)&np.all(inner[F],axis=1)
# Starting at the back of the throat, flood across included edges only.
def join(mask):
    start=np.flatnonzero(mask)
    pts=p[F[start]].mean(1)
    ok=np.zeros(len(mask),bool)
    ok[start[np.argmin(pts[:,1])]]=True
    while True:
        before=np.count_nonzero(ok)
        polys=F[ok].ravel()
        ok|=mask&(np.isin(F,polys).sum(1)>=2)
        if np.count_nonzero(ok)==before:return ok
mouth=join(selected)
islands=np.flatnonzero(selected&~mouth)
assert mouth.sum()==124 and len(islands)==10
table={}
records={}
tests=collections.Counter()
for obj in s.objects:
    if not obj.get('Performance seed'):continue
    detail=obj['Detail']
    linked=detail=='Gallery'
    m=next(c.data for c in obj.children if c.get('Linked portrait')) if linked else obj.data
    if m not in table:
        mats=np.empty(len(m.polygons),'i')
        m.polygons.foreach_get('material_index',mats)
        field=np.flatnonzero(reg!=4)
        if linked:
            pos=0
            field=field[~cut]
        else:
            dermal=[i for i,ma in enumerate(m.materials) if 'Dermis' in ma.name]
            pos=int(np.flatnonzero(np.isin(mats,dermal))[0])
        layer=int(mats[pos])
        assert 'Dermis' in m.materials[layer].name,(obj.name,m.materials[layer].name)
        # Verify the indices before testing a single assignment.
        reference=F[field]
        reference=np.unique(reference,return_inverse=True)[1].reshape(-1,4)
        idx=np.empty(len(m.loops),'i')
        m.loops.foreach_get('vertex_index',idx)
        st=m.polygons[pos].loop_start
        actual=idx[st:st+4*len(field)].reshape(-1,4)
        diff=actual-reference
        assert diff.min()==diff.max(),(obj.name,diff.min(),diff.max())
        use=(reg[field]<2)
        if obj['Role']=='vocal':
            assert np.all(mats[pos+np.flatnonzero(mouth[field])]==next(i for i,ma in enumerate(m.materials) if 'oral cavity' in ma.name))
            use&=~mouth[field]
        face=mats[pos:pos+len(field)]
        # The two slots for lip and cheek on the distant heads are
        # intentionally linked to one shared material datablock.
        if linked:
            assert m.materials[0]==m.materials[1]
            assert np.all(face[reg[field]==1]==1)
        assigned=np.array([ma==m.materials[layer] for ma in m.materials])
        issue=use&~assigned[face]
        table[m]=int(sum(use)),field[issue].tolist(),int(np.isin(field[use],islands).sum())
    size,issues,at_risk=table[m]
    tests[detail]+=1
    tests['skin_faces']+=size
    tests['jaw_faces']+=at_risk
    if issues:records[obj.name]=issues
summary=dict(counts=dict(tests),unique_meshes=len(table),unintended=records,internal_faces=int(mouth.sum()),jaw_ids=islands.tolist())
(base/'work'/(out+'.json')).write_text(json.dumps(summary,indent=1,ensure_ascii=False)+'\n',encoding='utf-8')
print('Inspected',dict(tests),'meshes',len(table),'cases',len(records),str(list(records.items())[:2])[:240],flush=True)
if 'require' in args:
    assert tests['jaw_faces']==11210 and tests['Gallery']+tests['Portrait']+tests['Concert']==1121 and not records
