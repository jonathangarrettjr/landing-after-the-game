"""Form the inside of short sleeve hems on the finished, moving figures.
After fitting the hem, ease contact under the arm in the marked poses.
The band has stitched single-surface cuffs and needs no folded edge.
"""
from sleeve_fit import anatomy,relevant
from joint_space import Dressing,garment_period
from drape import coordinates
import numpy as np
def turnback(p):
    # Follow the visible edge before turning back over the inside face.
    rim=p[:,-3]
    shoulder=p[:,-4]
    def push(q,m):
        r=q-q.mean(1,keepdims=True)
        return q-r*(m/np.linalg.norm(r,axis=2,keepdims=True).clip(.01))
    delta=shoulder-rim
    length=np.linalg.norm(delta,axis=-1).mean(1).clip(.004)
    t=np.minimum(.85,.0067/length)[:,None,None]
    p[:,-2]=push(rim+delta*t*.12,.00150)
    p[:,-1]=push(rim+delta*t,.00216)

def tuck(lip,arms):
    # Hold the hidden edge inside the turn. Match the side planes of
    # the polygonal opening, without moving the skin toward the elbow.
    def dot(a,b):return np.sum(a*b,axis=2,keepdims=True)
    def unit(a):return a/np.linalg.norm(a,axis=2,keepdims=True).clip(1.e-10)
    centre=lip.mean(1,keepdims=True)
    q=lip-centre
    e=np.roll(q,-1,axis=1)-q
    n=unit(np.cross(q,e).sum(1,keepdims=True))
    planes=unit(np.cross(e,n))
    d=arms-centre
    v=d-dot(d,n)*n
    allowed=dot(q,planes).swapaxes(1,2)-.00272
    factor=(allowed/(v@planes.swapaxes(1,2)).clip(.001)).min(2,keepdims=True)
    return v*np.minimum(factor-1.,0.)

def fit(o):
    if not o.get('Performance seed') or not o.name.startswith("Fan ") or o.get("Inside turn"):
        return 0
    arms=list(anatomy(o))
    if arms[0]['cut']!='short':
        return 0
    assert arms[1]['cut']=='short'
    sl=np.stack([d['cap'][-4:] for d in arms])
    rim=[relevant(d)[1] for d in arms if d['kind']=='rings']
    ids=np.unique(np.concatenate([sl.ravel(),*rim]))
    m=o.data
    storage=[m.vertices]+[k.data for k in m.shape_keys.key_blocks]
    raw=np.stack([coordinates(k) for k in storage])
    posed=raw[:,ids].astype(float)
    if o.get('Rig'):
        d=Dressing(o,ids)
        mats=[]
        stride=garment_period(o)
        frames=len(storage)-2
        for j,v in enumerate(posed):
            M=d.blend(d.skin(1+max(0,j-1)%frames*stride/frames))[d.map]
            v[:]=np.einsum('nij,nj->ni',M[:,:3,:3],v)+M[:,:3,3]
            mats.append(M)
    scale=o['Height m']/1.78
    dv=np.zeros_like(posed)
    for part,end in zip(arms,sl):
        pick=np.searchsorted(ids,end)
        q=posed[:,pick]/scale
        old=q.copy()
        turnback(q)
        dv[:,pick[-2:]]=(q[:,-2:]-old[:,-2:])*scale
        if part['kind']=='rings':
            border=np.searchsorted(ids,relevant(part)[1])
            dv[:,border]=tuck(q[:,-1],posed[:,border]/scale)*scale
    if o.get('Rig'):
        for j,M in enumerate(mats):
            dv[j]=np.einsum('nij,nj->ni',np.linalg.inv(M[:,:3,:3]),dv[j])
    raw[:,ids]+=dv
    for k,row in zip(storage,raw):
        k.foreach_set('co',row.ravel())
    m.update()
    o['Inside turn']='Folded hem • short sleeve'
    return 2

def finish(s):
    total=sum(fit(o) for o in s.objects)
    print('Short sleeves lined',total,flush=True)
    return total

