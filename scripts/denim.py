"""Cut the denim on the animated walkers.

Smooth the sharp corrugations around the patella along the grain, with a
different bias in front and in the hollow at the back. Let the surface pull
diagonally from the side seam at the top of the shin. The original weights,
heights of the soles and registrations of both edges of each seam survive.
"""
from math import tau
import numpy as np
from drape import coordinates, smooth, unit
from sidefit import regions

class Panel:
    def __init__(self,seed,side,scale):
        self.size=scale
        m=np.arange(37)[:,None]
        u=np.arange(20)[None,:]*tau/20
        # Side sign is the side of the outseam, not viewer's left.
        self.front=f=np.maximum(0.,-np.sin(u))
        flank=side*np.cos(u)
        self.yoke=smooth((m-3.6)/5.2)*smooth((25.9-m)/4.9)
        # Fit a second-order surface along each line of warp, varying
        # its width across the knee. Preserve the fall below the calf.
        t=np.array([0.,.062,.113,.158,.198,.236,.266,.291,.304,.315,.332,.35,.366,.382,.398,.413,.427,.441,.457,.474,.49,.507,.536,.564,.611,.662,.694,.723,.737,.75,.768,.787,.8,.812,.824,.835,.845])
        d=t[None,:]-t[:,None]
        w=np.exp(-(d/.041)**2)
        a0=w.sum(1,keepdims=True)
        a1=(d*w).sum(1,keepdims=True)
        a2=(d*d*w).sum(1,keepdims=True)
        self.filter=w*(a2-d*a1)/np.maximum(1.e-12,a0*a2-a1*a1)
        self.fit=self.yoke*(.664+.281*f**.72)
        a=np.sin(seed*.741+side*1.57)
        def ridge(c,r):
            return np.exp(-((m-c)/r)**2)-.561*np.exp(-((m-c-r*1.69)/(r*1.14))**2)
        field=.00273*ridge(20.21-1.44*flank+a+np.sin(u+.35)*.77,1.293)*(.53+.45*flank)
        field+=.00318*ridge(10.54+2.18*flank+1.52*np.sin(u+seed*.93),1.428)*(.717-.27*flank)
        field+=.00194*ridge(17.96-2.82*flank+np.sin(1.718+2.*u)*.92,1.113)*(.671-.279*flank)
        self.breaks=scale*self.yoke*field

    def drape(self,x):
        # x expressed in metres, one key at a time
        cloth=x.astype(float)
        damp=(self.filter@cloth.reshape(37,-1)).reshape(cloth.shape)
        cloth+=self.fit[:,:,None]*(damp-cloth)
        normal=unit(cloth-cloth.mean(1,keepdims=True))
        cloth+=normal*self.breaks[:,:,None]
        return cloth

def cut(o):
    if not o.get('Rig') or o.get('Bottom cut') not in ('jeans','shorts') or o.get('Detail')=='Concert':return
    z=regions(o);leg=[]
    for name in ('Leg.R','Leg.L'):
        q=np.flatnonzero(z==name)
        if len(q)<42:return
        leg.append(q)
    j=np.arange(5,16)
    r,l=leg
    seam_r=r[np.r_[5,6,16,17,22+j]]
    seam_l=l[np.r_[0,10,11,21,22+(10-j)%20]]
    return leg,np.vstack([seam_r,seam_l])

class Bones:
    """A compact skin palette at the exact authoring times of the cloth.
    The two strips of fabric at the centre seam must use a common influence.
    Work with the actor's native pose curves, even on a moving root.
    """
    def __init__(self,o,selection):
        from mathutils import Matrix
        self.chain=['Hips','Thigh.R','Thigh.L','Shin.R','Shin.L','Foot.R','Foot.L']
        arm=next(m for m in o.modifiers if m.type=='ARMATURE')
        rig=arm.object
        assert not arm.use_deform_preserve_volume
        assert o.parent==rig and sum(abs(x) for row in o.matrix_local-Matrix.Identity(4) for x in row)<1.e-5
        bones=rig.data.bones
        self.rest={k:bones[k].matrix_local.copy() for k in self.chain}
        self.parents={k:bones[k].parent.name if bones[k].parent else None for k in self.chain}
        self.index=selection
        act=rig.animation_data
        c=act.action.layers[0].strips[0].channelbag(act.action_slot).fcurves
        self.curves={(f.data_path,f.array_index):f for f in c}
        vertex=o.data.vertices
        data={o.vertex_groups[k].index:i for i,k in enumerate(self.chain)}
        weights=np.zeros((len(selection),len(self.chain)))
        for i,v in enumerate(selection):
            for g in vertex[int(v)].groups:
                if g.group in data:weights[i,data[g.group]]=g.weight
        assert np.max(np.abs(weights.sum(1)-1))<1.e-4
        self.weight,self.lookup=np.unique(weights,axis=0,return_inverse=True)
        self.lookup=self.lookup.reshape(-1)
    def weights(self,time):
        from mathutils import Vector,Quaternion,Matrix
        # The first and last samples both use the rest shape.
        xf={None:Matrix.Identity(4)}
        for k in self.chain:
            def curve(path,count):
                name='pose.bones["'+k+'"].'+path
                return [self.curves[name,i].evaluate(time) for i in range(count)]
            q=Quaternion(curve('rotation_quaternion',4)).normalized()
            vector=Vector(curve('location',3))
            basis=Matrix.LocRotScale(vector,q,None)
            m=self.rest[k]
            xf[k]=xf[self.parents[k]]@m@basis@m.inverted()
        palette=np.array([np.array(xf[k]) for k in self.chain])
        skin=(self.weight@palette.reshape(len(palette),-1)).reshape(-1,4,4)
        inv=np.linalg.inv(skin)
        def apply(part,xyz):
            return (np.einsum('ijk,ik->ij',part[:,:3,:3],xyz)+part[:,:3,3])
        self.pose=lambda xyz:apply(skin[self.lookup],xyz)
        self.restored=lambda xyz:apply(inv[self.lookup],xyz)
        h=np.linalg.inv(palette[0])
        self.at_hip=lambda xyz:xyz@h[:3,:3].T+h[:3,3]

