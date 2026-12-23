"""UV-attached numbers, seams, mesh and rib details for the fans."""
textile_root=root/'assets'/'cloth'
print_specs=json.loads((textile_root/'index.json').read_text())
def knit_print(top,paper,accent,campus):
    name='Stadium • '+campus+' '+':'.join(m.name.split('•')[-1].strip() for m in [top,paper,accent])
    if name in bpy.data.materials:return bpy.data.materials[name]
    q=mat(name,top.diffuse_color,.663)
    nt=q.node_tree
    bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Sheen Weight'].default_value=.086
    bs.inputs['Specular IOR Level'].default_value=.239
    page=bpy.data.images.load(str(textile_root/(campus+'.png')),check_existing=True)
    page.colorspace_settings.name='Non-Color'
    tex=node(nt,'ShaderNodeTexImage',-1256,276);tex.image=page;tex.label='Jacquard and heat transfer'
    split=node(nt,'ShaderNodeSeparateColor',-922,271);link(nt,tex,'Color',split,'Color')
    edge=node(nt,'ShaderNodeMixRGB',-672,374)
    edge.label='Contrast thread'
    edge.inputs[1].default_value=tuple(top.diffuse_color)
    edge.inputs[2].default_value=tuple(accent.diffuse_color)
    link(nt,split,'Blue',edge,0)
    print_layer=node(nt,'ShaderNodeMixRGB',-461,361)
    print_layer.label='Chest / back'
    link(nt,edge,0,print_layer,1);link(nt,split,'Green',print_layer,0)
    print_layer.inputs[2].default_value=tuple(paper.diffuse_color)
    yarn=node(nt,'ShaderNodeMapRange',-669,-6)
    yarn.inputs['From Min'].default_value=.135;yarn.inputs['From Max'].default_value=.929
    yarn.inputs['To Min'].default_value=.103;yarn.inputs['To Max'].default_value=1.274
    link(nt,split,'Red',yarn,'Value')
    final=node(nt,'ShaderNodeVectorMath',-221,284)
    final.operation='SCALE'
    link(nt,print_layer,0,final,'Vector');link(nt,yarn,0,final,'Scale')
    link(nt,final,0,bs,'Base Color')
    bump=node(nt,'ShaderNodeBump',-256,-151)
    bump.inputs['Strength'].default_value=.356
    bump.inputs['Distance'].default_value=.00414
    link(nt,split,'Red',bump,'Height');link(nt,bump,'Normal',bs,'Normal')
    return q
recent_jerseys=[]
def separate_numbers(campus,preferred,seed):
    # Retain the numbers worn by the featured walkers. Mix up nearby fans
    # on each deck to avoid three or four identical shirts together.
    if record['role']=='transit' or record['rig']:return preferred
    x,y,z=record['origin']
    available=print_specs['style'][:]
    rng0=random.Random(seed^258405)
    rng0.shuffle(available)
    used={c:25. for c in available}
    for xx,yy,zz,team,number in recent_jerseys:
        if abs(z-zz)>1.3:continue
        d=((x-xx)**2+(y-yy)**2)*(1. if team==campus else 4.86)
        if d<used[number]:used[number]=d
    take=preferred if used[preferred]>15.21 else max(available,key=used.get)
    recent_jerseys.append((x,y,z,campus,take))
    return take
