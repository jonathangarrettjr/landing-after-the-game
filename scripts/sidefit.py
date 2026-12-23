"""Fit the non-rigged spectators in their own keyed poses.
Use each sleeve as a local coordinate frame. Carry the hand and any props
together. The arm moves away from the side seam while the visible fingers
and the cup rim keep their original shape.
"""
import numpy as np
from pathlib import Path
import time
def smooth(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)

def skin_vertices(ob,body,ix,mat):
    bare=np.zeros(len(body),bool)
    for tag in ('.R','.L'):
        fingers=np.where(body=='Fingers'+tag)[0]
        if not len(fingers):continue
        if len(fingers)>=1600:
            bare[fingers[0]-372:fingers[-1]+1]=True
            arm=np.where(body=='Arm'+tag)[0]
            extra=fingers[0]-372-arm[0]
            if extra in (60,80):bare[arm[:extra]]=True
        else:
            # For the swept mesh, the skin material of the palm is also
            # used by the bare forearm. Cuff ribbing has its own material.
            where=(body=='Arm'+tag)|(body=='Fingers'+tag)
            skin=mat[np.where((ix==fingers[0]).any(axis=1))[0][0]]
            on=np.unique(ix[mat==skin])
            bare[on]|=where[on]
    return bare

def regions(ob):
    g={v.index:v.name[9:] for v in ob.vertex_groups if v.name.startswith('Select | ')}
    return np.array([next((g[j.group] for j in v.groups if j.group in g),'') for v in ob.data.vertices])

def get_template(lib,who):
    q=lib[who+'weights'][:372,0]
    u=lib[who+'u'][:372,2]
    v=lib[who+'l'][:372,2]
    return 1.+u*(1.-q)+v*.829*q

def section(me,coat):
    loop=np.empty(len(me.polygons),'i');me.polygons.foreach_get('loop_total',loop)
    ends=[me.polygons[i] for i in np.nonzero(loop>9)[0].tolist() if coat[me.polygons[i].vertices[0]]]
    assert len(ends)==3,(me.name,len(ends))
    last=max(ends[2].vertices)
    num=last-max(ends[1].vertices)
    n=len(ends[2].vertices)
    rings=num//n
    sleeves=np.arange(last-2*num+1,last+1).reshape(2,rings,n)
    torso=np.where(coat & (np.arange(len(coat))<=last-2*num))[0]
    return torso,sleeves

def knots(rings,long):
    t=[.012,.056,.114,.191,.257]
    if rings==2:return np.array([-.037,.043])
    if long:
        outer=[.41,.548,.738,.801,.845,.91,1.003,1.11,1.176,1.236,1.388,1.54,1.662,1.713,1.728,1.759,1.827]
        if rings==18:outer=[outer[i] for i in (0,1,2,4,5,6,7,8,9,10,11,13,16)]
        if rings==12:outer=[outer[i] for i in (0,2,6,9,11,13,16)]
    else:
        if rings==15:outer=[.342,.395,.467,.514,.544,.592,.618,.635,.632,.557]
        elif rings==12:outer=[.342,.395,.467,.514,.635,.632,.557]
        else:outer=[.436,.469,.502,.499,.424]
    assert len(outer)+5==rings,(rings,long)
    return np.array(t+outer)

def lower_body(ob,body):
    """Identify exposed legs by material. Never resample a shoe, cuff or sock."""
    belt=np.where(body=='Waist')[0]
    if len(belt)==112:skirt=belt.reshape(7,16)
    elif len(belt)==50:skirt=belt.reshape(5,10)
    else:skirt=None
    ids=[]
    if len(belt) in (32,112):
        m=ob.data
        material=[j for j,v in enumerate(m.materials) if v.name.startswith('Portrait • ')]
        if material:
            count=len(m.loop_triangles)
            mat=np.empty(count,'i')
            m.loop_triangles.foreach_get('material_index',mat)
            verts=np.empty((count,3),'i')
            m.loop_triangles.foreach_get('vertices',verts.ravel())
            points=np.unique(verts[np.isin(mat,material)])
            for name in ('Leg.L','Leg.R'):
                leg=points[body[points]==name]
                if not len(leg):continue
                if len(leg)%16 or len(leg)<9*16:continue
                ids.append(leg.reshape(-1,16))
    return skirt,ids

