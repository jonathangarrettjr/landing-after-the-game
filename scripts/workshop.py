"""Actor construction metadata. No custom handlers are needed in the resulting file."""
from mathutils import Matrix,Quaternion
# Numbered according to the call sheet. Each of these gets editable joint animation.
featured={7801,308,2335,1462,6817,9961,7157,8525,3915,5233,1243,76001,76002,87366,3423,83168,42167,80743,80744,80741,13374}
rig_queue=[]
linked_portraits={}
record=None
def start_record(origin,angle,seed,period,pose,hq,band):
    global record
    record=dict(origin=origin,angle=angle,seed=seed,period=period,role=pose,full=hq,
                rig=bool(band or seed in featured),frames=[],regions=[],data={},keep=None)
def start_position():
    record['basis']=len(record['frames'])==0
    record['frames'].append(dict())
def cut_at(tag):
    if record['basis']:record['regions'].append((len(vs),tag))
def joint(tag,base,tip,parent=None,lat=None):
    if not record['rig']:return
    q=Vector(base);v=Vector(tip)-q
    a=Vector(lat)-q if lat is not None else None
    record['frames'][-1][tag]=(q,v,a,parent)
def clean_subject():
    # Remove eyelash fitting helpers and vertices in the shirt armholes
    # which were only used while constructing the stitched outer shell.
    global live_fields
    n=len(vs)
    mask=np.zeros(n,'?')
    for face in fs:
        for ix in face:mask[ix]=1
    if not mask.all():
        keep=np.where(mask)[0]
        record['keep']=keep
        back=np.cumsum(mask)-1
        old=vs[:]
        vs[:]=[old[i] for i in keep]
        if 'Cap start' in record['data']:record['data']['Cap start']=int(back[record['data']['Cap start']])
        for ear in ('Lobe R','Lobe L'):
            if ear in record['data']:
                j,q,r=record['data'][ear]
                assert mask[j] and mask[q:q+r].all()
                record['data'][ear]=[int(back[j]),int(back[q]),r]
        idx=back.tolist()
        fs[:]=[tuple(idx[i] for i in f) for f in fs]
        if live_fields is not None:
            j,colors=live_fields
            live_fields=(int(back[j]),colors[mask[j:j+len(colors)]])
        record['regions']=[(int(back[k-1]+1) if k else 0,name) for k,name in record['regions']]
    record['regions'].append((len(vs),'End'))
def save_subject(ob):
    for tag,val in record['data'].items():ob[tag]=val
    ob['Detail']='Concert' if ob.name.startswith('Live') else 'Portrait' if record['full'] else 'Gallery'
    if not record['full']:add_linked_portrait(ob,record)
    areas={}
    for (k,label),(j,_) in zip(record['regions'],record['regions'][1:]):
        if j>k:areas.setdefault(label,[]).append([k,j])
    record['parts']=areas
    # Selection sets stay available through Object Data Properties.
    for label,segments in areas.items():
        if label.startswith('Panel'):continue
        vg=ob.vertex_groups.new(name='Select | '+label)
        for a,b in segments:vg.add(list(range(a,b)),1.,'REPLACE')
    if record['rig']:rig_queue.append((ob,record))
def fit_hair(first,front,W,body,width,hoodie,profile,dip,lift,twist,scale,fx,fy,baseX,baseY,baseZ):
    # Fit the fall of a bundle, not individual random hairs, to the instantaneous
    # chest and shoulder envelope. Preserve volume in front and behind the coat.
    if first>=len(vs):return
    points=np.asarray(vs[first:],float)
    H=(points[:,2]-baseZ)/scale+dip-lift
    use=np.where(H<1.553)[0]
    if len(use)==0:return
    P=points[use]
    h=H[use];m=np.minimum(1.,np.maximum(0.,(h-.922)/.51))
    a=twist*m
    x0=(P[:,0]-baseX)/scale;y0=(P[:,1]-baseY)/scale
    z1=body(0,0,1.45);z2=body(0,0,1.46);z0=body(0,0,.922)
    x=x0*fy-y0*fx-(z0[0]+(z1[0]-z0[0])*m)
    y=x0*fx+y0*fy-(z1[1]+(z2[1]-z1[1])*100*(h-1.45))
    X=np.cos(a)*x+np.sin(a)*y
    Y=np.cos(a)*y-np.sin(a)*x
    rad=np.interp(h,[1.16,1.26,1.31,1.368,1.415,1.457,1.48,1.5,1.534,1.553],
                    [.144,.168,.168,.151,.136,.112,.096,.079,.058,.047] if front else
                    [.139,.147,.143,.137,.129,.112,.104,.089,.068,.052])
    if hoodie and not front:rad+=.057*np.minimum(1,np.maximum(0,(1.534-h)/.052))
    rad*=1-np.minimum(.118,.118*(X/.135)**2)
    sig=1 if front else -1
    # Smooth positive offset. At an oblique angle use a little side clearance.
    miss=rad-Y*sig
    depth=.5*(miss+np.sqrt(miss**2+.000075))
    w=np.clip((1.553-h)/.047,0,1);w=w*w*(3-2*w)
    dy=w*sig*depth
    dx=-dy*np.sin(a);dy=dy*np.cos(a)
    points[use,0]+=(dx*fy+dy*fx)*scale
    points[use,1]+=(dy*fy-dx*fx)*scale
    vs[first:]=points.tolist()
def swept_hand(goal,elbow,d,palm_side,phone_side,pose,skin,size,loft,unit,frame,gesture=None):
    # Individual knuckles and rounded fingers at gallery distance.
    V=Vector
    along=(V(goal)-V(elbow)).normalized()
    # A continuous transported frame avoids a pole flip on a raised arm.
    q=V((.012*d,.479,-.878)).normalized().rotation_difference(along)
    sid=q@V((d,0,0))
    sid=(sid-sid.dot(along)*along).normalized()
    upv=along.cross(sid).normalized()
    if gesture:
        thumb,inward,kind=gesture
        sid=-d*thumb
        upv=inward
    O=V(goal)
    def pp(t,w,n):return O+(t*along+sid*w+upv*n)*size
    loft([[pp(t,cos(k*tau/8)*r,sin(k*tau/8)*r*b) for k in range(8)]
           for t,r,b in [(-.092,.029,1.),(-.053,.032,.771),(-.016,.041,.59),(.018,.041,.48),(.028,.034,.47)]],skin)
    curl=.67 if d in (palm_side,phone_side) else .08 if pose in ('cheer','clap') else .245
    for j in range(5):
        thumb=j==4
        p0=(j-1.5)*.0179
        length=[.061,.074,.07,.058,.065][j]
        radius=.0113 if thumb else (.0089 if j==3 else .0095)
        bend=curl+.098*sin(j*5+frame)
        if gesture:
            bend=(1.28 if kind=='fist' or (kind=='one' and j!=3) else .48 if kind=='loose' else .76 if kind=='curl' else .07)+.049*sin(j*5+frame)
        ring=[]
        for u,rr in [(0,1.),(.43,1.008),(.882,.873),(1.,.401)]:
            t=(-.039 if thumb else .015)+u*length*(1-.52*u*bend)
            w=.03+(.027-.011*u)*u if thumb else p0*(1+u*.12)
            base=(.031*u+.002 if thumb else .002)+u*u*bend*.044
            if gesture:
                w*=-d
                if thumb and kind in ('one','fist'):base-=.031*u*u
            count=5
            ring.append([pp(t,w+radius*rr*f,base+radius*rr*g) for f,g in unit(count)])
        loft(ring,skin)
loadfile('patrons.py')
loadfile('skeleton.py')
