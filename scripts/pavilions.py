# River-facing restaurant pavilions. Glass gable, parallel clerestory and white framing.
def switchback(side,Y):
    group('Scissor stair %s • %s'%('east' if side>0 else 'west','river' if Y<0 else 'court'))
    # Two flights along the X axis with a common overlook.
    X=15.22;Z=2.575;L=5.62;w=2.03
    def p(x,y,z):return (side*x,Y+y,z)
    for k in [0,1]:
        lo=Z*k
        sg=-1 if k==0 else 1
        def st(t,d,z):return p(X+L*(t if k else 1-t),sg*w*.5+d,lo+Z*t+z)
        for j in range(16):
            box(st((j+.5)/16,0,.018),(L/16+.003,w,.139),rim)
            box(st(j/16,0,.063),(.049,w,.045),painted)
        for d in (-.983,.983):
            railing(st(0,d,.097),st(1,d,.083),iron,brass)
            beam(st(0,d,-.073),st(1,d,-.073),.156,.384,painted)
        beam(st(0,0,-.126),st(1,0,-.126),.236,.28,iron)
    c=[(X,-w),(12.52,-w),(11.91,-w+.69),(11.91,w-.69),(12.52,w),(X,w)]
    solidpoly([p(x,y,0)[:2] for x,y in c],Z-.25,.25,stone)
    solidpoly([p(x,y,0)[:2] for x,y in c],Z-.012,.027,tile)
    for i in range(len(c)-1):railing(p(*c[i],Z),p(*c[i+1],Z),iron,brass)
    for y in [-1.56,1.56]:
        structural_column(*p(13.25,y,0),Z-.23,rad=.138)
    box(p(21.02,1.02,4.95),(1.38,2.09,.4),stone)
    for d in (0,2.04):railing(p(20.83,d,5.15),p(21.7,d,5.15))
    light('Stair • courtesy',p(13.24,0,2.23),'#ffc688',49,.44)
    for v in [-1.8,1.8]:
        ball(p(12.98,v,3.72),.086,bulb)
def gabled(X):
    side=1 if X>0 else -1
    def roof_plane(xa,xb,z,Z,front=-25.68,back=-7.04):
        mesh([(x,y,h+dz) for dz in (-.14,0) for x,y,h in [(xa,front,z),(xb,front,Z),(xb,back,Z),(xa,back,z)]],cube,roof)
        for j in range(38):
            y=front+(back-front)*j/37
            beam((xa,y,z+.027),(xb,y,Z+.027),.051,.07,rim)
        for y in [front,back]:
            beam((xa,y,z-.147),(xb,y,Z-.147),.267,.347,painted)
            beam((xa,y,z+.015),(xb,y,Z+.015),.31,.136,rim)
    for d in [-1,1]:
        x=X+d*5.15
        roof_plane(X+d*14.39,x,9.92,12.06)
        roof_plane(X,X+d*5.92,15.34,14.01,-25.88,-6.97)
        beam((X+d*14.3,-25.61,9.78),(X+d*14.3,-7.03,9.78),.18,.19,teal)
        for j in range(12):
            y=-25.6+1.544*j
            poly([(x,y,11.83),(x,y+1.552,11.83),(x,y+1.552,14.16),(x,y,14.16)],tint)
            box((x,y,13),(.149,.089,2.24),green)
            if j%3==0:box((x,y,12.58),(.55,.55,3.08),stucco)
            rod((x,y,13.99),(x,y+1.552,13.99),.113,painted,6)
        for y in [-25.43,-7.14]:
            x1=X+14.15*d
            poly([(x,y,11.88),(x1,y,9.72),(x1,y,9.23),(x,y,9.23)],tint)
            for j in range(5):
                u=x+1.789*j*d
                box((u,y,10.511-.22*j),(.092,.18,2.62-.432*j),teal)
            box((x,y,9.55),(.34,.38,8.8),painted)
            beam((x,y,10.77),(x1,y,9.13),.129,.16,green)
    for y in [-25.49,-7.23]:
        poly([(X-5.16,y,9.4),(X+5.16,y,9.4),(X+5.16,y,13.89),(X,y,15.13),(X-5.16,y,13.89)],tint)
        for j in range(-4,5):
            h=15.03-.225*abs(j)
            box((X+j*1.135,y,(h+9.17)/2),(.129,.175,h-9.17),green)
        for z in [10.6,13.63]:box((X,y,z),(10.29,.215,.179),teal)
        for d in [-1,1]:
            beam((X,y,10.83),(X+5.08*d,y,13.8),.146,.149,green)
    # canopy framing over open-air cross passage
    for k in range(4):
        y=-6.92+k*2.18
        for d in [-1,1]:
            beam((X,y,12.11),(X+d*14.62,y,9.02),.18,.21,painted)
            beam((X+d*14.63,y,9.02),(X+d*14.62,y,5.02),.175,.22,painted)
        if k==3:
            for d in [-1,1]:beam((X+d*14.68,.03,9.12),(X+d*14.68,-7,9.12),.23,.225,painted)
    for j in range(3):
        festoon((X-14,-.85-j*2,9.15),(X+14,-.85-j*2,9.15),3.11,.73)
    if X>0:
        for k in range(3):exhaust(X+7.41+k,-12.61,11.27-.23*k,1,.456)
    for x in [X-9,X+9]:
        for y in [-22.74,-11.65]:
            area('Gable • skim',(x,y,17.83),(x,y,10.99),'#ffb375',886,7.4,6.6)
    # Period oval and green signs are drawn in type, with a separate return and neon rim.
    signface=mat('Club • burgundy oval','#710b22',.35,.18,.32) if side<0 else cafeleg
    if side<0:
        ball((X,-26.021,11.11),(4.58,.31,1.88),signface,48,17)
        hoop((X,-26.25,11.13),4.42,1.792,.047,ad,n=48)
        hoop((X,-26.26,11.13),4.27,1.665,.029,neon,n=48)
        milk=mat('Club • ivory glass','#ffe6bf',.312,.072,2.613)
        fascia_text('AMERICAN',(X,-26.399,11.564),7.386,.862,milk,'timesbd',spacing=1.012)
        fascia_text('GRILL',(X,-26.396,10.369),4.125,.706,milk,'georgiab',spacing=1.173)
    else:
        sushi_diamond(X)
    area('River sign • accent',(X,-29.2,10.49),(X,-26,11.3),'#ffddad',198 if side<0 else 137,7.6,1.4)
