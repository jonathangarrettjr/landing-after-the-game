"""Two-segment fitting and hand articulation. Close unencumbered arms use
an anatomical section, from under the cuff to the nail beds. Prop-specific
grips keep their individually positioned contact points."""
handpath=root/'assets'/'portraits'
with np.load(handpath/'grip.npz') as h_file:
    limb_data={name:h_file[name] for name in h_file.files}
arm_colors=json.loads((handpath/'arms.json').read_text())
priority_cast=set(json.loads((handpath/'detail.json').read_text()))
def limb_skin_mat(skin,key):
    tint=np.array(skin.diffuse_color[:3])
    tag=key+('1' if tint[0]>=.28 else '2')
    name='Arm • '+tag+' '+skin.name.split('•')[-1].strip()
    if name in bpy.data.materials:return bpy.data.materials[name]
    q=mat(name,tint,.5)
    nt=q.node_tree;bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Subsurface Weight'].default_value=.076
    bs.inputs['Subsurface Scale'].default_value=.0031
    bs.inputs['Specular IOR Level'].default_value=.247
    tex=node(nt,'ShaderNodeTexImage',-891,281)
    tex.image=bpy.data.images.load(str(handpath/('arm-'+tag+'.jpg')),check_existing=True)
    amp=node(nt,'ShaderNodeVectorMath',-483,253)
    amp.operation='MULTIPLY'
    ref=np.power((np.array(arm_colors[tag])/255+.055)/1.055,2.4)
    amp.inputs[1].default_value=tuple(np.power(tint*.936/ref,.945))
    link(nt,tex,'Color',amp,0);link(nt,amp,0,bs,'Base Color')
    height=node(nt,'ShaderNodeBump',-281,-76)
    height.inputs['Strength'].default_value=.149;height.inputs['Distance'].default_value=.000486
    link(nt,tex,'Color',height,'Height');link(nt,height,'Normal',bs,'Normal')
    return q
loadfile('handling.py')
def cheering_fingers(key,kind,d,phase,seed,scale):
    # Angle accumulation from the base knuckle to the fingertip.
    # The thumb folds in opposition across the outside of the curled index.
    rest=knuckle[key+'joints']
    out=rest.copy()
    t=phase*2.+(seed%53)*.62+d*.694
    for i in range(1,5):
        closed=kind=='fist' or (kind=='one' and i!=1)
        if closed:
            arcs=(1.126,2.419,3.456)
            delta=.031*sin(t)+.04*(i-2.5)
            lat=(2.5-i)*.008
        elif kind=='curl':
            arcs=(.61,1.43,2.039)
            delta=.109*sin(t)+.074*(i-2.5)
            lat=(2.5-i)*.027
        elif kind=='loose':
            arcs=(.31,.69,1.006)
            delta=.083*sin(t)+.054*(i-2.5)
            lat=(2.5-i)*.054
        else:
            arcs=(.039,.131,.189)
            delta=.067*sin(t)+.048*(i-2.5)
            lat=(2.5-i)*.137 if kind=='open' else .022
        for j,ang in enumerate(arcs,1):
            a=ang+delta+.022*math.cos(3.*i+t)
            length=np.linalg.norm(rest[i,j]-rest[i,j-1])
            out[i,j]=out[i,j-1]+length*hp_unit(np.array([lat,math.sin(a),math.cos(a)]))
    if kind in ('fist','one'):
        out[0,1]=[.045,.036,.044]
        out[0,2]=[.051,.07,.066]
        out[0,3]=[.03,.081,.089]
    elif kind=='open':
        out[0,1]=[.048,.024,.052]
        out[0,2]=[.071,.043,.079]
        out[0,3]=[.086,.059,.099+.003*sin(t)]
    else:
        out[0,1]=[.045,.026,.05]
        out[0,2]=[.054,.049,.075]
        out[0,3]=[.049,.067,.096+.004*sin(t)]
    return out*scale

