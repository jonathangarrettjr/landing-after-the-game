"""Shared, editable architectural modules. All lengths use metres."""
parts={}
def part_data(title,signature,draw):
    # Cache the local prototype, preserving the construction context of its parent bay.
    global vs,fs,ms,sm,mats
    key=(title,signature)
    if key not in parts:
        old=vs,fs,ms,sm,mats
        vs,fs,ms,sm,mats=[],[],[],[],{}
        try:
            draw()
            me=bpy.data.meshes.new(title)
            assert len(fs)>0,(title,signature)
            me.from_pydata(vs,[],fs)
            for m in mats:me.materials.append(m)
            me.polygons.foreach_set('material_index',ms)
            me.polygons.foreach_set('use_smooth',sm)
            me.update()
            parts[key]=me
        finally:
            vs,fs,ms,sm,mats=old
    return parts[key]
def part(title,signature,draw,at=(0,0,0),yaw=0,owner=None):
    me=part_data(title,signature,draw)
    ob=obj(title,me,at)
    ob.rotation_euler.z=yaw
    if owner:ob.parent=owner
    ob['Module']=title
    return ob
def eased(ob,distance,segments=2,angle=36):
    bev=ob.modifiers.new('Edge radius','BEVEL')
    bev.limit_method='ANGLE';bev.angle_limit=radians(angle)
    bev.width=distance;bev.segments=segments
    bev.harden_normals=True
    return bev
def radial(title,signature,draw,angle,count,fillet=0.):
    ob=part(title,signature,draw)
    if fillet:eased(ob,fillet)
    axis=obj('Axis  |  '+title,None,(0,0,0))
    axis.empty_display_type='SINGLE_ARROW';axis.empty_display_size=.41
    axis.rotation_euler.z=angle
    mod=ob.modifiers.new('Radial bays','ARRAY')
    mod.use_relative_offset=False;mod.use_constant_offset=False
    mod.use_object_offset=True;mod.offset_object=axis;mod.count=count
    ob['Edit bays']='Adjust Radial bays count or the Z rotation of the matching Axis empty.'
    return ob
def roof_wedges(a,b,r,R,z,Z,clad=roof,n=20,step=.52):
    # Three profiles, one editable wedge per roof pitch.
    da=(b-a)/n
    flavor='Inner' if r<30 else 'Lantern' if r<47 else 'Outside'
    def sheet():
        slope(a,a+da,r,R,z,Z,clad)
    def detail():
        k=max(2,round(da*(r+R)*.5/step))
        for i in range(k):
            def p(rr,zz):return Vector(ar(a,rr,zz)).lerp(Vector(ar(a+da,rr,zz)),i/k)
            beam(p(r,z+.025),p(R,Z+.025),.05,.066,rim)
        for rr,zz in [(r,z),(R,Z)]:beam(ar(a,rr,zz-.055),ar(a+da,rr,zz-.055),.132,.225,rim)
    sig=(a,b,r,R,z,Z,clad,n,step)
    radial('Roof sheet  |  '+flavor,sig,sheet,-da,n)
    if not rough:radial('Standing seams  |  '+flavor,sig,detail,-da,n,.006)
def run_array(ob,n,offset):
    if n<2:return None
    md=ob.modifiers.new('Repeat along bay','ARRAY')
    md.use_relative_offset=False;md.use_constant_offset=True
    md.constant_offset_displace=offset
    md.count=n
    return md
def rail_unit(A,B,m=None,cap=None):
    # Vertical supports use a true vector for sloping stair segments.
    A=Vector(A);vec=Vector(B)-A
    D=hypot(vec.x,vec.y);z=vec.z
    if D<.017:return
    yaw=atan2(vec.y,vec.x);m=m or green;cap=cap or metal
    owner=obj('Rail bay  |  %0.2f m'%D,None,A)
    owner.empty_display_type='CUBE';owner.empty_display_size=.033
    owner.rotation_euler.z=yaw
    owner['Plan length m']=D;owner['Rise m']=z
    def rings():
        for dz,r in ((.11,.029),(.87,.024),(1.06,.055)):
            rod((0,0,dz),(D,0,dz+z),r,cap if dz>1 else m,16 if dz>1 else 10)
    part('Rail  |  handrail and channels',(round(D,5),round(z,5),m,cap),rings,owner=owner)
    def upright():
        rod((0,0,0),(0,0,1.058),.044,m,10)
        rod((0,0,0),(0,0,.049),.066,m,12)
        rod((0,0,.994),(0,0,1.023),.048,cap,10)
    n=ceil(vec.length/1.55)
    post=part('Rail  |  bolted upright',(m,cap),upright,owner=owner)
    run_array(post,n+1,(D/n,0,z/n))
    # One sub-array per bay skips the centre line of each structural upright.
    k=max(2,ceil(vec.length/n/.14))
    def vane():rod((0,0,.109),(0,0,.873),.015,m,8)
    ribs=part('Rail  |  baluster',m,vane,(D/n/k,0,z/n/k),owner=owner)
    run_array(ribs,k-1,(D/n/k,0,z/n/k))
    run_array(ribs,n,(D/n,0,z/n))
def modularize():
    global highchair,structural_column,canopy,railing
    column_geo=structural_column;chair_geo=highchair
    def post(x,y,z,h,shade=None,rad=.2):
        col=part('Column  |  market hall',(h,shade,rad),lambda:column_geo(0,0,0,h,shade,rad),(x,y,z))
        eased(col,.006,2,41)
        return col
    def chair(x,y,z,a,H=.72,mt=wood,back=True,detail=1):
        seat=part('Cafe  |  chair' if back else 'Cafe  |  stool',(H,mt,back,detail),lambda:chair_geo(0,0,0,0,H,mt,back,detail),(x,y,z),a)
        eased(seat,.006,2,62)
        return seat
    highchair=chair;structural_column=post;canopy=roof_wedges;railing=rail_unit
modularize()