def contour(p,legs,skirt,scale,phase,fwd):
    """Ease sharp bends at a seated knee and give the skirt a softer hem."""
    if skirt is not None:
        a=p[skirt]
        mid=a.mean(1,keepdims=True)
        size=a-mid
        ang=np.arange(a.shape[1])*np.pi*2./a.shape[1]
        weight=np.array([1.,1.,.428,.076,0.,1.,.995])[:len(a),None]
        # The same low waves follow the cloth into its bound edge.
        waves=np.sin(ang*3.+phase)*.022+np.cos(ang*5.-phase*.513)*.049
        scale_xz=weight*(waves-.057)
        whole=a+size*scale_xz[:,:,None]
        whole[:,:,2]+=scale*weight*(.0074*np.sin(ang*2.+phase)+.0036*np.sin(ang*5.-phase*.513)+.009*np.cos(ang-phase*.21))
        p[skirt]=whole
    for leg in legs:
        from mathutils import Vector
        def unit(v):
            return v/max(1.e-8,np.linalg.norm(v))
        rows=leg[-8:]
        data=p[rows]
        axis=data.mean(1)
        u=unit(axis[0]-p[leg[-9]].mean(0))
        v=unit(axis[4]-axis[2])
        bend=smooth((.927-u@v)/.621)
        knee=axis[1]-.00388*scale*v
        for j,q in enumerate((.239,.517,.756)):
            target=knee+.08*scale*(-u*(1.-q)**2+v*q*q)
            aligned=unit(u*(1.-q)+v*q)
            rad=data[j]-axis[j]
            normal=unit(np.cross(rad[0],rad[4]))
            if normal@aligned<0:normal=-normal
            R=np.asarray(Vector(normal).rotation_difference(Vector(aligned)).to_matrix())
            inner=unit(v-u-aligned*((v-u)@aligned))
            d=rad@R.T
            bow=d@inner
            d-=np.maximum(0.,bow-.019)[:,None]*.39*inner
            d-=np.maximum(0.,-bow)[:,None]*(.074 if j!=1 else .176)*inner
            p[rows[j]]+=bend*(target+d-data[j])
        # Preserve the tibial edge and put the fuller part of the calf
        # behind it, leaving both junctions with clothing fixed.
        forward=unit(fwd-v*(v@fwd))
        for j,factor in [(2,.0027),(3,.0097),(4,.0074),(5,.0018)]:
            radial=p[rows[j]]-axis[j]
            rear=1.-smooth((radial@forward+.031)/.061)
            p[rows[j]]-=(rear*scale*factor)[:,None]*forward

