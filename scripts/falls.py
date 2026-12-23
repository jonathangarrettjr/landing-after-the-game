"""Shoulder-length cuts. All dimensions in millimetres until H and body.
Run a swept shell down the nape and independent locks over both shoulders.
The roots ride the skull. Below the ear the tips increasingly follow the coat.
"""
def shoulder_hair(style,seed,cap,hd,H,W,body,hoodie,phase,hair,sheen,end,loft,unit,dip):
    ns=19 if hd else 13
    levels=14 if hd else 11
    sway=sin(phase+seed%5)
    def ease(t):
        w=min(1.,max(0.,t))
        return w*w*(3-2*w)
    def line(a,v,r,dt,right=False):
        # Readable, asymmetrical tapers. Keep the root in the scalp or under
        # the hat band. Crown and ear lobes are never used as hair anchors.
        x0=cos(a);y0=sin(a)
        start=(93+11*y0 if cap else 143-9*y0)
        bottom=end+dt+6.3*sin(13.7*a)+4.1*sin(21.3*a)-5.3*sin(3.6*a+.7)
        z=start+(bottom-start)*v
        free=ease((start-z)/(62 if cap else 89))
        lobe=ease((50-z)/158)
        lower=ease((63-z)/214)
        lower=min(1.,lower*1.017)
        depth=1.6 if style=='bob' else 5.3 if style=='waves' else 2.7
        wave=(sin(17.2*v+7.3*a+.83*lower*sway)+.307*sin(25*v+3.02*a))*depth
        skin=(73 if cap else 63)+(18 if cap else 28)*free
        extra=(wave+r+4.8*sin(26.*a-4*v)+3.4*sin(11*a+1.8*v))*(.14+.86*free)
        x=x0*(skin+extra+6.3*lower)
        y=y0*(skin*1.284+extra)-3.6-9.*lobe
        root=H(x,y,z)
        # Spring down into the plane of the shoulders. Interpolate towards a
        # broad ellipse behind the chest, softened along the neck.
        fallx=105.+10.*lobe
        tipx=x0*(fallx+extra)+sway*4.3*v
        tipy=-58.3-49.3*lobe+min(0.,y0)*(29.+r*.68+wave*.75)+3.*sin(v*7+a*6)
        if hoodie:tipy-=54*ease((48.-z)/108.)
        if right:
            tipx=(97.1+8.*lobe+extra*.84)*x0+sway*3.4*v
            tipy=59.6+65.9*lobe+34.*y0+(r+wave)*.626
        target=body(.001*tipx,.001*tipy,1.557+z*.001)
        return tuple(q+lower*(p-q) for q,p in zip(root,target))
    # Return along the inner surface, closing the top and hem with pairs of
    # quads so that no n-gon crosses the face or the nape opening.
    lim=.153 if cap else .232
    sweep=[-pi-lim+(pi+2*lim)*i/(ns-1) for i in range(ns)]
    rows=[]
    for k in range(levels):
        v=k/(levels-1)
        blend=.21+.79*ease((1-v)*4)
        row=[line(a,v,(-2.9+11.7*blend),0) for a in sweep]
        row+=[line(a,v,(-2.9-12.3*blend)-.47,0) for a in reversed(sweep)]
        rows.append(row)
    count=2*ns
    vs0=[W(p) for row in reversed(rows) for p in row]
    fs0=[]
    for j in range(levels-1):
        for i in range(count):
            n=j*count+i;nv=j*count+(i+1)%count
            fs0.append((n,nv,nv+count,n+count))
    for i in range(ns-1):
        q=(i,i+1,count-2-i,count-1-i)
        fs0.append(q[::-1])
        fs0.append(tuple(p+(levels-1)*count for p in q))
    mesh(vs0,fs0,hair,True)
    locks=30 if hd else 17
    rand=random.Random(152713551+seed)
    for i in range(locks):
        t=(i+rand.uniform(-.24,.24))/(locks-1)
        a=-pi-lim+(pi+2*lim)*t
        around=rand.uniform(.013,.115);offset=rand.uniform(1.,2*pi)
        dt=rand.uniform(-21.,8.)
        follows_face=i in (0,locks-1) and (style!='bob' or not cap)
        thick=rand.uniform(4.1,7.9) if hd else rand.uniform(7.7,10.8)
        depth=rand.uniform(5.1,12.8)
        parts=levels+3 if follows_face else levels
        rows=[]
        for j in range(parts):
            v=j/(parts-1)
            b=a+around*sin(offset+v*6.3)+.068*sin(v*2.9+offset)
            if follows_face:b=(.297 if i else -pi-.297)+.044*sin(11.*v+offset)
            xy=line(b,v,depth,dt,follows_face)
            # Elliptical ribbons turn with their owner, never crossing the
            # front near the upper ear. Radius converges under the hat.
            radius=.001*(.21+thick*sin(pi*v)**.59)
            k=5 if hd else 4
            rows.append([(xy[0]+radius*f,xy[1]+radius*g,xy[2]) for f,g in unit(k)])
        loft(rows[::-1],sheen if i%7==3 else hair)
