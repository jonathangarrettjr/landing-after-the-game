"""Boot-top tailoring. Keep the texture layout, the original vertex
order, the cuff tapes and the live assignments to the foot and shin.
The small taper below each welt happens inside the leather.
"""
import bpy,numpy as np
from sidefit import regions

def unit(p):
    return p/np.maximum(1.e-8,np.linalg.norm(p,axis=-1,keepdims=True))

def relative(o):
    # Rebuild the two local pivots from the authored key values. Avoid
    # evaluating an entire crowd scene for each secondary pose.
    from mathutils import Matrix,Quaternion,Vector
    rig=o.parent
    base={b.name:b.matrix_local.copy() for b in rig.data.bones}
    action=rig.animation_data
    bank=action.action.layers[0].strips[0].channelbag(action.action_slot).fcurves
    curves={(a.data_path,a.array_index):a for a in bank}
    at=[1.+o['Performance period']*i/(len(o.data.shape_keys.key_blocks)-1)
        for i in range(len(o.data.shape_keys.key_blocks))]
    def local(s,frame):
        def read(path,length):
            return [curves['pose.bones["'+s+'"].'+path,c].evaluate(frame) for c in range(length)]
        return Matrix.LocRotScale(Vector(read('location',3)),Quaternion(read('rotation_quaternion',4)).normalized(),None)
    for k,frame in enumerate([1.]+at):
        out=[]
        for end in ('.L','.R'):
            # Points in the Foot group have one rigid transform downstream
            # of those in the Shin group. The hip/knee chain cancels out.
            foot='Foot'+end
            M=base[foot]@local(foot,frame)@base[foot].inverted()
            out.append(np.eye(4) if k<2 else np.asarray(M))
        yield out

def tailor(s):
    for o in s.objects:
        if not o.name.startswith('Live • ') or not o.get('Performance seed') or o.get('Boot tops'):continue
        z=regions(o);me=o.data
        q=np.empty((len(z),3),'f')
        sets=[]
        for side in ['.L','.R']:
            jeans=np.flatnonzero(z=='Leg'+side)
            shoe=np.flatnonzero(z=='Shoe'+side)
            assert len(jeans) in [440,762] and len(shoe) in [306,338]
            tape=jeans[-40:] if len(jeans)==440 else np.array([],int)
            panel=jeans[:-40] if len(tape) else jeans[-280:]
            sets.append((np.r_[panel,tape],shoe[180:236]))
        seq=[me.vertices]+[k.data for k in me.shape_keys.key_blocks]
        for key,spaces in zip(seq,relative(o),strict=True):
            key.foreach_get('co',q.ravel())
            for (leg,shaft),matrix in zip(sets,spaces):
                core=q[shaft].astype('d').reshape(4,14,3).mean(1)
                core=core@matrix[:3,:3].T+matrix[:3,3]
                axis=unit(core[0]-core[-1])
                h=(q[leg]-core[0])@axis
                base=core[0]+h[:,None]*axis
                rad=q[leg]-base
                r=np.linalg.norm(rad,axis=1)
                # The uncut calf continues down to 39 mm over the rim.
                # Tuck inwards from there. Account for a small change in
                # axis between a pivoting boot and a bending shin.
                low=h<.041
                lim=np.interp(h,[-.163,-.114,-.064,-.034,-.011,.007,.023,.039],
                                      [.032,.035,.041,.045,.048,.052,.059,.129])
                strength=np.interp(h,[-.097,-.058,-.021,.004,.033],[.644,.773,.839,.886,1.])
                a=np.minimum(r*strength,lim)
                q[leg[low]]=(base+unit(rad)*a[:,None])[low]
            key.foreach_set('co',q.ravel())
        me.update();o['Boot tops']='Tapered from the calf • tape follows the inlay'
        print('Inside shaft',o.name,flush=True)
