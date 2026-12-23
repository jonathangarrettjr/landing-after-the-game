"""Tension and bind a single leather strap around the fitted jersey.
Work in each pose's hip coordinate system at tailoring scale. The upper run
stays on the shoulder. Both buckles and all stitches follow the webbing.
"""
import numpy as np
from math import sin,cos
from mathutils.bvhtree import BVHTree

def unit(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1.e-9)
def ortho(x):
    return np.array([-x[1],x[0],0.])
def smooth(x):
    a=np.clip(x,0.,1.)
    return a*a*(3-2*a)
def across(flag):
    if flag:return 32
    return 16

# Wardrobe call sheet, by original actor seed. A belt bag keeps the long
# strap out of hoods and long sleeves and off the lap when eating.
BELTS=frozenset((-614435506236,
    7220, 11838, 10286, 80744, -773456853658, 602066835994, 132623, 
    132620, 679334919992, -454364686145, -428397241654, 191811694406, 36828, 36536, 
    36518, 8480,
))
COLLARS=frozenset((
     175953, 174833, 4598, -1017595218706, -1948462987211, 164, -431985671494, 
    -12686010496, -642602573878, 670771291664, -140939121478, -113386296718, -871079151334, 24968, 
    8354, -308786126080, 655388082710,
))
INBOARD=frozenset((175953,164,-642602573878,-140939121478,-113386296718))

