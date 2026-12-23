"""Sneakers built on a foot-local last. The eye stays of each shoe use
the same rings as its tongue. Every lace is attached to an eye stay."""
def trainers(seed,d,rig,close,female,shoe,trim,top,white,black,M,footwear_pos,W,unit,loft,stick,bead):
    style=seed%5
    high=style in (2,4)
    offwhite=mat('Sneakers • vulcanized sole','#DFDAD3',.672)
    midsole=mat('Sneakers • foam midsole','#E8E6E3',.707)
    dark=mat('Sneakers • tread','#282522',.762)
    liner=mat('Sneakers • heel lining','#35363C',.779)
    tan=mat('Sneakers • gum sole','#664232',.721)
    if seed==7801:shoe=M('E4E3DF');style=1
    if seed==308:shoe=M('D9D8D0');style=0
    if style==4:shoe=M('2A2B36')
    if style==3:shoe=M('EBE6DD')
    side=trim if style not in (1,4) else shadeof(shoe,'Suede heel',(.613,.624,.641),.621)
    ink=trim if style not in (1,4) else top
    toecap=shadeof(shoe,'Shoe • counter',(.717,.722,.766),.551)
    skin=woven(shoe)
    laces=offwhite if style!=4 else M('A2A9AB')
    gum=tan if style==3 else dark
    n=28 if rig else 16 if close else 12
    sx=.928 if female else .993
    sy=.932 if female else 1.
    def local(i,j,k):return footwear_pos(i*sx,j*sy,k)
    def shape(i,j,k):
        f=cos(i*tau/n);g=sin(i*tau/n)
        z,xr,yr,yc=j
        # Heel tapers. Weight sits on two rubber pads below midsole and
        # heel. Real toe spring, measured from the ground-contact plane.
        toe=max(0.,(g-.53)/.47)
        fx=math.copysign(abs(f)**.784,f)
        gy=math.copysign(abs(g)**.853,g)
        x=xr*fx*(.923+.096*g+.109*g*g)
        x+=d*.0016*(g-.43)*abs(g)
        y=yr*gy+yc
        u=1.-min(1.,max(0.,(z-.051)/.073))
        z+=toe**2*.012*max(0.,1.-max(z-.029,0.)*22)
        z+=.0037*max(0.,(-g-.881)/.119)**2*u
        z+=.0019*max(0.,1.-abs((g+.14)/.22))**2*u
        return local(x,y,z)
    def line(j):return [shape(i,j,0) for i in range(n)]
    sole=[(.00135,.052,.137,.067),(.0056,.0563,.138,.067),(.0095,.0579,.1386,.067),(.014,.0582,.139,.067),
          (.024,.0587,.139,.067),(.0288,.0586,.1387,.067),(.032,.0571,.1384,.067),(.034,.0568,.1377,.067)]
    if not rig:sole=[sole[k] for k in (0,2,4,6,7)] if close else [sole[k] for k in (0,2,7)]
    outsole=[line(q) for q in sole]
    a=len(ms)
    loft(outsole,offwhite,True)
    if mesh is not points_only:
        count=2 if rig else 1
        ms[a:a+count*n+1]=[mats.setdefault(gum,len(mats))]*(count*n+1)
        if rig and style in (0,2,4):ms[a+1+4*n:a+1+5*n]=[mats.setdefault(ink,len(mats))]*n
    # A rounded stitched cap, rising to the tongue and overlapping the heel.
    U=[(.032,.0556,.135,.067),(.049,.0559,.131,.063),(.061,.0547,.116,.055),
       (.067,.0531,.099,.038),(.073,.0517,.085,.021),(.086,.051,.072,.01),
       (.096,.050,.0622,.005),(.116 if high else .105,.049,.055,.002)]
    if not close:U=[U[i] for i in (0,1,3,5,7)]
    rows=[]
    for k,q in enumerate(U):
        row=[]
        for j,(f,g) in enumerate(unit(n)):
            p=shape(j,q,0)
            if k>=2:
                # Follow the side of the foot and pad the tongue.
                a0=max(0.,g)
                fh=.013*max(0,(k-1)/(len(U)-2))**.87
                p=(p[0],p[1],p[2]+fh*(a0**4-.386*f*f))
            row.append(p)
        rows.append(row)
    # A real return at the opening, with a soft insole below.
    last=U[-1]
    rows.extend([line((last[0]-.004,.043,.051,.001)),line((.076,.038,.047,.001))])
    base=len(ms)
    loft(rows,skin,True)
    if mesh is not points_only:
        for j in range(n):
            g=sin((j+.5)*tau/n)
            if g<-.57:
                for k in range(len(U)-1):
                    ms[base+1+k*n+j]=mats.setdefault(side,len(mats))
            if g>.61:
                for k in range(2 if close else 1):
                    ms[base+1+k*n+j]=mats.setdefault(toecap,len(mats))
            if -.59<=g<.53:
                slot=int((n/4-j-.5+n)%n)
                k=1+int(abs(g)*2.)
                if style==2:k=2
                ms[base+1+k*n+j]=mats.setdefault(ink,len(mats))
            for k in range(len(U)-1,len(rows)-1):
                ms[base+1+k*n+j]=mats.setdefault(liner,len(mats))
    if not close:return
    # Flat crossed cotton laces pass over the actual tongue curvature. Tips
    # return into the upper. No parts depend on last-frame surface queries.
    toe=n//4
    delta=2 if rig else 1
    darkeye=mat('Sneakers • eyelets','#625B54',.431,.42)
    for k in range(3,7):
        for sign in [-1,1]:
            i=toe+sign*delta
            j=toe-sign*delta
            a=Vector(rows[k][i])
            b=Vector(rows[k+1][j])
            centre=Vector(rows[k][toe])*.46+Vector(rows[k+1][toe])*.54
            if rig:bead(a,(.0042,.0042,.00362),darkeye,6,3)
            z=.0028+.00106*sign
            # Offset in the local shoe normal, regardless of heel pitch.
            up=(Vector(local(.0,.044,.104))-Vector(local(0,.044,.004))).normalized()
            forward=(Vector(local(.0,.104,0))-Vector(local(0,.004,0))).normalized()
            m=centre+up*z+forward*.00191
            stick(tuple(a),tuple(m),.00227,laces,5)
            stick(tuple(m),tuple(b),.00227,laces,5)
    if rig:
        for side0 in [-1,1]:
            chain=[rows[k][toe+side0*delta] for k in range(3,8)]
            for a0,b0 in zip(chain,chain[1:]):stick(a0,b0,.00181,toecap,4)
        for j in range(toe-n//6,toe+n//6):
            stick(rows[2][j],rows[2][j+1],.00091,offwhite,4)
        # Functional woven pull tab, fixed to the heel counter.
        j=toe*3
        p0=rows[-4][j]
        p1=rows[-3][j]
        p2=local(.0,-.059,last[0]+.009)
        for a,b in [(p0,p2),(p1,p2)]:stick(a,b,.00431,ink,5)
    if record['basis']:record['data']['Footwear']='Inlaid trainers • '+str(style)
