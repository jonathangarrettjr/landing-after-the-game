"""Riverfront show. All dimensions in metres. Original scenic interpretation.

The flagpoles, canopy, pale lettered banner, barriers, dark stacked PA and
seaward siting are based on concert and river views. Musicians, instruments,
light plot, rigging, stage dimensions and backline are illustrative.
"""


def _band_ease(x):
    x=max(0.,min(1.,x))
    return x*x*(3-2*x)


def vocal_motion(frame):
    """Centroid offsets shared by the performing body and the mic head."""
    phase=tau*frame/48
    return (.085*sin(phase)+.019*sin(phase*2-.5)+.029*sin(phase*.25+.46),
            .032+.023*sin(phase*2+.36)+.006*cos(phase*4)+.014*cos(phase*.75),
            .022+.016*cos(phase*4-.49)+.006*cos(phase)+.013*sin(phase*.25-.6))


def band_mic(frame):
    sway, pitch, dip = vocal_motion(frame)
    t=tau*frame/48
    grille=Vector((sway+.012*sin(t)-.024*sin(.25*t), .163+1.27*pitch+.036*max(0,cos(.75*t+.97)), 1.562-dip-.064*max(0,cos(.75*t+.97))**4))
    axis=Vector((-.59+.112*sin(t-.4),-.71,.61+.146*cos(2*t))).normalized()
    return grille-axis*.104, axis


def band_stick(d,frame):
    """Return a stick's fulcrum and travel direction in the drummer's space.

    The snare is 0.125 m above its shell base. Alternate snare backbeats
    with eighth notes on the hi-hat. A stroke rises after the downbeat and
    accelerates into its next strike without changing the length of the wood.
    """
    t=tau*frame/48
    if d==1:
        # Backbeats at 12 and 36. Keep the tip above the snare in between.
        f=(frame-12)%24/24
        hit=Vector((.042,.428,.701))
        lift=.154*(sin(pi*f)**.8)+.029*sin(4*pi*f)
        dx=.066*sin(2*pi*f)
        grip=Vector((.266+.018*sin(2*t),.258,.782))+Vector((dx*.4,lift*.23,lift))
        if f==0:grip=Vector((.266,.258,.782))
        aim=hit-grip
        aim.z+=lift*2.08
        aim.x+=dx
    else:
        f=frame%6/6
        hit=Vector((-.338,.501,.778))
        lift=.044*(1+.19*cos(4*t))*(sin(pi*f)**1.3)
        gx=-.41-.012*sin(t)
        gy=hit.y-sqrt(.292**2-(hit.x-gx)**2-(.852-hit.z)**2)
        grip=Vector((gx,gy,.852))+Vector((.002*lift,.29*lift,lift))
        # Ensure the full 29 cm playing section actually lands on the hat.
        aim=hit-grip
        aim.z+=lift*2.59
    return grip,aim.normalized()


def band_hands(pose,hands,frame):
    """Palm centres in a metre-scale local frame, with the right hand first."""
    t=tau*frame/48
    if pose=='vocal':
        sway,pitch,dip=vocal_motion(frame)
        # Gesture out to the room and let the arm drop between phrases.
        slow=.25*t
        lift=.5-.5*cos(2*slow-.7)
        call=.5+.5*cos(3*slow-.19)
        reach=(.5+.5*sin(t-.45+.55*cos(slow)))*(.37+.65*lift)
        # Move from a low, quiet gesture to an invitation out over the stage lip.
        return tuple(band_mic(frame)[0]), (sway-.261-.145*sin(t+.34)-.132*call,
                .296+pitch+.117*cos(t)+.058*call,1.036+.673*reach+.036*sin(4*t)+.082*call-dip)
    if pose=='drums':
        return tuple(tuple(band_stick(d,frame)[0]) for d in (1,-1))
    if pose in ('guitar','bass'):
        bass=pose=='bass'
        c=.39 if bass else .28
        base=-.025 if bass else .035
        def at(u,v,w):
            return (.095-u*cos(c)+v*sin(c),.192+w,1.008+base+u*sin(c)+v*cos(c))
        # A precise attack over the strings, with a smaller stroke on bass.
        v=(.031 if bass else .088)*(-sin(4*t)+.21*sin(8*t))
        u=(.064 if bass else .033)+.022*sin(4*t-.4)+.013*sin(2*t)
        r=at(u,v,.061+.006*cos(8*t))
        # Slide during the two frames leading up to the next chord.
        chord=(frame%48)/12
        j=int(chord)
        frets=(.645,.527,.58,.474) if bass else (.545,.468,.59,.505)
        amount=_band_ease((chord-j-.71)/.29)
        offset=frets[j]+amount*(frets[(j+1)%4]-frets[j])
        return r,at(offset,-.042+.003*cos(8*t),.022)
    if pose=='keys':
        return tuple((d*(.182+.058*sin(t*d+.7)+.023*cos(2*t)),
                      .401+.014*sin(2*t+d*.32),
                      1.046+(.024 if d==1 else .016)*(1-cos(4*t*d+(0 if d==1 else pi))))
                     for d in (1,-1))
    return hands


