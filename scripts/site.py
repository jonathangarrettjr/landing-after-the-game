stone=mat('Oyster • precast','#e0d7c4',.62)
green=mat('Peacock • steel','#155565',.32,.48)
dark=mat('Graphite','#19212b',.32,.36)
glass=mat('Solar bronze • glass','#284253',.105,.54)
metal=mat('Rail cap • bright aluminium','#c3d0d6',.22,.8)
tile=mat('Old brick plaza','#995749',.41)
roof=mat('Tangerine • standing seam','#f26421',.38,.42,.094)
rim=mat('Copper seam','#b44016',.33,.48,.035)
bulb=mat('Edison','#ffce80',.25,0,10)
warm=mat('Apricot','#ffb059',.3,0,1.4)
sign=mat('Milk glass','#ffeed4',.28,0,4)
river=mat('St. Johns • midnight','#0b1c34',.09,.44)
lanterns()
def ar(t,r,z):return (sin(t)*r,cos(t)*r,z)
def arc(t1,t2,r,R,z,Z,m):
    mesh([ar(t,rad,h) for h in (z,Z) for t,rad in [(t1,r),(t2,r),(t2,R),(t1,R)]],cube,m)
def slope(t1,t2,r,R,z,Z,m):
    mesh([ar(t,rad,h+o) for o in [-.16,0] for t,rad,h in [(t1,r,z),(t2,r,z),(t2,R,Z),(t1,R,Z)]],cube,m)
def ring(r,R,z,Z,m,a=-pi,b=pi,n=96):
    if abs(b-a-tau)>1.e-5:
        for i in range(n):arc(a+(b-a)*i/n,a+(b-a)*(i+1)/n,r,R,z,Z,m)
        return
    if r==0.:
        rod((0,0,z),(0,0,Z),R,m,n)
        return
    vv=[ar(a+i*tau/n,d,h) for h,d in [(z,R),(Z,R),(Z,r),(z,r)] for i in range(n)]
    ff=[]
    for j in range(4):
        for k in range(n):
            lo=j*n;hi=(j+1)%4*n
            ff.append((lo+k,hi+k,hi+(k+1)%n,lo+(k+1)%n))
    mesh(vv,ff,m)
