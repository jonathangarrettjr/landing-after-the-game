# Atrium viewed on the local axis of the doors. Paired, functional stairs.
rib=mat('Escalators • black cleats','#172029',.37,.44)
flute=mat('Escalators • nosings','#969ba3',.34,.59)
chain=mat('Escalators • handrubber','#101519',.42,.06)
machine=mat('Escalators • brushed stainless','#9098ab',.29,.64)
mill=mat('Soffit • pale blue','#52728e',.43,.18)
amberline=mat('Security line • old yellow','#ebad36',.43,.07,.12)
def stairwell():
    N=28;y0,y1=33.843,44.613;run=(y1-y0)/N;rise=5.15/N
    for side in [-1,1]:
        x=3.52*side
        group('Moving treads • '+str(side))
        for k in range(-1,N+1):
            y=y0+(k+.5)*run;z=rise*(k+.5)
            box((x,y,z-.129),(1.189,run-.005,.222),rib)
            box((x,y-run/2+.018,z-.009),(1.209,.028,.026),flute)
            for j in range(48):
                X=x+(j-23.5)*.0243
                box((X,y,z-.01),(.013,run-.01,.019),flute if j%5==0 else iron)
                box((X,y-.5*run,z-.115),(.016,.013,.152),iron if j%4==0 else dark)
            for d in [-1,1]:box((x+d*.567,y,z+.002),(.044,run-.02,.014),amberline)
        steps=flush()
        steps.location=(0,0,0);steps.keyframe_insert('location',frame=1)
        steps.location=(0,-side*run,-side*rise);steps.keyframe_insert('location',frame=21)
        timetrack(steps,'location','LINEAR',True)
        group('Escalator • sloping enclosure')
        beam((x,y0,-.48),(x,y1,4.67),1.609,.703,iron)
        for d in [-1,1]:
            X=x+.738*d
            def p(y,z):return (X,y,z)
            route=[p(y0-1.294,.216),p(y0-1.681,.299),p(y0-1.861,.492),p(y0-1.903,.693),p(y0-1.838,.927),p(y0-1.562,1.071),p(y0-1.206,1.084),p(y0-.051,1.084)]
            route.extend([p(y1,6.234),p(y1+1.26,6.234),p(y1+1.6,6.16),p(y1+1.842,5.941),p(y1+1.902,5.744),p(y1+1.722,5.433),p(y1+1.43,5.37)])
            for j,(A,B) in enumerate(zip(route,route[1:])):
                rod(A,B,.059,chain,12)
                if j<7 or j>=8:ball(B,.058,chain)
            for ya,yb,za,zb in [(y0-1.393,y0,0,0),(y0,y1,0,5.15),(y1,y1+1.455,5.15,5.15)]:
                poly([p(ya,za+.237),p(yb,zb+.237),p(yb,zb+1.034),p(ya,za+1.034)],clear)
                beam(p(ya,za+.117),p(yb,zb+.117),.271,.377,machine)
                beam(p(ya,za+.331),p(yb,zb+.331),.245,.078,metal)
                beam(p(ya,za+1.029),p(yb,zb+1.029),.078,.074,metal)
                beam(p(ya,za+.333),p(yb,zb+.333),.043,.029,flood)
                if za!=zb:
                    beam(p(ya,za-.358),p(yb,zb-.358),.272,.715,mill)
                    for j in range(1,7):
                        h=za+(zb-za)*j/7;y=ya+(yb-ya)*j/7
                        beam(p(y,h+.293),p(y,h+1.026),.044,.058,metal)
                else:beam(p(ya,za+.136),p(yb,zb+.136),.391,.215,metal)
            for i in [-1,1]:
                y=y0-1.395 if i<0 else y1+1.41;z=0 if i<0 else 5.15
                beam(p(y,z+.027),p(y,z+1.049),.177,.139,machine)
                rod(p(y+.041*i,z+.439),p(y+.129*i,z+.439),.067,red if d==side else seafoam)
        for i in [-1,1]:
            y=y0-1.02 if i<0 else y1+1.023;z=0 if i<0 else 5.15
            box((x,y,z-.043),(1.322,2.052,.116),rib)
            for j in range(42):
                box((x+(j-20.5)*.028,y,z+.013),(.018,2.03,.012),metal if j%3==0 else dark)
            box((x,y+i*1.313,z+.011),(1.81,1.57,.044),machine)
            for j in range(38):
                box((x+(j-18.5)*.042,y+i*1.311,z+.035),(.019,1.519,.009),flute)
            box((x,y+i*.554,z+.023),(1.22,.086,.066),amberline)
    for x in [-6.62,6.62]:
        box((x,39.2,4.85),(.15,11.35,.51),mill)
        railing((x,33.58,5.15),(x,44.74,5.15),green)
    for x,X in [(-6.68,-4.694),(-2.37,2.37),(4.694,6.68)]:
        railing((x,44.806,5.15),(X,44.806,5.15),green)
        box(((X+x)*.5,44.893,4.989),(X-x,.252,.392),painted)
    box((0,33.563,4.919),(13.312,.203,.651),mill)
    railing((-6.667,33.57,5.15),(6.667,33.57,5.15))
    for Y in [33.657,44.744]:
        beam((-6.76,Y,4.561),(6.76,Y,4.561),.267,.32,stone)
        for x in [-6.37,6.37]:
            structural_column(x,Y,0,4.48,rad=.229)
            structural_column(x,Y,5.15,5.238,rad=.242)
    # planted gallery over the escalator landing, as seen in the 2018 interior
    for x in [-5.562,-.959,.959,5.562]:
        box((x,44.538,5.382),(1.878,.584,.649),mill)
        box((x,44.526,5.684),(1.933,.619,.098),plaster)
        vines(x,44.309,5.726,1.916)
    # slim steel bars above the escalator well
    for y in [38.65,41.9,44.91]:
        Z=10.219 if y<43 else 11.543
        for zz in [Z,Z-.378]:box((0,y,zz),(14.17,.147,.142),teal)
        for j in range(17):
            x=-7+j*.819
            beam((x,y,Z),(x+.82,y,Z-.37),.052,.061,teal)
            beam((x,y,Z-.37),(x+.82,y,Z),.052,.061,teal)
    for x in (-4.8,0,4.8):
        lamp_bowl(x,40.21,10.438,8.646,.42,166)
    light('Up through the void',(0,38,6.71),'#ffddae',468,1.622)
    # Ground-level directional blade
    for x in [-1.5,1.5]:rod((x,32.66,3.927),(x,32.66,4.717),.016,iron)
    box((0,32.66,3.642),(3.71,.171,.762),teal)
    box((0,32.76,3.642),(3.602,.054,.655),cream)
    label('COURTYARD',(0,32.802,3.733),2.531,teal,pi,'georgiab')
    label('S T A G E    /    R I V E R W A L K',(0,32.803,3.484),2.311,teal,pi)
    label('F O O D   C O U R T',(0,32.556,3.635),3.107,sign,0,'arialbd')
