"""Pairs in the upper room and around the stairs. Individual bodies retain their own animation."""
def fill_tables():
    for i,sgn,jj in [(-9,-1,0),(-8,1,0),(-8,-1,1),(-7,-1,0),(-6,1,0),(-1,1,1),(-1,-1,0),(2,1,1)]:
        u0=(i+.5)*pi/24
        t=u0+.033*sgn
        a=.1-u0
        x,y,z=ar(t,40.422 if jj else 37.75,5.15)
        for j in ([1,2] if jj else [0,1]):
            ang=tau*j/3+a
            sex='m' if (i+sgn+j)%2 else 'f'
            seed=(j+1)*7984+(i+16)*63+sgn*71
            X,Y=x+cos(ang)*.74,y+sin(ang)*.74
            if min(hypot(X-u,Y-v) for u,v in [ar(q,39.09,0)[:2] for q in [-1.07,-.712,-.101,.369,.76]])<.584:continue
            person(X,Y,z,ang+pi,'sit','GA' if seed%3==1 else 'FL',True,1.76 if sex=='m' else 1.729,sex,seed)
            px=x+.295*cos(ang);py=y+.295*sin(ang)
            rod((px,py,z+.793),(px,py,z+.81),.112,cream,12)
            rod((px,py,z+.812),(px,py,z+.834),.078,tangerine,7)
            shortglass(x+.256*cos(ang-.726),y+.256*sin(ang-.726),z+.791,red if (i+j)%2 else cream)
        tray(x+.175,y-.089,z+.796)
def use_stairs():
    # Stair spectators on individual treads, front feet facing across the court.
    for side in [-1,1]:
        for n,Y in enumerate([-12.81,3.95]):
            for i,(lo,step) in enumerate([(.0,4),(.0,8),(.0,10),(1,3),(1,7),(1,9),(1,13)]):
                if (i*5+side+n)%4==0:continue
                # Each rises 16.1 cm. The tread face is just above the nominal stair line.
                height=2.575*(lo+(step+.5)/16)+.0875
                x=(15.22+5.62*((step+.5)/16 if lo else 1-(step+.5)/16))*side
                y=Y+1.015*(1 if lo else -1)-.516
                # The crowd looks across the rail. Give both soles the same tread depth.
                ang=-pi/2-.104*side
                x+=side*.009
                person(x,y,height,ang,('watch','phone','chat','cheer','drink','watch','clap')[i],
                    'GA' if (i+side+n)%3 else 'FL',False,None,None,40761+side*226+87*n+i)
            # Two more on the lower overlook edge, set back behind the rail
            for j in range(2):
                p='chat' if j else 'drink'
                person(side*(13.486+j*1.032),Y-1.484,2.591,-pi/2+side*(j-.73)*.533,p,
                    'GA' if j else 'FL',False,None,None,725561+257*side+128*n+j)
fill_tables()
use_stairs()