def cap_depth(q,upper,level=8.):
    """Round the concealed ends inside the moving, non-planar cuff.
    Project along the local sleeve slope, using its polygon as a limit.
    Skin past the inner lip stays exactly where it was.
    """
    def dot(a,b):return np.sum(a*b,axis=-1,keepdims=True)
    def unit(a):return a/np.linalg.norm(a,axis=-1,keepdims=True).clip(1.e-10)
    lip=q[:,-1];O=lip.mean(1,keepdims=True);R=lip-O
    edges=np.roll(R,-1,axis=1)-R
    N=unit(np.cross(R,edges).sum(1,keepdims=True))
    side=unit(np.cross(edges,N))
    N=np.where(dot(N,q[:,-3].mean(1,keepdims=True)-q[:,0].mean(1,keepdims=True))<0,-N,N)
    deep=dot(R,N).min(1,keepdims=True)
    x=upper-O
    h=dot(x,N)-deep
    l=level*.001
    u=np.maximum(-h,0.)
    d=u*u/(l+u)
    r=x-dot(x,N)*N
    # Angle of the last two sections of the sleeve, projected
    # onto a plane parallel to the opening.
    s=O-q[:,-4].mean(1,keepdims=True)
    angle=(s-N*dot(s,N))/dot(s,N).clip(.018)
    y=r+angle*d*.71
    ramp=np.clip(u/.012,0.,1.)
    ramp=ramp*ramp*(3.-2.*ramp)
    reach=dot(R,side).swapaxes(1,2)-.0050
    factor=np.minimum(1.,(reach/(y@side.swapaxes(1,2)).clip(.0001)).min(2,keepdims=True))
    y=y*(1.+ramp*(factor-1.))
    return upper+np.where(h<0.,d*N+(y-r),0.)
