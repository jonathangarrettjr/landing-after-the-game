"""Joint-space fitting of anatomical fingers to instruments.
Coordinates start with +X toward the index, +Y into the palm and +Z along
the outstretched middle finger. The wrist frame is reflected for a right hand."""
with np.load(root/'assets'/'portraits'/'knuckles.npz') as ff:
    knuckle={k:ff[k] for k in ff.files}
def hp_unit(arr):
    return arr/np.maximum(np.linalg.norm(arr,axis=-1)[...,None],1.e-11)
def bend_fingers(key,bones,scale):
    m=knuckle[key+'bind']
    z=hp_unit(np.diff(bones,axis=1))
    left=np.zeros_like(z)
    left[:,:,0]=1.
    left[0]=[0,1.,-.58]
    y=hp_unit(np.cross(z,left))
    x=np.cross(y,z)
    a=np.stack([x*scale,y*scale,bones[:,:-1],bones[:,1:]],axis=2)
    return m@np.vstack([a.reshape(-1,3),np.eye(3)*scale])
def free_motion(key,pose,d,phase,seed,scale):
    rest=knuckle[key+'joints']
    bones=rest.copy()
    t=phase*2.0+d*1.77+seed
    gentle=(.31+.13*math.cos(t) if pose=='transit' else .32+.14*math.sin(t) if pose=='watch' else .238+.112*math.sin(t))
    if pose in ('dance','cheer','vocal'):gentle=.132+.166*math.sin(t)
    if pose in ('lean','clap'):gentle=.13 if pose=='lean' else .054
    if pose=='sit':gentle=.39
    spread=.068 if pose in ('dance','cheer','vocal') else .012
    for i in range(1,5):
        curl=.145+gentle+.074*(i-1)+.049*math.cos(3.*i+phase*2)
        if pose=='clap':curl=.107
        lat=(2.25-i)*(.057+spread)
        angle_shift=.086*math.cos(t+.897*i)
        for j in range(1,4):
            delta=rest[i,j]-rest[i,j-1]
            length=np.linalg.norm(delta)
            angle=curl*[0,.588,1.482,1.927][j]+angle_shift
            bones[i,j]=bones[i,j-1]+length*hp_unit(np.array([lat,math.sin(angle),math.cos(angle)]))
    outer=.11 if pose in ('dance','cheer','vocal') else .064
    # The fleshy base of the thumb retains its volume. Fold the two
    # distal joints into light opposition without warping the web of skin.
    bones[0,1]=[.046,.026,.049]
    bones[0,2]=[.053+outer*.043,.043+.009*gentle,.077]
    bones[0,3]=[.049+.002*sin(t)+outer*.066,.061+.007*gentle,.101+.006*math.cos(phase)]
    return bones*scale
def cylinder_hold(G,d,ax,outer,kind):
    # Axis through the centre of the prop. Start with the mid-palm
    # normal, then roll a four-finger arc around the actual diameter.
    A=hp_unit(np.array(ax))
    R=hp_unit(np.array(outer)-A*np.dot(outer,A))
    U=d*np.cross(A,R)
    X=A;Y=-R;Z=U
    mic=kind=='vocal'
    drink=kind=='cup'
    A0=.017 if mic else .062 if kind=='drums' else .0
    radius=.0208 if mic else .0078 if kind=='drums' else .042
    origin=G+R*(radius+.016)-U*(.078 if mic else .068 if kind=='drums' else .083)-A*A0
    axes=np.array([X,Y,Z])
    centre=(G-origin)@axes.T
    positions=np.empty((5,4,3))
    for i in range(4):
        q=(1.5-i)*(.02035 if mic else .0218)
        rad=radius+.0084-.00058*i
        def polar(angle,r=rad,adj=0):
            return centre+[q+adj,-r*cos(angle),r*sin(angle)]
        spread=(.06,-.046,.007,.222)[i]
        positions[i+1,0]=polar(.131+spread,rad+.0095,-.0007*i)
        positions[i+1,1]=polar((.698 if drink else 1.161 if mic else 1.49)+spread*.11,rad+.0021)
        positions[i+1,2]=polar((1.142 if drink else 1.957 if mic else 2.698)+spread*.37,rad+.0004)
        positions[i+1,3]=polar((1.616 if drink else 2.85 if mic else 3.976)-(.0,.01,.044,.201)[i],rad+.0002,-.002)
    positions[0,0]=[.032,.006,.032]
    positions[0,1]=centre+[.038,-.016,-(radius+.014)]
    positions[0,2]=centre+[.045,.007,-(radius+.009)]
    positions[0,3]=centre+[.028,radius+.010,-.012]
    if kind=='drums':
        # Matched grip. The thumb/index fulcrum lies ahead of the wrist.
        # Keep the bases of all four proximal phalanges on a shallow
        # arc. The pinky metacarpal must stay clear of the carpus.
        for i in range(4):
            q=(1.5-i)*.0218
            positions[1+i,0,2]-=q*.362
            positions[1+i,1,2]-=q*.089
        tilt=.752
        new=np.stack([X*cos(tilt)-Z*sin(tilt),Y,X*sin(tilt)+Z*cos(tilt)])
        positions=positions@axes@new.T
        positions[0,0]=[.026,.006,.035]
        positions[0,1]=positions[0,1]*.611+positions[0,0]*.389
        axes=new
    return origin,axes,positions,None
