"""Allow for the full path of each guest's hands.
Move whole stationary actors, never an animated pivot or a seated pair.
Values are metres in court coordinates. Both adjustments on the stairs
are along the tread, perpendicular to the changes in height.
"""
from mathutils import Vector

SPACING={
    23: (-0.028, 0.052),
    26: (0.089, 0.013),
    108: (0.023, 0.027),
    161: (-0.024, 0.047),
    180: (0.044, -0.009),
    224: (-0.086, -0.012),
    255: (-0.023, -0.027),
    340: (0.024, -0.047),
    383: (0.062, 0.018),
    397: (-0.053, 0.015),
    432: (0.028, -0.052),
    458: (-0.016, 0.107),
    526: (0.019, -0.064),
    630: (0.044, 0.019),
    634: (0.129, 0.025),
    638: (0.000, 0.093),
    647: (0.045, 0.096),
    653: (0.103, -0.063),
    654: (-0.062, 0.067),
    655: (0.046, 0.058),
    673: (-0.105, 0.019),
    674: (0.000, 0.247),
    735: (0.000, 0.280),
    749: (0.074, 0.000),
    1041: (0.000, 0.066),
    1048: (0.000, 0.056),
    1087: (-0.043, 0.000),
    1088: (0.043, 0.000),
    1100: (-0.060, 0.000),
    1101: (0.060, 0.000),
    1102: (-0.034, -0.007),
    1103: (0.034, 0.007),
}

def arrange(scene):
    people={int(o.name.split()[1]):o for o in scene.objects if
            o.name.startswith('Fan ') and o.get('Performance seed') is not None}
    for number,(dx,dy) in SPACING.items():
        o=people[number]
        if 'Gesture clearance' in o:continue
        assert o.parent is None and not o.animation_data and not o.get('Rig')
        assert o['Role'] not in ('sit','transit')
        if 'Tread stance' in o:assert dx==0.
        o.location+=Vector((dx,dy,0.))
        o['Gesture clearance']=(dx,dy)
    assert sum('Gesture clearance' in o for o in people.values())==len(SPACING)

