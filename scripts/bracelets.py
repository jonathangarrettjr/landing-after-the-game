"""Fit watch straps and stadium wristbands to the moving skin.

A band has rolled edges over a short length of the forearm. Its hidden
ends can sit just in the skin, but the visible face must stay outside.
The original bracelet thickness is similar to the watch strap, so use
a softer curve and a narrower return on the lighter bands.
"""
import numpy as np
from mathutils.bvhtree import BVHTree
from drape import coordinates, unit
from sidefit import regions

class Band:
    def __init__(self,skin,polys,tape,metal,s,distance):
        self.backward=distance
        self.ease=0.
        self.skin=skin
        self.polys=polys
        tris=np.asarray(polys)
        self.edges=np.unique(np.sort(np.concatenate([tris[:,[0,1]],tris[:,[1,2]],tris[:,[2,0]]]),axis=1),axis=0)
        self.edges=self.edges[(self.edges.min(1)>=239)&(self.edges.max(1)<415)]
        self.nearby=tris[(tris.min(1)>=239)&(tris.max(1)<415)].tolist()
        self.tape=tape
        self.metal=metal
        self.s=s

    def apply(self,p):
        ring=p[self.tape].astype(float)
        count=ring.shape[1]
        scale=self.s
        surface=BVHTree.FromPolygons(p[self.skin].tolist(),self.nearby,all_triangles=True)
        shift=-self.backward*scale*unit(ring[5].mean(0)-ring[0].mean(0))
        ring+=shift
        if len(self.metal):p[self.metal]+=shift
        centres=ring.mean(1)
        start=centres[1]
        finish=centres[-2]
        mid=.5*(start+finish)
        direction=unit(finish-start)
        radial=ring[2]-centres[2]
        radial-=np.outer(radial@direction,direction)
        radial=unit(radial)
        # Trace the skin at both selvedges and along the centre line. Rigid
        # enough to span little hollows, soft enough to follow the ulna.
        samples=[]
        for c in (start,mid,finish):
            row=[]
            for d in radial:
                point,_,_,_=surface.ray_cast(c,d,.086*scale)
                row.append((np.array(point)-c)@d if point is not None else np.nan)
            samples.append(row)
        radii=np.array(samples)/scale
        if not np.isfinite(radii).all() or radii.min()<.004 or radii.max()>.060:
            raise ValueError(('band radii',radii.round(4)))
        watch=bool(len(self.metal))
        high=.00307 if watch else .00265
        bevel=.00058 if watch else .00056
        # Circumscribe the real skin with the flat faces of the clasp.
        # Work from triangles clipped by each end of the band. Testing only
        # the twelve vertices can miss a bump halfway along a flat edge.
        skin=(p[self.skin]-start)/scale
        level=skin@direction
        distance=np.linalg.norm(finish-start)/scale
        keys=self.edges
        k0,k1=keys[:,0],keys[:,1]
        part=np.arange(len(skin))
        blocks=[skin[(level>=0.)&(level<=distance)&(part>=239)&(part<415)]]
        for zpos in (0.,distance):
            use=(level[k0]<=zpos)!=(level[k1]<=zpos)
            a=keys[use,0];b=keys[use,1]
            u=(zpos-level[a])/(level[b]-level[a])
            blocks.append(skin[a]+u[:,None]*(skin[b]-skin[a]))
        sample=np.vstack(blocks)
        edge=unit(radial+np.roll(radial,-1,axis=0))
        u=((sample@direction)/distance)[:,None]
        side=sample@edge.T
        base=side[u[:,0]<.001].max(0)
        tip=side[u[:,0]>.999].max(0)
        top=np.maximum(0.,(side-base-(tip-base)*u).max(0))
        # A gentle arc instead of pressed hollows across tendons.
        allowance=np.stack((base+top,tip+top))
        prev=np.roll(allowance,1,axis=1)
        nxt=np.roll(allowance,-1,axis=1)
        shape=np.maximum(allowance,(prev+allowance*4.+nxt)/6.)
        a,b=shape+high
        a+=self.ease
        widths=np.array([a-bevel,.914*a+.086*b,.091*a+.909*b,b-bevel])
        d1=unit(np.cross(direction,edge))
        other=np.roll(edge,1,axis=0)
        prod=(edge*other).sum(1)
        change=(other*d1).sum(1)
        along=(np.roll(widths,1,axis=1)-widths*prod)/change
        target=ring.copy()
        target[1:5]=centres[1:5,None,:]+scale*(edge*widths[:,:,None]+d1*along[:,:,None])
        target[[0,-1]]=centres[[0,-1],None,:]+(radii[[0,-1],:,None]-.00069)*radial*scale
        p[self.tape]=target
        if watch:
            case=p[self.metal].astype(float)
            back=case[:14].mean(0)
            face=unit(case[14:28].mean(0)-back)
            # Tilt the rigid mount to the taper of the watchband. Its
            # underside must press into the strap without entering the wrist.
            axis=unit(direction-face*(direction@face))
            wing=np.cross(face,axis)
            index=int(np.argmax(radial@face))
            q0=target[2,index];q1=target[3,index]
            taper=np.clip(-((q1-q0)@face)/max(.008,(q1-q0)@axis),-.243,.243)
            tilt=unit(face+axis*taper)
            along=unit(np.cross(wing,tilt))
            # Support the case on the strap along its circumference. Restrict
            # both tests to the footprint of this watch.
            def disk(q):
                item=q-back
                reach=np.square(item@along)+np.square(item@wing)
                return item[(reach<(.0201*scale)**2)&(item@tilt>-.024*scale)]
            cover=disk(target[1:5].reshape(-1,3))
            hand=p[self.skin][220:416]
            exposed=disk(hand)
            raised=(cover@tilt).max()-.00151*scale
            if len(exposed):raised=max(raised,(exposed@tilt).max()+.00112*scale)
            raised=min(raised,(cover@tilt).max()-.00058*scale)
            case[28:42]-=face*.000293*scale
            turn=np.array([face,axis,wing]).T@np.array([tilt,along,wing])
            p[self.metal]=(case-back)@turn+back+raised*tilt