def fit(ob,lib,debug=False):
    me=ob.data
    body=regions(ob)
    torso,sleeves=section(me,body=='Coat')
    _,nr,n=sleeves.shape
    role=ob['Role']
    natural=next((m.name for m in me.materials if m.name.startswith('Arm ')),None)
    who='m' if natural and ' m' in natural else 'f'
    template=lib[who]
    probe=np.empty((len(body),3),'f')
    me.vertices.foreach_get('co',probe.ravel())
    span=np.linalg.norm(np.diff(probe[sleeves[0]].mean(1),axis=0),axis=1).sum()
    long=nr>16 or (nr==12 and span>.36)
    tank=nr==2
    t=knots(nr,long)
    cuff=1.827 if long else .391 if tank else t[-3]
    pieces=[]
    for side,tag in enumerate(('.R','.L')):
        arm=np.where(body=='Arm'+tag)[0]
        hand=np.where(body=='Fingers'+tag)[0]
        natural_arm=len(hand)>=1600
        if natural_arm:
            stem=np.arange(hand[0]-372,hand[0])
            at=template.copy()
        elif long:
            stem=np.array([],int)
            at=np.empty(0)
        else:
            z=np.array([.431,.558,.785,.91,.956,1.,1.128,1.254,1.453,1.642,1.791,1.88])
            if n==12:z=z[[0,2,5,7,9,11]]
            if tank:z=np.r_[-.028,.018,.114,.249,z]
            else:z=np.r_[cuff-.131,z[z>cuff-.087]]
            at=np.repeat(z,n)
            stem=arm[:len(at)]
        if len(at)!=len(stem):raise ValueError((ob.name,tag,len(stem),len(at),len(arm),long,nr,n))
        whole=np.r_[arm,hand]
        other=np.setdiff1d(whole,stem,assume_unique=True)
        pieces.append((whole,stem,hand,other,at,natural_arm))
    if debug:
        print(ob.name,'long' if long else 'tank' if tank else 'short',nr,n,np.round(span,3),[(len(a),len(b),len(c),len(d)) for a,b,c,d,_,_ in pieces])
    torso_mask=np.r_[torso,np.where((body=='Layers')|(body=='Satchel'))[0]]
    n0=28 if n==16 else 12
    scale=float(np.clip(ob.get('Height m',1.78)/1.77,.85,1.13))
    # Allow room across three particularly deep side bends without
    # spreading every arm or changing the overall width of the dancers.
    ease={('175954',1):.064, ('820804865952',0):.062, ('621069429816',0):.034}
    controlled=np.where(np.isin(body,['Arm.L','Arm.R','Fingers.R','Fingers.L','Coat','Layers','Satchel']))[0]
    skirt,legs=lower_body(ob,body)
    cloth_phase=(int(ob['Performance seed'])%2011)*np.pi*2./2011.
    if skirt is not None:controlled=np.r_[controlled,skirt.ravel()]
    for leg in legs:controlled=np.r_[controlled,leg.ravel()]
    lower=[np.where(np.isin(body,['Leg'+tag,'Waist']))[0] for tag in ('.R','.L')]
    # The cafes use pedestal tables. Let both feet clear the flared
    # metal at the floor, with one foot slightly ahead of the other.
    # Take the direction once so a shrug cannot make the shoes slide.
    pedestals=role=='sit' and abs(int(ob['Performance seed']))<70000
    if pedestals:
        boots=probe[np.isin(body,['Shoe.R','Shoe.L'])]
        down=boots.mean(0).astype(float);down[2]=0.
        assert .2<np.linalg.norm(down)<.82,(ob.name,down)
        down/=np.linalg.norm(down)
        cross=np.array([down[1],-down[0],0.])
        right=probe@cross>0.
        shoe_adjustment=np.where(right[:,None],-.079*down+.059*cross,.026*down-.068*cross)
        tucked=np.where((probe[:,2]<.51)&np.isin(body,['Shoe.R','Shoe.L','Leg.R','Leg.L']))[0]
        controlled=np.r_[controlled,tucked]
    def pose(coords):
        p=np.empty((len(coords),3),'f')
        coords.foreach_get('co',p.ravel())
        mid=p[torso[:n0]].mean(0)
        shoulder=p[sleeves[:,0]].mean(1)
        center=shoulder.mean(0)
        span=shoulder[0]-shoulder[1]
        span[2]=0.
        span/=np.linalg.norm(span)
        fwd=np.array([-span[1],span[0],0.])
        # Follow the local tilt from the lower hem to the shoulder yoke.
        def local(a):
            h=(a[...,2]-mid[2])/(center[2]-mid[2])
            return h,a-mid-np.clip(h,0.,1.)[...,None]*(center-mid)
        h,w=local(p[torso_mask])
        breadth=w@span
        take=.054*smooth((h-.03)/.34)*smooth((.94-h)/.28)*smooth((abs(breadth)-.084)/.068)
        p[torso_mask]-=(take*breadth)[:,None]*span
        for i,(whole,stem,hand,other,at,natural_arm) in enumerate(pieces):
            cloth=sleeves[i]
            out=span if i==0 else -span
            ct=p[cloth].mean(1)
            if long:
                elbow=ct[np.argmin(abs(t-1.))]
            else:elbow=p[stem[(at>.91)&(at<1.127)]].mean(0)
            handroot=p[hand[:25]].mean(0)
            def away(pt,x):
                h,q=local(pt)
                return np.clip(x*scale-q@out,0.,.112)*smooth((.309-abs(q@fwd))/.166)*smooth((1.048-h)/.57)
            forward=away(elbow,.278)
            bottom=away(handroot,.278)
            allowance=ease.get((str(ob['Performance seed']),i),0.)
            forward+=allowance
            bottom+=allowance*.72
            if skirt is not None:
                side_seam=smooth((mid[2]+.167-handroot[2])/.175)
                # A full skirt has further flare at fingertip height.
                extra=.026 if (str(ob['Performance seed']),i)==('-856838624217',0) else 0.
                bottom+=(.042+extra)*side_seam
                forward+=.009*side_seam
            # Keep a relaxing hand at the hip on the outside of the
            # moving trouser leg. Take a section at finger height. Exclude
            # the far side of the leg and cloth beyond the hand's reach.
            if role!='sit':
                palm=p[hand]
                low=palm[:,2].min()
                if low<mid[2]+.19:
                    lev=smooth((mid[2]+.19-low)/.175)
                    shin=p[lower[i]]
                    v=shin[:,2]
                    a=shin@fwd;b=palm@fwd
                    dy=np.maximum(b.min()-a,a-b.max())
                    dz=np.maximum(low-v,v-palm[:,2].max())
                    zone=(dy<.106)&(dz<.115)
                    if zone.any():
                        # Square falloff avoids a kick as a finger moves
                        # in front of a pocket, between performance keys.
                        sidewall=shin[zone]@out
                        sidewall-=17.*np.maximum(0.,dy[zone])**2+17.*np.maximum(0.,dz[zone])**2
                        offset=sidewall.max()+.018-(palm@out).min()-bottom
                        lift=lev*np.clip(offset,.0,.094)
                        bottom+=lift
                        forward+=.26*lift
            # Forearm and elbow are displaced as one chain. Hands reaching
            # out to a friend or a drink keep their position in front.
            def shift(u):
                a=np.clip(u,0.,1.)
                b=smooth((u-.93)/.874)
                return (a*forward+(bottom-forward)*b)[...,None]*out
            p[cloth]+=shift(t)[:,None]
            p[other]+=bottom*out
            if len(stem):
                p[stem]+=shift(at)
            # Keep the hands above the table and leave room for the cups.
            # People sitting on boats have a lower, more relaxed gesture.
            if role=='sit':
                # Guests above the hall and on the two patios have plates
                # and drinks in front of them. Raise the forearm over the
                # rim while rotating about the elbow. The hands and wrists
                # stay together, and the chair keeps the person's weight.
                deck=abs(int(ob.get('Performance seed')))>=70000
                from mathutils import Vector
                A=handroot-elbow
                u=Vector(A)
                if deck:
                    goal=Vector(A+.108*fwd+np.array([0.,0.,-.108]))
                    bump=fwd*.058
                else:
                    goal=Vector(A+.029*fwd+np.array([0.,0.,.172]))
                    bump=fwd*.079+np.array([0.,0.,.067])
                R=np.asarray(u.rotation_difference(goal).to_matrix())
                pivot=elbow
                def bend(v,parm):
                    delta=((v-pivot)@R.T-(v-pivot))
                    result=smooth((parm-.717)/.62)[...,None]*delta+np.clip(parm,0.,1.)[...,None]*bump
                    if pedestals and not long:
                        # Leave the short cuff back over the upper arm.
                        result-=smooth(parm/.426)[...,None]*smooth((1.267-parm)/.714)[...,None]*(.067*fwd)
                    return result
                p[other]=(p[other]-pivot)@R.T+pivot+bump
                if len(stem):p[stem]+=bend(p[stem],at)
                p[cloth]+=bend(p[cloth],t[:,None])
                elbow=elbow+bump
                handroot=p[hand[:25]].mean(0)
                ct=p[cloth].mean(1)
            def norm(x):
                return x/max(1.e-8,np.linalg.norm(x))
            fold=-(norm(elbow-shoulder[i])@norm(handroot-elbow))
            # Give a folded free forearm a real radius of flexion. Rotate
            # about the elbow, leaving the wrist and palm as one rigid end.
            if role in ('cheer','dance') and fold>.335:
                from mathutils import Vector
                reach=norm(handroot-elbow)
                aim=norm(elbow-shoulder[i])
                aside=norm(reach+aim*fold)
                limit=min(fold,.335+.12*np.tanh((fold-.335)/.12))
                adjusted=-limit*aim+np.sqrt(1.-limit*limit)*aside
                R=np.asarray(Vector(reach).rotation_difference(Vector(adjusted)).to_matrix())
                p[other]=(p[other]-elbow)@R.T+elbow
                for keep,times in ((cloth,t[:,None]),(stem,at)):
                    if not len(keep):continue
                    dv=p[keep]-elbow
                    p[keep]+=(dv@R.T-dv)*smooth((times-.802)/.427)[...,None]
                handroot=p[hand[:25]].mean(0)
                fold=limit
            roll=smooth((fold-.277)/.43)
            trace=t.copy()
            if long:
                ct=p[cloth].mean(1)
                # Round the bend through the elbow. Keep the ring coordinates
                # clear of the inside crook on a tight turn.
                if nr>=18:
                    from mathutils import Vector
                    idx=np.where((t>.655)&(t<1.37))[0]
                    first=idx[0]-1;last=idx[-1]+1
                    q=(t[idx]-t[first])/(t[last]-t[first])
                    a,b=ct[first],ct[last]
                    elbow_local=ct[np.argmin(abs(t-1.))]
                    fillet=(1.-q[:,None])**2*a+2*q[:,None]*(1.-q[:,None])*elbow_local+q[:,None]**2*b
                    smoothness=.49+.446*smooth((fold+.58)/.8)
                    arc=ct[idx]+smoothness*(fillet-ct[idx])
                    u=norm(elbow_local-a);v=norm(b-elbow_local)
                    for j,q0,cen in zip(idx,q,arc):
                        rad=p[cloth[j]]-ct[j]
                        normal=norm(np.cross(rad[0],rad[n//4]))
                        axis=norm((1.-q0)*u+q0*v)
                        if normal@axis<0:normal=-normal
                        R=np.asarray(Vector(normal).rotation_difference(Vector(axis)).to_matrix())
                        rad=rad@R.T
                        inner=norm(v-u-axis*((v-u)@axis))
                        excess=np.maximum(0.,rad@inner-.015)*smoothness
                        rad-=inner*excess[:,None]*np.sin(np.pi*q0)*.613
                        p[cloth[j]]=cen+rad
                    ct=p[cloth].mean(1)
                vector=norm(ct[-1]-ct[-4])
                # Pull ribbing clear of the wrist crease. Keep the hem
                # centred over the forearm rather than touching the palm.
                shortening=(.062 if role=='drink' else .048) if natural_arm else 0.
                tip=smooth((t-1.365)/.384)
                taper=np.maximum(0.,t-1.325)/.502
                p[cloth]+=(p[cloth]-ct[:,None])*(tip[:,None,None]*.114)-taper[:,None,None]*shortening*vector
                trace=t-taper*shortening/.316
                if not natural_arm:
                    # Keep the first wrist loop inside the sleeve even at
                    # intermediate frames when the forearm rotates quickly.
                    band=hand[:(9 if len(hand)>200 else 8)]
                    pts=p[band]
                    radial=pts-pts.mean(0)
                    p[band]=p[cloth[-1]].mean(0)-.024*vector+.837*(radial-(radial@vector)[:,None]*vector)
                if n==16:
                    rib=whole[:n*2].reshape(2,n)
                    edge=p[cloth][-3:][[0,2]].copy()
                    edge[0]=.71*edge[0]+.29*p[cloth][-2]
                    edge[1]=.84*edge[1]+.16*p[cloth][-2]
                    p[rib]=edge+.056*(edge-edge.mean(1,keepdims=True))
            elif not tank:
                ct=p[cloth].mean(1)
                cuff_zone=smooth((t-.12)/.296)
                shorten=(.196 if cuff>.6 else .114)*roll
                base=np.maximum(0.,t-.11)/(cuff-.11)
                gain=base*shorten
                direction=(ct[-3]-ct[4])/(t[-3]-t[4])
                p[cloth]+=(p[cloth]-ct[:,None])*(cuff_zone[:,None,None]*.033)-gain[:,None,None]*direction
                trace=t-gain
            if tank:
                # Sleeveless vest. The arm cap starts behind the bound
                # opening and emerges through it. Keep the deltoid outside
                # the side of the shirt even on slim poses.
                ct=p[cloth].mean(1)
                bind=p[cloth[1]]-ct[1]
                plane=norm(np.cross(bind[0],bind[n//4]))
                if plane@out<0.:plane=-plane
                cap=whole[:(5 if natural_arm else 4)*n].reshape(-1,n)
                base=p[cap].mean(1)
                radial=p[cap]-base[:,None]
                p[cap[0]]=ct[1]-.022*plane+.512*bind
                p[cap[1]]=ct[1]+.010*plane+.716*bind
                p[cap[2]]=ct[1]+.041*plane+.43*bind+.27*radial[2]
                p[cap[3]]=ct[1]+.044*plane+.19*(elbow-ct[1])+.827*radial[3]
                if natural_arm:
                    p[cap[4]]=ct[1]+.017*plane+.45*(elbow-ct[1])+.753*radial[4]
                    p[stem]+=smooth((.881-at)/.54)[:,None]*.042*out
                else:
                    p[stem[n*4:]]+=smooth((.883-at[n*4:])/.571)[:,None]*.036*out
                continue
            if not len(stem):continue
            ct=p[cloth].mean(1)
            end=len(t) if long else len(t)-2
            ref=at
            if not natural_arm:
                ref=np.minimum(at,at-smooth((.92-at)/.42)*shorten)
                p[stem]-=(at-ref)[:,None]*direction
            target=np.stack([np.interp(ref,trace[:end],v[:end]) for v in ct.T],axis=1)
            if long:
                factor=.786*smooth((1.75-ref)/.234)
            else:
                factor=.702*smooth((trace[-3]+.09-ref)/.204)
            p[stem]+=(target-p[stem])*factor[:,None]
        contour(p,legs,skirt,scale,cloth_phase,fwd)
        if pedestals:
            p[tucked]+=shoe_adjustment[tucked]*smooth((.482-p[tucked,2])/.319)[:,None]
        # Sub-micron precision on edits keeps the compressed edition compact.
        p[controlled]=np.rint(p[controlled]*1048576.)/1048576.
        if not np.isfinite(p).all():raise ValueError(ob.name)
        coords.foreach_set('co',p.ravel())
    pose(me.vertices)
    for key in me.shape_keys.key_blocks:pose(key.data)
    me.update()
    ob['Side seams']='Fitted to the pose'

def run(scene,debug=False):
    with np.load(Path(__file__).resolve().parents[1]/'assets/portraits/grip.npz') as data:
        lib={k:get_template(data,k) for k in ('m','f')}
    start=time.perf_counter()
    items=[]
    for o in scene.objects:
        if not o.get("Performance seed") or o.get('Rig') or o.get('Role')=='transit' or not o.name.startswith('Fan '):continue
        if o.get('Side seams'):continue
        fit(o,lib,debug)
        items.append(o.name)
        if len(items)%100==0:print('Tailoring',len(items),round(time.perf_counter()-start,2),flush=True)
    print('Tailored',len(items),'supporting figures in',round(time.perf_counter()-start,3),'s',flush=True)
