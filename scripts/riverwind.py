"""Riverfront flags. Metre units and absolute, periodic deformation keys.
Run in Blender, after workshop construction. No simulation files or drivers.
The wave field approximates gusts. Warp and weft constraints limit strain.
"""
import math, os, sys, struct, zlib
from pathlib import Path
import numpy as np

# The top and bottom snaps are on the same fixed halyard.
H=1.47
L=1.90*H
W=42
D=22
STEPS=192
PERIOD=192

def weave(file):
    """Rasterize the 13 bars, 50 pentagrams and stitched border of the fabric."""
    w,h=2128,1120
    u=(np.arange(w,dtype=np.float32)[None,:]+.5)/w
    v=(np.arange(h,dtype=np.float32)[:,None]+.5)/h
    # The first 1.55 percent of the width wraps around the hoist rope.
    s=(u-.0155)/.9845
    union=(v<7/13)&(s<.40)
    c=np.empty((h,w,3),np.float32)
    c[:]=np.where(((13*v).astype(int)%2==0)[:,:,None],[198.,25.,54.],[251.,247.,237.])
    c[union]=[26.,51.,104.]
    for j in range(9):
        for i in range(6-j%2):
            x0=.0155+.9845*(i+.5+.5*(j%2))*.4/6
            y0=(j+1)*7/130
            x=slice(int(x0*w)-38,int(x0*w)+39)
            y=slice(int(y0*h)-38,int(y0*h)+39)
            dx=(u[:,x]-x0)*1.9
            dy=v[y,:]-y0
            a=np.abs((np.arctan2(dx,-dy)+np.pi/5)%(np.pi*.4)-np.pi/5)
            # An outer vertex points up. The inner vertex is 0.382 R out.
            frac=.381966
            d=(np.sin(np.pi/5-a)+np.sin(a)/frac)/np.sin(np.pi/5)
            star=(np.sqrt(dx*dx+dy*dy)*d<.0308)
            c[y,x][star]=[252.,250.,241.]
    c[:,u[0]<.0155]=[242.,234.,213.]
    rim=(u>.9805)|(v<.015)|(v>.985)|(u<.0155)
    c[rim]*=.90
    # Hems and fell seams, with interrupted rows of topstitching.
    c[(np.abs(v*13-np.round(v*13))<.019)&(~union)&(u>.0155)]*=.80
    c[((np.abs(v-.013)<.00085)|(np.abs(v-.987)<.00085))&(u*172%1<.70)]*=.72
    for x in [.004,.014,.981,.986,.991,.996]:
        c[(np.abs(u-x)<.00047)&(v*84%1<.67)]*=.72
    for y in [.022,.978]:
        d2=((u-.0078)*1.9)**2+(v-y)**2
        c[d2<.0109**2]=[148,106,42]
        c[d2<.0089**2]=[229,197,127]
        c[d2<.0065**2]=[56,45,41]
    def chunk(tag,b):
        return struct.pack('>I',len(b))+tag+b+struct.pack('>I',zlib.crc32(tag+b))
    ih=struct.pack('>IIBBBBB',w,h,8,2,0,0,0)
    pixels=b''.join(b'\0'+row.tobytes() for row in np.rint(c).astype('u1'))
    png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',ih)+chunk(b'IDAT',zlib.compress(pixels,9))+chunk(b'IEND',b'')
    file.parent.mkdir(exist_ok=True,parents=True)
    file.write_bytes(png)