def plant_gallery(scene):
    """Grow the two banks of window boxes into the open escalator well.
    The two long fascia beams sit below the railings. A vine starts above
    its own trough, clears the guard and falls entirely on the open side.
    The exact planting and colours are an interpretation.
    """
    import bpy
    from math import sin, cos, pi, tau
    from random import Random
    from collections import Counter
    X,Y,Z=map(Vector,[(1,0,0),(0,1,0),(0,0,1)])
    panels=['Atrium • stainless escapement and return panels','Escalator • sloping enclosure.001']
    audit={}
    for bank,label in enumerate(panels):
        ob=scene.objects.get(label)
        if ob is None: continue
        mesh=ob.data
        if 'Gallery planting' in mesh: continue
        assert not mesh.shape_keys and not len(mesh.uv_layers) and ob.scale[:]==(1.,1.,1.)
        # The original layout used two strips at the street end, one at
        # the river end. Retain every construction face and replace only
        # the old leaves and berries. The pale trim is part of the rail.
        mats=list(mesh.materials)
        def slot(name):
            mat=bpy.data.materials[name]
            if mat not in mats:mats.append(mat)
            return mats.index(mat)
        green=[slot('Palm • '+str(i))for i in range(6)]
        red,ivory,berry,steel,amber=[slot(n)for n in ('Crimson canvas','Ivory • linen','Canopy • deep Bordeaux','Gunmetal • powder coated','Security line • old yellow')]
        leafslot=set(green+[berry])
        keep=[p for p in mesh.polygons if p.material_index not in leafslot]
        assert len(keep)==(1300,3916)[bank]
        which=sorted({i for p in keep for i in p.vertices})
        assert len(which)==(1840,4796)[bank]
        numbers={v:k for k,v in enumerate(which)}
        v=[mesh.vertices[i].co.copy()for i in which]
        f=[tuple(numbers[i] for i in p.vertices)for p in keep]
        ids=[p.material_index for p in keep]
        smooth=[p.use_smooth for p in keep]
        centres=([-5.69,-.952,.952,5.69],[-5.562,-.959,.959,5.562])[bank]
        direction=(1,-1)[bank]
        out=direction*Y
        # Move the rim back from the balusters. Support the cantilevered
        # troughs with painted steel brackets secured on the sill.
        edge=(33.570,44.806)[bank]
        cy=(33.279,44.402)[bank]
        height=(5.6055,5.733)[bank]
        depth=(.2005,.3095)[bank]
        side=(.9285,.9665)[bank]
        old_y=(33.409,44.526)[bank]
        changed=0
        for p in v:
            # Match the precise corners of the eight pieces of casework.
            center=min(centres,key=lambda value:abs(p.x-value))
            if bank and abs(abs(p.x)-.0075)<.00004:center=-center
            near=abs(p.x-center)
            a,b,h=(p.y,p.z,near)
            match=(lambda q,r,s,t,u:abs(abs(a-q)-r)<.00004 and abs(abs(b-s)-t)<.00004 and abs(h-u)<.00004)
            box=match(44.538,.292,5.382,.3245,.939) if bank else match(33.409,.1815,5.334,.2055,.9005)
            rim=match(old_y,depth,(5.574,5.684)[bank],(.0315,.049)[bank],side)
            if box or rim:
                p.y+=cy-old_y
                if box:
                    if bank:p.z=5.173 if p.z<5.38 else 5.655
                    else:p.z=5.15 if p.z<5.33 else 5.552
                if bank and rim:
                    p.x=center+(p.x-center)*.949/.9665
                if abs(center)>4:
                    # End bays stop short of the flared column bases.
                    p.x=(5.39 if center>0 else -5.39)+(p.x-center)*(.592/(.949 if bank else side))
                changed+=1
        assert changed==64,changed
        if bank:side=.949
        centres=[-5.39,centres[1],centres[2],5.39]
        def point(p):
            v.append(p.copy())
            return len(v)-1
        def face(index,tone,shade=False):
            f.append(tuple(index))
            ids.append(tone)
            smooth.append(shade)
        def block(p,w,d,h,tone):
            j=len(v)
            for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
                point(p+Vector((w*a,d*b,h*c))*.5)
            for ix in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
                face([j+k for k in ix],tone)
        def stem(points,start,end,tone,n=4):
            # Parallel-transport a thin stem section along each bend.
            prev=None
            for j,p in enumerate(points):
                t=(points[min(j+1,len(points)-1)]-points[max(j-1,0)]).normalized()
                a=(t.orthogonal().normalized() if prev is None else (a-t*a.dot(t)).normalized())
                b=t.cross(a)
                r=start+(end-start)*j/(len(points)-1)
                cur=[point(p+r*(a*cos(k*tau/n)+b*sin(k*tau/n))) for k in range(n)]
                if prev is None:face(cur[::-1],tone)
                else:
                    for k in range(n):face((prev[k-1],prev[k],cur[k],cur[k-1]),tone,True)
                prev=cur
            face(cur,tone)
        rng=Random(10841+bank*901)
        u=rng.uniform
        stats=Counter()
        def blade(base,axis,normal,length,width,shade,rib=False):
            # One folded blade. Successive sections broaden, turn and
            # close to a single point, with the centre rib slightly raised.
            along=axis.normalized()
            side=normal.cross(along).normalized()
            lift=along.cross(side).normalized()
            droop=u(.19,.43); rise=u(.024,.137)
            curl=u(-.35,.35)
            start=point(base)
            steps=(-1,-.017,.017,1) if rib else (-1,0,1)
            def hue(k):return green[3 if shade!=green[3] else 2] if rib and k==1 else shade
            for j,(t,girth) in enumerate(((.214,.81),(.491,1.),(.799,.531))):
                p=base+length*(t*along+lift*(rise*sin(t*pi)-droop*t*t)+side*curl*t*t*.22)
                ring=[point(p+width*girth*(sign*side-lift*(.21*abs(sign)+sign*curl*t)))for sign in steps]
                if not j:
                    for k in range(len(ring)-1):face((start,ring[k+1],ring[k]),hue(k),True)
                else:
                    for k in range(len(ring)-1):face((old[k],old[k+1],ring[k+1],ring[k]),hue(k),True)
                old=ring
            tip=point(base+length*(along-lift*droop+side*curl*.22))
            for k in range(len(ring)-1):face((ring[k],ring[k+1],tip),hue(k),True)
            stats['leaves']+=1
        def flower(p,normal,sz,tone):
            a=normal.orthogonal().normalized()
            b=normal.cross(a)
            # The five petals share the throat of the same corolla.
            centre=point(p)
            basis=u(0,tau)
            for j in range(5):
                angle=basis+j*tau/5
                across=a*cos(angle)+b*sin(angle)
                tangent=normal.cross(across)
                e=p+normal*sz*.23
                a1=point(e+sz*(across*.53-tangent*.37))
                a2=point(e+sz*(across*.53+tangent*.37))
                a3=point(e+sz*(across*.912+tangent*.39+normal*.12))
                a4=point(e+sz*(across*1.092+normal*.14))
                a5=point(e+sz*(across*.912-tangent*.39+normal*.12))
                face((centre,a1,a2),tone,True)
                face((a1,a5,a4,a2),tone,True)
                face((a2,a4,a3),tone,True)
            stem([p-sz*.03*normal,p+sz*.225*normal],sz*.20,sz*.124,amber,6)
            stats['flowers']+=1
        bedstart=len(v)
        # A bed of foliage sits within the trough lip. Two bands run
        # below each street planter to the supported edge of the floor.
        for x in centres:
            w=.592 if abs(x)>4 else side
            block(Vector((x,cy,height+.004)),2*w-.116,2*depth-.099,.012,green[5])
            if bank:
                for s in (-w*.638,w*.638):
                    block(Vector((x+s,44.418,5.149)),.056,.617,.056,steel)
                    block(Vector((x+s,44.741,5.020)),.056,.078,.235,steel)
            stats['troughs']+=1
        lead=len(v)
        # The handrail is 1.06 m above the walkway. Its vertical rods
        # determine the openings for trailing stems.
        gaps=[]
        spans=[(-6.667,6.667)] if not bank else [(-6.68,-4.694),(-2.37,2.37),(4.694,6.68)]
        for left,right in spans:
            from math import ceil
            m=ceil((right-left)/1.55);n=m*max(2,ceil((right-left)/(m*.14)))
            posts=[left+(right-left)*j/m for j in range(m+1)]
            for j in range(n):
                x=left+(right-left)*(j+.5)/n
                if min(abs(x-a)for a in posts)>.065:gaps.append(x)
        for row,x in enumerate(centres):
            # Low sprays follow the long axis of the box. The richer
            # growth is close to the root, leaving gaps below the rail.
            width=.612 if abs(x)>4 else 1.
            for k in range(24 if width==1. else 18):
                z=height+.006
                p=Vector((x+(((k%12)-5.5)*.137+u(-.034,.034))*width,cy+(-.055 if k<12 else .037)+u(-.022,.022),z))
                angle=u(0,tau)
                h=u(.091,.229)*(.91+.19*sin(.54*k+.8*row))
                drift=(X*cos(angle)+Y*sin(angle))*.042
                branch=[p-Z*.0005]+[p+Z*(h*t+.022)+drift*t*t for t in (.295,.564,.791,1.)]
                stem(branch,.0036,.0018,green[rng.randrange(3)])
                for j in range(7):
                    a=angle+2.4*j
                    direction=cos(a)*X+sin(a)*Y+Z*(.24+j*.119)
                    length=u(.091,.179)*(1.19-.059*j)
                    blade(branch[1+j//2],direction,Z,length,length*u(.269,.409),
                          rng.choice(green if j>2 else [green[k]for k in (0,1,4,5)]))
                if k%2==0 or k in (1,15):
                    normal=(Z*u(.7,1.04)+out*u(-.2,1.43)+X*u(-.84,.84)).normalized()
                    t=branch[-1]+normal*u(.049,.084)+Z*.041
                    stem([branch[-1],t],.0023,.0018,green[0])
                    color=ivory if k in (2,8,20) else red
                    flower(t,normal,u(.041,.059),color)
                    if k%4==0:
                        bend=normal.orthogonal().normalized()
                        r=t+bend*.061-Z*.023
                        stem([branch[-1],r],.002,.0017,green[0])
                        flower(r,(normal+bend*.74).normalized(),u(.024,.042),berry if k%3 else ivory)
            candidates=[a for a in gaps if abs(a-x)<.804*width]
            assert len(candidates)>=(7 if width==1. else 4)
            selected=sorted(rng.sample(candidates,7 if width==1. else 4))
            for i,a in enumerate(selected):
                top=height+u(.115,.181)
                lip=(edge+.241 if not bank else cy-depth-.049)
                y=lip+out.y*u(.071,.105)
                t=u(.373,.864)
                if i==3:t=u(.885,.953)
                b=a+u(-.043,.043)
                start=Vector((a,cy+out.y*.057,height+.007))
                # Go over the rim, through one picket bay, then down.
                mid=(cy-depth+.029 if bank else edge)
                c=[start,Vector((a,(start.y+mid)*.5,top-.058)),Vector((a,mid,top))]
                q0,q1,q2=c[-1],Vector((a,y,top+.042)),Vector((b,y,top-.099))
                c.extend(q0*(1-t0)**2+2*t0*(1-t0)*q1+t0*t0*q2 for t0 in (.185,.36,.52,.716,.856,1.))
                dropping=len(c)-1
                n=round(t/.061)
                phase=u(0,tau)
                trail=len(v)
                for j in range(n):
                    f1=(j+1)/n
                    q=phase+f1*6.58
                    c.append(Vector((b+.058*sin(q)*f1,y+out.y*.041*sin(q*1.46)*f1,top-.099-f1*t)))
                assert c[-1].z>4.64
                stem(c,.0041,.0016,green[rng.choice((0,1,4))])
                stats['trails']+=1
                for j in (5,7):
                    sign=(-1 if j==5 else 1)*(1 if i%2 else -1)
                    blade(c[j],out*.63+X*sign-Z*(.83 if j==7 else .45),
                          Z+out*.43,.126,.043,green[(i+j)%6],True)
                low=len(v)
                for j,anchor in enumerate(c[dropping:]):
                    a1=(-1 if (i+j)%2 else 1)*u(.615,1.336)
                    axis=X*sin(a1)+out*cos(a1)-Z*u(.151,.841)
                    axis.z+=.35*sin(4.15*j)
                    norm=(Z*.643+out*.766-X*.34*sin(a1))
                    bend=anchor+axis.normalized()*.017
                    stem([anchor,bend],.0024,.0018,green[0],3)
                    length=u(.096,.159)*(1.15-.463*(j/n)**2)
                    blade(bend,axis,norm,length,length*u(.292,.396),rng.choice(green),True)
                behind=min(out.y*(p.y-edge) for p in v[low:])
                assert behind>.198
                stats['low_mm']=min(stats.get('low_mm',9000),int(min(p.z for p in v[trail:])*1000))
        assert all(p.z>4.48 for p in v[lead:])
        assert all((p.y>33.807 if not bank else p.y<44.072) for p in v[lead:] if p.z<5.59)
        assert len(v)==len(set(i for face0 in f for i in face0))
        assert len(f)==len(ids)==len(smooth)
        mesh.clear_geometry()
        mesh.from_pydata(v,[],f)
        for i,mat in enumerate(mats):
            if i>=len(mesh.materials):mesh.materials.append(mat)
            assert mesh.materials[i]==mat
        for p,t,g in zip(mesh.polygons,ids,smooth,strict=True):
            p.material_index=t
            p.use_smooth=g
        mesh.update()
        assert not mesh.validate(clean_customdata=False)
        assert min(p.area for p in mesh.polygons)>1e-12
        mesh['Gallery planting']=stats['troughs']
        mesh['Open well']=stats['trails']
        mesh['Plant vertices from']=lead
        mesh['Construction vertices']=bedstart
        audit[label]=[len(v),len(mesh.edges),len(f),len(mesh.loops),dict(stats)]
        print('Window boxes', label, audit[label],flush=True)
    return audit