def outfitter(ga,jersey,top,main,accent,trim,white,seed,crew,casual,polo,hoodie,digits,offset,ff,count,knots,TN):
    if jersey:
        digits=separate_numbers('GA' if ga else 'FL',digits,seed)
        design=print_specs['style'].index(digits)
        record['data']['Jersey no.']=digits
    elif crew:design=26
    elif hoodie:design=21 if seed%3 else 25
    elif polo:design=25
    elif casual:design=(22,23,21,25,24,27,23,24,27,21,22)[seed%11]
    else:design=27
    campus='GA' if ga else 'FL'
    paper=main if sum(top.diffuse_color[:3])>2.19 else white
    accent0=accent if sum(top.diffuse_color[:3])>2.19 else trim
    if paper==accent0:accent0=main
    cloth=knit_print(top,paper,accent0,campus)
    record['data']['Top design']=campus+'/'+str(design)
    nx,ny=print_specs['columns'],print_specs['rows']
    U=(np.arange(TN+1)/TN*.996+.002+design%nx)/nx
    V=1.-(design//nx+(1.51-np.array(knots))/.71)/ny
    rows=np.asarray(ff[1:count],dtype=np.int32)
    j=rows%TN
    j[(j[:,0]==TN-1),1:3]=TN
    UV=np.stack([U[j],V[rows//TN]],axis=-1).reshape((-1,2))
    assert len(UV)==4*(count-1)
    record.setdefault('panels_uv',[]).append((offset+1,UV))
    ms[offset+1:offset+count]=[mats.setdefault(cloth,len(mats))]*(count-1)

def cut_fabric(profile,n,seed,shift,jersey,female,hoodie,close,soft,wear):
    """Drape the rest pattern with narrow bias folds pulled from the side
    panels, asymmetric gathers over the waistband and small oblique creases
    at the armscyes. Deforming the material coordinates with the surface
    keeps the dye and panel stitches registered."""
    a=tau*np.arange(n)[None,:]/n
    f,g=np.cos(a),np.sin(a)
    v=np.array(profile)
    k,w,d,y=[u[:,None] for u in v.T]
    def smooth(p):
        q=np.clip(p,0.,1.)
        return q*q*(3.-2.*q)
    def bell(q):return np.exp(-(q*q))
    bodytype=np.clip(soft,-.45,1)
    side=np.abs(f)
    front=np.maximum(g,0.)
    back=np.maximum(-g,0.)
    top=smooth((1.455-k)/.09)
    bottom=smooth((1.161-k)/.275)
    center=bell((k-1.039)/.158)
    shrug=smooth((1.391-k)/.142)
    # Fit a separate hip and chest profile. Leave positive ease over the
    # waistband and break up the straight spline from ribs to upper chest.
    widen=(.0061 if jersey else .0011)*top
    if hoodie:widen+=.007*top
    ease=(.007+.022*bodytype)*center
    w=w+widen+ease
    d=d+(.006 if jersey else .0)*shrug+(.012+.029*bodytype)*center
    y=y+(.001+.021*bodytype)*center
    if female:
        d=d+.009*bell((k-1.303)/.076)*front
        y=y-.007*center
    # Long downward folds in the jersey mesh. The folds and shoulder tension
    # vary from one wearer to the next. Use a separate pseudorandom stream.
    dx=-.0028*np.cos(a*7.+1.3*shift+2.145*k)*top
    dz=.0037*top*np.sin(a*5.+7.912*k+shift)
    dz+=.0043*bottom*np.sin(3*a+shift)+.004*front*bottom
    dz+=.0112*center*np.sin(2.3*a+shift)
    dx+=.0042*np.sin(6.*a+shift+3.14*k)*top
    dx+=.0036*np.sin(11.*a-1.26*shift-6.7*k)*shrug
    dx+=.0041*np.sin(4.*a+shift+4.51*k)*bottom
    dx+=.0023*np.sin(14.*a+shift+5.33*k)*bottom
    dx+=.0074*front*bottom*bell((f-.365)/.224)
    # Compression ridges travel diagonally over the abdomen. A shallow
    # neighbouring trough gives a definite change in lighting at 4K.
    weight=.621 if not close else .893 if not jersey else 1.08
    for q in range(7):
        t=shift+q*1.617
        sl=.038*sin(t*3.31)+(.077 if q%2 else -.053)
        pull=.903+.0533*q+(.025*cos(t*2.9))
        dist=k-(pull+f*sl+np.sin(2*a+t)*.022)
        sigma=.0104+.0066*(.5+.5*cos(t*.81))
        amt=(.0135+.0049*cos(2.7*t))*weight
        skew=(.637+.363*np.cos(a-t))*(.8+.42*side**2.31)
        dx+=(bell(dist/sigma)-.694*bell((dist-.0162)/(sigma*1.257)))*skew*amt
        dz+=.0065*skew*bell(dist/(2.*sigma))
    # The upper sleeves draw out a few small folds over each clavicle.
    for q in range(3):
        dd=k-(1.216+.055*q+.11*side+.022*np.sin(2*a+shift+q))
        bias=(.354+.746*side**1.574)*(.67+.33*np.cos(a+1.67*q+shift))
        dx+=.0064*(bell(dd/.022)-.66*bell((dd-.019)/.018))*bias
    # Understated shoulder and collar drop.
    z0=smooth((k-1.375)/.098)
    dz-=.011*side**2*bell((k-1.446)/.071)
    fall=smooth((k-1.428)/.072)*np.maximum(g,0.)**2
    if jersey:fall=fall*(1.-.27*np.minimum(1.,abs(f)*4.21))
    dz-=fall*(.0295 if jersey else .026)
    # Pull the side seams up over the hips on a step.
    t=smooth((1.03-k)/.097)
    dz+=t*(.0091*np.sin(2.*a+shift)+.0063*front-.0054*back)
    # Stay clear of seated thighs.
    if wear=='sit':
        dz+=t*.046*front
        dx+=t*.025*front
    if not close:dx*=.731
    dx*=top
    dx+=.0027*np.cos(5.*a+shift)*z0*(1.-fall)
    # Constrain the side silhouette at the arm. Use row neighbours for
    # broader folds with consistent tension and a clear hem.
    if close:
        for _ in range(2):
            u=.52*dx+.24*(np.roll(dx,1,axis=1)+np.roll(dx,-1,axis=1))
            dx=.73*u+.135*(u[np.r_[1:len(u),-1]]+u[np.r_[0,0:len(u)-1]])
    dx*=.87
    X=(w+dx)*f
    Y=(d+dx)*g+y
    Z=k+dz
    # Optional local V seam on the rib. No new UV seam at the shoulders.
    return np.stack([X,Y,Z],axis=2)
def relax_tailoring(points,faces,neck,tn,armhole,ns,levels,steps=3):
    """Several small Laplacian relaxations across the joined sleeve. Keep the
    collar, underarm and cuff bound. Precompute the local ring connectivity."""
    if 'shoulder smoothing' not in record:
        weights={}
        for j in range(armhole,armhole+6):
            for k in range(tn):
                p=j*tn+k
                dist=abs(cos(tau*k/tn))
                if dist>.48:
                    weights[p]=min(.631,(dist-.48)*1.73)*(.59 if j==armhole or j>=armhole+5 else 1.)
        cursor=neck
        for r in levels:
            for j in range(min(5,r-1)):
                for k in range(ns):
                    weights[cursor+j*ns+k]=[.687,.72,.651,.546,.289][j]
            cursor+=ns*r
        bonded={p:set() for p in weights}
        for f in faces:
            for i,p in enumerate(f):
                if p in weights:bonded[p].update([f[i-1],f[(i+1)%len(f)]])
        ids=np.array([p for p in weights if len(bonded[p])>1],int)
        num=max(len(bonded[p]) for p in ids)
        nbr=np.array([list(sorted(bonded[p]))+[p]*(num-len(bonded[p])) for p in ids])
        w=np.array([weights[p] for p in ids])[:,None]
        record['shoulder smoothing']=ids,nbr,w
    ids,nbr,w=record['shoulder smoothing']
    p=np.asarray(points)
    for k in range(steps):p[ids]+=(p[nbr].mean(axis=1)-p[ids])*w
    points[:]=p.tolist()

def tailored_trousers(base):
    name='Twill • '+base.name.split('•')[-1].strip()
    if name in bpy.data.materials:return bpy.data.materials[name]
    tint=np.array(base.diffuse_color[:3])
    jeans=mat(name,tint,.716)
    nt=jeans.node_tree;bs=nt.nodes.get('Principled BSDF')
    bs.inputs['Sheen Weight'].default_value=.081
    bs.inputs['Specular IOR Level'].default_value=.207
    tex=node(nt,'ShaderNodeTexImage',-1248,311)
    page=bpy.data.images.load(str(textile_root/'Bluejeans.png'),check_existing=True)
    page.colorspace_settings.name='Non-Color';tex.image=page
    tex.label='Denim and twill • four cuts'
    split=node(nt,'ShaderNodeSeparateColor',-909,316);link(nt,tex,'Color',split,'Color')
    wear=node(nt,'ShaderNodeValToRGB',-643,413)
    wear.label='Wash'
    ramp(wear,[(.061,tint*.141),(.48,tint*.749),(.708,tint*1.244+np.array([.011,.014,.017])),(.941,tint*1.62+np.array([.059,.067,.081]))])
    link(nt,split,'Red',wear,'Fac')
    st=node(nt,'ShaderNodeMixRGB',-274,325)
    st.label='Topstitching'
    st.inputs[2].default_value=(*np.minimum(.9,tint*1.18+np.array([.107,.066,.027])),1.)
    link(nt,split,'Blue',st,0);link(nt,wear,'Color',st,1);link(nt,st,0,bs,'Base Color')
    bu=node(nt,'ShaderNodeBump',-303,-71)
    bu.inputs['Strength'].default_value=.369
    bu.inputs['Distance'].default_value=.00507
    link(nt,split,'Green',bu,'Height');link(nt,bu,'Normal',bs,'Normal')
    return jeans
def drape_legs(thigh,pants,d,waist,rows,W,mix,leg,unit,body,seed,female,shorts,hem,close,band,width):
    """Make a seam from waist to cuff with the twill pattern continuous
    across the flexing knee. Both semi-waist sections finish at centre."""
    n=len(thigh[0])
    # Fit two half panels into the rise below the waist. Unused inner faces
    # above the crotch are omitted. N is always a multiple of four.
    if record['basis']:
        record['data']['Bottom cut']='shorts' if shorts else 'jeans'
    first=thigh[0];basis=unit(n)
    y0=-.009
    ins=[max(0.,d*f) for f,g in basis]
    def bandrow(h,r,ry,bias):
        return [body(d*w*r*width,bias-g*ry,h) for w,(f,g) in zip(ins,basis)]
    lower=bandrow(.911,waist*.981,.115,-.008)
    upper=bandrow(.973,waist*.908,.104,-.004)
    # Coordinates of a cut leg, in anatomical order. Keep the crest across
    # the centre fly, then taper below the calf and bunch at the ankle.
    tt=[0.,.062,.118,.151,.188]+[.071+.925*t/2. for t in rows]
    if shorts:
        tt=[.0,.113,.232,.297,.363]+[.363+.633*(t-.259)/(hem-.259) for t in rows]
    elif tt[-1]<.995:tt[-1]=.995
    q=np.array([upper,lower]+thigh,float)
    assert len(q)==len(tt),(len(q),len(tt),rows)
    if record['basis']:
        h=np.array(tt)[:,None]
        q0=tau*np.arange(n)[None,:]/n
        F,G=np.cos(q0),np.sin(q0)
        phase0=float((seed*1397+d*4214)%2167)/2167*tau
        fwd=np.maximum(-G,0.)
        back=np.maximum(G,0.)
        def ridge(c,b):return np.exp(-((h-c)/b)**2)
        def spline(x):
            a=np.clip(x,0,1);return a*a*(3.-2.*a)
        u=spline((h-.105)/.112)
        jeans_dye=(seed%4==2 or seed%9==4)
        k=int(jeans_dye)+int(shorts)*2
        profile=1.0 if female else 1.153
        # Long diagonal tension wrinkles over the quadriceps.
        radial=.048*np.sin(3.*q0+5.13*h+phase0)+.028*np.cos(7.*q0-5.2*h+1.1*phase0)
        if not shorts:
            # Denim folds are pulled out in front, compressed behind the knee.
            z0=h+.0221*np.sin(2.1*q0+phase0)-.014*F
            for j in range(5):
                c=.413+j*.041+.008*np.sin(j+q0*1.9)
                width0=.011+.008*abs(math.cos(j*33.376))
                radial+=.127*(np.exp(-((z0-c)/width0)**2)-.66*np.exp(-((z0-c-.019)/width0)**2))*(.86-.51*fwd)
            for j in range(5):
                c=.817+j*.039+.023*np.sin(q0+phase0+3.3*j)
                radial+=.116*(ridge(c,.015)-.37*ridge(c+.021,.016))
            radial+=.049*ridge(.541-.011*G,.045)*fwd-.024*ridge(.512,.037)*back
            radial+=.069*ridge(.67,.135)*back
            radial+=.096*ridge(.937,.073)
        else:
            radial+=.061*np.sin(5*q0+h*3.64+1.96*phase0)+.048*np.cos(2.*q0-h*6.17+1.651*phase0)
            radial+=.079*ridge(.873+.151*np.cos(q0+phase0),.097)
        radial=(radial*2.+np.roll(radial,1,axis=1)+np.roll(radial,-1,axis=1))*.25
        ratio=1+u*radial*profile
        ratio[:3]=1.
        # Only the outer half of each leg meets the waistband.
        allfaces=[];maps=[]
        for l in range(len(tt)-1):
            for j in range(n):
                if l<2 and d*math.cos((j+.5)*tau/n)<-1e-6:continue
                i=l*n+j;i2=l*n+(j+1)%n
                allfaces.append((i,i2,i2+n,i+n))
                # Mirror the pattern at the inseam on the second leg.
                ua=(j/n if d==1 else .5-j/n)%1
                if d==-1 and ua<.0001:ua+=1
                ub=ua+d/n
                maps.extend([(ua,tt[l]),(ub,tt[l]),(ub,tt[l+1]),(ua,tt[l+1])])
        uv=np.asarray(maps)
        uv[:,0]=(k%2+.001+.998*uv[:,0])*.5
        uv[:,1]=1.-(k//2+.001+.998*uv[:,1])*.5
        record['pattern %d'%d]=(allfaces,ratio)
        record.setdefault('panels_uv',[]).append((len(ms),uv))
    allfaces,ratio=record['pattern %d'%d]
    if len(thigh)>=10:
        q[4:-1]=q[4:-1]*.717+(q[3:-2]+q[5:])*.1415
    mid=q.mean(axis=1)
    q=mid[:,None,:]+(q-mid[:,None,:])*ratio[:,:,None]
    material=tailored_trousers(pants)
    mesh([W(p) for p in q.reshape(-1,3).tolist()],allfaces,material,True)
