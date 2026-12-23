# West upper arcade. An interpretation of the architect's photographs.
chine=mat('Food hall • unglazed ceramic','#ebdfc1',.32)
lapis=mat('Food hall • cobalt ceramic','#123667',.21,.09)
slate=mat('Idle counters • shutter','#5e696e',.33,.3)
def kitchen(t,name,isopen,col,num):
    group('Food hall • '+(name or str(num)))
    ca,sa=cos(t),sin(t)
    def p(u,v,z):return (ca*u+sa*v,-sa*u+ca*v,5.15+z)
    def B(x,y,z,w,d,h,m):box(p(x,y,z),(w,d,h),m,-t)
    w=5.89;y=46.59
    B(0,y,.512,w,1.17,1.024,chine)
    B(0,y,1.023,w+.12,1.291,.111,wood)
    B(0,y-.645,1.049,w+.124,.079,.053,brass)
    for k in range(6):
        for j in range(35):
            B((j-17)*.168,y-.58,.1+k*.151,.163,.042,.146,lapis if k in (1,3) else chine)
    B(0,51.7,2.803,w+1.16,.571,5.676,shop if isopen else mill)
    B(0,50.56,.55,w,.865,1.082,chine)
    B(0,50.44,1.133,w,1.083,.148,metal)
    B(0,50.29,3.93,w,.241,.94,col)
    for x in (-2.87,2.87):
        B(x,49.143,1.93,.16,4.89,3.86,chine)
        structural_column(*p(x,47.34,0),4.51,rad=.127)
    # stainless vent hood and hanging menu
    B(0,48.29,3.11,w+.071,3.937,.974,chine)
    B(0,46.526,3.33,w+.14,.628,.689,col)
    B(0,46.348,2.983,w,.387,.113,metal)
    for x in (-2.56,2.56):rod(p(x,48.23,3.49),p(x,48.23,9),.11,metal)
    if not isopen:
        B(0,46.649,1.926,5.769,.131,1.696,slate)
        for i in range(22):B(0,46.542,1.15+i*.074,5.714,.078,.037,metal)
        for x in (-1.15,1.15):B(x,46.487,1.303,.217,.072,.054,iron)
    else:
        B(0,46.182,2.94,w-.47,.164,.053,bulb)
        for i in range(3):
            x=-1.67+1.67*i
            B(x,50.019,1.966,1.463,.189,1.086,litglass[7])
            B(x,49.913,2.39,1.31,.053,.127,ad)
            for j in range(6):
                B(x-.121,49.91,1.574+.107*j,.873,.052,.033,pale)
                B(x+.51,49.91,1.574+.107*j,.219,.052,.034,pale)
        B(1.948,46.479,1.201,.54,.452,.261,iron)
        B(1.948,46.6,1.454,.659,.076,.401,dark)
        B(1.948,46.661,1.456,.591,.055,.344,litglass[4])
        for j in range(6):
            x=-2.116+j*.523
            B(x,46.363,1.153,.463,.392,.131,metal)
            B(x,46.352,1.216,.394,.314,.068,[rim,brass,base,green][(j+num)%4])
        for x in (-2.46,1.023):rod(p(x,46.091,1.08),p(x,46.091,1.708),.028,metal)
        poly([p(X,46.064+(H-1.17)*.41,H) for X,H in [(-2.46,1.17),(1.023,1.17),(1.023,1.747),(-2.46,1.747)]],door)
        rod(p(-2.46,46.325,1.737),p(1.023,46.325,1.737),.033,metal)
        area('Food hall • warming strip',p(0,46.33,2.62),p(0,46.4,1.11),'#ffd987',124,4,.274)
        light('Food hall • kitchen',p(0,48.52,2.39),'#ffae66',149,.47)
        label(name,p(0,46.17,3.329),min(4.37,.331*len(name)),sign,-t,'impact')
