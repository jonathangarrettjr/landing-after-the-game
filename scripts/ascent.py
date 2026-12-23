"""Animate each leading walker up the three stone nosings at Independent Drive.

Fit five alternating stance points to the curved treads. The free foot
clears each edge before it swings forward. Transfer weight to the higher
foot over half a cycle. Solve the pelvis-knee-ankle chain in armature
space, preserving the original foot roll and bone twist. No runtime Python.
"""
import bpy,math,numpy as np
from mathutils import Matrix,Vector,Quaternion

def draw_steps():
    def curves(ob):
        a=ob.animation_data
        return a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves
    def rewrite(c,keys,mode='LINEAR'):
        for m in list(c.modifiers):c.modifiers.remove(m)
        c.keyframe_points.clear()
        c.keyframe_points.add(len(keys))
        c.keyframe_points.foreach_set('co',np.array(keys,'f').ravel())
        for p in c.keyframe_points:p.interpolation=mode
        c.update()
    def smooth(u):
        u=max(0.,min(1.,u))
        return u*u*(3.-2.*u)
    def climber(o,seed):
        rig=o.parent
        root=rig.parent
        assert rig.type=='ARMATURE' and root.name.startswith('Track')
        path=sorted([c for c in curves(root) if c.data_path=='location'],key=lambda c:c.array_index)
        X,Y,Z=path
        period=int(o['Gait period']);half=period*.5
        shift=(seed*7)%period
        speed=o['Meter per frame'];scale=speed*period/1.072
        x=X.evaluate(1120)
        lock=lambda j:1.-shift+j*half
        print('GAIT',seed,o.name,root.name,period,shift,speed,x,'path',[(c.data_path,c.array_index,c.evaluate(1120),c.range()[:]) for c in path],flush=True)
        mid=min((j for j in range(60,130) if 941<lock(j)<1430),key=lambda j:abs(Y.evaluate(lock(j))-scale*.268-math.sqrt(80.133**2-x*x)))
        # index 1 lands on the first step, 2 on the second, and 3 on the apron
        when=lambda k:lock(mid-2+k)
        def foot(k):
            natural=Y.evaluate(when(k))-.268*scale
            level=(.002,.159,.307,.455,.446)[max(0,min(4,k))]
            r=80.126-.42*(k-2)+max(0,-k)*.084-max(0,k-3)*.084
            side=-1 if (mid-2+k)%2 else 1
            aimed=math.sqrt(r*r-(x-side*.112*scale)**2)
            blend=smooth((8-abs(k-1.5))/5.5)
            return (natural+(aimed-natural)*blend,level)
        def track(t):
            phase=(t-when(0))/half
            k=math.floor(phase+1.e-6);u=phase-k
            y0,z0=foot(k-1);y1,z1=foot(k);y2,z2=foot(k+1)
            lead=0.5*(y0+y1)*(1.-u)+0.5*(y1+y2)*u
            lift=z0+(z1-z0)*smooth((u+.05)/1.05)
            return k,u,lead,lift-.046*smooth(min((phase+5.55)/3.5,(8.5-phase)/3.5))
        start,end=when(-6),when(10)
        data=curves(rig)
        read={(fc.data_path,fc.array_index):fc for fc in data}
        bones=rig.data.bones
        rest={b.name:b.matrix_local.copy() for b in bones}
        inv={n:r.inverted() for n,r in rest.items()}
        tags=['Hips']+[k+s for s in ('.L','.R') for k in ('Thigh','Shin','Foot')]
        ch={}
        for tag in tags:
            key='pose.bones["'+tag+'"].'
            ch[tag]=[read[key+p,d] for p,n in [('location',3),('rotation_quaternion',4)] for d in range(n)]
        def samples(t):
            how={}
            for tag in tags:
                v=[c.evaluate(t) for c in ch[tag]]
                parent=bones[tag].parent
                M=rest[tag]
                if parent:M=how[parent.name]@inv[parent.name]@M
                how[tag]=M@Matrix.LocRotScale(Vector(v[:3]),Quaternion(v[3:]).normalized(),None)
            return how
        def align(p,q,old,delta):
            new=delta.rotation_difference(q-p).to_matrix().to_4x4()@old
            new.translation=p
            return new
        corrected={t:[] for t in tags[1:]}
        errors=[]
        # Keep every original key outside the stair passage. A separate sample
        # every half frame resolves the faster vertical movement over the nosings.
        before=[1+i*period/16 for i in range(1+int((start-1)*16/period)) if 1+i*period/16<start-.08]
        after=[1+i*period/16 for i in range(int((end-1)*16/period),1+int(3073*16/period)+2) if 1+i*period/16>end+.08]
        times=[start+i*.5 for i in range(round(2*(end-start))+1)]
        for t in times:
            original=samples(t)
            k,u,y,z=track(t)
            revised={'Hips':original['Hips']}
            weight=smooth(min((t-start)/half,(end-t)/half,1))
            for side in ['.L','.R']:
                a,b,c=[n+side for n in ['Thigh','Shin','Foot']]
                hip,knee,ankle=[original[m].translation for m in (a,b,c)]
                pivot=hip.lerp(ankle,.5)
                contact=((mid-2+k)%2==int(side=='.L'))
                if contact:
                    ay,az=foot(k)
                    target=Vector((ankle.x,ay-y,az+.103*scale-z))
                else:
                    l,L=foot(k-1);r,R=foot(k+1)
                    rising=R>L+.02
                    fraction=.5-.5*math.cos(math.pi*u)
                    if rising:fraction=smooth((u-.159)/.816)
                    ay=l+(r-l)*fraction
                    high=L+(R-L)*smooth(u/(.536 if rising and R-L<.225 else .755))
                    rise=scale*(.157 if rising else .102)*max(0,math.sin(math.pi*u))**1.45
                    target=Vector((ankle.x,ay-y,high+.103*scale+rise-z))
                target=ankle.lerp(target,weight)
                A=knee-hip;B=ankle-knee
                ray=target-hip;d=ray.length
                errors.append(d-A.length-B.length)
                foot_dir=ray.normalized()
                pole=(knee-pivot)
                pole=(pole-foot_dir*pole.dot(foot_dir)).normalized()
                if pole.y>-.25:pole=Vector((0,-1,0));pole=(pole-foot_dir*pole.dot(foot_dir)).normalized()
                along=(A.length**2-B.length**2+d*d)/(2*d)
                bend=math.sqrt(max(.00036,A.length**2-along**2))
                hinge=hip+foot_dir*along+pole*bend
                hinge=knee.lerp(hinge,weight)
                revised[a]=align(hip,hinge,original[a],A)
                revised[b]=align(hinge,target,original[b],B)
                revised[c]=original[c].copy()
                revised[c].translation=target
                for tag in (a,b,c):
                    parent=bones[tag].parent.name
                    basis=inv[tag]@rest[parent]@revised[parent].inverted()@revised[tag]
                    quat=basis.to_quaternion().normalized()
                    quat.make_compatible(Quaternion([fc.evaluate(t) for fc in ch[tag][3:]]))
                    corrected[tag].append((t,[*basis.translation,*quat]))
        print('STEPS',seed,'footfalls',[when(i) for i in range(1,4)],'max reach error %.2f mm'%(1000*max(errors)),flush=True)
        assert max(errors)<.035
        for tag,pairs in corrected.items():
            for i,fc in enumerate(ch[tag]):
                seq=[(t,fc.evaluate(t)) for t in before]+[(t,v[i]) for t,v in pairs]+[(t,fc.evaluate(t)) for t in after]
                rewrite(fc,seq,'BEZIER')
        for j,fc in enumerate([Y,Z]):
            keys=[tuple(key.co) for key in fc.keyframe_points if key.co[0]<start-.05 or key.co[0]>end+.05]
            rewrite(fc,sorted(keys+[(t,track(t)[j+2]) for t in times]))
        rig['Stair contacts']=[when(k) for k in [1,2,3]]
        rig['Motion']='Position and lower-body keys include the three curved stone steps. Upper body motion loops.'
    people={int(o['Performance seed']):o for o in bpy.context.scene.objects if o.type=='MESH' and o.get('Role')=='transit'}
    for seed in [7157,8525,3915,5233,1243]:climber(people[seed],seed)
    bpy.context.scene.frame_set(1)
draw_steps()
