# Fountain, palms, shaded stands, terrace tables, lamps. Pump off for the show.
def court():
    group('Fountain • inlaid plaza')
    shell=mat('Fountain tiles • twilight','#274960',.25,.24)
    fillet=mat('Fountain brass • aged','#b07636',.27,.56)
    pavers=coating(mat('Steps • coquina and quartz','#bcac94',.431),'#99836f','#d4c4af',1.72,.0021,.41)
    ring(0,3.44,.002,.019,shell)
    ring(3.44,3.654,.003,.029,pavers)
    ring(3.654,3.786,.004,.027,fillet)
    ring(3.786,4.265,.004,.036,pavers)
    for k in range(14):
        r=.319+.221*k;ring(r,r+.012,.0193,.023,metal,n=64)
    for j in range(40):
        t=tau*j/40;v=t+tau/40
        beam(ar(t,.301,.021),ar(t,3.42,.022),.012,.006,metal)
        if j%2:arc(t+.002,v-.002,3.89,4.169,.038,.042,concrete)
        if j%4==0:
            x,y,z=ar(t,2.85,.019)
            rod((x,y,z),(x,y,.062),.167,metal,14)
            rod((x,y,.061),(x,y,.071),.129,iron,14)
            ball((x,y,.067),(.088,.088,.022),warm,12)
            for i in range(6):
                X=x+cos(i*pi/3)*.122;Y=y+sin(i*pi/3)*.122
                ball((X,Y,.076),.012,brass,5,3)
    rod((0,0,.024),(0,0,.044),.546,brass,24)
    rod((0,0,.043),(0,0,.062),.49,green,24)
    for j in range(14):
        x,y,z=ar(j*tau/14,.41,.055);rod((x,y,z),(x,y,z+.067),.041,metal)
    # The partly concentric light bands pick up the axes of the stairs.
    for r,R,m in [(9.081,9.157,stone),(9.22,9.608,pavers),(9.706,10.112,pavers),(10.178,10.314,stone)]:
        ring(r,R,.001,.019,m,-pi*.5,pi*.5,n=60)
    for side in [-1,1]:
        for k in range(3):
            x=side*(9.214+k*.533)
            box((x,-14.7,.013),(.46,29.401,.028),pavers)
        for y in [-8.932,10.197]:
            box((side*17.437,y,.017),(14.776,.523,.036),pavers)
        for k in range(7):box((side*20.238,-28.462+.174*k,.018),(18.82,.148,.034),pavers)
    for a in range(24):
        x,y,z=ar(tau*a/24,4.979,0)
        if abs(x+5.65)>.98 and a%2==0:
            profile(x,y,0,[(0,.151),(.144,.114),(.468,.104),(.585,.119)],green,14)
            rod((x,y,.555),(x,y,.577),.125,brass,14)
            ball((x,y,.606),(.114,.114,.043),teal)
    for side in [-1,1]:
        for x,y in [(10.39,-8.51),(17.49,-.33),(13.281,13.296),(10.89,19.61)]:
            post(x*side,y,4.23 if y<0 else 4.5)
        for x,y in [(18.47,11.68),(19.73,-6.38),(17.81,-19.39),(15.303,-22.567)]:
            X=x*side
            ringx=rod((X,y,.012),(X,y,.031),1.111,iron,22)
            palm(X,y,6.464+sin(x)*.683,2.751)
        for x,y in [(11.414,16.739),(16.049,-19.931),(17.975,-6.082),(20.071,11.894)]:
            planter(x*side,y,.023,.963)
    group('Market stands • game night')
    for side in [-1,1]:
        x=side*16.261;y=10.037
        for d in [-1,1]:
            box((x,y+d*.89,.563),(3.81,.447,1.121),teal)
            box((x,y+d*.823,1.108),(3.988,.667,.115),wood)
            box((x+d*1.677,y,1.108),(.621,1.032,.115),wood)
            box((x+d*1.752,y,.563),(.396,1.421,1.121),teal)
            for j in [-1,1]:
                box((x,y+1.123*d,.545+.384*j),(3.684,.023,.041),brass)
            label('REFRESHMENTS',(x,y+d*1.126,.571),2.76,pale,pi if d>0 else 0,'impact')
        for dx in (-1.826,1.826):
            for dy in (-1.019,1.019):
                rod((x+dx,y+dy,0),(x+dx,y+dy,2.789),.052,painted)
            beam((x+dx,y+1.131,2.643),(x+dx,y,3.665),.075,.078,painted)
            beam((x+dx,y-1.131,2.643),(x+dx,y,3.665),.075,.078,painted)
        for j in range(9):
            X=x-1.991+.443*j;col=cream if j%2 else navy
            for k in [-1,1]:
                poly([(X,y,3.676),(X+.444,y,3.676),(X+.444,y+k*1.414,2.714),(X,y+k*1.414,2.714)],col)
                box((X+.222,y+k*1.414,2.617),(.443,.052,.222),col)
                ball((X+.222,y+k*1.414,2.504),(.222,.026,.081),col,9,4)
        for j in [1,-1]:
            # Service mat, empty cups and an order pad.
            box((x+.593*j,y+.77*j,1.176),(.762,.416,.019),cafeleg)
            for k in range(7):
                shortglass(x-.968*j,y+.841*j,1.17+k*.017,red if j>0 else pale)
            tray(x+.16,y+.834*j,1.17)
            for q in range(4):
                bottle(x+j*.627+.183*cos(2.522*q),y+j*.816+.129*sin(2.521*q),1.191,q+j)
            box((x-.368,y+.794*j,1.184),(.23,.17,.036),cream,.103)
            box((x-.368,y+.794*j,1.205),(.17,.068,.006),navy,.103)
            for k in [0,1]:shortglass(x+(1.123+.171*k)*j,y+.718*j,1.166,red if k else stone)
        for j in [-1,1]:
            box((x+j*1.386,y,1.173),(.421,.74,.021),iron)
            for q in range(5):
                bottle(x+j*1.736,y-.343+.165*q,1.176,q)
        for k in [0,1]:
            box((x+1.423-k*2.784,y,1.565),(.672,.412,.807),metal)
            for j in [-1,1]:
                rod((x+1.42-k*2.784+.179*j,y-.022,1.827),(x+1.42-k*2.784+.179*j,y-.022,2.218),.039,brass)
        menu(x+side*1.726,y+.11,1.899,pi*.5*side,'BAR',['Beer','Soda','Water'],.888)
        light('Concessions',(x,y,2.65),'#ffae5c',114,.551)
        for j in [-1,1]:ball((x+1.43*j,y,2.681),.123,bulb)
    # North-east, fabric shade canopy seen in the county photo
    group('Oyster shade • east arc')
    for j in range(20):
        a=.172+j*.052;b=a+.052
        def P(u,v):
            r=23.87-(5.19+.431*sin((u-.172)*16))*(1-v)
            return ar(u,r,3.318+.863*v+.169*cos((u-.172)*16)*(1-v))
        for k in range(3):
            poly([P(a,k/3),P(b,k/3),P(b,(k+1)/3),P(a,(k+1)/3)],pale)
        beam(P(a,0),P(b,0),.058,.062,painted)
        if j%5==0:
            for k in [0,1]:
                x,y,z=P(a,k);rod((x,y,.0),(x,y,z),.065,painted)
            beam(P(a,0),P(a,1),.078,.081,painted)
            festoon(P(a,0),P(a+.26,0),.267,.39)
            light('Shade • golden pool',ar(a+.1,21.81,3.01),'#ffbf79',163,.478)
    for j in range(4):
        a=.322+.234*j
        cafe(*ar(a,21.448,.01),3,True,-a)
    group('High tops • phone and drinks')
    for x,y in [(9.653,6.935),(-10.189,10.793),(7.31,12.328),(-9.217,15.467),(11.256,-.341),(-15.345,-2.843)]:
        rod((x,y,0),(x,y,.051),.293,iron,10)
        rod((x,y,0),(x,y,1.06),.061,teal,10)
        rod((x,y,1.036),(x,y,1.112),.499,reed,16)
        rod((x,y,1.12),(x,y,1.126),.461,wood,16)
        for j in range(3):
            a=j*tau/3
            shortglass(x+.27*cos(a),y+.27*sin(a),1.126,red if j%2 else pale)
    for x in [-98,-83,-63.5,-57.53,-31.6,-12.47,11.92,29.82,48.16,102.7]:
        y=margin(x)+2.98
        palm(x,y,6.797+sin(x)*1.11,2.641)
    for x in [-70.7,-47.13,-21.74,23.823,49,66.02,88.7]:
        planter(x,margin(x)+1.49,.04,1.028)
court()