LOW=frozenset((132623,11838,10286,-773456853658,602066835994,679334919992,-428397241654))
class Strap:
    def __init__(self,fit,faces=None):
        self.fit=fit
        self.d=1. if fit.seed%2==0 else -1.
        if faces is None:
            mesh=fit.object.data
            faces=np.empty((len(mesh.loop_triangles),3),'i')
            mesh.loop_triangles.foreach_get('vertices',faces.ravel())
        # Only the torso is needed. Ignore the sleeve and both armholes.
        n=fit.n;torso=fit.torso
        self.stations=torso
        use=(faces.min(1)>=torso[0])&(faces.max(1)<=torso[-1])&(faces.max(1)>=torso[n])
        tris=faces[use]-torso[0]
        assert np.array_equal(torso,np.arange(torso[0],torso[-1]+1))
        self.polys=tris.tolist()
        self.high=fit.seed in COLLARS
        self.belt=fit.seed in BELTS
        if self.high or self.belt:
            self.worn=np.r_[torso,fit.extras,fit.sleeves.ravel() if self.high and fit.seed not in INBOARD else np.empty(0,int)]
            pick=np.full(len(fit.z),-1,'i')
            pick[self.worn]=np.arange(len(self.worn))
            tri=pick[faces]
            self.side=tri[(tri>=0).all(1)].tolist()
        bag=fit.bag
        self.case=bag[:-1342]
        self.strap=bag[-1342:-846].reshape((62,8))
        self.thread=bag[-846:-114].reshape((2,61,2,3))
        self.loop=bag[-114:-58].reshape((4,2,7))
        self.anchors=bag[-58:]
        self.seam=np.array([[-.012,-.0011],[-.0108,-.0017],[.0108,-.0017],[.012,-.0011],[.012,.0011],[.0108,.0017],[-.0108,.0017],[-.012,.0011]])
        self.station=across(fit.rig)
        assert len(self.case)==(1954 if fit.rig else 750)
        # The zipper runs parallel to the body of the case. Carry the bag
        # against the hip with the inside face tangent to the lower garment.
        self.out=np.array([self.d*sin(.493),cos(.493),0.])
        self.inside=(np.arange(self.station//2,self.station)[None,:]+self.station*np.array([1,2,3,4,5])[:,None]).ravel()


    def at_waist(self,tree,read,write,center):
        """Run the smaller cases along the belt, clear of a long sleeve or
        a tall collar. Shape the belt over the garment and front pocket."""
        g=self.fit; d=self.d
        tilt=.063*d
        across=np.array([cos(tilt),-sin(tilt),0.])
        fwd=np.array([sin(tilt),cos(tilt),0.])
        up=np.array([0.,0.,1.])
        level=.228 if g.hood else .178 if g.seat else .146
        if g.seed in LOW:level=.125
        if g.seed in (602066835994,10286):level=.066
        if g.seed==80744:level=.035
        if g.seed==132623:level=.104
        cv=center(level)
        # The case and fasteners use the same rigid motion and scale.
        rows=read(self.case[:7*self.station]).reshape(7,self.station,3)
        k=self.station//4
        A=unit(rows[3,0]-rows[3,2*k]);B=rows[3,k]-rows[3,3*k]
        C=unit(np.cross(A,B));B=unit(np.cross(C,A))
        view=np.array([A,B,C]).T@np.array([across,fwd,up])
        ctr=rows[3].mean(0)
        width=.815 if g.hood else .888
        def assemble(part):
            return (read(part)-ctr)@view*width+cv+(-.024 if g.seed==10286 else .02)*d*across
        box=assemble(self.case)
        tests=box[self.inside]
        dist=.109
        for v in tests:
            loc,_,_,_=tree.ray_cast(v+.274*fwd,-fwd,.4)
            if loc is not None:dist=max(dist,(np.asarray(loc)-v)@fwd+.0087)
        if g.seed in LOW:dist+=.005
        travel=dist*fwd
        write(self.case,box+travel);write(self.anchors,assemble(self.anchors)+travel)
        tab=assemble(self.strap[[0,-1]]).mean(1)+travel
        q=np.empty((62,3))
        q[0],q[-1]=tab
        def shadow(v):
            r=v-center(v[2])
            return np.arctan2(-d*r[0],r[1])
        a,b=shadow(tab[0]),np.pi*2.+shadow(tab[-1])
        # The run around the back has a small amount of slack at centre
        # back, with the webbing kept flat by the buckle on the front.
        radial=np.empty((62,3))
        for i in range(62):
            f=i/61
            angle=a+(b-a)*f
            n=np.array([-d*sin(angle),cos(angle),0.])
            radial[i]=n
            if i in (0,61):continue
            z=tab[0,2]*(1.-f)+tab[1,2]*f-(.017 if g.seed in LOW else .022)*np.sin(f*np.pi)
            pivot=center(z)
            edge=.087
            for off in [-.014,-.007,0.,.007,.014]:
                loc,_,_,_=tree.ray_cast(pivot+.316*n+off*up,-n,.325)
                if loc is not None:edge=max(edge,(np.asarray(loc)-pivot)@n+(.0108 if g.seed in LOW else .0075 if g.seed==80744 else .0064))
            q[i]=pivot+n*edge
        # Lay the webbing tightly around the corners without cutting through
        # them. Solve a minimum-length strip outside the radial envelope.
        arc=np.arange(1,61)
        front=q[arc].copy()
        for _ in range(23):
            trial=q[arc]+.376*(q[arc-1]+q[arc+1]-2.*q[arc])
            gap=np.maximum(0.,((front-trial)*radial[arc]).sum(1))
            q[arc]=trial+radial[arc]*gap[:,None]
        tangent=unit(np.diff(q[np.r_[0,np.arange(len(q)),len(q)-1]],axis=0))
        tangent=unit(tangent[:-1]+tangent[1:])
        wide=unit(np.cross(radial,tangent))
        norm=unit(np.cross(tangent,wide))
        new=q[:,None,:]+wide[:,None,:]*self.seam[None,:,0,None]+norm[:,None,:]*self.seam[None,:,1,None]
        self.bind(new,read,write)

    def adjust(self,model):
        g=self.fit
        hip=model[g.belt[0 if not g.skirt else 3]]
        origin=hip.mean(0)
        edge=hip[0]-hip[len(hip)//2]
        edge[2]=0.;x=unit(edge)
        view=np.stack([x,ortho(x),[0,0,1.]],axis=1)
        s=g.s
        def read(idx):return (model[idx]-origin)@view/s
        def write(idx,v):model[idx]=v@(view.T*s)+origin
        shape=read(self.stations)
        tree=BVHTree.FromPolygons(shape.tolist(),self.polys,all_triangles=True)
        contour=shape[:len(g.rows)*g.n].reshape((-1,g.n,3)).mean(1)
        top=contour[-1]
        def center(z):
            delta=np.clip((z-top[2])/.186,0.,1.)
            upper=shape[-g.n:].mean(0)-top
            return np.array([np.interp(z,contour[:,2],col)+delta*u for col,u in zip(contour.T[:2],upper[:2])]+[z])
        if g.seed==80744:
            # Leave room between the relaxed elbow and the belt when this
            # visitor turns. Ease arm, sleeve and hand together from the yoke.
            # All displacements here are in the live skeleton's bind space.
            ids=np.r_[g.sleeves[0].ravel(),np.flatnonzero(np.isin(g.z,['Arm.R','Fingers.R']))]
            part=read(ids)
            part[:,0]+=smooth((.384-part[:,2])/.223)*.047
            write(ids,part)
        if self.high or self.belt:
            cover_tree=BVHTree.FromPolygons(read(self.worn).tolist(),self.side,all_triangles=True)
        if self.belt:
            self.at_waist(cover_tree,read,write,center)
            return
        def distance(v):
            loc,n,k,a=tree.find_nearest(v)
            y=np.asarray(n)
            return (v-np.asarray(loc))@y,y
        def pin(z,v):
            x=read(z);write(z,x+v)
        # The two tabs are held inside the piped top edge. Lift the case
        # above bent legs. Shift rigidly as a whole, including the zip pull.
        travel=np.array([0.,0.,.095 if g.seat else .0])
        inner=read(self.case[self.inside.reshape(-1,self.station//2)])
        # The lower-detail case has only sixteen stations. Include middle
        # sections so the flat facets of the case stay clear of the ribs.
        if self.station==16:
            inner=np.concatenate([inner,(inner[:,1:]+inner[:,:-1])*.5],axis=1)
            inner=np.concatenate([inner,(inner[1:]+inner[:-1])*.5],axis=0)
        test=inner.reshape((-1,3))
        for _ in range(4):
            cloud=test+travel
            samples=[distance(v) for v in cloud]
            gap=min((d for d,n in samples if n@self.out>.35),default=.0018)
            if abs(gap-.0027)<.00021:break
            travel+=self.out*np.clip((.00271-gap)*1.033,-.012,.016)
        pin(self.case,travel);pin(self.anchors,travel)
        old=read(self.strap)
        q=old.mean(1)
        q[0]+=travel;q[-1]+=travel
        # Keep the existing shoulder arc. Run a taut diagonal from the
        # collar to the forward tab. At the back, a travelling angle about
        # the body lays out the strip in an unbroken sweep to the rear tab.
        forward=np.array([0.,1.,0.])
        for k in range(1,14):
            t=k/14.
            p=q[0]+(q[14]-q[0])*t
            start=center(p[2]);start[0]=p[0]
            loc,n,_,_=tree.ray_cast(start,forward,.274)
            if loc is not None:p[1]=max(p[1],loc.y+.0064)
            q[k]=p
        def az(v):
            t=v-center(v[2])
            return np.arctan2(t[0]*self.d,-t[1])
        first=az(q[41]);end=az(q[-1])
        for k in range(42,61):
            t=(k-41)/20.
            a=first+(end-first)*t
            p=q[41]+(q[-1]-q[41])*t
            start=center(p[2])
            direction=np.array([self.d*sin(a),-cos(a),0.])
            loc,n,_,_=tree.ray_cast(start,direction,.324)
            if loc is None:
                p=start+(.158-.031*abs(direction[1]))*direction
            else:p=np.asarray(loc)+.0065*direction
            q[k]=p
        # Alternate smoothing and unilateral contact. The strap may bridge
        # the hollow above a waist, but it should not enter the fabric.
        move=np.r_[1:14,42:61]
        shoulder=np.arange(14,42)
        upper=unit(old[:,4:].mean(1)-old[:,:4].mean(1))
        for i in shoulder:
            dist,n=distance(q[i])
            q[i]+=max(0.,.0051-dist)*n
        if self.high:
            # A folded collar projects above the knit. Ride just outside
            # the flap, rolling the outer edge over the shoulder.
            nx=unit(old[:,4]-old[:,7])
            amount=smooth((shoulder-14)/5.)*smooth((39-shoulder)/6.)
            q[shoulder,0]-=(.018 if g.seed not in INBOARD else -.040 if g.seed==164 else -.029 if g.seed==-140939121478 else -.009)*self.d*amount
            extra=[]
            for i in shoulder:
                n=upper[i]
                cover=-.024
                for j in (-.013,-.007,0.,.007,.013):
                    v=q[i]+j*nx[i]
                    pt,_,_,_=cover_tree.ray_cast(v+.064*n,-n,.115)
                    if pt is not None:cover=max(cover,(np.asarray(pt)-v)@n+.0066)
                extra.append(cover)
            height=np.asarray(extra)
            original=height.copy()
            for _ in range(14):
                height=np.maximum(original,.41*(np.r_[0.,height[:-1]]+np.r_[height[1:],0.])+.18*height)
            q[shoulder]+=height[:,None]*upper[shoulder]
        for it in range(18):
            q[move]+=.412*(q[move-1]+q[move+1]-2.*q[move])
            for i in move:
                dist,n=distance(q[i])
                gap=.0075 if i<14 else .0087 if g.seed==655388082710 else .00634
                if dist<gap:q[i]+=(gap-dist)*n
        tangent=unit(np.diff(q[np.r_[0,np.arange(len(q)),len(q)-1]],axis=0))
        tangent=unit(tangent[:-1]+tangent[1:])
        # Transport the cross section with the surface normal as a guide.
        # The original grain and shoulder remain fixed at both ends.
        normal=unit(old[:,4:].mean(1)-old[:,:4].mean(1))
        for j in np.r_[0:14,42:62]:
            d,n=distance(q[j])
            neck=unit(np.r_[q[j,:2]-center(q[j,2])[:2],0.])
            if n@neck<.4:n=neck
            normal[j]=unit(n*.7+neck*.3)
        for _ in range(3):
            normal[move]=unit(.55*normal[move]+.225*(normal[move+1]+normal[move-1]))
        axis=unit(np.cross(normal,tangent))
        normal=unit(np.cross(tangent,axis))
        blend=np.ones(62)
        blend[14:42]=0.
        blend[13]=blend[42]=.72
        blend[12]=blend[43]=.95
        # Reposition entire sections near an obstruction, not just the two
        # vertices on one side. Keep a constant 24 mm cut across the webbing.
        for j in range(1,61):
            a=axis[j]
            n=normal[j]
            closest=min(distance(q[j]+a*u-.0017*n)[0] for u in (-.012,0.,.012))
            if closest<.0018:
                adj=max(.54,distance(q[j])[1]@n)
                q[j]+=min(.009,(.0018-closest)/adj)*n
        bar=q[:,None,:]+axis[:,None,:]*self.seam[None,:,0,None]+normal[:,None,:]*self.seam[None,:,1,None]
        fix=old+(q-old.mean(1))[:,None,:]
        new=fix+(bar-fix)*blend[:,None,None]
        self.bind(new,read,write)

    def bind(self,new,read,write):
        write(self.strap,new)
        # Remount both lines of waxed thread and the buckle on the edges.
        side=unit(new[:,4]-new[:,7])
        front=unit(new[:,4:].mean(1)-new[:,:4].mean(1))
        centre=new.mean(1)+.00166*front
        lines=np.array([centre-.0091*side,centre+.0091*side])
        thread=read(self.thread)
        oldrow=thread.mean(-2)
        target=np.stack([lines[:,:-1],lines[:,1:]],axis=2)
        write(self.thread,thread+(target-oldrow)[:,:,:,None,:])
        pins=read(self.loop)
        long=lines[:,10:12].copy()
        fly=long[1]-long[0]
        long[0]-=.253*fly;long[1]+=.253*fly
        goal=np.concatenate([long.transpose((1,0,2)),long],axis=0)
        write(self.loop,pins+(goal-pins.mean(2))[:,:,None,:])