# Record the actual faces touched in the moving crowd. The Torso list
# gives the shirt vertices at the centre of each pressure point.
# The ease value is the local travel in mm at 1.78 m stature.
# A zero means the deeper fold alone gives the arm enough room.
sites={
    "Fan  044 • Watch": {"L":{"Torso":[3409,3410,3438,3439],"ease":0}},
    "Fan  090 • Drink": {"R":{"Torso":[5245,5273,5274,5300,5301,5302,5303,5328,5329,5330,5331,5356],"ease":16}},
    "Fan  237 • Watch": {"L":{"Torso":[1037,1038,1049,1050,1051],"Shoulder":[1049,1050,1051,1254,1255],"ease":4},"R":{"Torso":[1032,1043,1044,1045],"ease":0}},
    "Fan  246 • Cheer": {"R":{"Sleeve":[3849,3850,3865,3866]}},
    "Fan  247 • Chat": {"L":{"Shoulder":[5351,5352,5353,5376,5703,5704,5705,5706],"Torso":[5322,5323,5324,5350,5351,5352,5353],"ease":10}},
    "Fan  288 • Phone": {"L":{"Torso":[5057,5058,5086,5087],"ease":0}},
    "Fan  322 • Chat": {"R":{"Torso":[1032,1043,1044,1045],"Shoulder":[1044,1045,1055,1134,1135],"ease":0}},
    "Fan  355 • Cheer": {"R":{"Sleeve":[1085,1086,1098]}},
    "Fan  370 • Chat": {"R":{"Torso":[6634,6635,6662,6663,6664,6689,6690,6691,6692],"ease":7}},
    "Fan  430 • Watch": {"R":{"Torso":[3368,3395,3396,3397,3423,3424,3425],"ease":0},"L":{"Torso":[3381,3409,3410,3438,3439],"ease":0}},
    "Fan  461 • Watch": {"R":{"Torso":[1048,1059,1060,1061,1071],"Shoulder":[1060,1061,1071,1150,1151],"ease":0}},
    "Fan  467 • Clap": {"R":{"Sleeve":[6778,6794,6795]}},
    "Fan  474 • Chat": {"R":{"Shoulder":[1060,1071,1150,1151,1161]}},
    "Fan  476 • Watch": {"R":{"Torso":[1048,1059,1060,1061,1071],"Shoulder":[1060,1061,1071,1150,1151],"ease":4},"L":{"Torso":[1053,1054,1065,1066,1067],"Shoulder":[1065,1066,1270,1271],"ease":0}},
    "Fan  574 • Watch": {"L":{"Torso":[1037,1038,1049,1050,1051],"Shoulder":[1049,1050,1051,1254,1255],"ease":0}},
    "Fan  585 • Chat": {"R":{"Torso":[6644,6645,6646,6672,6673,6674,6701],"ease":7}},
    "Fan  588 • Chat": {"L":{"Shoulder":[3044,3045,3046,3249,3250]}},
    "Fan  592 • Drink": {"R":{"Torso":[5113,5140,5141,5142,5168,5169,5170],"ease":0}},
    "Fan  603 • Chat": {"R":{"Shoulder":[5105,5106,5131,5132,5311,5312,5326],"Torso":[5077,5104,5105,5106],"ease":4}},
    "Fan  611 • Transit": {"L":{"Torso":[6632,6633,6660,6661,6662,6689,6690],"ease":4},"R":{"Torso":[6646,6647,6673,6674,6675],"ease":4}},
    "Fan  618 • Transit": {"R":{"Torso":[9510,9553,9554,9555,9596,9597,9598,9599,9641],"ease":7},"L":{"Torso":[9574,9575,9576,9619,9620,9621],"ease":4}},
    "Fan  625 • Chat": {"R":{"Shoulder":[3628,3629,3630,3655,3834,3835,3836]}},
    "Fan  650 • Watch": {"R":{"Shoulder":[1060,1071,1150,1151]},"L":{"Shoulder":[1065,1066,1067,1270,1271],"Torso":[1053,1065,1066],"ease":0}},
    "Fan  669 • Chat": {"R":{"Torso":[5033,5060,5061,5062,5087,5088,5089,5090,5115,5116],"Shoulder":[5089,5090,5116,5295,5296,5297],"ease":7}},
    "Fan  683 • Drink": {"R":{"Shoulder":[3167,3178,3257,3258],"Torso":[3155,3166,3167,3168,3178],"ease":4}},
    "Fan  714 • Drink": {"R":{"Torso":[3155,3166,3167,3168],"ease":4}},
    "Fan  726 • Chat": {"L":{"Torso":[3024,3025,3036,3037,3038],"Shoulder":[3036,3037,3038,3241,3242],"ease":10}},
    "Fan  740 • Chat": {"L":{"Shoulder":[3028,3029,3233,3234]}},
    "Fan  752 • Chat": {"R":{"Torso":[3135,3146,3147,3148,3158],"Shoulder":[3147,3158,3237],"ease":0}},
    "Fan  758 • Chat": {"R":{"Shoulder":[1044,1055,1065,1134,1135,1145]},"L":{"Shoulder":[1050,1051,1254,1255]}},
    "Fan  774 • Drink": {"R":{"Shoulder":[3039,3040,3050,3129,3130],"Torso":[3027,3038,3039,3040,3050],"ease":0}},
    "Fan  827 • Drink": {"L":{"Shoulder":[3044,3045,3046,3249,3250]}},
    "Fan  843 • Phone": {"R":{"Torso":[5128,5155,5156,5157,5182,5183,5184,5185,5211],"ease":7}},
    "Fan  848 • Chat": {"R":{"Shoulder":[3628,3629,3655,3834,3835]}},
    "Fan  851 • Chat": {"L":{"Shoulder":[5282,5283,5284,5635,5636],"Torso":[5254,5255,5282,5283,5284],"ease":1}},
    "Fan  852 • Phone": {"R":{"Torso":[5012,5039,5040,5041,5066,5067,5068,5069,5094,5095,5096,5097,5123],"ease":10}},
    "Fan  855 • Chat": {"R":{"Torso":[5065,5066,5092,5093,5094,5120,5121,5122,5123,5148],"ease":7}},
    "Fan  859 • Drink": {"L":{"Torso":[5214,5215,5242,5243,5244,5271,5272],"ease":0}},
    "Fan  872 • Chat": {"R":{"Torso":[3596,3623,3624,3625,3651],"ease":0},"L":{"Torso":[3581,3609,3610,3611,3637,3638,3639],"ease":4}},
    "Fan  874 • Watch": {"L":{"Torso":[3445,3446,3473,3474,3475,3501,3502,3503],"ease":0},"R":{"Torso":[3432,3459,3460,3461,3487,3488,3489],"ease":0}},
    "Fan  876 • Phone": {"L":{"Torso":[4989,4990,5017,5018,5019],"ease":4}},
    "Fan  890 • Chat": {"R":{"Shoulder":[1060,1061,1071,1150,1151]}},
    "Fan  902 • Chat": {"L":{"Torso":[6667,6668,6696,6697],"ease":4}},
    "Fan  909 • Chat": {"R":{"Shoulder":[1060,1071,1081,1150,1151,1161]}},
    "Fan  932 • Chat": {"R":{"Shoulder":[5137,5163,5164,5186,5343,5344,5357,5358],"Torso":[5081,5108,5109,5110,5136,5137,5138,5139,5164],"ease":10}},
    "Fan  935 • Chat": {"L":{"Torso":[3409,3437,3438],"ease":0}},
    "Fan  940 • Chat": {"L":{"Torso":[3501,3502,3529,3530,3531,3557,3558,3559],"ease":4},"R":{"Torso":[3516,3542,3543,3544,3545,3570,3571],"Shoulder":[3544,3571,3750],"ease":0}},
    "Fan  946 • Drink": {"R":{"Torso":[5173,5200,5201,5228],"ease":0}},
    "Fan  957 • Chat": {"R":{"Torso":[3420,3421,3448,3449],"ease":0}},
    "Fan  960 • Chat": {"R":{"Torso":[5097,5123,5124,5125,5126,5151,5152,5153,5154,5179,5180],"Shoulder":[5153,5179,5180,5359,5374],"ease":4}},
    "Fan  966 • Chat": {"R":{"Shoulder":[3027,3038,3117,3118]}},
    "Fan  976 • Transit": {"L":{"Torso":[9192,9193,9237,9238,9282],"ease":4}},
    "Fan  977 • Transit": {"L":{"Torso":[8661,8662,8705,8706,8707],"ease":4}},
    "Fan  978 • Transit": {"R":{"Torso":[9466,9509,9510,9511,9552,9553,9554,9555,9597],"ease":7}},
    "Fan  985 • Transit": {"L":{"Torso":[6704,6732,6733,6734,6760,6761,6762],"ease":7},"R":{"Torso":[6690,6717,6718,6719,6744,6745,6746,6747,6773],"ease":13}},
    "Fan  991 • Transit": {"R":{"Torso":[9290,9333,9334,9335,9376,9377,9378,9379,9421],"ease":7}},
    "Fan  999 • Chat": {"L":{"Torso":[3453,3454,3481,3482,3483,3509,3510,3511],"ease":4},"R":{"Torso":[3468,3495,3496,3497,3523],"ease":0}},
    "Fan  1007 • Chat": {"L":{"Torso":[3537,3538,3564,3565,3566,3567,3593,3594,3595],"Shoulder":[3594,3595,3596,3947,3948],"ease":4},"R":{"Torso":[3524,3551,3552,3553,3578,3579,3580,3581,3607],"ease":4}},
    "Fan  1013 • Chat": {"R":{"Torso":[3436,3437,3463,3464,3465],"ease":0},"L":{"Shoulder":[3477,3478,3479,3480,3830,3831,3832,3845],"Torso":[3448,3449,3450,3476,3477,3478,3479],"ease":10}},
    "Fan  1017 • Chat": {"R":{"Shoulder":[5209,5210,5211,5236,5415,5416,5417],"Torso":[5181,5208,5209,5210,5236],"ease":4}},
    "Fan  1020 • Chat": {"L":{"Torso":[5195,5223,5224],"Shoulder":[5222,5223,5224,5225,5575,5576,5577],"ease":0}},
    "Fan  1022 • Chat": {"L":{"Torso":[3564,3565,3566,3593,3594,3595],"Shoulder":[3593,3594,3595,3946,3947],"ease":4},"R":{"Torso":[3524,3552,3553,3579,3580,3581,3607],"Shoulder":[3580,3606,3607,3786,3801],"ease":4}},
    "Fan  1045 • Chat": {"L":{"Shoulder":[2972,2973,2974,3177,3178,3188],"Torso":[2960,2961,2972,2973,2974],"ease":13}},
    "Fan  1110 • Chat": {"R":{"Torso":[5129,5156,5157,5158,5184,5185,5186,5212],"ease":0}},
    "Fan  1121 • Watch": {"L":{"Shoulder":[1137,1138,1342,1343]}},
}