def fabric(k,frames=None,passes=44):
    """Integrate tangents down the fly, then relax the resulting sail.
    k is a staff index from west to east. Motion and wind move east to west.
    The slow gust travels along the row; the shorter eddies at the five staffs
    differ in phase, incidence and rate. One complete period is eight seconds.
    """
    if frames is None:frames=np.arange(STEPS)
    n=len(frames)
    dtype=np.float32
    t=np.asarray(frames,dtype=dtype)[:,None,None]*np.float32(2*np.pi/STEPS)
    # Spatial advection. Separate time and spanwise scales avoid uniform rolls.
    v=np.linspace(0.,1.,D+1,dtype=dtype)[None,:,None]
    s=(np.arange(W,dtype=dtype)[None,None,:]+.5)/W
    V=v-.5
    phi=t+.416*k
    noise=math.sin(12.632*k+4.1)*1.37+1.956*k
    si=np.sin;co=np.cos
    breeze=.48+.255*si(phi+.345)+.154*co(2*phi+1.59)+.101*si(3*t+.8*k+.19)
    weak=1.-breeze
    # Local turn of the fabric. Each tangent has unit length before relaxation.
    lag=1.27*co(phi-.7)+.47*si(3*t+.66*k-2*s)+.396*co(2*t+noise)
    a=8.36*s-6*phi+noise+lag
    b=15.44*s-(11+k%2)*t+1.5*noise+.68*si(phi*3-1.35*s)+1.38*si(phi+.4)
    c=26.07*s-(17+k)*t-.5*noise+.69*co(t*4+noise)
    d=40.11*s-(23-k)*t+1.4*noise+1.04*si(2*phi-.5)
    mean=.182+.146*si(phi+.606)+.093*si(3*phi+noise-1.371*s)
    twist=(.126+.335*s)*si(4*t+noise-2.85*s)
    angle=(mean+(.31+.36*s+.20*weak)*si(a+V*(.81+.74*si(phi+noise)))
              +(.186+.325*s)*si(b-(.54+.41*co(2*phi))*V)
              +(.096+.268*s*s)*si(c+1.67*V)
              +.214*s**2*si(d-2.35*V)+twist*V)
    # When the wind eases the fly falls farther. The free corners twist and lift.
    dip=(.052+.233*weak+.124*weak*s+.032*s+.095*si(phi*2+noise-.61*s)
         +.21*si(a+.9)+.21*s*si(b+.88)+.17*s*s*si(c+1.94)+.103*s**3*si(d+V*1.98))
    p=np.zeros((n,D+1,W+1,3),dtype=dtype)
    p[:,:,:,2]=-H*v
    tang=np.stack([-co(angle)*co(dip),si(angle)*co(dip),-si(dip)],axis=3)
    p[:,:,1:]+=np.cumsum(tang*(L/W),axis=2)
    u=np.linspace(0.,1.,W+1,dtype=dtype)[None,None,:]
    # Cant the fly relative to the vertical bolt rope. The lower rows
    # have more slack and gain extra transverse folds.
    g=.056+.31*weak+.084*si(2*phi+noise-.36*u)
    cant=.68*g*H*v*(1.31*u-.31*u**2)
    p[:,:,:,0]+=cant
    p[:,:,:,2]+=cant*g*.58
    p[:,:,:,1]+=(.065+.024*weak)*si(19*u+3*v-6*t+noise+.94*si(2*phi))*v*(1.-np.exp(-3.3*u))
    # Small diagonal folds originate at the fixed points, with more slack below.
    p[:,:,:,1]+=(.034+.022*weak)*si(9.7*v-5.2*u+noise+.84*si(5*t-4*u+noise))*u**.53
    p[:,:,:,1]+=.036*si(18*v+7*u-7*t+noise)*u**1.9
    p[:,:,:,2]+=.052*u**1.85*si(7*v-8*t+noise-9*u)

    # Unsteady leech. Both borders pull obliquely from the snaps.
    eddy=13*u-9*t+noise+.81*si(2*phi+.35*k)
    roll=18.2*u-13*t+noise*2.27+.725*co(phi-1.4*v)
    puff=.46+.31*co(2*t+noise-1.9*u)+.22*si(4*t+noise*2.21-.6*u)
    pp=.73*u**1.68
    p[:,:,:,1]+=pp*((.108+.052*puff)*si(eddy+5*v)
                     +(.065+.044*puff)*si(roll-9.1*v)
                     +.043*si(21*v+8.1*u-11*t+noise))
    p[:,:,:,2]+=pp*(.077*si(eddy+3.73*v+.4)+.067*si(roll-5.75*v+1.027))
    p[:,:,:,0]+=pp*(.106*si(10*v-2*t+noise+5.7*u)+.027*si(20*v-8*t+3.8*u+noise))
    p[:,:,:,1]+=.022*si(26*v-12*u+noise+.54*si(3*phi-4*u))*np.maximum(0.,np.sin(np.pi*u))**.8
    # Position projections in material coordinates, including both diagonals.
    dx=L/W;dy=H/D
    rest=math.hypot(dx,dy)
    spans=[(np.s_[:,:-1,:-1],np.s_[:,1:,1:]),
           (np.s_[:,1:,:-1],np.s_[:,:-1,1:])]
    warp=[(np.s_[:,:,j:-1:2],np.s_[:,:,j+1::2],dx) for j in (0,1)]
    warp+=[(np.s_[:,j:-1:2],np.s_[:,j+1::2],dy) for j in (0,1)]
    fixed=p[:,:,0].copy()
    ref=np.diff(p,axis=2)
    def relax(left,right,spacing,stiff):
        delta=p[right]-p[left]
        frac=1.-spacing/np.sqrt(np.einsum('...i,...i->...',delta,delta))
        frac=np.where(frac<0,np.maximum(-.27,frac)*.69,frac)
        delta*=(frac*stiff)[...,None]
        p[left]+=delta
        p[right]-=delta
    for i in range(passes):
        if i<passes-2:
            # Bending resistance suppresses creases shorter than the weave grid.
            if i%2==0:
                p[:,:,1:-1]+=.112*(p[:,:,2:]+p[:,:,:-2]-2*p[:,:,1:-1])
                p[:,1:-1]+=.077*(p[:,2:]+p[:,:-2]-2*p[:,1:-1])
        if i<passes*.81:
            for left,right in spans:relax(left,right,rest,.22*(1.-i/(passes*.81))**2)
        for left,right,d in warp:relax(left,right,d,.59 if i<passes-6 else .415)
        # Keep cloth on the fly side of the pole. A small stiffened
        # heading supports both snaps while the loose lower hem can fold.
        # The yarn resists an instantaneous fold through 180 degrees.
        # Project the correction toward the uncompressed local warp.
        warp_delta=p[:,:,1:]-p[:,:,:-1]
        scale=np.sqrt(np.einsum('...i,...i->...',ref,ref))
        scale=np.maximum(1.e-4,scale)
        resid=np.einsum('...i,...i->...',warp_delta,ref)/scale
        fix=(.33*np.maximum(.802*dx-resid,0.)/scale)[...,None]*ref
        p[:,:,1:]+=fix
        p[:,:,:-1]-=fix
        p[:,:,0]=fixed
        np.minimum(p[:,:,:,0],-(.055*(1.-np.exp(-71*u))+.15*u),out=p[:,:,:,0])
    if frames is not None and len(frames)==STEPS:
        p=.78*p+.11*(np.roll(p,1,0)+np.roll(p,-1,0))
    return p