def skin_arm(shoulder,elbow,goal,d,sex,wd,pose,sleeve,phase,seed,skin,tag,W,unit,loft,bead,braid,metal,black,engaged=None,action=None):
    key='f' if sex else 'm'
    u=limb_data[key+'u'];v=limb_data[key+'l']
    j,t,b,c=limb_data[key+'weights'].T
    def unitvec(z):return z/max(.000001,np.linalg.norm(z))
    A=np.array(elbow)-shoulder
    T=np.array(goal)-elbow
    # Transport the hinge normal in the plane of flexion. The elbow target
    # supplies the same pole even with the arm held overhead.
    U=unitvec(A)
    F=unitvec(T)
    B=unitvec(np.cross(U,F))
    n=-d*B
    head=np.cross(B,U);hand=np.cross(B,F)
    w=wd*(1.037 if sex else 1.089)
    fore=np.linalg.norm(T)*.829
    P0=np.asarray(elbow)+fore*F
    if engaged:
        P0,Qhand,targets,pick=engaged
        fore=np.linalg.norm(np.asarray(P0)-elbow)
        # Ease the radius/ulna roll toward the requested thumb vector.
        # The hand itself has a distinct orientation, so the forearm
        # remains round through the turn.
        direct=Qhand[0]-F*(Qhand[0]@F)
        angle=math.atan2(np.dot(direct,n),np.dot(direct,hand))
        if pose in ('keys','guitar','bass') and abs(angle)>2.2:
            if angle<0:angle+=tau
    else:Qhand=None
    ext=np.linalg.norm(A)
    upper=u * [w,w,ext]
    upper[:,:2]*=.62 if sleeve=='long' else 1.083
    if sleeve!='tank':upper[:,:2]*=(1.-.218*np.clip((-upper[:,2]-.477)/.144,0,1))[:,None]
    P=upper@np.array([head,n,U])
    offset=(-.253+.131*sin(seed+1.567*d)+.103*sin(phase*2+seed*.14))
    if pose in ('cheer','dance'):
        kind,offset=supporter_hand(action,seed,d,phase)
    if pose=='lean':offset=.28
    if pose=='chat':offset-=.383*cos(phase+.31*d)
    if engaged:offset=angle
    roll=offset*t
    co=np.cos(roll);si=np.sin(roll)
    a=v[:,0]*co-v[:,1]*si
    h=v[:,1]*co+v[:,0]*si
    extra=1.+.058*(1.-b)
    S=np.stack([a*w*extra,h*w*extra,v[:,2]*fore+v[:,3]*w],axis=1)
    if sleeve=='long':S[:,:2]*=(.58+.42*np.clip((v[:,2]-.694)/.207,0.,1.))[:,None]
    L=S@np.array([hand,n,F])
    cut=int(limb_data['cut'])
    # Keep the wrist crease continuous. Solve separate hand posture in
    # local space and crossfade only over the carpal bones.
    if not engaged:
        Qhand=np.stack((hand*cos(offset)+n*sin(offset),
                        -hand*sin(offset)+n*cos(offset),F))
        if action:
            hand_size=.951+.28*(w-.981)
            targets=cheering_fingers(key,kind,d,phase,seed,hand_size)
        else:targets=free_motion(key,pose,d,phase,seed,w)
    hand_scale=(1.014 if sex else 1.031) if engaged else w
    if action:hand_scale=hand_size
    finger=bend_fingers(key,targets,hand_scale)@Qhand+P0-np.array(elbow)
    t0=np.clip((knuckle[key+'rest'][cut:,2]+.017)/.046,0.,1.)
    blend=t0*t0*(3.-2*t0)
    L[cut:]+=(finger-L[cut:])*blend[:,None]
    # A partial sleeve sometimes hides almost the entire upper arm. Narrow
    # the covered end into the fabric and bury the boundary under the seam.
    if sleeve=='long':
        w0=np.clip((v[:,2]-.788)/.17,0.,1.)
        L+=((w0-1.)*.17)[:,None]*(S[:,:2]@np.array([hand,n]))
    Q=(P*(1.-j[:,None])+L*j[:,None])+np.array(elbow)
    if sleeve=='long' and pose=='drink':
        # Keep the covered elbow inside the rounded sleeve at peak flexion.
        middle=np.array(shoulder)*.045+np.array(elbow)*.91+np.array(goal)*.045
        f=np.clip(1.-np.linalg.norm(Q-elbow,axis=1)/.119,0,1)
        Q+=(middle-Q)*(.37*f[:,None])
    if record['basis']:
        record['regions'].append((len(vs)+int(limb_data['cut']),'Fingers'+tag))
        side=slice(None,None,-1 if d>0 else 1)
        coords=limb_data['uv'][:,side].reshape(-1,2)
        record.setdefault('panels_uv',[]).append((len(ms),coords))
        record['data']['Anatomical reach']='Sewn to cuff • joint-relative hand'
        F0=limb_data['faces'][:,side].tolist()
    else:F0=()
    p0=np.asarray(W((0,0,0)))
    basis=np.asarray([W((1,0,0)),W((0,1,0)),W((0,0,1))])-p0
    baseface=len(ms)
    mesh((Q@basis+p0).tolist(),F0,limb_skin_mat(skin,key),True)
    if record['basis']:
        enamel=mat('Stage • wine lacquer','#66112C',.24) if pose=='vocal' else mat('Stage • muted rose lacquer','#934C50',.266) if pose=='bass' else shadeof(skin,'Nail',(.916,.768,.793),.331)
        def setpolish(nail):
            slot=mats.setdefault(nail,len(mats))
            for k in knuckle[key+'nails']:ms[baseface+int(k)]=slot
        setpolish(enamel)
    if engaged and pick is not None:
        m=mat('Instruments | ivory plectrum','#f2dc8f',.287)
        loft([pick-.00072*Qhand[1],pick+.00072*Qhand[1]],m,True,False)
    if engaged and record['basis']:
        record['data']['Articulation']='15 finger segments per hand • animated from prop space'

    cut_at('Arm'+tag)
    if sleeve!='long' and pose not in ('vocal','guitar','bass','keys','drums'):
        def wrist_ring(r,material,deep,width=1.):
            # Real loop thickness. Fit the inside against the two extremal
            # skin axes at this wrist, instead of a free-floating cylinder.
            m=20 if record['rig'] else 12
            anchor=(np.abs(v[:,2]-r)<.051)&(v[:,3]<.001)
            lateral=S[anchor,:2]
            bot=lateral.min(axis=0);top=lateral.max(axis=0)
            centre=(top+bot)*.5
            x,y=(top-bot)*.5
            loops=[]
            for off,k in [(-.5,-.002),(-.5,.0034),(-.362,.004),(.404,.0041),(.5,.0034),(.5,-.002)]:
                loops.append([elbow+hand*(centre[0]+(x+k)*f)+n*(centre[1]+(y+k)*g)+F*(r*fore+deep*off*width) for f,g in unit(m)])
            if d>0:loops=[q[::-1] for q in loops]
            loft(loops,material,False)
            return np.asarray(elbow)+hand*centre[0]+n*(centre[1]-y-.005)+F*r*fore
        if d<0 or seed%5:
            wrist_ring(.881,braid,.014 if sex else .018)
        if d<0 and seed%3==1:
            hold=wrist_ring(.716,black,.021)
            face=mat('Wrist • crystal','#212933',.204,.51)
            for r1,k0,k1,col in [(.017,-.002,.00371,metal if seed%2 else black),(.01459,.00372,.00471,face)]:
                loft([[hold+n*(-k)+hand*(f*r1)+F*(g*r1) for f,g in unit(14)] for k in (k0,k1)],col,True)
