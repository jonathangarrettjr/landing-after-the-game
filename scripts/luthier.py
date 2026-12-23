"""Instrument parts in local millimetres. Each instrument has a continuous
parent frame from neck to electronics. Both sit in the moving stage group.
"""
import bpy,bmesh,math,numpy as np
from math import pi,tau,sin,cos
from mathutils import Matrix
from fingerboard import instrument

def pieces(mesh):
    for v in mesh.verts:
        if v.tag:continue
        stack=[v];v.tag=True;ids=[]
        while stack:
            x=stack.pop();ids.append(x.index)
            for e in x.link_edges:
                y=e.other_vert(x)
                if not y.tag:y.tag=True;stack.append(y)
        yield np.array(sorted(ids)),v.link_faces[0].material_index

def wood_glaze(o,axes,role):
    for i,mat in enumerate(o.data.materials):
        name=mat.name
        wood=name.endswith(('Rosewood','Maple frets'))
        if not (wood or name.endswith(('Crimson lacquer','Surf lacquer','Ivory'))):continue
        m=mat.copy();m.name='Stage | '+role+' • '+name.split(' | ')[-1]
        o.data.materials[i]=m
        nodes=m.node_tree.nodes;links=m.node_tree.links
        bs=nodes.get('Principled BSDF')
        bs.inputs['Coat Weight'].default_value=.113 if wood else .336
        bs.inputs['Coat Roughness'].default_value=.277 if wood else .163
        if not wood:continue
        # Work in instrument axes to follow the neck and the headstock.
        def nd(kind,x,y,caption=''):
            n=nodes.new('ShaderNode'+kind)
            n.location=x,y;n.label=caption
            return n
        pale=name.endswith('Maple frets')
        xyz=nd('TexCoord',-1422,-578)
        v=nd('CombineXYZ',-949,-712)
        for j,(row,depth) in enumerate(zip(axes,(7.25,461.,284.))):
            d=nd('VectorMath',-1188,-462-228*j)
            d.operation='DOT_PRODUCT'
            d.inputs[1].default_value=tuple(row*depth)
            links.new(xyz.outputs['Object'],d.inputs[0]);links.new(d.outputs['Value'],v.inputs[j])
        grain=nd('TexNoise',-756,-530,'Longitudinal fibres')
        grain.inputs['Scale'].default_value=.723
        grain.inputs['Detail'].default_value=3.1;grain.inputs['Roughness'].default_value=.576
        grain.inputs['Distortion'].default_value=.311
        links.new(v.outputs[0],grain.inputs[0])
        factor=nd('MapRange',-527,-553)
        factor.inputs['From Min'].default_value=.294;factor.inputs['From Max'].default_value=.715
        factor.inputs['To Min'].default_value=.543 if pale else .365
        factor.inputs['To Max'].default_value=1.22 if pale else 1.951
        links.new(grain.outputs[0],factor.inputs[0])
        tint=nd('MixRGB',-256,318,'Quarter-sawn timber')
        tint.blend_type='MULTIPLY';tint.inputs[0].default_value=1.
        albedo=bs.inputs['Base Color']
        if albedo.is_linked:links.new(albedo.links[0].from_socket,tint.inputs[1])
        else:tint.inputs[1].default_value=albedo.default_value
        links.new(factor.outputs[0],tint.inputs[2]);links.new(tint.outputs[0],albedo)
        b=nd('Bump',-276,-576,'Pores')
        b.inputs['Strength'].default_value=.211
        b.inputs['Distance'].default_value=.000269
        links.new(grain.outputs[0],b.inputs['Height'])
        if bs.inputs['Normal'].is_linked:links.new(bs.inputs['Normal'].links[0].from_socket,b.inputs['Normal'])
        links.new(b.outputs[0],bs.inputs['Normal'])

