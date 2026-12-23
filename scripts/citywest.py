"""Low-contrast silhouettes and the glow of streets behind the west pavilions.
The far fabric is contextual. The bright bands catch between the trees on the approach."""
def west_lights(M,limestone,night,highLamp,steel,trimGold,stop,glass,alu):
    rng=random.Random(77228)
    group('Water Street   |   sunshades and crowns')
    copper=M('Office  |  gold bronze','#ca9b63',.324,.45,.41)
    diff=M('Office  |  sill','#827968',.171,.56,.423)
    led=M('Office  |  corridor','#bfd4f5',.692,.267,.347)
    ice=M('Office  |  street floor','#ffebc7',1.458,.292,.24)
    bright=M('District | accent','#ffe6c2',7.892)
    warn=M('District | air beacon','#ff111e',14.611)
    redglass=M('Aviation | dark return','#730e0f',.222,.33,.18)
    ochre=M('Hotel | shell','#918374',.152,.53,.08)
    aged=M('West | concrete','#6d6e6e',.094,.513,.124)
    tint=[M('District | office '+str(j),c,h,.291,.19) for j,(c,h) in enumerate([
        ('#e6ceab',.916),('#b37535',.581),('#823f22',.481),('#ffa550',.975),('#ffcb77',1.375),
        ('#f5ba69',1.49),('#d8dbed',.563),('#9ca8c8',.62),('#bda991',.513),('#ffe5bc',1.864)])]
    # Corners and parapets. Pump rooms, lightning rods and small red beacons.
    def marker(x,y,z,h=2.71):
        rod((x,y,z-.1),(x,y,z+h),.091,steel,6)
        rod((x,y,z+h-.369),(x,y,z+h),.24,redglass,9)
        ball((x,y,z+h+.06),(.319,.319,.259),warn,9,5)
    for x,y,w,d,z in [(-176,113,46,54,81),(-200,32,69,44,57),(-264,278,102,37,134),(-157,271,45,47,76.59)]:
        for a in [-1,1]:
            marker(x+a*(w/2-3.03),y-d/2+2.91,z,rng.uniform(1.171,2.842))
            box((x+a*(w/2-.479),y,z+.218),(.293,d-.5,.59),aged)
            box((x,y+a*(d/2-.34),z+.191),(w,.217,.478),diff)
            box((x,y+a*(d/2+.144),z-.433),(w+.302,.111,.145),copper)
        if x==-200:continue
        for j in range(12):
            xx=x+rng.uniform(-.431,.431)*w
            yy=y+rng.uniform(-.297,.297)*d
            top=z+rng.uniform(1.24,4.918)+(7.94 if x==-176 else 0.)
            box((xx,yy,(top+z)*.5),(.168,.112,top-z),steel)
            if j%3==1:
                for k in (0,1,2):
                    box((xx+.246*k-.248,yy-.15,top-.712),(.129,.24,1.547),aged)
    # Bank crown and TIAA name. Repeating pale stone joints.
    for d in (-1,1):
        for j in range(13):
            box((-264+7.911*(j-6),259.441,129.34),(.103,.072,8.7),diff)
        for j in (-1,1):
            marker(63+23*d,166+13.5*j,163.281,1.644)
            box((-264+48.7*j,278+d*18.78,129.359),(.429,.287,9.243),aged)
        box((-264+51.169*d,278,130.443),(.42,37.12,6.31),ochre)
        box((-264+51.566*d,278,130.021),(.311,36.956,.16),diff)
        for k in range(3):
            box((-264+(50.347-k*.93)*d,259.261,129.149),(.167,.315,8.16),alu)
    for j in range(30):
        z=.29+j*4.16
        box((-264,259.241,z+.446),(101.9,.238,.243),aged)
        box((-264,259.024,z+.55),(101.57,.096,.059),tint[8] if j in [0,1,9,18,29] else diff)
        for d in (-1,1):
            box((-264+51.301*d,278,z+.537),(.434,36.728,.541),aged)
    box((-264,257.958,134.086),(101.2,2.77,.357),aged)
    box((-264,258.79,124.117),(101.616,.397,.199),copper)
    box((-264,278,135.269),(19.782,11.74,2.673),aged)
    for j in [-1,1]:
        marker(-264+j*9.575,274.521,136.57,2.59)
    # Softer night highlights along the hotel and white fins at CSX.
    for x,y,w,d,n,H,z in [(-200,32,69,44,15,3.8,0),(-176,113,46,54,20,4,1)]:
        hotel=x==-176
        for side in [0,-1,1]:
            a=side*pi/2
            u=Vector((cos(a),sin(a),0.));v=Vector((sin(a),-cos(a),0.))
            half=(d if side else w)/2
            p=Vector((x,y,z))+v*(.5*(w if side else d))
            def q(X,D,Z):return p+u*X+v*D+up*Z
            def beam0(X,D,Z,W,L,K,m):box(q(X,D,Z),(W,L,K),m,a)
            count=int(half/2.23)
            for j in range(2,n+1):
                zh=j*H
                beam0(0,.406,zh-.459 if hotel else zh-.752,2*half-.544,.176,.077,alu)
                beam0(0,.382,zh+.355 if hotel else zh+.554,2*half-.788,.176,.21,ochre if hotel else diff)
                if not hotel:beam0(0,.232,zh,2*half+.19,.448,.18,aged)
                for dx in (-1,1):
                    if hotel:
                        beam0(dx*(half-1.639),.206,zh-1.577,.549,.22,2.758,steel)
                        beam0(dx*(half-1.773),.389,zh-1.577,.079,.097,2.758,led if j%5==1 else diff)
                    else:
                        beam0(dx*(half-.528),.389,zh-1.971,.458,.55,3.715,limestone)
                    if j%4:continue
                    beam0(dx*(half-.9),.519,zh,.254,.321,.148,ice)
            # horizontal louvres guard roof equipment
            for dx in (-1,1):
                beam0(dx*(half-.219),.369,H*n/2,.593,.33,H*n,ochre if hotel else limestone)
                beam0(dx*(half-.527),.511,H*n/2,.082,.132,H*n-.453,copper if hotel else diff)
            if hotel:
                for k in range(4):
                    beam0(0,-3.824,n*H+.72+k*.987,2*half-7.97,.655,.322,diff)
                beam0(0,-3.866,84.23,2*half-7.588,.444,.163,copper)
                for j in [-2,-1,0,1,2]:
                    beam0(j*(half-4.61)*.499,-3.59,82.08,.433,.281,4.111,ochre)
            for k in range(count*2):
                m=rng.choice(tint)
                X=half*((k+.5)/count-1)
                f=half/count
                e=.623 if hotel else 4.188
                if k in [0,2*count-1]:continue
                beam0(X,e,3.569,f-.074,.18,4.724,glass if rng.random()<.349 else m)
                for h in (1.334,3.466,5.744):
                    beam0(X,e+.119,h,f-.103,.127,.142,steel)
                beam0(X-f*.494,e+.101,3.599,.195,.427,6.461,aged)
                if k%2==0:beam0(X,e+.066,5.934,f*.722,.27,.122,bright)
            beam0(0,1 if hotel else 4.222,6.942,2*half-1.733,.711,.366,ochre)
            beam0(0,1.39 if hotel else 4.59,6.824,2*half-1.791,.119,.081,ice)
            if side>=0:
                for d0 in (-1,1):
                    area('Water Street • spill',q(half*.56*d0,4.79,6.747),q(half*.561*d0,9.17,.16),'#ffc376',2539,half*.647,1.79)
    # Additional stepped commercial blocks and nearer streets receding west.
    group('Water Street   |   extension beyond the Landing')
    for x,y,w,d,f in [(-314,25,61,34,4),(-402,89,36,42,6),(-295,125,79,80,6),
                       (-396,157,41,55,5),(-459,248,48,54,8),(-531,167,54,37,4),
                       (-341,269,31,25,7),(-474,14,43,38,6),(-584,34,36,74,7),(-622,125,63,47,8),
                       (-740,-82,36,37,8),(-546,-117,57,47,4),(-664,-157,42,59,6),
                       (-612,249,55,77,9),(-696,223,52,66,5),(-644,342,49,53,6)]:
        h=3.84*f
        box((x,y,h/2),(w,d,h),night)
        box((x,y,h+.296),(w+.727,d+.715,.667),aged)
        box((x,y,h+1.591),(w*.323,d*.382,3.227),steel)
        for side in [0,1]:
            nn=int((w if not side else d)/3.06)
            p=(w if not side else d)/nn
            dx,dy=(0,1) if side else (1,0)
            for j in range(f):
                z=3.84*j
                box((x,y,z+.397),(w+.369,d+.417,.972),limestone if j%3 else ochre)
                m=rng.choice(tint)
                for k in range(nn):
                    if rng.random()<.473:continue
                    if k%5==0:m=rng.choice(tint)
                    u=p*(k-nn*.5+.5)
                    box((x+dx*u+dy*(w/2+.058),y+dy*u-dx*(d/2+.062),z+2.477),
                        (p*.894 if dx else .103,p*.89 if dy else .098,rng.choice([1.256,1.81,1.937])),m)
        if f>7:marker(x+w*.422,y-d*.403,h)
    group('West   |   disappearing city lights')
    for i in range(18):
        y=rng.uniform(-150,453)
        slope=rng.uniform(-.19,.19)
        z=rng.uniform(5.49,22.97)
        n=rng.randrange(18,28)
        for j in range(n):
            x=rng.uniform(-996,-988)+22.836*j
            if rng.random()<.17:continue
            k=y+slope*(x+633)
            if k<margin(x)+4:continue
            h=z+rng.uniform(-.299,.399)
            box((x,k,h),(1.248,.982,.685),bright if j%7==0 else rng.choice(tint))
    flush()
