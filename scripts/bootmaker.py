"""Seat metal studs and crossed laces on the upper in every keyed pose.
The shoe is rigid relative to its Foot bone. Work in mesh space before skinning.
Do this once when preparing the camera master, never at runtime.
"""
import bpy,numpy as np
def fasten_shoes(scene):
    boots=laces=tags=poses=0
    worst=0.
    def unit(v):return v/np.linalg.norm(v)
    def fit(x,band,d):
        nonlocal boots,laces,tags,worst
        n=20 if band else 12
        toe=n//4
        upper=x[4*n:9*n].reshape(5,n,3)
        # The next two arcs are along the tongue, from the cuff to the toe.
        # Let the ends follow corresponding vertices of each successive loop.
        if band:
            boots+=1
            shaft=x[180:236].reshape(4,14,3)
            hardware=x[264:306].reshape(3,14,3)
            mid=shaft.mean(1)
            vv=shaft[2]-mid[2]
            direction=hardware.mean((0,1))-mid[2]
            j=int((vv@direction).argmax())
            for t,points in zip((.42,.645,.87),hardware):
                here=(1-t)*shaft[3,j]+t*shaft[2,j]
                old=points.mean(0)
                worst=max(worst,float(np.linalg.norm(here-old)))
                points[:]+=here-old
            if len(x)==306:return 264
            assert len(x)==338,len(x)
            i=306
        else:
            # 108 vertices of sole and upper, then an optional stripe and heel tab.
            i=len(x)-36
            assert i in (108,112,156,160),len(x)
            if i in (112,160):
                heel=x[i-4:i]
                # Keep the heel flash on the back of the heel.
                anchor=upper[1,3*toe]
                heel[:]+=anchor-heel.mean(0)
            # Lay the contrasting side inset on two successive rings.
            f=0 if d>0 else 2*toe
            front=f+d
            center=upper[1].mean(0)
            for k,(a,b,u,r) in enumerate([(0,1,.96,f),(1,2,.81,f),(1,2,.58,front),(1,2,.36,f)]):
                v=upper[a,r]*(1-u)+upper[b,r]*u
                x[-4+k]=v+.00076*unit(v-center)
            tags+=1
        ties=x[i:i+32].reshape(4,2,4,3)
        for k,pair in enumerate(ties):
            side=1 if k%2 else -1
            j=4-k//2
            t=.46
            row=upper[j]*(1-t)+upper[j-1]*t
            # Two charcoal or white cord lengths meet over the shoe's instep.
            start=row[toe+side]
            end=.23*upper[j,toe]+.77*upper[j-1,toe]
            along=unit(end-start)
            up=unit(row[toe]-row.mean(0))
            breadth=unit(np.cross(up,along))
            normal=np.cross(along,breadth)
            radius=float(np.linalg.norm(pair[0,0]-pair[0,2]))*.5
            ring=np.array([breadth,normal,-breadth,-normal])*radius
            pair[0]=ring+start
            pair[1]=ring+end
        laces+=1
        return 264 if band else 108
    for ob in scene.objects:
        if ob.get('Detail') not in ('Concert','Portrait'):continue
        if ob.get('Footwear'):continue
        band=ob.get('Detail')=='Concert'
        m=ob.data
        idx={ob.vertex_groups['Select | Shoe.'+suffix].index:d for suffix,d in (('L',-1),('R',1))}
        data={-1:[],1:[]}
        for v in m.vertices:
            for group in v.groups:
                if group.group in idx:data[idx[group.group]].append(v.index)
        coords=np.empty((len(m.vertices),3),'f')
        for d,ids in data.items():assert ids==list(range(ids[0],ids[-1]+1)),ob.name
        for k,key in enumerate(m.shape_keys.key_blocks):
            key.data.foreach_get('co',coords.ravel())
            for d,ids in data.items():
                x=coords[ids[0]:ids[-1]+1]
                fit(x,band,d)
            key.data.foreach_set('co',coords.ravel())
            if k==0:m.vertices.foreach_set('co',coords.ravel())
            poses+=1
        m.update()
        if band:ob['Boot fastenings']='Three brass studs set into each leather upper'
    assert boots>=10
    print('LEATHER',boots,'boot poses,',laces,'pairs of chevrons,',tags,'side inlays.',poses,'keys. Largest shift',round(worst*1000,1),'mm.',flush=True)
fasten_shoes(bpy.context.scene)
