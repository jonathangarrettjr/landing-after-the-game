"""Fit the hem and lower lining to moving legs, retaining the keyed waist.
Do this once at binding time. No cloth modifier or cache required at playback.
"""
import bpy, numpy as np, math
def hemline(scene):
    # Fit in each skirt's section plane. The secondary waist on a rigged
    # figure is stored in rest space, where it is pinned to the hips.
    def ids(ob,name):
        group=ob.vertex_groups['Select | '+name].index
        return np.array([v.index for v in ob.data.vertices if any(g.group==group for g in v.groups)])
    def section(legs,plane):
        # Legs are built in loops. Include the actual crossings of the triangle edges.
        a,b=legs[:,0,:],legs[:,1,:]
        use=(a[:,2]-plane)*(b[:,2]-plane)<=0
        use&=abs(a[:,2]-b[:,2])>1.e-7
        a=a[use];b=b[use]
        return a+(b-a)*((plane-a[:,2])/(b[:,2]-a[:,2]))[:,None]
    edits=0;maximum=[];fitted=0
    for o in scene.objects:
        if o.type!='MESH' or o.get('Performance seed') is None:continue
        m=o.data
        n=16 if o.get('Detail')=='Portrait' else 10
        if o.get('Detail')=='Concert':continue
        group=o.vertex_groups['Select | Waist'].index
        count=next((j for j in range(128) if not any(k.group==group for k in m.vertices[j].groups)),128)
        if count not in (50,112):continue
        assert count==(112 if n==16 else 50)
        legs=np.r_[ids(o,'Leg.L'),ids(o,'Leg.R')]
        idx=np.empty((len(m.edges),2),'i');m.edges.foreach_get('vertices',idx.ravel())
        use=np.zeros(len(m.vertices),bool);use[legs]=True
        edges=idx[use[idx].all(1)]
        theta=(np.arange(n)+.5)*2*math.pi/n
        normals=np.array((np.cos(theta),np.sin(theta)))/math.cos(math.pi/n)
        coords=np.empty((len(m.vertices),3),'f')
        samples=[]
        for key in m.shape_keys.key_blocks:
            key.data.foreach_get('co',coords.ravel())
            loops=coords[:count].copy().reshape((-1,n,3))
            c=loops.mean(1)
            ax=loops[0,0,:2]-c[0,:2]
            ax/=np.linalg.norm(ax)
            proj=np.array([ax,[-ax[1],ax[0]]]).T
            local=(loops[:,:,:2]-c[:,None,:2])@proj
            r=np.sqrt(np.mean(local**2,axis=1)*2.)
            points=coords[edges]
            pelvis=coords[legs]
            shift=np.zeros((len(c),2))
            # A light A-line drape follows a bent knee and returns to the waist.
            for j,k in enumerate([0,1,2]):
                # Sample both legs below the truncated upper surfaces. The very
                # top of the thighs can have only one side above a section,
                # which would push a whole ring sideways mid-cycle.
                ring=section(points,min(c[k,2],c[2,2]-.079))
                if not len(ring):ring=pelvis[pelvis[:,2]>pelvis[:,2].max()-.057]
                row=(ring[:,:2]-c[k,:2])@proj
                mid=(row.max(axis=0)+row.min(axis=0))*.5
                shift[k]=mid*([.91,.91,.648][j])
            shift[0]=shift[1]=.5*(shift[0]+shift[1])
            if n==16:
                shift[5]=shift[1];shift[6]=shift[1]+.06*(shift[2]-shift[1])
            # Test a stack of slices through both thighs against all the
            # flat planes of the polygon, including at the return of the hem.
            table=np.r_[c[0,2],np.linspace(c[1,2],c[2,2],7),np.linspace(c[2,2],c[3,2],6)[1:]]
            worst=0.;prior=0.
            for z in table:
                ring=section(points,z)
                if not len(ring):continue
                j=min(2,max(0,int(np.searchsorted(c[:4,2],z)-1)))
                k=j+1
                v=(z-c[j,2])/(c[k,2]-c[j,2])
                interpolate=lambda x:x[j]*(1-v)+x[k]*v
                delta=(ring[:,:2]-interpolate(c)[:2])@proj
                radii=interpolate(r)
                prior=max(prior,((delta/radii)@normals).max())
                worst=max(worst,(((delta-interpolate(shift))/radii)@normals).max())
            samples.append((key,loops,shift@proj.T,prior,worst))
        correction=max(t[3] for t in samples)
        fitted+=1
        if correction<.977:continue
        enlargement=max(1.,max(t[-1] for t in samples)+.032)
        assert enlargement<1.34,(o.name,enlargement)
        for j,(key,loops,shift,old,score) in enumerate(samples):
            center=loops[:,:,:2].mean(axis=1)
            for k in ([0,1,2,5,6] if n==16 else [0,1,2]):
                points=loops[k,:,:2]
                points[:]+=shift[k]+(points-center[k])*(enlargement-1.)
            for v,co in enumerate(loops.reshape((-1,3))):
                key.data[v].co=co
                if not j:m.vertices[v].co=co
        m.update()
        maximum.append([round(float(correction),3),o.name,round(float(enlargement),3)])
        o['Skirt drape']='Knee and hip sections fitted per pose'
        edits+=1
    print('HEMS',fitted,'checked',edits,'adjusted',sorted(maximum,reverse=True)[:6],flush=True)
hemline(bpy.context.scene)