def vines(x,y,z,w):
    rng=random.Random(int(4000+x*411))
    for j in range(int(w*8)):
        X=x+(.5-rng.random())*w
        l=rng.uniform(.31,1.294)
        for k in range(12):
            h=z-k/12*l
            for d in [-1,1]:
                a=X+.068*sin(k*.744+j)
                poly([(a,y,h),(a+d*.084,y-.034,h+.036),(a+d*.133,y-.09,h-.093),(a,y,h-.105)],rng.choice(leaves))
            if j%2==0 and k%4==0:ball((X,y-.066,h),.054,velvet)
def vestibule():
    group('Vestibule • lobby and promenade')
    # shallow ramp ties the raised entry step to the court datum
    for i in range(-14,14):
        a=i*.023;b=(i+1)*.023
        slope(a,b,51.31,58.68,.008,.444,tile)
    for x in [-7.431,7.431]:
        for y in [54.7,60.311,65.861,71]:
            z=.444 if y>=58.68 else .19
            structural_column(x,y,z,4.68-z if y<58.68 else 8.68-z,rad=.304)
    for i in [-1,1]:
        X=i*8.041
        for j in range(7):
            y=33.05+j*4.266
            if j==3:continue
            close=y>47
            z=max(0,min(.444,.444*(y-51)/7.67))
            for k in [-1,1]:
                entry_panel(X,y+k*1.064,z,2.131,4.618-z,-pi/2*i,door,green,k<0 and j%2==0)
            box((X+i*.012,y,3.863),(.174,4.218,.687),teal)
            X0=X+i*.28
            if close:
                strip_awning(X-i*.105,y,4.03,4.031,1.156,navy if i<0 else red,-pi/2*i,.726)
                box((X+i*1.73,y,2.26),(1.71,4.2,4.433),shop if i<0 else coolwall)
                collegiate_display(X,y,z,j,i)
            else:
                tap_bar(X+i*2.338,y,0,3.916,-1,-pi/2*i,False)
                box((X+i*2.93,y,2.28),(.27,4.11,4.538),shop)
            lamp_bowl(X+i*.647,y,4.653,3.096,.224,66)
            if j%3==0:planter(X-i*.962,y+1.3,z,.709)
        for j in range(7):
            y=32.734+4.007*j
            if j==1 or j==2:continue
            lamp_bowl(i*4.614,y,4.613,3.789,.322,113)
    for y in [52.454,57.65,60.982,67.282]:
        Z=4.57 if y<58 else (8.74 if y>62 else 9.764)
        light('Atrium • pool',(0,y,Z-.628),'#ffd28b',236,.917)
        if Z<6:
            beam((-7.76,y,Z),(7.76,y,Z),.176,.1,painted)
            for j in range(-5,6):box((1.248*j,y,Z-.09),(.484,.443,.042),litglass[1])
    for k in range(4):
        for d in [-1,1]:
            r=58.15
            t=d*(k+.5)*.0636
            entry_panel(*ar(t,r,5.15),3.698,5.596,pi-t,tint,teal)
            beam(ar(t,r,5.18),ar(t,r,10.888),.144,.139,painted)
    for x in [-5.18,5.18]:
        lamp_bowl(x,60.675,9.936,6.276,.477,169)
        lamp_bowl(x,66.547,9.037,5.927,.389,104)
    for d in (-1,1):
        for y in [58.9,66.889,70.483]:
            planter(5.603*d,y,.445,1.04)
    # Lit walls and balcony edge trim
    for j in range(-5,5):
        a=.057*j;b=a+.057
        beam(ar(a,58.49,4.54),ar(b,58.49,4.54),.244,.49,stone)
        beam(ar(a,58.64,4.749),ar(b,58.64,4.749),.127,.096,green)
        if j%2==0:lamp_bowl(*ar((a+b)*.5,57.361,4.519),3.836,.248,82)
    # kiosk, directories and timeworn directional signage
    for d in [-1,1]:
        x=d*4.857
        y=63.994 if d>0 else 68.217
        a=-pi/2*d
        box((x,y,1.787),(.418,1.909,2.642),teal)
        box((x-.21*d,y,1.913),(.098,1.682,2.088),pale)
        label('D I R E C T O R Y',(x-.306*d,y,2.721),1.211,dark,a,'arialbd')
        wayfinding(x,y,d)
        area('Directory',(x-d*.826,y,3.042),(x,y,1.341),'#ffdcaf',37,1.44,.131)
    for sgn in [-1,1]:
        box((sgn*5.736,57.81,4.402),(.851,.377,.047),metal)
        for y in [51.68,56.097]:
            rod((sgn*6.43,y,.09),(sgn*6.43,y,.962),.249,iron,16)
            rod((sgn*6.43,y,.955),(sgn*6.43,y,1.107),.302,base,16,.262)
            rod((sgn*6.43,y,1.107),(sgn*6.43,y,1.109),.198,dark,16)
    for x in [-2.09,2.09]:rod((x,55.069,3.913),(x,55.069,4.683),.018,green)
    box((0,55.069,3.517),(4.881,.135,.851),green)
    box((0,55.149,3.516),(4.734,.043,.718),pale)
    label('RIVERFRONT   STAGE',(0,55.191,3.617),3.679,teal,pi,'georgiab')
    label('C O U R T Y A R D     •     R I V E R W A L K',(0,55.193,3.34),2.842,teal,pi)
    area('Wayfinding',(0,56.098,4.341),(0,55,3.41),'#ffdfb1',26,4.028,.254)
    box((0,55.03,3.518),(4.638,.187,.689),teal)
    label('INDEPENDENT  DRIVE',(0,54.911,3.518),3.928,sign)
loadfile('arcade.py')
stairwell();vestibule();escalator_return();arcade_side()
pivot('Entrance hall • radial axis',(0,0,0),-ent)
