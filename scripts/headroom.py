"""Fit selected ends against the animated shoulders and hoods.
Work in millimetres above the collar. The moving torso defines the directions
for the non-rigged hair. The head takes the local correction through the
skin when a visitor has a skeleton. Preserve the pose keys and UV layout.
"""
import numpy as np
from drape import smooth,unit,coordinates,Pattern
import sidefit

def local(p,cut):
    rim=p[cut.torso[-cut.n:]].astype(float)
    c=rim.mean(0)
    x=unit((rim[:,:2]*cut.a[:,0,None]).sum(0))
    y=np.array([-x[1],x[0]])
    axes=np.array([[*x,0.],[*y,0.],[0.,0.,1.]])
    return c,axes

FRONT={8,100,189,444,130,194,217,218,249,290,448,471,499,739,857,907,1062}
HOOD={423,506,514,630,864,871,1097}
BACK={670:20.,1006:26.}
NAPE={980}
SUBJECTS={99,150,418,766}|FRONT|HOOD|set(BACK)|NAPE

def trim(p,cut,ids,n):
    c,a=local(p,cut)
    local_points=(p[ids]-c)@a.T*(1000./cut.s)
    x,y,z=local_points.T
    offset=np.zeros_like(local_points)
    dx,dy,dz=offset.T
    if n in FRONT:
        # Sweep the loose locks inwards along the chest. Leave the part and
        # hairline above the ear in place.
        amt=20. if n!=218 else 26.
        drawn=smooth((abs(x)-40.)/55.)*smooth((y+5.)/77.)*smooth((111.-z)/102.)
        dx-=np.sign(x)*amt*drawn
        dy+=amt*.62*drawn
    if n==150:
        # Leave the fingertips outside the head during a high wave.
        # Open the gesture about the right elbow for the raised poses.
        arm=np.where(cut.z=='Arm.R')[0].reshape(7,12)
        hand=np.where(cut.z=='Fingers.R')[0]
        xh=((p[hand]-c)@a[0]).min()/cut.s
        t=.172*smooth((.27-xh)/.144)
        co,si=np.cos(t),np.sin(t)
        rot=a.T@np.array([[co,0.,si],[0.,1.,0.],[-si,0.,co]])@a
        joint=p[arm[3]].mean(0)
        move=np.r_[arm[4:].ravel(),hand]
        p[move]=(p[move]-joint)@rot.T+joint
        v=p[arm[3]]-joint
        p[arm[3]]+=.5*(v@rot.T-v)
    if n in (418,766):
        w=smooth((89.-z)/134.)*smooth((y+3.)/99.)*smooth((x-19.)/69.)
        dy-=22.*w
    if n==99:
        w=smooth((103.-z)/122.)*smooth((y+12.)/86.)*smooth((x-32.)/56.)
        dx+=8.*w
        dy-=6.*w
    if n in HOOD:
        # Gentle lift over the rolled hood at the back of the neck.
        rear=smooth((22.-y)/69.)
        up=smooth((87.-z)/125.)*rear
        dz+=23.*up
        cover=np.interp(z+dz,[-210,-128,-40,-12,5,29,49,84],[173.,184.,183.,171.,160.,132.,85.,0.])
        overlap=y+cover
        dy-=rear*(.82*.5*(overlap+np.sqrt(overlap*overlap+16.)) + 17.*smooth((66.-z)/110.))
        if n==864:
            dy-=20.*smooth((82.-z)/78.)*rear
            dz+=22.*smooth((76.-z)/68.)*rear*smooth((85.-abs(x))/50.)
            # Right hand lifts a drink across the front.
            w=smooth((102.-z)/126.)*smooth((y+8.)/73.)
            dx-=np.sign(x)*5.*w*smooth((abs(x)-42.)/50.)
            dy-=40.*w*smooth((x-5.)/65.)
            dz+=71.*w
    if n in BACK:
        dy-=smooth((35.-z)/125.)*smooth((17.-y)/95.)*BACK[n]
    if n in NAPE:
        dz+=17.*smooth((70.-z)/61.)
    p[ids]+=offset@a*(cut.s*.001)

def refit(ob):
    if not ob.name.startswith('Fan '):return False
    number=int(ob.name.split()[1])
    if number not in SUBJECTS:return False
    if 'Lock clearance' in ob:return True
    cut=Pattern(ob)
    ids=np.flatnonzero(cut.z=='Hair')
    me=ob.data
    for b in [me.vertices,*[key.data for key in me.shape_keys.key_blocks]]:
        p=coordinates(b)
        trim(p,cut,ids,number)
        b.foreach_set('co',p.ravel())
    me.update()
    ob['Lock clearance']='Loose ends / collar and upper sleeves'
    return True

def fit(scene,whole=True):
    targets=set()
    for ob in scene.objects:
        if refit(ob):targets.add(int(ob.name.split()[1]))
    if whole:assert targets==SUBJECTS
    print('Collar fittings',len(targets),flush=True)