def pavilion(side):
    X=40.06*side
    group('Double gable • '+('American Grill' if side<0 else 'Koja sign'))
    gabled(X)
    # Four-sided rooms, back bar, mirrors, bistro and continuous patio
    group('Restaurant • main rooms '+str(side))
    box((X,-16.03,4.884),(29.5,19.18,.48),stone)
    box((X,-16.03,5.128),(29.29,18.96,.044),tile)
    box((X,-15.95,4.583),(26.48,15.38,.157),plaster)
    box((X-side*5.01,-16.22,4.914),(27.15,17.13,.424),stone)
    box((X-side*5.01,-16.22,5.126),(27.04,17.05,.048),tile)
    box((side*26.14,-3.67,4.896),(5.27,7.98,.486),stone)
    box((side*26.14,-3.67,5.14),(5.28,7.81,.02),tile)
    railing((23.6*side,-7.8,5.15),(23.6*side,-.03,5.15))
    railing((28.68*side,-7.8,5.15),(28.68*side,-.03,5.15))
    for j in (0,1):
        z=j*5.15
        # floor trade faces river. Deep light wells behind transparent glazing
        for k in range(12):
            x=X-12.1+2.2*k
            entry_panel(x,-22.61,z,2.2,4.44,0,clear if not j else tint,green,k%4==1)
            entry_panel(x,-7.83,z,2.2,4.43,pi,tint,green,k%4==1)
            if k%2:
                lamp_bowl(x,-21.25,z+4.42 if not j else 10.64,z+3.126,.358,51)
                lamp_bowl(x,-9.62,z+4.42 if not j else 10.64,z+3.28,.347,56)
        for k in range(7):
            y=-21.555+k*2.113
            for d in [-1,1]:
                entry_panel(X+13.25*d,y,z,2.114,4.361,pi*.5*d,clear,teal,k%4==1)
        box((X,-15.25,z+2.29),(18,3.64,4.6),shop if side<0 else coolwall)
        tap_bar(X,-18.51,z,12.33)
        for j0 in [-1,1]:
            for k in range(6):
                x=X+9.9*j0
                cafe(x,-20.88+2.19*k,z,2,False,0,0,wood,False)
            for k in range(6):
                x=X+8.3*j0
                box((x,-17.3,z+.96+k*.423),(1.21,.104,.154),litglass[(k+j)%7])
        for k in [-1,1]:area('Past the doors',(X+k*6,-15.9,z+4.28),(X+k*6,-22.6,z+.8),'#ffb463' if side<0 else '#ffae8a',620,8,2.4)
        for j0 in range(7):
            cafe(X-7.8+j0*2.57,-11.04,z,3,False,0,0,wood,False)
    group('Patio gallery • '+str(side))
    for j in range(7):
        x=X-14.21+4.74*j
        structural_column(x,-24.76,0,4.68,rad=.239)
        structural_column(x,-24.83,5.15,4.57,rad=.177)
        structural_column(x,-7.46,0,4.71,rad=.218)
        if j<6:cafe(x+2.21,-24.146,5.15,2,False,0,0,wood)
        lamp_bowl(x,-23.5,4.65,3.65,.226,105)
        if j<6:
            if side>0:
                strip_awning(x+2.37,-22.83,3.48,4.64,2.48,mat('Canvas   •   faded merlot','#86384a',.76),0,.66)
                strip_awning(x+2.37,-22.83,8.69,4.74,3.18,mat('Canvas   •   east gallery blue','#527198',.723,.041,.12),0,.77)
                for j1 in range(2):beam((x+j1*4.74,-22.79,7.2),(x+j1*4.74,-25.939,7.946),.059,.067,iron)
        if side<0:
            beam((x,-22.8,9),(x,-25.95,7.86),.104,.11,painted)
            beam((x,-22.8,7.24),(x,-25.95,7.86),.082,.096,painted)
    railing((X-14.56,-25.56,5.15),(X+14.56,-25.56,5.15),iron)
    railing((X-14.56,-6.52,5.15),(X+14.56,-6.52,5.15),iron)
    for j in range(4):
        z=7.804 if side>0 else 7.822
        festoon((X-14+j*7,-26.058,z),(X-7+j*7,-26.058,z),.197,.513)
        if side<0 or j in [0,3]:festoon((X-14+j*7,-25.576,3.852),(X-7+j*7,-25.576,3.852),.21,.542)
        else:
            for v in range(3):ball((X-13.81+j*7+v*2.34,-25.089,4.081),.066,bulb)
    for k in range(5):
        x=X-10.81+5.4*k
        cafe(x,-26.33,0,3,False,.1,1,wood)
        if side<0:shade_table(x,-26.33,0,tangerine)
    if side<0:
        for j in range(4):
            box((X-11.12+7.361*j,-26.02,7.83),(7.39,.109,.094),painted)
        for j in range(27):
            x=X-14+j*1.077
            beam((x,-22.76,8.93),(x,-25.92,7.84),.046,.075,painted)
    # Edge-lit signs, painted return and dark gasket. The oblique walk should
    # read the lettering even where the extrusion hides most of the face.
    m0=mat('Letters  |  tangerine acrylic','#ff4112',.266,.062,1.682) if side<0 else mat('Letters  |  warm acrylic','#ffe5b7',.275,.07,1.657)
    mt=m0.node_tree
    geo=node(mt,'ShaderNodeNewGeometry',-890,180)
    nm=node(mt,'ShaderNodeSeparateXYZ',-685,175);link(mt,geo,'True Normal',nm,0)
    q0=node(mt,'ShaderNodeMath',-452,131);q0.operation='LESS_THAN';q0.inputs[1].default_value=-.804;link(mt,nm,1,q0,0)
    shade=node(mt,'ShaderNodeMixRGB',-211,182);link(mt,q0,0,shade,0)
    shade.inputs[1].default_value=(*rgb('#70261e' if side<0 else '#371e14'),1)
    shade.inputs[2].default_value=(*rgb('#ff5119' if side<0 else '#ffedcb'),1)
    b0=mt.nodes.get('Principled BSDF')
    link(mt,shade,0,b0,'Base Color')
    scale0=node(mt,'ShaderNodeMath',-206,-137);scale0.operation='MULTIPLY';scale0.inputs[1].default_value=2.156 if side<0 else 1.888
    link(mt,q0,0,scale0,0);link(mt,scale0,0,b0,'Emission Strength')
    if side<0:
        for z0 in [4.543,5.121]:box((X,-25.638,z0),(6.27,.14,.064),iron)
        for j0 in range(9):box((X+6.07*(j0/8-.5),-25.547,4.846),(.055,.276,.669),iron)
        fascia_text('HOOTERS',(X,-25.774,4.858),6.387,1.028,m0,'impact',spacing=1.089,depth=.135,bevel=.0054)
        area('Letters | spill',(X,-25.939,5.111),(X,-25.479,5.027),'#fe4e07',28.15,6.37,.604)
    else:
        # August exterior photos show an unlettered front fascia above the red shades.
        # The side identification over the courtyard door is an inference.
        box((X,-25.238,4.869),(29.436,.674,.626),stone)
        for k in range(7):
            x=X-14.19+k*4.732
            beam((x,-24.792,4.355),(x,-25.749,4.376),.072,.056,iron)
            box((x,-25.679,4.271),(.232,.381,.162),iron)
            ball((x,-25.619,4.21),(.084,.104,.046),bulb)
        box((21.546,-9.826,4.669),(.188,5.966,.868),iron)
        fascia_text('CHICAGO  PIZZA',(21.389,-9.826,4.669),5.615,.582,m0,'impact',-pi/2,spacing=1.081)
    # returns along the court
    for k in range(4):
        y=-23.8+k*4.85
        structural_column(side*22.06,y,0,4.688,rad=.23)
        structural_column(side*23.84,y,5.15,4.89,rad=.216)
        cafe(side*23.43,y+1.6,5.15,3,True,pi/2)
        if k<3:
            strip_awning(side*26.7,y+2.42,8.99,4.93,5.11,navy if side>0 else pale,-pi*.5*side,1.6)
            lamp_bowl(side*23.095,y,8.32,7.1,.31,116)
    tap_bar(side*25.15,-16.27,0,9.33,-1,-pi*.5*side,False)
    if side<0:menu(-26.32,-14,2.73,pi/2,'WINGS',['Original','Boneless','Buffalo','Fries'],1.35)
    for y,Y in [(-24.67,-12.83),(-10.78,-7.7)]:
        railing((side*21.65,y,5.15),(side*21.65,Y,5.15),iron)
    railing((side*21.64,-24.62,5.15),(side*25.44,-24.62,5.15),iron)
    railing((side*25.46,-24.62,5.15),(side*25.46,-25.5,5.15),iron)
    box((side*21.51,-17.49,4.686),(.151,7.19,.868),pale)
    label('FULL BAR   •   BEER   •   MARGARITAS',(side*21.396,-17.49,4.68),6.65,red,-pi/2*side,'impact')
    for y in [-24.57,-19.18,-13.79]:
        festoon((side*21.78,y,7.54),(side*21.78,y+5.41,7.54),.36,.265)
    switchback(side,-12.81)
    switchback(side,3.95)
    box((side*23.44,4.4,4.926),(4.89,8.56,.399),stone)
    box((side*23.44,4.4,5.133),(4.89,8.56,.034),tile)
    for y,Y in [(.18,3.94),(6.0,8.61)]:railing((side*21.17,y,5.15),(side*21.17,Y,5.15),iron)
    for y,X2 in [(.16,24.95),(8.64,23.32)]:railing((side*21.17,y,5.15),(side*X2,y,5.15),iron)
    for y in [.94,7.49]:structural_column(side*21.76,y,0,4.71,rad=.22)
    for k in range(7):
        y=-21.82+2.1*k
        box((side*54.51,y,4.39),(.2,2.06,8.71),glass)
        box((side*54.7,y,4.9),(.44,2.13,.49),stone)