def canvas(base):
    import bpy
    name='Old Glory  |  Two-sided nylon and fell seams'
    if name in bpy.data.materials:return bpy.data.materials[name]
    path=base/'assets'/'cloth'/'River Standard.png'
    if not path.exists():weave(path)
    img=bpy.data.images.load(str(path),check_existing=True)
    img.name='Flag  |  50 stars and 13 stripes'
    img.filepath=bpy.path.relpath(str(path)) if bpy.data.filepath else str(path)
    if not img.packed_file:img.pack()
    m=bpy.data.materials.new(name)
    m.use_nodes=True;m.diffuse_color=(.69,.029,.064,1)
    m.cycles.emission_sampling='NONE'
    nt=m.node_tree
    def node(typ,x,y,label=''):
        a=nt.nodes.new('ShaderNode'+typ);a.location=x,y;a.label=label
        return a
    def conn(a,i,b,j):nt.links.new(a.outputs[i],b.inputs[j])
    uv=node('TexCoord',-930,190)
    ink=node('TexImage',-660,280,'Fifty stars • single, continuous UV')
    ink.image=img;ink.extension='EXTEND';ink.interpolation='Linear'
    conn(uv,'UV',ink,0)
    t=nt.nodes.get('Principled BSDF');t.location=(-50,341)
    t.inputs['Roughness'].default_value=.54
    t.inputs['Specular IOR Level'].default_value=.298
    t.inputs['Sheen Weight'].default_value=.12
    t.inputs['Sheen Roughness'].default_value=.43
    t.inputs['Emission Strength'].default_value=.036
    conn(ink,0,t,'Base Color');conn(ink,0,t,'Emission Color')
    # Small-scale nap is subordinate to the simulated folds.
    grain=node('TexNoise',-625,-96,'Woven fibre')
    grain.inputs['Scale'].default_value=824.
    grain.inputs['Detail'].default_value=1.
    grain.inputs['Roughness'].default_value=.61
    conn(uv,'UV',grain,0)
    bump=node('Bump',-320,-54)
    bump.inputs['Strength'].default_value=.135
    bump.inputs['Distance'].default_value=.00042
    conn(grain,0,bump,'Height');conn(bump,0,t,'Normal')
    through=node('BsdfTranslucent',-55,-275,'Light through the reverse')
    conn(ink,0,through,0);conn(bump,0,through,'Normal')
    mix=node('MixShader',293,231)
    mix.inputs[0].default_value=.218
    conn(t,0,mix,1);conn(through,0,mix,2)
    out=nt.nodes.get('Material Output')
    out.location=(541,233);conn(mix,0,out,'Surface')
    return m