def instrument_hand(pose,G,d,frame,phase):
    g=np.array(G)
    if pose=='vocal' and d>0:
        return cylinder_hold(g,d,band_mic(frame)[1],[.877,.421,.43],pose)
    if pose=='drums':
        return cylinder_hold(g,d,band_stick(d,frame)[1],[d*.617,-.21,1.] if d>0 else [.487,.097,1.],pose)
    y=np.array([0.,1.,0.])
    key='f' if pose=='bass' else 'm'
    T=tau*frame/48.
    if pose in ('guitar','bass'):
        c=.39 if pose=='bass' else .28
        u=np.array([-cos(c),0.,sin(c)])
        v=np.array([sin(c),0.,cos(c)])
        if d<0:
            # Fingers rise around the underside of the neck. Individual
            # knuckles move as a chord is released and fretted again.
            W=g-.072*v-.041*y-u*.003
            Q=np.array([u,-y*.79+v*sqrt(1.-.79**2),y*sqrt(1.-.79**2)+v*.79])
            bones=np.empty((5,4,3))
            press=(.5+.5*cos(T*4))**3
            for i,t in enumerate([.032,.010,-.011,-.031]):
                h=.044+.014*sin(T*2+i*1.59)+.009*cos(T*4+i)
                off=(t-.001)*1.064
                bones[i+1]=[g+t*u-.008*v+.024*y,
                        g+(t+.001)*u+(.024-.002*i)*v+.035*y,
                        g+off*u+(.045+.008*cos(T+i))*v+.034*y,
                        g+(off-.002)*u+h*v+(.0166+.004*press)*y]
            bones[0]=[W+.034*u+.014*v+.003*y,g+.032*u-.021*v-.04*y,
                       g+.028*u+.01*v-.048*y,g+.019*u+.047*v-.043*y]
            return W,Q,(bones-W)@Q.T,None
        # Flat pick projects past the thumbnail, through the shallow plane
        # of the strings on alternate downstrokes and upstrokes.
        X=.675*u+.737818*v
        Z=.737818*u-.675*v
        Q=np.array([hp_unit(X),-y,hp_unit(Z)])
        W=g-Q[2]*.101+.022*y-.016*Q[0]
        bones=knuckle[key+'joints'].copy().astype(float)
        for i,t in enumerate([.034,.012,-.012,-.032]):
            k=i*.002
            bones[i+1]=[[t,.002,.093-abs(t)*.18],[t-.004,.010,.123-k],[t-.007,.03,.129-k],[t-.008,.046,.111-k]]
        bones[1]=[[.033,.003,.096],[.03,.013,.123],[.021,.027,.121],[.013,.0395,.108]]
        bones[0]=[[.028,.012,.032],[.049,.024,.057],[.041,.034,.085],[.031,.040,.106]]
        pick=None
        if pose=='guitar':
            pick=(np.array([[.034,.035,.101],[.01,.034,.099],[.019,.056,.12]])@Q)+W
        else:
            bones[1,3]=[.022,.049,.141]
            bones[1,2]=[.027,.036,.135]
            bones[2,3]=[.008,.046,.128]
        return W,Q,bones,pick
    if pose=='keys':
        # The white keys are hinged, with their unpressed tops at 1.0005.
        Q=np.array([[-d,0.,0.],[0.,0.,-1.],[0.,1.,0.]])
        W=g+np.array([.004*d,-.047,.002])
        bones=knuckle[key+'joints'].copy().astype(float)
        for i,t in enumerate([.034,.011,-.012,-.032]):
            k=(.003,.001,.004,.013)[i]
            amt=.5+.5*sin(T*4*d+(.03 if d==1 else pi)+i*2.18+.6)
            bones[i+1]=[[t,-.006,.09-k],[t,.0006,.118-k],[t,.017,.133-k],
                [t+.002,.044-.009*amt,.143-k]]
        bones[0]=[[.032,.008,.033],[.05,.021,.056],[.062,.032,.077],[.071,.04,.101]]
        return W,Q,bones,None
    return None

def fan_gesture(goal,d,cup,phone,pose,phase,female):
    g=np.asarray(goal)
    if d==cup:
        p=g+[-.046*d,.046,0.]
        engaged=cylinder_hold(p,d,[0.,0.,1.],[d*.94,.126,0],'cup')
        return engaged,p
    if d==phone:
        p=g+[0.,.042,.042]
        # Fingers curl over the glass edge away from the display, thumb
        # moves on the near surface. Actual slab thickness is 18 mm.
        ax=np.array([[0.,0.,1.],[-d,0.,0.],[0.,1.,0.]])
        W=p+np.array([.059*d,-.069,-.038])
        t=np.empty((5,4,3),float)
        for k in range(4):
            x=.065-k*.021
            t[k+1]=[[x-.011,.002,.066],[x,.019,.094],
                     [x,.045,.09],[x,.063+.012*sin(k+.76),.087+.001*k]]
        t[0]=[[.03,.009,.022],[.047,.029,.021],[.064,.048,.035],
               [.058+.009*cos(phase*2),.072+.006*sin(phase*2),.045]]
        return (W,ax,t,None),p
    if pose=='clap':
        Z=hp_unit(np.array([0.,.484,.881]))
        Y=np.array([-float(d),0.,0.]);X=d*np.cross(Z,Y)
        hand=free_motion('f' if female else 'm',pose,d,phase,0,.952)
        hand[0,1:]=[[.043,.003,.052],[.054,.009,.078],[.064,.019,.091]]
        W=g-.091*Z
        return (W,np.stack((X,Y,Z)),hand,None),None
    return None,None
