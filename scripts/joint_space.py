"""Convert editable secondary keys to joint space and back."""
from mathutils import Quaternion,Matrix,Vector
import numpy as np
from drape import coordinates

def garment_period(o):
    """On the riverwalk the gaze spans three strides. The fabric keys loop once per stride."""
    return o['Gait period'] if o.get('Quay pace') else o['Performance period']

class Dressing:
    def __init__(self,o,indices):
        self.o=o
        self.ids=indices
        self.posed=bool(o.get('Rig'))
        if not self.posed:return
        r=o.parent
        data=r.animation_data
        curves=data.action.layers[0].strips[0].channelbag(data.action_slot).fcurves
        b=self.bones={}
        for bone in r.data.bones:
            label=bone.name
            channels=[]
            for key in ['location','rotation_quaternion']:
                path='pose.bones["'+label+'"].'+key
                picked=sorted((f for f in curves if f.data_path==path),key=lambda fc:fc.array_index)
                assert len(picked) in (3,4)
                channels+=picked
            base=bone.matrix_local.copy()
            b[label]=(bone.parent.name if bone.parent else None,base,base.inverted(),channels)
        self.arr={}
        self.assignment=np.zeros((len(indices),len(b)))
        names=list(b)
        for j,i in enumerate(indices):
            for g in o.data.vertices[i].groups:
                name=o.vertex_groups[g.group].name
                if name in b:self.assignment[j,names.index(name)]=g.weight
        assert np.allclose(self.assignment.sum(1),1.),o.name
        self.weights,self.map=np.unique(self.assignment,return_inverse=True,axis=0)
        self.map=self.map.ravel()
    def skin(self,f):
        skin={}
        def deform(label):
            if label in skin:return skin[label]
            par,b,w,k=self.bones[label]
            values=[c.evaluate(f) for c in k]
            rot=Quaternion(values[3:]).normalized().to_matrix().to_4x4()
            rot.translation=Vector(values[:3])
            m=(deform(par)@b if par else b)@rot@w
            skin[label]=m
            return m
        mats=np.array([np.asarray(deform(n)) for n in self.bones])
        return mats

    def blend(self,mats):
        return (self.weights@mats.reshape(len(mats),16)).reshape(-1,4,4)
    def retarget(self,operation,names,rigid=None,cycle=None):
        o=self.o
        keys=o.data.shape_keys.key_blocks
        records={name:[] for name in names}
        upgrade=None
        if self.posed and rigid is not None:
            tag,cup=rigid
            revised=self.assignment.copy()
            pos=np.isin(self.ids,cup.ravel())
            revised[pos]=0.
            revised[pos,list(self.bones).index(tag)]=1.
            upgrade,indices=np.unique(revised,axis=0,return_inverse=True)
            indices=indices.ravel()
            ref=o.vertex_groups[tag]
            for v in self.bones:
                if v==tag:continue
                o.vertex_groups[v].remove(cup.ravel().tolist())
            ref.add(cup.ravel().tolist(),1.,'REPLACE')
        first=None
        for j,key in enumerate(keys[:-1]):
            f=1.+(o['Performance period'] if cycle is None else cycle)*j/(len(keys)-1)
            frame=coordinates(key.data)
            pts=frame.astype(float)
            ix=self.ids
            if self.posed:
                mats=self.skin(f)
                T=self.blend(mats)[self.map]
                pts[ix]=np.einsum("nij,nj->ni",T[:,:3,:3],pts[ix])+T[:,:3,3]
                joints={name:(Matrix(mats[list(self.bones).index(name)])@self.bones[name][1]) for name in names}
            else:joints={}
            edit=operation(pts,f,joints)
            if self.posed:
                for name in names:
                    k=list(self.bones).index(name)
                    mats[k]=edit[name]@mats[k]
                for name in names:
                    parent,rest,inv,channels=self.bones[name]
                    v=Matrix(mats[list(self.bones).index(name)])
                    b=Matrix(mats[list(self.bones).index(parent)])
                    rel=(b@rest).inverted()@v@rest
                    q=rel.to_quaternion().normalized()
                    old=Quaternion([fc.evaluate(f) for fc in channels[3:]])
                    if q.dot(old)<0.:q.negate()
                    records[name].append([*rel.translation,*q])
                if upgrade is not None:
                    T=np.linalg.inv((upgrade@mats.reshape(len(mats),16)).reshape(-1,4,4))[indices]
                else:
                    T=np.linalg.inv(self.blend(mats))[self.map]
                pts[ix]=np.einsum("nij,nj->ni",T[:,:3,:3],pts[ix])+T[:,:3,3]
            frame[ix]=pts[ix]
            if not j:first=frame
            key.data.foreach_set('co',frame.ravel())
        for block in (o.data.vertices,keys[-1].data):block.foreach_set('co',first.ravel())
        if self.posed:
            for name in names:
                seq=records[name]
                prv=Quaternion(seq[-1][3:])
                q=Quaternion(seq[0][3:])
                if q.dot(prv)<0.:q.negate()
                seq.append(seq[0][:3]+list(q))
                assert all(np.dot(b[3:],a[3:])>0 for b,a in zip(seq,seq[1:]))
                for points,fc in zip(zip(*seq),self.bones[name][-1],strict=True):
                    for value,pt in zip(points,fc.keyframe_points,strict=True):
                        pt.co.y=value
                    fc.update()
            o.parent.update_tag()
        o.data.update()