def ease(x,scale=1.):
    # Ease the short transition from the fly to the leading thigh. The two
    # legs share a central edge through the rise. Its displacement must
    # match on both sides even when one leg is swung all the way forward.
    p=x.copy()
    j=np.arange(20)
    front=np.maximum(-np.sin(j*tau/20.),0.)
    cross=unit(p[0,15]-p[0,5])
    offset=.00925*scale*cross
    p[0]+=front[:,None]**2.63*offset
    p[1]+=front[:,None]**2.16*offset*.423
    # Unequal spacing of the courses just below the pocket. Shift the
    # changing fold down, tapering over the inside of the moving leg.
    a=front[:,None]**2.278
    p[2]+=(.499*p[1]+.501*p[3]-p[2])*a*.603
    p[1]+=(.538*p[0]+.462*p[2]-p[1])*a*.608
    p[3]+=(.514*p[2]+.486*p[4]-p[3])*a*.181
    return p

def roll(panels,scale,seed):
    # Shape the front rise to lead into the thigh at a shallow angle.
    # Both halves of the fly must move as a pair. Below this point the
    # sections of each trouser leg can respond to different stride phases.
    curves=panels.copy()
    ridge=panels[:,:,15]
    axis=unit((ridge[:,0]-panels[:,0,5]).mean(0))
    vertical=np.array((0.,0.,1.))
    run=((ridge[:,2]-ridge[:,0])@axis)/scale
    turn=np.clip(run.max(),.005,.052)
    # The lowest shirt fronts have less room behind the tape.
    depth,height={1243:(0.342,0.695), 42167:(0.249,0.596), 76002:(0.445,0.78), 83168:(0.345,0.629)}.get(seed,(1.,1.))
    ease=depth*(.0099+turn*.167)
    lift=height*(.0146+turn*.133)
    u=np.arange(20)*tau/20.
    spread=np.maximum(-np.sin(u),0.)
    f=spread**3.2
    curves[:,0]+=scale*(ease*axis+lift*vertical)*f[:,None]
    # Follow the grain over the fronts of the legs. Remove the corner
    # just below the pocket without smoothing across the knee.
    a=spread[:,None]**2.72
    for j,t,w in [(1,.54,.857),(2,.52,.513),(3,.493,.251),(1,.532,.516)]:
        toward=(1.-t)*curves[:,j-1]+t*curves[:,j+1]-curves[:,j]
        curves[:,j]+=a*w*((toward@axis)[:,:,None]*axis+(toward@vertical)[:,:,None]*vertical)
    return curves

