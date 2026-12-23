"""Riverfront signs. Use actual ink bounds to keep the lines apart in wide shots."""
def fascia_text(body,xyz,w,h,m,font='arialbd',angle=0,curve=0,spacing=1,depth=.068,bevel=.0065,slant=0):
    from mathutils import Matrix
    ob=label(body,xyz,w,m,angle,font)
    ob.scale=(1,1,1)
    ob.data.space_character=spacing
    ob.data.extrude=depth*.5
    ob.data.bevel_depth=bevel
    ob.data.bevel_resolution=2
    ob.data.shear=slant
    ob.data.resolution_u=9
    _=ob.dimensions.x
    corners=[Vector(c) for c in ob.bound_box]
    x0=min(c.x for c in corners);x1=max(c.x for c in corners)
    y0=min(c.y for c in corners);y1=max(c.y for c in corners)
    assert x1>x0 and y1>y0,(body,x0,x1,y0,y1)
    S=ob.scale=(w/(x1-x0),h/(y1-y0),1.)
    rot=Matrix.Rotation(angle,3,'Z')@Matrix.Rotation(pi/2,3,'X')@Matrix.Rotation(curve,3,'Z')
    ob.rotation_euler=rot.to_euler()
    ob.location=Vector(xyz)-rot@Vector(((x1+x0)*.5*S[0],(y1+y0)*.5*S[1],0))
    ob['Ink height']=h
    return ob

def sushi_diamond(X):
    group('East gable   |   Koja   •   existing sign, August 2018')
    tealface=mat('Koja • enamel teal','#136971',.398,.244,.205)
    rim=mat('Koja • green enamel','#39989a',.37,.25,.327)
    darkreturn=mat('Koja • bronze edge','#133136',.34,.41)
    sea=mat('Koja • sea glass','#85dccf',.38,.125,.62)
    redback=mat('Koja • pinot','#731928',.39,.25,.26)
    acrylic=mat('Koja • faded white face','#ffe2cb',.332,.139,1.49)
    ink=mat('Koja • strip ink','#122333',.428,.168)
    strip=mat('Koja • porcelain strip','#bed5c8',.428,.126,.32)
    coral=mat('Koja • medallion','#c85245',.54,0,.48)
    for x in [-2.41,0,2.41]:
        for z in [11.37,12.08]:
            box((X+x,-25.782,z),(.135,.545,.14),darkreturn)
    z0=11.534
    def panel(a,b,y,d,m):
        pp=[(-a,0),(-a+.125,-.117),(-.233,-b),(.233,-b),(a-.125,-.117),(a,0),(a-.125,.117),(.233,b),(-.233,b),(-a+.125,.117)]
        vs=[(X+x,y+q,z0+z) for q in [-d/2,d/2] for x,z in pp]
        n=len(pp)
        fs=[tuple(range(n)),tuple(reversed(range(n,n*2)))]+[(j,n+j,n+(j+1)%n,(j+1)%n) for j in range(n)]
        mesh(vs,fs,m)
    panel(4.216,2.317,-26.083,.236,darkreturn)
    panel(4.127,2.231,-26.216,.056,rim)
    panel(3.966,2.132,-26.254,.045,sea)
    panel(3.793,2.023,-26.294,.043,tealface)
    for s in [-1,1]:
        for dz in [-1,1]:
            for j in [.123,.302,.483,.673,.866]:
                p=(X+(.198+j*3.745)*s,-26.277,z0+(2.116*(1-j)+.061)*dz)
                ball(p,(.028,.026,.028),darkreturn,7,4)
    def channel(letter,x,z,w,h,c=0,sl=0):
        # Burgundy returns and gently arched, independently editable lettering.
        fascia_text(letter,(X+x,-26.396,z-.009),w+.108,h+.109,redback,'arialbd',curve=c,depth=.172,bevel=.013,slant=sl)
        fascia_text(letter,(X+x,-26.513,z),w,h,acrylic,'arialbd',curve=c,depth=.079,bevel=.007,slant=sl)
    for L,x,w in zip('SUSHI',[-2.143,-1.0,.155,1.306,2.258],[.873,.882,.882,.901,.328]):
        channel(L,x,12.794-.122*x*x,w,1.013,-x*.156,.034)
    for L,x,w in zip('KOJA',[-1.23,-.374,.41,1.17],[.656,.719,.534,.724]):
        channel(L,x,11.333,w,.718,0,.026)
    box((X,-26.39,10.357),(5.779,.15,.68),darkreturn)
    box((X,-26.476,10.357),(5.69,.035,.61),strip)
    fascia_text('KOREAN & JAPANESE CUISINE',(X,-26.524,10.357),5.374,.401,ink,'impact',spacing=1.073,depth=.026,bevel=.0014)
    rod((X,-26.233,9.651),(X,-26.47,9.651),.413,redback,40)
    rod((X,-26.47,9.651),(X,-26.501,9.651),.37,strip,40)
    for z,w in [(9.532,.476),(9.481,.347),(9.429,.221)]:
        box((X,-26.524,z),(w,.025,.038),coral)
    ball((X,-26.509,9.716),(.147,.026,.118),coral,19,8)
    group('East gable   |   returns and patio')