def _band_key_prop(ob, state, step=1,period=48):
    """Bake a rigid prop with its local Z axis along the action line."""
    ob.rotation_mode='QUATERNION'
    poses=[]
    last=None
    for f in range(0,period,step):
        pos,direction=state(f)
        rotation=Vector(direction).to_track_quat('Z','Y')
        if last is not None and last.dot(rotation)<0:rotation.negate()
        poses.append((pos,rotation))
        last=rotation
    for f in range(0,period+1,step):
        loc,quat=poses[(f%period)//step]
        ob.location=loc
        ob.rotation_quaternion=quat
        ob.keyframe_insert('location',frame=f+1)
        ob.keyframe_insert('rotation_quaternion',frame=f+1)


def stage():
    night = mat("Stage | Midnight paint", "#131928", .56)
    rubber = mat("Stage | Cables and grille", "#0a0b10", .72)
    deck = mat("Stage | Phenolic deck", "#29303a", .32)
    curtain = mat("Stage | Deep blue canvas", "#123361", .76)
    roof = mat("Stage | Red canvas", "#bb2736", .63)
    trim = mat("Stage | Aluminium", "#b8c2ce", .29, .76)
    steel = mat("Stage | Chromed steel", "#d4dde9", .19, .84)
    zinc = mat("Stage | Barrier rails", "#c7ced6", .39, .36)
    gold = mat("Stage | Brass", "#e0a247", .22, .65)
    porcelain = mat("Stage | Ivory", "#f8ebd5", .35)
    linen = mat("Stage | Letter cloth", "#fff1ca", .68, emit=.28)
    red = mat("Stage | Oxide", "#9c1224", .64)
    pine = mat("Stage | Maple frets", "#ebad5c", .31)
    wood = mat("Stage | Rosewood", "#311c19", .39)
    lacquer = mat("Stage | Crimson lacquer", "#b8122b", .2, .25)
    lagoon = mat("Stage | Surf lacquer", "#14aeab", .18, .26)
    ice = mat("Stage | Pole lamps", "#61c6ff", emit=14)
    amber = mat("Stage | Filament", "#ffc270", emit=18)
    diode = mat("Stage | Pilot", "#5bffd1", emit=4)
    scrim = mat("Stage | Port screening", "#16213b", .82)
    z = 1.15

    def line(points, radius, material, n=7):
        for a, b in zip(points, points[1:]):
            rod(a, b, radius, material, n)

    def beam(a, b, w, h, m):
        # Horizontal normal across the underside, with a sloping top edge.
        p, q = Vector(a), Vector(b)
        u = (q-p).normalized()
        v = Vector((-u.y, u.x, 0)).normalized()
        t = u.cross(v)
        verts = [end + v*dx*w/2 + t*dy*h/2 for end in (p, q)
                 for dx, dy in ((-1,-1), (1,-1), (1,1), (-1,1))]
        mesh(verts, [(3,2,1,0), (4,5,6,7)] +
             [(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)], m)

    def truss(a, b):
        p, q = Vector(a), Vector(b)
        axis = q-p
        d = axis.normalized()
        x = d.orthogonal().normalized() if abs(d.z) > .9 else Vector((0,0,1))
        if abs(d.z) > .9:
            x = Vector((1,0,0))
        y = d.cross(x)
        pts = [x*u*.157+y*v*.157 for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
        count = round(axis.length/.31)
        for j, corner in enumerate(pts):
            adj = pts[(j+1)%4]
            rod(p+corner, q+corner, .026, trim)
            for end in (p,q):
                rod(end+corner, end+adj, .017, trim)
            for i in range(count):
                l, r = (corner,adj) if i%2 else (adj,corner)
                rod(p+axis*(i/count)+l,p+axis*((i+1)/count)+r,.0115,trim,5)

    group("Sleiman  /  01   Rolling deck, wings and steps")
    box((0,-14,.53), (15,7,1.06), rubber)
    for i in range(10):
        for j in range(4):
            box((-6.75+1.5*i,-16.625+1.75*j,z-.045),(1.494,1.744,.09),deck)
    for side in (-1,1):
        box((side*7.5,-14,z-.11),(.065,7,.2),night)
        box((0,-14+3.5*side,z-.11),(15,.055,.21),night)
        for j in range(9):
            box((-7+j*1.75,-14+3.53*side,z-.1),(.045,.015,.075),zinc)
        # Outrigger stacks, steel-grilled dual 18s.
        for i in range(2):
            for j in range(3):
                x,y,h = side*(6.48+i*1.27),-11.16,.39+.77*j
                box((x,y,h),(1.25,1.24,.75),night)
                for k in (-.3,.3):
                    rod((x+k,y+.62,h),(x+k,y+.632,h),.256,rubber,18)
                    rod((x+k,y+.632,h),(x+k,y+.64,h),.132,deck,16,.076)
                for k in range(16):
                    box((x,y+.652,h-.305+.04*k),(1.16,.014,.021),night)
                box((x,y+.665,h),(.075,.012,.036),zinc)
        # Ground-stacked crowd fences.
        for j in range(4):
            mid = side*(1.07+2.15*j)
            y = -9.45
            for h in (.15,1.09):
                rod((mid-1.04,y,h),(mid+1.04,y,h),.023,zinc)
            for a in (-1,1):
                x = mid+a*1.04
                rod((x,y,.05),(x,y,1.09),.021,zinc)
                rod((x,y-.32,.043),(x,y+.32,.043),.023,zinc)
            for i in range(1,15):
                x = mid-1.04+i*2.08/15
                rod((x,y,.15),(x,y,1.09),.013,zinc,6)
    for i in range(6):
        x,h = 7.66+.313*i, z-z*i/6
        box((x,-15.65,h-.04),(.312,1.5,.08),deck)
        box((x+.145,-15.65,h-.01),(.029,1.5,.035),zinc)
    for y in (-16.37,-14.93):
        rod((7.5,y,.99),(9.34,y,.03),.06,night)
        rod((7.55,y,2.17),(9.32,y,1.1),.027,trim)
        for x,h in ((7.55,2.17),(9.32,1.1)):
            rod((x,y,0),(x,y,h),.022,trim)
    for x in (-5.62,5.62):
        for i in range(2):
            mid=x+i*.16
            box((mid,-16.64,1.55+i*.81),(1.62,.75,.79),night)
            for h in (1.21,1.83,1.91):
                box((mid,-16.64,h+i*.81),(1.635,.766,.02),trim)
            for dx in (-.75,.75):
                box((mid+dx,-16.64,1.55+i*.81),(.024,.77,.8),trim)

    group("Sleiman  /  02   Box truss and canopy")
    for x in (-7.16,7.16):
        truss((x,-17.2,5.87),(x,-10.95,5.87))
        for y in (-10.95,-17.2):
            truss((x,y,z),(x,y,5.87))
            box((x,y,z+.06),(.68,.68,.12),night)
    for y in (-10.95,-17.2):
        truss((-7.16,y,5.87),(7.16,y,5.87))
    for dy in (1,-1):
        beam((0,-14.075,6.51),(0,-14.075+3.63*dy,6.12),15.13,.069,roof)
        box((0,-14.075+3.62*dy,6.015),(15.18,.048,.245),curtain)
        box((0,-14.075+3.62*dy,5.89),(15.18,.052,.018),zinc)
        for x in (-7.47,-4.9,-2.45,0,2.45,4.9,7.47):
            rod((x,-14.075,6.43),(x,-14.075+3.57*dy,6.054),.04,trim)
    for x in (-7.48,7.48):
        poly([(x,-17.7,5.9),(x,-10.45,5.9),(x,-10.45,6.13),
              (x,-14.075,6.51),(x,-17.7,6.13)],curtain)
    # The reference concert banner is a scenic identifier, not an event poster.
    box((0,-16.97,2.39),(8.5,.054,2.48),curtain)
    box((0,-16.96,4.29),(8.62,.06,1.33),linen)
    for h in (3.69,4.88):
        box((0,-16.921,h),(8.55,.008,.025),red)
    for x in (-4.23,-2.12,0,2.12,4.23):
        rod((x,-16.98,4.93),(x,-17.04,5.83),.013,night)
    label("Jacksonville Landing",(0,-16.9,4.29),7.75,red,pi,font="georgiab")
    # Hanging line arrays follow a shallow curve down to the near audience.
    for side in (-1,1):
        x = 6.05*side
        for j in range(7):
            a = j*.105
            h = 5.27-.30*j
            y = -11.08-.021*j*j
            beam((x,y-.24,h+.24*sin(a)),(x,y+.24,h-.24*sin(a)),.91,.285,night)
            beam((x,y+.23,h-.23*sin(a)),(x,y+.25,h-.25*sin(a)),.84,.242,rubber)
            for dx in (-.464,.464):
                box((x+dx,y,h),(.025,.21,.24),deck)
            box((x,y+.259,h-.255*sin(a)),(.057,.018,.031),trim)
        for dx in (-.34,.34):
            rod((x+dx,-11.12,5.4),(x+dx,-11.12,5.88),.018,trim)

    group("Sleiman  /  03   River flagstaffs and sewn stripes")
    scarlet = mat("Flags | Old Glory red","#d82443",.67,emit=.09)
    navy = mat("Flags | Union blue","#193368",.65,emit=.09)
    white = mat("Flags | White","#fff6ef",.68,emit=.14)
    for k in range(-2,3):
        x, y, tip = k*3.1,-17.65,13.65
        rod((x,y,0),(x,y,tip),.092,zinc,12,.048)
        rod((x-.078,y,.77),(x-.078,y,tip),.007,porcelain,5)
        ball((x,y,tip),.09,ice)
        rod((x,y,.02),(x,y,.17),.27,steel,10)
        group("River breeze | flag "+str(k+3))
        flag_uv=[]
        def drape(u,v,off,t):
            # The two moving ripples attenuate into the fixed hoist.
            gust=.5+.5*sin(t+k*1.31+v*.83)
            swell=8*u+k*.84+v*.82-4*t+.78*gust
            ripple=16*u+k*.56-v*1.2-7*t
            return (x-.07-u*(2.179+.13*cos(k)+.147*gust)+.13*sin(5*u+k-3*t)*v*u,
                    y+(.261*sin(swell)+.104*sin(ripple)+.042*cos(28*u+v*2.6-9*t)+.26+.36*gust)*u+off,
                    tip-.42-1.47*v-u*(1.12+.192*sin(k)-.431*gust)-.41*u*u+
                    (.128*sin(swell)+.044*sin(ripple)+.101*sin(3*t+k*.78))*u)
        def cloth(u,v,off=0):
            flag_uv.append((u,v,off))
            return drape(u,v,off,0)
        for i in range(13):
            for j in range(40):
                color = navy if j<16 and i<7 else (scarlet if not i%2 else white)
                poly([cloth(j/40,i/13),cloth((j+1)/40,i/13),
                      cloth((j+1)/40,(i+1)/13),cloth(j/40,(i+1)/13)],color)
        for i in range(9):
            for j in range(6-i%2):
                u = .4*(j+1+.5*(i%2))/7
                v = 7/13*(i+1)/10
                for off in (-.006,.006):
                    poly([cloth(u+.0135*cos(pi*t/5)*(1 if t%2==0 else .45),
                                v+.020*sin(pi*t/5)*(1 if t%2==0 else .45),off)
                          for t in range(10)],white)
        flag=flush()
        if 'loop_shapes' in globals():
            loop_shapes(flag,[np.asarray([drape(*uv,tau*j/48) for uv in flag_uv],
                                         dtype=np.float32).ravel()
                              for j in range(1,49)],120+k*6)
        group("Sleiman  /  03   River flagstaffs")
        light("Flagstaff wash",(x-.7,y+.9,6.65),"#ffdfbd",240,.28,(x-.75,y,12.1),38)
    for side in (-1,1):
        x = side*8.2
        y = -11.27
        rod((x,y,.01),(x,y,14.38),.115,zinc,12,.067)
        ball((x,y,14.38),.087,ice)
        for a in (-1,1):
            box((x+a*.23,y,7.1),(.32,.25,.23),deck)
            box((x+a*.23,y+.133,7.1),(.28,.021,.18),amber)

    group("Sleiman  /  04   Pars, moving heads and footlights")
    colors = ("#55c2ff","#ff65a0","#ffb452","#a16cff")
    lenses = [mat("Lamp | "+s,s,.25,emit=28) for s in colors]
    def par(p,q,r,material):
        p,q = Vector(p),Vector(q)
        d = (q-p).normalized()
        rod(p,p+d*r*2.15,r*.77,rubber,12,r)
        rod(p+d*r*1.95,p+d*r*2.27,r*1.045,deck,12)
        rod(p+d*r*2.27,p+d*r*2.31,r*.82,material,12)
        rod(p,p+Vector((0,0,.225)),.029,night)
        return p+d*r*2.33

    shafts = []
    for side in (-1,1):
        for i in range(7):
            x = side*(.48+i*.82)
            origin = par((x,-11.1,5.50),(x*.72,-14,z),.139,
                         (amber,lenses[2],lenses[0])[i%3])
            if i in (1,5):
                light("Warm front wash",origin,"#ffce9f",301,.298,(x*.89,-13.65,z+.8),68)
        for i in range(3):
            x = side*(1.17+i*1.98)
            t = (side*(3.9,1.0,7.45)[i],(-9.5,-11.85,-8.55)[i],(.1,1.18,.1)[i])
            c = (0,1,3)[i]
            pivot=Vector((x,-16.66,5.38))
            box((x,-16.68,5.69),(.50,.42,.16),rubber)
            for direction in (-1,1):
                rod((x+direction*.213,-16.66,5.38),(x+direction*.213,-16.66,5.63),.029,deck)
            shafts.append((pivot,Vector(t),c,side,i))
        for i in range(5):
            x = (4.62+.355*(i%2))*side
            h = 2.01+.61*i
            box((x,-16.85,h),(.38,.3,.68),night)
            par((x,-16.72,h),(x*.4,-10,2.25),.146,amber if i%2 else lenses[1])
        origin = par((side*4.4,-16.23,1.39),(side*3.4,-16.95,4.4),.13,lenses[0])
        light("Silk wash",origin,"#7a9bff",160,.15,(side*3.4,-16.98,3.5),75)
        light("Spill beyond apron",(side*4.1,-10.5,5.66),
              "#ffc055" if side>0 else "#ff74a7",650,.4,(side*1.1,-5,.2),70)
        light("Drum rim",(side*1.9,-16.4,4.5),"#59bcff",180,.2,(0,-15,2.29),58)
        for j in range(5):
            x = side*(j*1.13+.55)
            for k in range(8):
                box((x+.09*(k-3.5),-10.455,1.09),(.05,.022,.032),
                    lenses[1] if j%2 else lenses[0])

    # Restrict the suggestion of stage haze to the camera. No global
    # volume or path-traced scattering is needed for this small effect.
    group("Sleiman  /  05   Haze shafts (optional)")
    def haze(c):
        m = mat("Haze | "+colors[c],colors[c])
        nt = m.node_tree
        nt.nodes.clear()
        def node(kind,x,y):
            b = nt.nodes.new("ShaderNode"+kind)
            b.location = (x,y)
            return b
        link = nt.links.new
        geo = node("NewGeometry",-1080,20)
        path = node("LightPath",-250,-230)
        sep = node("SeparateXYZ",-870,210)
        link(geo.outputs["Position"],sep.inputs[0])
        fade = node("MapRange",-655,285)
        link(sep.outputs["Z"],fade.inputs["Value"])
        for name,value in (("From Min",.3),("From Max",5.35),("To Min",.014),("To Max",.193)):
            fade.inputs[name].default_value = value
        dot = node("VectorMath",-655,-45)
        dot.operation = "DOT_PRODUCT"
        link(geo.outputs["Normal"],dot.inputs[0])
        link(geo.outputs["Incoming"],dot.inputs[1])
        mul = node("Math",-460,180)
        mul.operation = "MULTIPLY"
        mul.use_clamp = True
        link(dot.outputs["Value"],mul.inputs[0])
        link(fade.outputs["Result"],mul.inputs[1])
        cam_only = node("Math",0,140)
        cam_only.operation = "MULTIPLY"
        link(path.outputs["Is Camera Ray"],cam_only.inputs[0])
        link(mul.outputs["Value"],cam_only.inputs[1])
        glow = node("Emission",200,180)
        glow.inputs[0].default_value = tuple((int(colors[c][t:t+2],16)/255)**2.2 for t in (1,3,5))+(1,)
        dist=node("CameraData",-482,-461)
        fall=node("MapRange",-252,-496)
        fall.interpolation_type="SMOOTHERSTEP"
        link(dist.outputs["View Distance"],fall.inputs[0])
        for j,w in enumerate([.47,7.57,.038,1.]):fall.inputs[j+1].default_value=w
        depth=node("Math",15,-182)
        depth.operation="MULTIPLY"
        link(cam_only.outputs[0],depth.inputs[0])
        link(fall.outputs[0],depth.inputs[1])
        link(depth.outputs[0],glow.inputs[1])
        clear = node("BsdfTransparent",200,0)
        add = node("AddShader",420,100)
        link(clear.outputs[0],add.inputs[0])
        link(glow.outputs[0],add.inputs[1])
        link(add.outputs[0],node("OutputMaterial",620,100).inputs["Surface"])
        return m

    haze_mats = {c:haze(c) for c in (0,1,3)}
    for pivot,q,c,side,index in shafts:
        # Housing and visible light cone are coaxial in the head's local frame.
        # The fixture pivots on its yoke. Its child spotlight follows the lens.
        group('Show light | moving head '+str(index+1)+' '+('east' if side>0 else 'west'))
        R=.194
        rod((0,0,-.115),(0,0,R*2.15),R*.77,rubber,16,R)
        rod((0,0,R*1.95),(0,0,R*2.27),R*1.045,deck,16)
        rod((0,0,R*2.27),(0,0,R*2.31),R*.82,lenses[c],16)
        rod((-.216,0,0),(.216,0,0),.041,trim,12)
        house=flush()
        spot=light("Backlight  /  "+colors[c],(0,0,R*2.33),colors[c],672,.169,(0,0,1),22)
        spot.parent=house
        spot.rotation_euler=(pi,0,0)
        group('Sleiman  /  05   Haze shafts (optional)')
        reach=(q-pivot).length
        n=32
        verts=[(r*cos(i*tau/n),r*sin(i*tau/n),v)
               for v,r in ((R*2.33,.14),(reach,.14+(reach-R*2.33)*.145))
               for i in range(n)]
        mesh(verts,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],haze_mats[c],True)
        cone=flush()
        cone.parent=house
        def focus(f):
            a=tau*f/96+.74*index+.26*sin(tau*f/192+side*1.56)
            drift=Vector((side*(.95+.23*index)*sin(a),.58*cos(a+.4*side),.13*sin(2*a)))
            return pivot,q+drift-pivot
        _band_key_prop(house,focus,4,192)

    group("Backline  /  Monitor mixes, pedalboards and cabinets")
    for i,x in enumerate((-4.4,-2.65,-.90,.90,2.65,4.4)):
        y=-11.1
        yz = [(-.27,.03),(.255,.03),(.255,.318),(.05,.318),(-.27,.094)]
        verts = [(x+dx,y+dy,z+dh) for dx in (-.33,.33) for dy,dh in yz]
        mesh(verts,[(4,3,2,1,0),(5,6,7,8,9)]+
             [(j,(j+1)%5,(j+1)%5+5,j+5) for j in range(5)],night)
        box((x,y+.258,z+.16),(.555,.011,.192),rubber)
        box((x,y+.265,z+.16),(.093,.012,.033),trim)
        beam((x,y-.249,z+.111),(x,y+.035,z+.312),.579,.011,rubber)
        line([(x+.32,y,z+.055),(x+.37,y-.06,z+.01),
              (x+.39,y-.21,z+.01),(x+.49,y-.33,z+.01),
              (x+.63,y-.37,z+.01),(5.41,y-.4-.02*i,z+.01)],.009,rubber)
    for x in (-3.08,2.98):
        y=-15.39
        for i in range(2):
            h = z+.41+i*.81
            box((x,y,h),(1.00,.46,.81),rubber)
            box((x,y+.231,h),(.941,.022,.74),deck)
            for j in (-1,1):
                for k in (-1,1):
                    rod((x+.236*j,y+.245,h+.174*k),(x+.236*j,y+.255,h+.174*k),
                        .167,night,16)
            box((x,y+.263,h),(.193,.016,.029),zinc)
        box((x,y,z+1.75),(.91,.39,.26),night)
        box((x,y+.2,z+1.722),(.78,.02,.104),gold)
        for j in range(9):
            rod((x+.08*j-.32,y+.209,z+1.73),(x+.08*j-.32,y+.237,z+1.73),
                .02,diode if j==8 else rubber)

    if 'person' not in globals() or rough:
        return

    # A fictional five-piece. Local frame +X is a musician's right,
    # +Y is forward, and the origin is directly under the hips.
    def local(x,y,h,yaw=0):
        right=Vector((cos(yaw),sin(yaw),0))
        forward=Vector((-sin(yaw),cos(yaw),0))
        origin=Vector((x,y,h))
        return lambda u,v,w:origin+right*u+forward*v+Vector((0,0,w))

    def stand(p,h=.9,spread=.265):
        foot = p(0,0,.17)
        tip = p(0,0,h)
        rod(foot,tip,.013,steel)
        for a in (0,tau/3,2*tau/3):
            bottom = p(spread*cos(a),spread*sin(a),.025)
            rod(foot,bottom,.012,steel)
            ball(bottom,(.026,.026,.016),rubber)
        rod(p(0,0,h*.55),p(0,0,h*.55+.059),.022,rubber)

    def mic(p,q):
        direction=(q-p).normalized()
        rod(p,q,.016,night,48,.022)
        for offset,sleeve,radius in [(.024,rubber,.026),(.041,steel,.022),(.053,trim,.0223),(.161,rubber,.0228)]:
            rod(q-direction*(offset+.0072),q-direction*offset,radius,sleeve,44)
        ball(q,.0314,night,28,16)
        vx=direction.cross(Vector((0,0,1))).normalized();vy=vx.cross(direction)
        for j in range(-10,11):
            rr=sqrt(.0319**2-(j*.00291)**2)
            rod(q+direction*(j*.00291-.000607),q+direction*(j*.00291+.000607),rr,trim,32)
        for k in range(32):
            def pl(j):
                theta=j*.229
                a=k*tau/32+theta*.291
                return q+.03212*(sin(theta)*direction+cos(theta)*(vx*cos(a)+vy*sin(a)))
            line([pl(j) for j in range(-6,7)],.000672,steel,4)
        rod(q-direction*.0031,q+direction*.0031,.03284,steel,28)

    def strings(x,y,a,bass):
        group("Band  /  "+("Bass, strap and patch cable" if bass else
                         "Electric guitar, strap and patch cable"))
        W = local(x,y,z,a)
        c = .39 if bass else .28
        L = .897 if bass else .754
        n = 4 if bass else 6
        base = -.025 if bass else .035
        paint = lagoon if bass else lacquer
        # Body centre with longitudinal, transverse and face offsets.
        def G(u,v,t):
            return W(.095-u*cos(c)+v*sin(c),.192+t,1.008+base+u*sin(c)+v*cos(c))
        person(x,y,z,pi/2+a,pose="bass" if bass else "guitar",team="band",
               close=True,h=1.78,sex="f" if bass else "m",seed=14 if bass else 92,
               hands=((.11,.241,1.003+base),(.095-.55*cos(c),.217,1.008+base+.55*sin(c))))
        contour = [(-.216,-.028),(-.204,-.080),(-.155,-.139),(-.098,-.164),(-.042,-.156),
                   (.015,-.114),(.078,-.097),(.151,-.122),(.192,-.121),(.215,-.093),
                   (.148,-.069),(.131,-.049),(.16,-.033),(.209,-.032),(.209,.038),
                   (.181,.055),(.214,.084),(.302,.118),(.296,.14),(.248,.15),(.178,.138),
                   (.108,.11),(.045,.105),(-.023,.144),(-.073,.161),(-.139,.153),
                   (-.187,.117),(-.212,.058)]
        def roundover(path):
            out=[]
            for i,(u,v) in enumerate(path):
                x0,y0=path[(i+1)%len(path)]
                out.extend((u+w*(x0-u),v+w*(y0-v)) for w in (.21,.79))
            return out
        contour=roundover(roundover(roundover(contour)))
        def profile(points,back,front,m):
            count = len(points)
            vv = [G(u,v,t) for t in (back,front) for u,v in points]
            mesh(vv,[tuple(reversed(range(count))),tuple(range(count,2*count))]+
                 [(i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count)],m)
        profile(contour,-.025,.024,paint)
        profile(roundover(roundover([(-.085,-.079),(.078,-.088),(.14,-.054),(.17,-.03),
                 (.17,.029),(.10,.054),(-.063,.032)])),.024,.027,porcelain)
        profile([(.135,-.028),(L,-.021),(L,.021),(.135,.028)],-.009,.026,wood)
        profile([(L,-.022),(L+.144,-.043),(L+.174,-.024),(L+.131,.016),
                 (L+.024,.036),(L,.021)],-.007,.026,pine)
        for i in range(22):
            u=-.075+(L+.075)*2**(-i/12)
            if u>.165:
                rod(G(u,-.024,.027),G(u,.024,.027),.0012,trim,5)
        for i in range(n):
            v=(i-(n-1)/2)*.033/(n-1)
            rod(G(-.091,v,.034),G(L+.02,v,.03),.0008,steel,5)
            u=L+.017+.127*i/(n-1)
            rod(G(u,-.05,.012),G(u,-.019,.012),.004,trim)
            ball(G(u,-.053,.012),(.009,.009,.006),trim)
            rod(G(u,.012,.027),G(u,.012,.041),.00566,steel,12)
            rod(G(L,v,.031),G(u,.012,.037),.00097,steel,5)
            rod(G(-.091,v,.032),G(-.105,v,.04),.0031,trim,8)
        rod(G(L,-.022,.029),G(L,.022,.029),.0039,porcelain,10)
        for i in (3,5,7,9,12,15,17,19,21):
            u=-.075+(L+.075)*2**(-(i-.5)/12)
            if u>.166:
                for vv in ((-.010,.010) if i==12 else (0,)):
                    rod(G(u,vv,.026),G(u,vv,.0272),.0038,porcelain,12)
        for u in (-.099,-.015,.084):
            rod(G(u,-.034,.029),G(u,.034,.029),.009,steel if u<-.08 else rubber,8)
        # Metal binding catches highlights on the lacquer body. The strap
        # is a flat web from the upper horn to the opposite lower bout.
        for i,(u,v) in enumerate(contour):
            du,dv=contour[(i+1)%len(contour)]
            rod(G(u,v,.022),G(du,dv,.022),.0026,trim if bass else porcelain,5)
        for i in (3,5,7,9,12,15,17,19):
            u=-.075+(L+.075)*2**(-(i-.5)/12)
            if u>.177:
                for v in ((-.011,.011) if i==12 else (0,)):
                    rod(G(u,v,.026),G(u,v,.028),.0037,porcelain,10)
        for j in range(n):
            v=(j-(n-1)/2)*.034/(n-1)
            for u in (-.015,.084):
                rod(G(u,v,.032),G(u,v,.04),.0024,trim,8)
        for u in (-.09,-.033):
            rod(G(u,-.114,.025),G(u,-.114,.039),.0125,gold,16,.011)
            rod(G(u,-.114,.039),G(u,-.114,.04),.0098,porcelain,16)
            rod(G(u,-.114,.041),G(u+.003,-.107,.041),.0012,night,6)
        rod(G(.021,-.093,.027),G(.057,-.076,.027),.0025,rubber,8)
        rod(G(.037,-.084,.027),G(.047,-.081,.039),.0019,steel,6)
        ball(G(.047,-.081,.039),.0038,porcelain)
        for u,v in [(-.068,-.067),(.116,-.055),(.134,.018),(-.069,.014),(.076,-.073)]:
            rod(G(u,v,.026),G(u,v,.028),.0027,trim,8)
        # The leather strap is animated with the jacket, joining these buttons.
        for u0,v0 in [( -.185,.038),(.253,.122)]:
            rod(G(u0,v0,-.01),G(u0,v0,.032),.006,trim,12)
            rod(G(u0,v0,.032),G(u0,v0,.035),.009,steel,16)

        line([G(-.168,-.099,.01),W(.316,.107,.65),W(.345,.03,.28),
              W(.335,.08,.09),W(.342,.205,.014),W(.317,.35,.014),
              W(.21,.458,.014),W(.085,.497,.014)],.006,rubber)
        box(W(0,.485,.038),(.59,.244,.073),night,a)
        for j,m in enumerate((gold,lagoon,lacquer,trim)):
            u = -.19+j*.127
            box(W(u,.47,.092),(.099,.145,.064),m,a)
            ball(W(u,.425,.128),.014,steel)
            ball(W(u,.52,.129),.009,diode)
        # Place the boom outside the fingerboard in the solo camera.
        base_pt=W(-.972,.473,0.)
        M = local(base_pt.x,base_pt.y,base_pt.z,a)
        stand(M,1.295)
        hinge=M(0,0,1.295)
        barrel=W(-.172,.346,1.505)
        rod(hinge+(hinge-barrel)*.323,barrel,.0107,night)
        rod(hinge+(hinge-barrel)*.341,hinge+(hinge-barrel)*.21,.023,night)
        rod(M(0,-.029,1.295),M(0,.032,1.295),.035,rubber,14)
        rod(M(0,.032,1.295),M(0,.05,1.295),.023,trim,12)
        mic(barrel,W(-.058,.19,1.512 if bass else 1.544))
        line([barrel,W(-.322,.369,1.425),W(-.636,.428,1.342),hinge,
              M(-.021,.008,.872),M(.007,.023,.514),M(.025,.027,.134),
              M(.074,.119,.024),M(.18,.156,.01),M(.283,.114,.009),
              M(.421,.065,.011),M(.62,-.08,.01)],.004,rubber)
        for i in range(2):
            rod(M(0,0,.31+.648*i),M(0,0,.337+.648*i),.016,rubber)

    strings(-2.66,-12.56,-.19,False)
    strings(2.53,-12.68,.21,True)

    group("Band  /  Lead vocal and handheld mic")
    V = local(0,-11.93,z,.155)
    person(0,-11.93,z,pi/2+.155,pose="vocal",team="band",close=True,
           h=1.78,sex="f",seed=882,hands=((.064,.255,1.533),(-.419,.37,1.568)))
    group('Band | wireless handheld')
    # Origin at the grip, local +Z toward the lips.
    rod((0,0,-.131),(0,0,.065),.015,night,40,.0215)
    rod((0,0,-.126),(0,0,-.108),.0175,rubber,20)
    rod((0,0,-.098),(0,0,-.092),.018,gold,20)
    rod((0,0,.052),(0,0,.083),.024,steel,48,.027)
    ball((0,0,.104),(.031,.031,.033),night,20,12)
    for j in range(-10,11):
        r=.0315*sqrt(1-(j*.00291/.033)**2)
        rod((0,0,.104+j*.00291-.00056),(0,0,.104+j*.00291+.00056),r,trim,32)
    rod((0,0,.101),(0,0,.107),.0325,steel,36)
    # Staggered wire mesh at the capsule, and locking ring at the base.
    for i in range(31):
        a=tau*i/31
        pts=[]
        for j in range(-6,7):
            bend=j*.219
            pts.append((.03155*cos(a+bend*.33)*cos(bend),.03155*sin(a+bend*.33)*cos(bend),.104+.0325*sin(bend)))
        line(pts,.00058,trim,4)
    rod((0,0,-.033),(0,0,-.01),.0206,night,24)
    rod((0,0,-.062),(0,0,-.058),.0192,gold,40)
    def mic_pose(f):
        point,axis=band_mic(f)
        return V(*point),V(*axis)-V(0,0,0)
    _band_key_prop(flush(),mic_pose,1,192)

    group("Band  /  Stage piano")
    x,y,a=4.45,-14.28,.45
    P=local(x,y,z,a)
    person(x,y,z,pi/2+a,pose="keys",team="band",close=True,h=1.78,sex="m",seed=148)
    for i in (-1,1):
        for j in (.397,.64):
            rod(P(.422*i,j,.039),P(-.397*i,j,.887),.026,night)
        for dx,h in ((.422*i,.039),(.397*i,.884)):
            rod(P(dx,.32,h),P(dx,.734,h),.03,rubber)
    box(P(0,.539,.927),(1.41,.392,.104),lacquer,a)
    box(P(0,.646,.983),(1.35,.166,.058),night,a)
    group("Band | performance keybed")
    for i in range(52):
        u=.023*(i-25.5)
        if .075<abs(u)<.312:
            group("Band | piano note "+str(i+1))
            box((0,-.0915,0),(.0219,.183,.023),porcelain)
            ob=flush()
            ob.location=P(u,.5375,.989)
            ob.rotation_euler=(0,0,a)
            d=1 if u>0 else -1
            # Choose keys from each hand's path. Front edges descend about
            # 9 mm, turning on the hinge instead of translating freely.
            notes=[]
            for f in range(0,48,2):
                px,py,pz=band_hands('keys',None,f)[int(d<0)]
                amount=max(0.,min(1.,1.-(pz-1.046)*44))
                closeness=min(abs(u-px-.025),abs(u-px+.025))
                notes.append(.052*amount*_band_ease((.026-closeness)/.016))
            for f in range(0,481,2):
                ob.rotation_euler.x=notes[f%48//2]
                ob.keyframe_insert('rotation_euler',index=0,frame=f+1)
            group("Band | piano hardware")
        else:
            box(P(u,.446,.989),(.0219,.183,.023),porcelain,a)
        if i%7 in (0,2,3,5,6) and i<51:
            box(P(u+.0115,.488,1.009),(.012,.097,.021),rubber,a)

    for i in range(16):
        box(P(.13+i*.029,.613,1.016),(.014,.019,.009),diode if not i%3 else trim,a)
    line([P(.69,.674,.927),P(.712,.661,.65),P(.54,.652,.084),
          P(.523,.71,.013),P(.571,.815,.013),P(.769,.918,.013)],.008,rubber)

    group("Band  /  Drum riser, five-piece kit and brass")
    x,y,h = -.625,-16.047,z+.283
    D = local(x,y,h)
    box(D(0,.471,-.142),(2.66,2.26,.282),night)
    box(D(0,.471,-.008),(2.59,2.21,.014),wood)
    for dx in (-1.29,1.29):
        box(D(dx,.471,-.138),(.012,2.267,.255),trim)
    stand(D,.411,.204)
    rod(D(0,0,.36),D(0,0,.444),.174,rubber,24)
    person(x,y,h,pi/2,pose="drums",team="band",close=True,h=1.78,sex="m",seed=293,
           hands=((.227,.364,.813),(-.254,.33,1.013)))
    for d in (1,-1):
        group('Band | drumstick '+('snare' if d==1 else 'hi-hat'))
        rod((0,0,-.115),(0,0,.218),.0083,pine,10,.0072)
        rod((0,0,.218),(0,0,.286),.0072,pine,10,.0045)
        ball((0,0,.292),(.007,.007,.011),pine,10,5)
        for j in range(2):
            rod((0,0,-.069+j*.009),(0,0,-.065+j*.009),.0085,night,10)
        _band_key_prop(flush(),lambda f:(D(*band_stick(d,f)[0]),band_stick(d,f)[1]))
    group('Band | drum shells, cymbals and stands')

    def shell(a,b,r,m):
        d=(b-a).normalized()
        u=d.orthogonal().normalized()
        v=d.cross(u)
        rod(a,b,r,m,28)
        for p in (a,b):
            rod(p-.011*d,p+.011*d,r+.01,steel,28)
        rod(b+.009*d,b+.014*d,r-.008,porcelain,28)
        for i in range(8):
            offset=(u*cos(i*tau/8)+v*sin(i*tau/8))*(r+.005)
            rod(a+offset,b+offset,.0065,steel)
            rod(b+offset-.049*d,b+offset-.028*d,.012,trim)

    shell(D(0,.653,.321),D(0,1.135,.321),.297,lacquer)
    rod(D(.124,1.147,.228),D(.124,1.155,.228),.058,night,16)
    for side in (-1,1):
        rod(D(side*.201,.982,.208),D(side*.342,.958,.021),.014,steel)
        rod(D(0,.861,.552),D(side*.172,.839,.769),.013,steel)
        shell(D(side*.172,.9,.679),D(side*.172,.831,.891),
              .152+.008*side,lacquer)
    stand(local(x,y+.423,h),.572,.126)
    shell(D(0,.423,.55),D(0,.423,.679),.154,steel)
    shell(D(.476,.341,.304),D(.476,.341,.639),.189,lacquer)
    for i in range(3):
        u,v=cos(tau*i/3),sin(tau*i/3)
        rod(D(.476+.197*u,.341+.197*v,.492),D(.476+.225*u,.341+.225*v,.018),.009,steel)
    for u,v,w,r,j in ((-.454,.521,.759,.176,0),(.659,.8,.999,.253,1),
                      (-.609,.899,1.137,.222,2),(.525,.551,1.282,.218,3)):
        stand(local(x+u,y+v,h),w+.074)
        for k in range(2 if j==0 else 1):
            group('Band  /  Lathed cymbal %d'%j)
            rod((0,0,-.003),(0,0,0),r,gold,56,r)
            rod((0,0,0),(0,0,.008),r,gold,56,r*.72)
            rod((0,0,.008),(0,0,.022),r*.72,gold,56,.057)
            rod((0,0,.022),(0,0,.042),.057,gold,48,.041)
            rod((0,0,.042),(0,0,.046),.041,gold,32,.026)
            patina=mat('Brass • turned rings','#b47933',.283,.76)
            for z0 in [.002,.004,.0047,.007]:
                radius=r*(1-.28*z0/.008)
                rod((0,0,z0+.0002),(0,0,z0+.000245),radius,patina,56)
            box((0,r*.68,.01),(.032,.012,.001),rubber,.056)
            rod((0,0,.044),(0,0,.056),.019,rubber)
            rod((0,0,.054),(0,0,.064),.012,steel)
            rod((-.019,0,.065),(.019,0,.065),.0048,steel)
            dish=flush()
            dish.location=D(u,v,w-.028*k)
            if k:dish.rotation_euler.x=pi
            else:
                for f in range(97):
                    t=tau*f/96
                    hat=.009*(.5-.5*cos(16*t)) if j==0 else 0
                    body=.008 if j else .011
                    dish.rotation_euler=(.04*(j>0)+body*sin(16*t+j),.075*u+body*.81*sin(8*t+j),.37*j)
                    dish.location.z=h+w+hat
                    dish.keyframe_insert('location',frame=f+1,index=2)
                    dish.keyframe_insert('rotation_euler',frame=f+1)
            group('Band  /  Pedal coupling and tripod locks')
            for z0 in [.302,.591,.666]:
                rod(D(u,v,z0),D(u,v,z0+.035),.0185,steel)
                rod(D(u,v,z0+.021),D(u+.038,v,z0+.021),.006,night)
        if j==0:
            box(D(u,v-.077,.017),(.068,.218,.018),night)
            for t in range(8):box(D(u,v-.118+.017*t,.03),(.053,.004,.004),steel)
            rod(D(u,v,.02),D(u,v,.186),.018,trim)