def hang(o,k,material,p=None):
    import bpy
    if p is None:p=fabric(k)
    p=p.reshape(STEPS,-1,3)
    n=W+1
    faces=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(D) for i in range(W)]
    me=bpy.data.meshes.new('Sewn standard  |  '+str(k+3))
    me.from_pydata(p[-1].tolist(),[],faces)
    me.materials.append(material)
    coords=np.array([(i/W,1.-j/D) for j in range(D+1) for i in range(W+1)],dtype='f')
    uv=me.uv_layers.new(name='Cloth')
    uv.data.foreach_set('uv',coords[np.array(faces).ravel()].ravel())
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    me.update()
    old=o.data
    o.data=me
    if old.users==0:bpy.data.meshes.remove(old)
    o.location=(k*3.1-.078,-17.65,13.23)
    o['Hoist']='Head and tack secured to the halyard'
    o['Wind']='Westbound, variable. 8 s deformation cycle at 24 fps.'
    o['River staff']=k+3
    first=o.shape_key_add(name='Before',from_mix=False)
    keys=me.shape_keys
    keys.use_relative=False
    first.interpolation='KEY_CATMULL_ROM'
    for j in range(STEPS+2):
        key=o.shape_key_add(name='Gust %03d'%(j+1),from_mix=False)
        key.interpolation='KEY_CATMULL_ROM'
        key.data.foreach_set('co',p[j%STEPS].ravel())
    for f,i in [(1,1),(1+PERIOD,STEPS+1)]:
        keys.eval_time=keys.key_blocks[i].frame
        keys.keyframe_insert('eval_time',frame=f)
    a=keys.animation_data
    fc=a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves[0]
    for pt in fc.keyframe_points:pt.interpolation='LINEAR'
    fc.modifiers.new('CYCLES')
    mod=o.modifiers.new('Round the cloth folds','SUBSURF')
    mod.levels=1;mod.render_levels=1;mod.uv_smooth='PRESERVE_BOUNDARIES'
    mod.boundary_smooth='PRESERVE_CORNERS'
    return o

def pier_tracks(s,strict=True):
    """Exclude the 480-frame workshop preview key from the two long tracks."""
    result={}
    for person in s.objects:
        seed=person.get('Performance seed')
        if seed not in ('48544','416911'):continue
        node=person
        while node is not None:
            data=node.animation_data
            if data and data.action:
                curves=data.action.layers[0].strips[0].channelbag(data.action_slot).fcurves
                xyz=sorted([fc for fc in curves if fc.data_path=='location'],key=lambda fc:fc.array_index)
                if xyz:break
            node=node.parent
        if node is None:
            if strict:raise RuntimeError('No travel for '+person.name)
            continue
        assert len(xyz)==3
        for fc in xyz:
            for key in list(fc.keyframe_points):
                if abs(key.co.x-480.)<.01:
                    fc.keyframe_points.remove(key,fast=True)
                    break
            for key in fc.keyframe_points:key.interpolation='LINEAR'
            fc.update()
        p=np.array([[c.evaluate(t) for c in xyz] for t in range(1,841)])
        speed=24*np.linalg.norm(np.diff(p,axis=0),axis=1)
        assert speed.min()>.86 and speed.max()<1.21 and np.ptp(speed)<.006,(person.name,speed.min(),speed.max())
        result[seed]=(round(float(speed.min()),5),round(float(speed.max()),5))
    if strict:assert len(result)==2
    return result