def dial(o,role):
    if o.get('Intonation'):return
    origin,axes,scale=instrument(role)
    nut=scale*1000
    m=np.asarray(o.matrix_world)
    n=6 if role=='guitar' else 4
    me=o.data
    tabs=[mt.name.split('| ')[-1] for mt in me.materials]
    v0=np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',v0.ravel())
    p=(v0@m[:3,:3].T+m[:3,3]-origin)@axes.T*1000
    count={};discard=[]
    bm=bmesh.new();bm.from_mesh(me)
    for ids,mx in pieces(bm):
        mat=tabs[mx]
        pts=p[ids]
        u,v,t=pts.mean(0)
        du,dv,dt=np.ptp(pts,axis=0)
        norm=0
        def found(what):
            count[what]=count.get(what,0)+1
        # Each magnet projects through the black bobbin but stops
        # at least 1 mm below the vibrating string.
        if abs(u+15)<.05 or abs(u-84)<.05:
            if mat=='Cables and grille' and abs(dv-68)<.01 and abs(t-29)<.1:
                p[ids,2]=27.18+.29*(pts[:,2]-29.)
                found('cover')
            if mat=='Aluminium' and abs(t-36)<.1 and abs(dt-8.)<.025:
                p[ids,2]=28.+.369*(pts[:,2]-32.)
                p[ids,1]-=v*(1.-33./34.)
                found('magnet')
        if abs(t-27)<.1 and dv>47.9 and abs(v)<.1 and 145.<u<nut and mat=='Aluminium':
            p[ids,1]*=(27.46-7.*(u-135)/(nut-135))/24.
            found('fret')
        if 160<u<nut-10 and abs(v)<12. and mat=='Ivory' and abs(du-7.4)<.21 and dt<3.:
            if len(ids)==20:
                discard.extend(ids)
                found('extra')
            elif len(ids)==24:
                p[ids,2]=25.92+.27*(pts[:,2]-26.)
                found('pearl')
        if du>nut+100 and abs(t-32)<.8 and mat=='Chromed steel':
            j=int(round((v/33.+.5)*(n-1)))
            wire=(.47+.254*j/(n-1)) if n==6 else (.752+.395*j/(n-1))
            p[ids,0]=np.minimum(nut+.23,pts[:,0])
            p[ids,1]=v+(pts[:,1]-v)*wire/.8
            p[ids,2]=np.where(pts[:,0]>nut-1.,31.34+(pts[:,2]-30.)*wire/.8,34.+(pts[:,2]-34.)*wire/.8)
            found('string')
        if u>nut+.2 and mat=='Chromed steel':
            if abs(du-11.32)<.6 and abs(dt-14.)<.05 and abs(v-12)<.05:
                j=int(round((u-nut-17)*(n-1)/127.))
                p[ids,1]+=16.5-33.*j/(n-1)+5.66-12.
                found('post')
            elif pts[:,0].min()>nut-1.4 and abs(pts[:,0].min()-nut)<1. and dt<9. and len(ids)==10:
                # Fan the six leads out across a row of stepped machine heads.
                # Replace the original leader with a smaller wound steel wire.
                discard.extend(ids)
                found('lead')
    expect={'cover':2,'magnet':2*n,'string':n,'post':n,'lead':n}
    print('Machine shop',role,count,flush=True)
    assert all(count.get(k)==v for k,v in expect.items()),(o.name,count)
    assert count['extra']>=8 and count['pearl']>=8 and count['fret']>=20
    # Only these static parts are remeshed. Armatures and hand shape keys
    # are independent and stay live.
    q=(p*.001@axes+origin-m[:3,3])@np.linalg.inv(m[:3,:3].T)
    for j,v in enumerate(bm.verts):v.co=q[j]
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.verts[int(k)] for k in discard],context='VERTS')
    bm.to_mesh(me);bm.free();me.update()

    verts=[];faces=[];mats=[];smooth=[]
    def add(face,mat,soft=False):
        faces.append(tuple(face));mats.append(tabs.index(mat));smooth.append(soft)
    # U,V,T is a right handed basis. Revolve each profile from back to face.
    def stack(rows,mat,soft=False,cap=True):
        a=len(verts);k=len(rows[0])
        for row in rows:verts.extend(row)
        if cap:add(reversed(range(a,a+k)),mat)
        for i in range(1,len(rows)):
            b=a+k
            for j in range(k):
                d=(j+1)%k
                add((a+j,a+d,b+d,b+j),mat,soft)
            a=b
        if cap:add(range(a,a+k),mat)
    def ring(u,v,t,r,k=24):
        return [(u+r*cos(tau*i/k),v+r*sin(tau*i/k),t) for i in range(k)]
    def post(u,v,profile,mat='Aluminium',k=20):
        stack([ring(u,v,t,r,k) for t,r in profile],mat,True)
    def rect(x,y,z,u,v,w,r,mat='Aluminium',roll=.36):
        def row(a,d):
            out=[]
            for i,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
                for j in range(5):
                    angle=pi*.5*(i+j/4.)
                    out.append((x+sx*(u/2.-r)+(r-d)*cos(angle),y+sy*(v/2.-r)+(r-d)*sin(angle),a))
            return out
        roll=min(roll,.46*w,.74*r)
        stack([row(z,roll),row(z+roll,0.),row(z+w-roll,0.),row(z+w,.92*roll)],mat,True)
    def tube(path,r,mat='Chromed steel',k=7):
        rows=[]
        for i,a in enumerate(path):
            D=np.subtract(path[min(i+1,len(path)-1)],path[max(0,i-1)])
            D=D/np.linalg.norm(D)
            X=np.cross(np.array([0.,0.,1.]),D)
            X=X/np.linalg.norm(X);Y=np.cross(D,X)
            rows.append([a+r*(X*cos(j*tau/k)+Y*sin(j*tau/k)) for j in range(k)])
        stack(rows,mat,True)
    black='Cables and grille';nickel='Chromed steel';gold='Brass';pearl='Ivory'
    def screw(x,y,z,j=0,mat='Aluminium',radius=1.93):
        post(x,y,[(z-.67,radius*.89),(z+.1,radius),(z+.4,radius*.87),(z+.53,radius*.69)],mat,16)
        d=np.array([cos(2.51*j),sin(2.51*j),0.])*radius*.58
        a=np.array([x,y,z+.535])
        tube([a-d,a+d],.089*radius,black,5)
    for j in range(n):
        u=nut+17.+127.*j/(n-1)
        v=16.5-33.*j/(n-1)
        y=v+5.66
        # Individual collars, hex nuts, wound turns and string trees.
        post(u,y,[(25.92,7.62),(26.83,7.62),(27.1,7.22)],'Aluminium',24)
        post(u,y,[(27.,6.87),(28.9,6.87),(29.14,6.36)],nickel,6)
        post(u,y,[(40.77,5.88),(41.03,5.88),(41.63,5.19),(41.72,4.61)],'Aluminium',24)
        post(u,y,[(41.5,1.4),(41.81,1.4)],black,16)
        r=.42+.19*(n-1-j)/(n-1) if n==6 else .67
        turns=np.linspace(0.,tau*2.28,58)
        tube([[nut,v,31.34]]+[[u+5.75*sin(a),y-5.75*cos(a),34.6+.24*a] for a in turns],r,nickel)
    for i,u in enumerate([-15.,84.]):
        rect(u,0,24.2,21.,75.,3.89,6.,nickel,.35)
        rect(u,0,27.22,18.65,69.25,2.98,6.71,black,.52)
        for sgn in [-1,1]:
            screw(u,34.92*sgn,28.25,sgn+i*2,nickel,1.61)
        for v in np.linspace(-16.5,16.5,n):
            post(u,v,[(30.1,2.14),(31.02,2.14),(31.16,1.98)],'Aluminium',16)
    # Machined bridge base, rear saddle screws and high-contrast side markers.
    rect(-99.,0.,23.89,26.,63.,5.33,5.,nickel,.61)
    for j,v in enumerate(np.linspace(-16.5,16.5,n)):
        rect(-95.2,v,28.65,12.,5.75,4.68,1.13,'Aluminium')
        screw(-108.,v,29.13,j,'Aluminium',1.56)
    for i,u in enumerate([-90.,-33.]):
        post(u,-114,[(23.7,14.63),(24.45,14.96),(24.88,14.45)],nickel)
        post(u,-114,[(37.98,11.45),(39.22,11.2),(39.48,10.6)],gold)
        for j in range(11):
            a=-.84*pi+j*.169*pi
            pos=(u+7.55*sin(a),-114.+7.55*cos(a))
            post(*pos,[(39.93,.771),(40.2,.654)],black,8)
    # Inlaid motif on the head, with two small slotted mounting screws.
    for d in [-1,1]:
        tube([(nut+48,-15,26.3),(nut+60,-15+3*d,26.3),(nut+72,-15,26.3)],.74,pearl)
        screw(nut+60+d*17,-15.,26.14,d,nickel,1.53)
    post(nut+60.,-15.,[(25.80,1.91),(26.68,1.84)],gold,16)
    a=bpy.data.meshes.new('Wound steel, pole pieces and saddles • '+role)
    a.from_pydata((np.array(verts)*.001).tolist(),[],faces)
    for item in me.materials:a.materials.append(item)
    a.polygons.foreach_set('material_index',np.array(mats,dtype='i'))
    a.polygons.foreach_set('use_smooth',np.array(smooth,bool))
    a.update()
    obj=bpy.data.objects.new('Band  /  '+role.title()+' • fine hardware',a)
    o.users_collection[0].objects.link(obj)
    obj.parent=o
    frame=np.eye(4);frame[:3,:3]=axes.T;frame[:3,3]=origin
    obj.matrix_basis=Matrix(np.linalg.inv(m)@frame)
    obj['Local directions']='X toward nut  •  Y toward low E  •  Z toward audience'
    wood_glaze(o,axes,role)
    o['Intonation']='Slotted saddles • independent magnets • wound and staggered posts'

def fit(s):
    for name,role in [('Electric guitar','guitar'),('Bass','bass')]:
        dial(s.objects['Band  /  '+name+', strap and patch cable'],role)