def upper_room():
    # the exposed blue steel and perforated cream liner are distinct from the outer orange roof
    for i in range(-24,24):
        a=i*pi/48;b=a+pi/48;u=(a+b)*.5
        if i%2==0:group('Roof • acoustic lining '+str(i))
        for r,R,z,Z in [(25.17,42.5,9.613,12.3),(41.94,47.61,13.667,15.071),(47.61,58.61,15.075,11.697)]:
            poly([ar(a,r,z),ar(b,r,z),ar(b,R,Z),ar(a,R,Z)],plaster)
            for j in range(7):
                v=(j+.3)/7
                beam(ar(a,r+(R-r)*v,z+(Z-z)*v-.089),ar(b,r+(R-r)*v,z+(Z-z)*v-.089),.088,.139,stucco)
        if i%2==0:
            beam(ar(a,42.56,10.24),ar(a+pi/24,47.17,10.24),.111,.176,teal)
            beam(ar(a,47.17,10.24),ar(a+pi/24,42.56,10.24),.111,.176,teal)
            for r in [38.67,45.15,52.74]:
                lamp_bowl(*ar(u,r,10.191),8.93,.315,134 if r<50 else 57)
                if r==38.67:
                    area('Cove • steelwork',ar(u,r,9.467),ar(u,45.6,12.79),'#ffdaa5',401,3.021,1.49)
            if -10<i<17:lamp_bowl(*ar(u,55.25,10.32),8.634,.41,114)
    # Wide arc of stalls on either side of a clear route to the upper landing.
    # General food court closure was reported for October. Temporary weekend stalls are separate.
    labels=[]
    for i in range(-11,12):
        a=i*pi/24;b=(i+1)*pi/24;t=(a+b)*.5
        num=i+11
        if -5<=i<-1:continue
        name=labels[num] if num<len(labels) else ''
        kitchen(t,name,bool(name),[teal,velvet,navy,soffit][num%4],num)
        for z in [8.554,9.21]:
            beam(ar(a,44.889,z),ar(b,44.889,z),.108,.108,painted)
        for j in range(8):
            u=a+(b-a)*j/8;v=u+(b-a)/8
            beam(ar(u,44.889,8.56),ar(v,44.889,9.2),.051,.051,painted)
            if j%2:rod(ar(u,44.889,8.449),ar(u,44.889,8.55),.109,bulb)
        for r in [44.77,47.46]:
            beam(ar(a,r,9.198),ar(b,r,9.198),.118,.118,painted)
        lamp_bowl(*ar(t,45.34,9.193),8.003,.282,82 if name else 35)
        if -9<=i<=-6 or -1<=i<=3:
            for q in (-.033,.033):
                for r in (37.75,40.422):cafe(*ar(t+q,r,5.15),3,False,.1-t,1 if q<0 else 0,wood,False)
            structural_column(*ar(a,43.11,5.15),4.19,rad=.176)
    for t in [-1.32,-.956,-.106,.627,1.35]:
        planter(*ar(t,44.578 if t==-.956 else 42.76,5.15),.676)
    for sgn in [-1,1]:
        for dy in (48.83,52.719,55.717):
            for dx in (2.166,6.888,9.593):
                cafe(*EP(dx*sgn,dy,5.15),3,False,.47-ent,1,wood,False)
    # pair of interior freestanding lamp posts and hanging decorative discs.
    for t in [-1.07,-.712,-.101,.369,.76]:
        x,y,z=ar(t,39.09,5.15)
        profile(x,y,z,[(0,.327),(.14,.197),(.265,.104),(3.387,.074),(3.52,.162)],green)
        ball((x,y,z+3.698),(.174,.174,.257),bulb,14,8)
        rod((x,y,z+3.84),(x,y,z+4.014),.215,green,12,.041)
        for sg in [-1,1]:
            rod((x,y,z+3.161),(x+.608*sg,y,z+3.049),.029,metal)
            rod((x+.507*sg,y-.061,z+2.361),(x+.507*sg,y+.056,z+2.361),.401,banana,28)
            rod((x+.507*sg,y,z+2.718),(x+.507*sg,y,z+3.066),.018,metal)
            hoop((x+.507*sg,y-.068,z+2.361),.37,.37,.014,pale)
            disc_art(x+.507*sg,y,z+2.361,sg)
upper_room()