def sew(o):
    from sidefit import regions,section
    from sleeve_fit import unit
    if o.name not in sites or o.get("Sleeve clearance"):return {}
    assert o.get("Performance seed") and o.data.shape_keys
    s=o['Height m']/1.78
    m=o.data
    torso,both=section(m,regions(o)=='Coat')
    todo=[]
    full=[torso,both.ravel()]
    for part in anatomy(o):
        tag=part['tag']
        if tag not in sites[o.name]:continue
        mark=sites[o.name][tag]
        skip=o.get('Rig') or o['Role']=='transit' or (part['kind']=='mesh' and 'Sleeve' not in mark)
        if part['cut']=='short' and not skip:
            ids=part['mesh'][part['rank']<=3] if part['kind']=='mesh' else part['arm'][:len(part['cap'][0])*3]
            full.append(ids)
        else:ids=np.array([],dtype=int)
        todo.append((tag,part,ids,mark))
    keep=np.unique(np.concatenate(full))
    storage=[m.vertices]+[k.data for k in m.shape_keys.key_blocks]
    poses=np.stack([coordinates(k) for k in storage])
    bind=poses[:,keep].astype(float)
    world=bind.copy()
    if o.get('Rig'):
        dr=Dressing(o,keep)
        stride=garment_period(o)
        frames=len(storage)-2
        mats=[]
        for j,v in enumerate(world):
            M=dr.blend(dr.skin(1+max(0,j-1)%frames*stride/frames))[dr.map]
            v[:]=np.einsum('nij,nj->ni',M[:,:3,:3],v)+M[:,:3,3]
            mats.append(M)
    world/=s
    orig=world.copy()
    view=lambda a:np.searchsorted(keep,a)
    chest=orig[:,view(torso)]
    shoulders=orig[:,view(both[:,0])].mean(2)
    edits={}
    for tag,part,ids,marks in todo:
        j='RL'.index(tag)
        cap=orig[:,view(part['cap'])]
        if len(ids):
            edited=cap_depth(cap,orig[:,view(ids)],8.)
            world[:,view(ids)]=edited
        if 'Torso' in marks:
            focus=marks['Torso']
            assert set(focus).issubset(set(torso))
            origin=orig[:,view(np.array(focus))].mean(1,keepdims=True)
            d=shoulders[:,j:j+1]-shoulders[:,1-j:2-j]
            normal=unit(d)
            v=chest-origin
            r=np.sum(v*v,axis=2,keepdims=True)
            scale=marks['ease']*.001
            displace=scale*np.exp(-r/.079**2)
            displace=np.where(displace>=.00005,displace-.00005,0.)
            world[:,view(torso)]-=displace*normal
        edits[tag]=[len(ids),len(marks.get('Torso',[]))]
    delta=(world-orig)*s
    if o.get("Rig"):
        for i,M in enumerate(mats):
            delta[i]=np.einsum('nij,nj->ni',np.linalg.inv(M[:,:3,:3]),delta[i])
    assert np.isfinite(delta).all() and np.max(abs(delta))>0.
    poses[:,keep]=bind+delta
    for k,frame in zip(storage,poses):k.foreach_set('co',frame.ravel())
    m.update()
    o['Sleeve clearance']='Adjusted inside the fold and under the arm'
    return edits

def settle(scene):
    figures=[ob for ob in scene.objects if ob.name in sites]
    assert len(figures)==len(sites)
    n=sum(len(sew(ob)) for ob in figures)
    print('Sleeves checked in motion',n,flush=True)
    return n
