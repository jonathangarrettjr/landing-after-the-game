# Blue bridge • steel lift towers, service rails, lift hut, cable falls.
# All in bridge station coordinates before the parent is rotated to survey alignment.
def historic_lift(blue,lit,edge,steel,alu,night,concrete,granite,stop,lamp):
    S=(-1,1)
    # The old light plot illuminated the moving truss and pier bases most strongly.
    for m,c,gain in [(blue,'#194095',.233),(lit,'#1648cf',.785),(edge,'#517fff',1.996)]:
        nt=m.node_tree
        bs=nt.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(*rgb(c),1)
        bs.inputs['Metallic'].default_value=.317
        bs.inputs['Roughness'].default_value=.337
        pos=node(nt,'ShaderNodeNewGeometry',-924,71)
        sep=node(nt,'ShaderNodeSeparateXYZ',-715,81)
        lm=node(nt,'ShaderNodeMapRange',-526,82)
        for j,z in [(1,10.),(2,56.),(3,gain),(4,gain*.228)]:lm.inputs[j].default_value=z
        link(nt,pos,'Position',sep,0);link(nt,sep,2,lm,0);link(nt,lm,0,bs,'Emission Strength')
        scuff=node(nt,'ShaderNodeTexNoise',-613,-302)
        scuff.inputs['Scale'].default_value=3.34;scuff.inputs['Detail'].default_value=3.
        link(nt,pos,'Position',scuff,0)
        roughness=node(nt,'ShaderNodeMapRange',-343,-273)
        roughness.inputs[3].default_value=.212;roughness.inputs[4].default_value=.642
        link(nt,scuff,'Fac',roughness,0);link(nt,roughness,0,bs,'Roughness')
    darkblue=mat('Bridge • blue marine steel','#163573',.334,.417,.089)
    doorblue=mat('Bridge • powder blue baffles','#224fbb',.44,.269,.265)
    glazing=mat('Bridge • tower shadows','#091321',.242,.298)
    tin=mat('Bridge • hot-dip zinc','#85a6cb',.324,.605,.051)
    rivet=mat('Bridge • bolt cap','#213d7e',.312,.656,.076)
    bluehalo=mat('Bridge • halide blue','#3076ff',.235,.11,10.37)
    cablemetal=mat('Bridge • greased steel','#253040',.43,.66)
    lensred=mat('Bridge • channel red','#ff1914',.18,.1,6.85)
    def footwalk(A,B,high=1.15,paint=blue,period=1.792):
        A=Vector(A);B=Vector(B);n=ceil((B-A).length/period)
        for k in range(n+1):
            pt=A.lerp(B,k/n)
            rod(pt,pt+Vector((0,0,high)),.032,paint,6)
        for h in [.159,.613,high]:
            shift=Vector((0,0,h));rod(A+shift,B+shift,.034,paint,7)
    def ladder(x,y,z,a,r):
        for d in S:rod((x+d*.272,y,z),(x+d*.272,y,a),.031,r)
        for i in range(ceil((a-z)/.291)):
            rod((x-.274,y,z+.112+.291*i),(x+.274,y,z+.112+.291*i),.022,r,5)
    def wall_web(A,B,w,d,m):
        # Width in XY and depth on the interval normal to the member.
        beam(A,B,w,d,m)
        v=Vector(B)-Vector(A);u=v.cross(Vector((0,0,1))).normalized()
        for sign0 in [-1,1]:
            aa=Vector(A)+u*w*.499*sign0;bb=aa+v
            beam(aa,bb,.058,d+.127,darkblue)
            count=round(v.length/.787)
            for i in range(count):
                pt=aa.lerp(bb,(i+.5)/count)
                rod(pt,pt+u*sign0*.061,.049,doorblue,6)
    for side in [-1,1]:
        y=56*side
        group('Steelwork • tower '+str(side))
        # Deep blue vertical uprights with a riveted flange at each corner.
        for a in S:
            x=7.643*a
            for b in S:
                Y=y+b*2.466
                box((x,Y,31.09),(.96,.909,57.378),blue)
                for d in S:
                    box((x+d*.496,Y,31.576),(.117,1.108,56.384),lit)
                    box((x,Y+d*.467,31.576),(1.103,.127,56.394),darkblue)
                    box((x+a*.554,Y+d*.47,29.71),(.082,.148,40.77),lit)
                for k in range(17):
                    z=4.96+3.264*k
                    box((x,Y,z),(1.072,1.063,.37),darkblue)
                    for j in [-.341,.341]:
                        for h in (z-.122,z+.113):
                            rod((x+j,Y+.488*b,h),(x+j,Y+.571*b,h),.048,doorblue,6)
            # Pier feet and the open support frame below sidewalk level.
            box((x,y,2.051),(4.45,7.93,2.313),granite)
            box((x,y,3.203),(3.753,7.623,.466),concrete)
            box((x,y,3.64),(2.291,6.68,.496),blue)
            for j in range(2):
                z=3.862+2.947*j
                box((x,y,z),(.677,5.23,.39),lit)
                wall_web((x,y+(-1)**j*2.377,z),(x,y-(-1)**j*2.377,z+3.087),.262,.471,lit)
            for b in S:
                xx=x+a*.787
                box((xx,y+2.281*b,6.89),(.629,.528,6.538),lit)
                beam((xx+a*.412,y+2.271*b,3.781),(xx,y+2.277*b,9.837),.214,.329,edge)
                box((x+a*1.315,y+b*2.413,3.576),(.611,.449,.32),tin)
                box((x+a*1.315,y+b*2.413,3.792),(.499,.339,.167),bluehalo)
                light('Pier • hard uplight',(x+a*1.323,y+b*2.395,3.89),'#193aff',1179,.295,(x,y+1.13*b,8.976),74)
            for j in range(11):
                z=11.8+j*3.881
                box((x,y,z),(.709,5.023,.402),blue)
                b=(-1)**j
                wall_web((x,y+2.367*b,z),(x,y-2.367*b,z+3.894),.292,.348,lit)
            for j in range(7):
                box((x-a*.91,y+(j-3)*.274,32.832),(.061,.065,41.988),cablemetal)
                rod((x-a*.822,y+side*(2.03+.06*j),21.644),(x-a*.822,y+side*(2.03+.06*j),54.626),.042,cablemetal,6)
            for j in range(5):
                rod((x-a*(1.16+.286*j),y,57.272),(x-a*(1.312+.286*j),y,57.272),1.807,darkblue,24)
            box((x,y,56.396),(1.06,5.793,6.478),doorblue)
            for j in range(6):
                box((x+a*.539,y,53.409+j*1.094),(.046,5.77,.04),darkblue)
            for j in range(14):
                for h in [53.481,56.687,59.416]:
                    rod((x+a*.541,y-2.61+j*.402,h),(x+a*.59,y-2.61+j*.402,h),.045,rivet,6)
            box((x+a*.583,y,53.019),(.169,5.982,.191),lit)
            box((x+a*.633,y,59.52),(.195,6.11,.148),tin)
            for z in [21.72,33.15,52.877]:
                box((x+a*.867,y,z),(1.13,6.12,.151),darkblue)
                footwalk((x+a*1.361,y-3.04,z),(x+a*1.361,y+3.04,z),1.067,tin,1.14)
                for b in S:beam((x,y+b*2.47,z-1.107),(x+a*1.381,y+b*2.47,z),.126,.143,blue)
            ladder(x+a*.913,y+2.102*side,21.8,53.961,darkblue)
            ball((x+2.287*a,y+side*3.221,2.625),.178,lensred)
            light('Main Street • reflected cobalt',(x+a*3.26,y,1.31),'#243cff',871,1.241)
            light('Main Street • steel wash',(x+a*1.78,y,13),'#315bff',1689,.51,(x,y,32.7),33)
        # Double X above the truss. Open machinery screen with a shorter window row.
        for b in S:
            Y=y+b*2.469
            for j in range(2):
                z=21.831+j*9.299
                box((0,Y,z),(15.283,.498,.348),lit)
                for a in S:
                    wall_web((a*7.137,Y,z),(-a*7.137,Y,z+9.303),.37,.479,lit)
                box((0,Y,z+4.645),(1.212,.57,.773),blue)
            for z,h in [(41.335,2.574),(53.151,2.379),(58.944,1.858)]:
                box((0,Y,z),(15.842,.549,h),doorblue)
                for dx in range(-6,7,2):box((dx,Y+b*.289,z),(.061,.077,h*.931),darkblue)
            for j in range(9):
                x=(j-4)*1.718
                box((x,Y,50.512),(.357,.689,17.826),lit)
                box((x,Y+b*.346,50.492),(.448,.074,17.691),doorblue)
            for z in [40.24,42.525,51.968,54.274,57.996,59.901]:
                box((0,Y+b*.319,z),(16.618,.187,.184),blue)
            light('Tower • wash',(0,Y+b*3.568,32.49),'#5b76ff',2188,.82,(0,Y,39.41),81)
            for j0 in (-1,1):
                light('Machinery • blue wash',(j0*4.583,Y+b*2.71,58.911),'#405aff',836,1.122,(j0*4.024,Y,49.031),65)
                rod((j0*7.616,Y+b*.659,42.911),(j0*7.616,Y+b*.659,59.818),.051,edge,5)
            for k in range(-3,4):
                box((k*2.502,Y+b*.55,59.94),(.271,.297,.162),tin)
                ball((k*2.502,Y+b*.697,59.969),.091,bluehalo)
        box((0,y,46.207),(12.801,3.342,8.219),glazing)
        box((0,y,51.188),(13.511,3.27,.953),steel)
        box((0,y,56.323),(14.303,3.564,4.016),glazing)
        # Side channels and a lintel behind the upper machinery windows.
        box((0,y,58.773),(14.384,4.517,.652),darkblue)
        for a in S:
            box((a*6.877,y,56.51),(.349,5.009,3.919),doorblue)
            box((0,y+2.24*a,54.252),(14.539,.384,.346),lit)
            for k in range(-4,5):
                box((k*1.718,y+2.102*a,56.143),(.299,.619,3.948),blue)
            for k in (-3,0,3):
                box((k*1.719+.854,y+a*1.879,56.233),(.983,.114,2.779),mat('Bridge • interior blue glass','#203675',.264,.398,.184))
        box((0,y,59.923),(16.671,6.131,.409),darkblue)
        for j in range(17):
            box((-7.88+.988*j,y,60.154),(.074,5.8,.062),steel)
        for a in S:
            footwalk((a*8.116,y-2.86,60.12),(a*8.116,y+2.86,60.12),1.118,tin)
            footwalk((-8.11,y+a*2.861,60.12),(8.11,y+a*2.861,60.12),1.118,tin)
            box((6.829*a,y,60.46),(.358,.417,.934),blue)
            rod((6.829*a,y,60.721),(6.829*a,y,61.073),.166,tin,12)
            ball((6.829*a,y,61.17),(.163,.163,.227),lensred,12,7)
        for i in range(3):
            box((-4.1+i*4.064,y,60.279),(2.304,1.353,.234),steel)
            box((-4.1+i*4.064,y,60.465),(2.061,1.133,.132),darkblue)
    group('Main Street • operator walkways and signals')
    # Enclosed cabin between the trusses. A railed catwalk runs at the service level.
    z0=18.75
    for y0 in [-5.17,5.17]:
        box((0,y0,z0-.226),(16.9,.411,.693),lit)
        for x0 in [-6.508,6.508]:
            beam((x0,y0,z0-.492),(x0*.806,y0,22.428),.239,.274,blue)
    box((0,0,z0),(16.645,11.1,.311),darkblue)
    for a in S:
        footwalk((8.202*a,-5.378,z0),(8.202*a,5.378,z0),1.141,tin)
        footwalk((-8.202,a*5.378,z0),(8.202,a*5.378,z0),1.141,tin)
        box((7.12*a,-27,z0+.746),(.573,43,.162),steel)
        footwalk((7.362*a,-48.49,z0+.83),(7.362*a,-5.571,z0+.83),.914,tin)
    box((0,0,20.059),(12.764,8.04,2.424),darkblue)
    box((0,0,20.824),(12.944,8.147,1.676),mat('Bridge • keeper glass','#bca477',.21,.331,.381))
    box((0,0,21.946),(13.699,8.642,.536),blue)
    for a in S:
        for j in range(-3,4):box((a*6.475,j*1.306,20.793),(.14,.124,1.784),darkblue)
        for j in range(-5,6):box((j*1.219,a*4.113,20.793),(.118,.11,1.731),darkblue)
    for j in [-1,1]:
        rod((j*2.13,0,21.868),(j*2.13,0,24.321),.068,steel)
        ball((j*2.13,0,24.38),.118,lensred)
    ball((-9.433,0,10.441),.269,mat('Channel green','#23ffb9',.21,.1,7))
    for a in S:
        for y in [-115.596,-100.79,-86.,-71.18,-56.,-39.75,-23.85,-7.95,7.95,23.85,39.75,56.,72.274,88.09,104.12,120.04]:
            pos=(a*7.86,y,12.6)
            ball((pos[0],pos[1],12.57),.143,bluehalo)
            light('Truss • uplighter',pos,'#2a45ff',318,.132,(a*7.439,y,19),57)