def restaurant_row(side):
    group('Riverwalk • '+('Fionn MacCool’s' if side>0 else 'West terrace'))
    A=54.43
    B,C=(76.39,94.11) if side>0 else (79.9,102.4)
    ca=mat('Irish pub • deep green','#07613d',.27,.22,.068)
    h=mat('Irish pub • emerald tubing','#20f497',.28,0,2.16)
    shadow=mat('River bistro • glass shadow','#202b39',.2,.36,.049)
    for part,(start,end) in enumerate([(A,B),(B,C)]):
        k=10 if not part else 8
        dw=(end-start)/k
        if side<0:low,high=(seablue,banana) if not part else (seablue,pale)
        else:low,high=(ca,iron)
        for j in range(k):
            X=(start+(j+.5)*dw)*side
            for level in [0,1]:
                y=-24.611 if part else -24.3
                z=4.41*level
                for i in range(3):
                    box((X+side*(i-1)*dw*.312,y,z+1.886),(dw*.306,.099,3.521),shadow if (i+3*j+level)%6==1 else [litglass[7],litglass[3],glass,litglass[6],litglass[5],litglass[4]][(j//2+level*2)%6])
                    box((X+side*(i-1.54)*dw*.312,y-.135,z+1.836),(.041,.078,3.44),teal)
                for q in [z+.24,z+1.24,z+2.86,z+3.22,z+3.55]:
                    box((X,y-.15,q),(dw,.147,.057),iron)
                if j%3==0:
                    for i in [-1,1]:box((X+i*.21,y-.265,z+1.16),(.046,.16,.432),metal)
                box((X+dw*.491,y-.176,z+2.1),(.155,.24,4.18),ca if side>0 and not level else painted)
            if j%2==0:
                strip_awning(X+side*dw/2,y-.15,3.23,dw*1.98,1.61,iron if side>0 else low)
                strip_awning(X+side*dw/2,y-.13,7.97,dw*1.68 if not part else dw*2,1.09 if not part else 2.153,high,0,.571)
                cafe(X,-26.5,0,2,False,0,0,wood)
                light('Pub • patio spill',(X,-25.61,2.52),'#ffb575',88,.55)
                ball((X,-25.62,2.69),.118,bulb)
            if not j%3:
                lamp_bowl(X,-25.04,7.58,6.83,.195,39)
        X=side*(start+end)/2
        box((X,-24.65,3.959),(end-start,.73,.831),low if not part else iron)
        if part:
            box((X,-25.31,4.285),(end-start,2.1,.23),iron)
            railing((side*start,-26.221,4.4),(side*(end-3),-26.221,4.4),iron)
            if side>0:
                fascia_text("Fionn MacCool’s",(X,-26.495,3.986),11.235,.807,h,'georgiab',spacing=1.028)
                box((X,-26.314,3.883),(end-start,.193,.831),iron)
                box((X,-26.444,3.202),(5.61,.14,.457),ca)
                fascia_text('IRISH   PUB',(X,-26.576,3.201),4.338,.31,sign,'georgiab',spacing=1.228)
                # Straight service stair by eastern terrace
                for j in range(26):
                    box((100.663-.368*j,-25.422,.1715*(j+.5)),(.38,2,.16),rim)
                for y in [-26.41,-24.46]:
                    beam((100.8,y,-.113),(91.12,y,4.274),.17,.243,iron)
                    railing((100.7,y,.054),(91.11,y,4.448),iron)
                strip_awning(94.1,-16.437,4.39,14.98,4.88,pale,pi*.5,1.17)
                for j in range(5):structural_column(94.18,-9.42-j*3.44,0,8.55,rad=.277)
                # Raised square lantern on the east hip
                box((X,-15.61,11.122),(8.7,7.97,1.464),glass)
                for j in range(7):
                    for sg in [-1,1]:
                        box((X-4.14+j*1.379,-15.61+4.036*sg,11.27),(.139,.154,1.834),painted)
                        box((X+4.387*sg,-19.52+j*1.31,11.27),(.193,.136,1.844),painted)
                for i in range(4):
                    p=[Vector((X+q,-15.61+w,12.1)) for q,w in [(-5.7,-4.93),(5.7,-4.93),(5.7,4.93),(-5.7,4.93)]]
                    tip=Vector((X,-15.61,13.91))
                    poly([p[i],p[(i+1)%4],tip],roof)
                    beam(p[i],p[(i+1)%4],.17,.21,rim)
                    for j in range(16):beam(p[i].lerp(p[(i+1)%4],j/16),tip,.055,.052,rim)
                rod((X,-15.61,13.81),(X,-15.61,14.62),.076,teal)
            else:
                for j in range(5):
                    cafe(X-7.33+3.54*j,-27.36,0,3,False,.33,0)
                    shade_table(X-7.33+3.54*j,-27.36,0,navy)
        else:
            for j in [-1,1]:festoon((X,-25.38,4.63),(X+(end-start)/2*j,-25.38,4.63),.53,.514)
    for j in range(3):
        y=-8.07+3.57*j
        for x in [55,58]:structural_column(side*x,y,0,8.79,rad=.193)
    # Open cross passage from street. A small video display faces the court on the west side.
    if side<0:
        x=-32.12
        box((x,-3.81,6.69),(.38,6.17,4.51),iron)
        box((x+.198,-3.81,6.82),(.058,5.81,3.75),navy)
        for j in range(29):
            box((x+.245,-3.81,5.092+j*.121),(.017,5.735,.041),litglass[4])
        label('JACKSONVILLE',(x+.29,-3.81,7.07),5.12,sign,pi/2,'impact')
        label('L A N D I N G',(x+.29,-3.81,6.3),4.28,ad,pi/2,'impact')
        box((x,-3.81,4.075),(.41,6.244,.81),red)
        label('H O O T E R S',(x+.232,-3.81,4.082),4.24,sign,pi/2,'impact')
    for i in range(4):
        x=side*(23.365+i*9.77)
        light('River arcade • pools',(x,-4.079,6.09),'#ffda92',272,1.047)
for orientation in [-1,1]:
    pavilion(orientation)
    restaurant_row(orientation)