def dress(s,base,strict=True,quiet=False):
    if s.get('Riverfront revision')=='16':return
    material=canvas(base)
    flags=sorted([o for o in s.objects if o.name.startswith('River breeze | flag ') and o.type=='MESH'],key=lambda o:o.name)
    if strict:assert len(flags)==5,[o.name for o in flags]
    for i,o in enumerate(flags):
        k=i-2
        hang(o,k,material)
        if not quiet:print('Fitted',o.name,len(o.data.vertices),len(o.data.shape_keys.key_blocks),flush=True)
    speeds=pier_tracks(s,strict)
    crossing(s,strict)
    if not quiet:print('Boardwalk speed ranges',speeds,flush=True)
    s['Riverfront revision']='16'
    s.frame_set(s.frame_current)

# An earlier appearance, in the 23–35 s dock shot, for two featured visitors.
# The cut hides their move round the corner into the main court, 36 s later.
QUAY={'132621':(-11.154,-26.72),'132623':(-11.08,-27.783)}
def crossing(s,strict=True):
    n=0
    for o in s.objects:
        k=o.get('Performance seed')
        if k not in QUAY:continue
        if o.get('Quay entrance'):n+=1;continue
        a=o.animation_data
        cur=a.action.layers[0].strips[0].channelbag(a.action_slot).fcurves
        assert not o.parent and not o.get('Rig') and not o.children
        x,y=QUAY[k]
        speed=o['Meter per frame']
        # Both start right of the palm and walk between the equipment and rail.
        # The thin inset stone stripes sit over the brickwork.
        def h(X):
            rise=.028*min(1.,max(0.,(abs(X)-8.87)*4.7))
            if y<-27.42:rise=max(rise,.034*min(1.,max(0.,(abs(X)-10.67)*5.8)))
            return rise
        xyz=sorted([fc for fc in cur if fc.data_path=='location'],key=lambda c:c.array_index)
        hide=next(c for c in cur if c.data_path=='hide_render')
        assert abs(xyz[1].evaluate(1715)-xyz[1].evaluate(1705)+speed*10)<.00005
        for fc in xyz:
            for i in reversed(range(len(fc.keyframe_points))):
                pt=fc.keyframe_points[i]
                if pt.co.x<1704:fc.keyframe_points.remove(pt,fast=True)
            fc.update()
        for i in list(range(552,617,2))+[840.3]:
            xx=x+(i-553)*speed
            for fc,v in zip(xyz,(xx,y,h(xx))):
                fc.keyframe_points.insert(i,v,options={'FAST'}).interpolation='LINEAR'
        for fc in xyz:fc.update()
        for i,val in [(552,1.),(553,0.),(840,0.),(841,1.)]:
            hide.keyframe_points.insert(i,val,options={'FAST'}).interpolation='CONSTANT'
        hide.update()
        for i,val in [(552,math.pi/2),(840.5,math.pi/2),(841.5,0.)]:
            o.rotation_euler[2]=val
            o.keyframe_insert('rotation_euler',index=2,frame=i)
        fc=next(c for c in cur if c.data_path=='rotation_euler')
        for pt in fc.keyframe_points:pt.interpolation='CONSTANT'
        for f in [553,640,789,840]:
            assert abs(xyz[0].evaluate(f)-x-(f-553)*speed)<.00005 and hide.evaluate(f)<.5
        assert hide.evaluate(841)>.5 and hide.evaluate(552)>.5 and hide.evaluate(1705)<.5
        o['Quay entrance']='Docks • 553–840. Returns in the courtyard from 1705.'
        n+=1
    if strict:assert n==2,n
    return n