def sew(o):
    result=cut(o)
    if result is None:return 0
    legs,seam=result
    me=o.data;jeans=o.get('Bottom cut')=='jeans'
    seed=int(o['Performance seed'])
    size=float(o['Height m'])/1.78
    if jeans:
        assert all(len(a)>=762 for a in legs)
        panels=[Panel(seed,j,size) for j in (1,-1)]
    count=762 if jeans else 42
    picks=np.stack([a[:count] for a in legs])
    flat=picks.ravel()
    rig=Bones(o,flat)
    cycle=int(o['Performance period'])
    keys=me.shape_keys.key_blocks
    raw=coordinates(me.vertices)
    gap=lambda x:np.linalg.norm(x[seam[0]]-x[seam[1]],axis=1).max()
    assert gap(raw)<.00001,(o.name,'rest',gap(raw))
    residual=0.
    for i,block in enumerate([k.data for k in keys]):
        p=coordinates(block)
        moment=1.+cycle*i/(len(keys)-1)
        rig.weights(moment)
        # Compare and recut in the actual pose. Rest keys for the two legs
        # can be quite far apart because the armature brings them together.
        p[flat]=rig.pose(p[flat])
        residual=max(residual,float(gap(p)))
        if jeans:
            for which,line in enumerate(picks):
                ids=line[22:].reshape(37,20)
                cloth=panels[which].drape(p[ids])
                if o['Role']=='transit':cloth=ease(cloth,size)
                p[ids]=cloth
            if o["Role"]=="transit":
                rows=picks[:,22:].reshape(2,37,20)
                p[rows]=roll(p[rows],size,seed)
        join=p[seam].mean(0)
        p[flat]=rig.restored(p[flat])
        p[seam]=rig.at_hip(join)
        if i==0:
            start=p.copy()
            me.vertices.foreach_set('co',p.ravel())
        elif i==len(keys)-1:p[flat]=start[flat]
        block.foreach_set('co',p.ravel())
    # The uppermost parts of the leg have been taken in by the shirt fitting.
    # Their bind distances can differ here. Validate the joined seam post-skin.
    assert residual<.053,(o.name,'before joining',residual)
    ids=seam.ravel().tolist()
    for name in rig.chain[1:]:
        o.vertex_groups[name].remove(ids)
    o.vertex_groups['Hips'].add(ids,1.,'REPLACE')
    o['Centre seam']=len(seam[0])
    if jeans:o['Denim bias']='Shin and knee'
    me.update()
    return 2


def courses(o):
    """Break the mirrored wear between left and right trouser legs."""
    if o.get('Bottom cut')!='jeans':return
    me=o.data
    if not me.uv_layers.active:return
    mats=[i for i,m in enumerate(me.materials) if m.name.startswith('Twill • ')]
    if not mats:return
    which=np.empty(len(me.polygons),'i')
    count=np.empty(len(me.polygons),'i')
    me.polygons.foreach_get('material_index',which)
    me.polygons.foreach_get('loop_total',count)
    used=np.repeat(np.isin(which,mats),count)
    if not used.any():return
    ids=np.empty(len(me.loops),'i')
    me.loops.foreach_get('vertex_index',ids)
    side=np.where(regions(o)[ids[used]]=='Leg.L',-1.,1.)
    layer=me.uv_layers.active.data
    uv=np.empty((len(layer),2),'f')
    layer.foreach_get('uv',uv.ravel())
    chart=np.column_stack((uv[used,0],1.-uv[used,1])).astype(float)*2.
    base=np.floor(chart)
    u,v=((chart-base-.001)/.998).T
    # Shift the stacks of radiating folds without moving either pocket.
    a=.207*int(o['Performance seed'])
    w=np.sin(2.*np.pi*u)**2*smooth((v-.256)/.128)*smooth((.827-v)/.173)
    dv=.022*np.sin(5.71*u+1.24*a)*np.sin(6.32*v+a)
    dv+=side*(.026*np.sin(8.27*v-.643*a)+.021*np.sin(5.91*u-2.07*a))
    v+=dv*w
    u+=w*(.029*np.sin(11.14*v+a)*side+.027*np.cos(12.3*u+7.13*v-1.439*a))
    uv[used,0]=.5*(base[:,0]+.001+.998*u)
    uv[used,1]=1.-.5*(base[:,1]+.001+.998*v)
    layer.foreach_set('uv',uv.ravel())
    o['Dye']='Offset twill'
    me.update()

def renew(base):
    """Replace the early swatch when completing an existing packed scene."""
    from pathlib import Path
    import bpy
    source=Path(base)/'Bluejeans.png'
    def all_maps():
        return [i for i in bpy.data.images if i.source=='FILE' and
                (i.name=='Bluejeans.png' or Path(i.filepath).name=='Bluejeans.png')]
    old=all_maps()
    if not old:return
    data=source.read_bytes()
    if len(old)==1 and old[0].packed_file and old[0].packed_file.data==data:return
    page=bpy.data.images.load(str(source),check_existing=False)
    page.colorspace_settings.name='Non-Color'
    page.pack()
    page.filepath_raw='//'+'./'*165+source.name
    page.filepath_raw='//../assets/cloth/'+source.name
    for p in page.packed_files:
        p.filepath='//'+'./'*165+source.name
        p.filepath=page.filepath
    for aged in old:
        aged.user_remap(page)
        bpy.data.images.remove(aged)
    page.name=source.name
    assert page.packed_file and page.packed_file.data==data and page.users>0
    print('Denim',page.name,page.filepath,page.users,len(data),flush=True)