def gather(o):
    if not o.get('Anatomical reach') or o.get('Detail')=='Concert':return []
    m=o.data
    z=regions(o)
    result=[]
    triangles=np.empty((len(m.loop_triangles),3),'i')
    m.loop_triangles.foreach_get('vertices',triangles.ravel())
    low,high=triangles.min(1),triangles.max(1)
    n=20 if o.get('Rig') else 12
    for end in ('.R','.L'):
        fingers=np.flatnonzero(z=='Fingers'+end)
        if len(fingers)!=1649:continue
        start=int(fingers[0])-372;stop=int(fingers[-1])+1
        assert stop-start==2021
        skin=slice(start,stop)
        polys=(triangles[(low>=start)&(high<stop)]-start).tolist()
        for j in range(2):
            begin=stop+j*6*n
            after=begin+n*6
            if after>len(z) or not np.all(z[begin:after]=='Arm'+end):break
            section=triangles[(low>=begin)&(high<after)]
            if len(section)!=10*n or section.min()!=begin or section.max()!=after-1:break
            metal=np.empty(0,int)
            if after+55<len(z) and z[after+55]=='Arm'+end:
                window=triangles[(low>=after)&(high<after+56)]
                if len(window)==104 and window.max()==after+55:metal=np.arange(after,after+56)
            path=np.arange(begin,after).reshape(6,n)
            shift=.022 if o['Role']=='drink' else .011 if o['Role']=='phone' else 0.
            result.append(Band(skin,polys,path,metal,float(o['Height m'])/1.78,shift))
            if len(metal):
                # The elbow of this raised glass has a slightly deeper bend
                # during the sip. Ease the upper edge during the turn.
                if int(o['Performance seed'])==3565:result[-1].ease=.00137
                break
    return result

def fit(o):
    bands=gather(o)
    if not bands:return 0
    assert not o.get('Wrist fitting')
    m=o.data
    for block in [m.vertices]+[k.data for k in m.shape_keys.key_blocks]:
        p=coordinates(block)
        try:
            for b in bands:b.apply(p)
        except ValueError as error:
            print('Wrist sizes',o.name,o.get('Performance seed'),flush=True)
            raise error
        block.foreach_set('co',p.ravel())
    from timepiece import plate
    plate(o,bands)
    m.update()
    o['Wrist fitting']=len(bands)
    return len(bands)
