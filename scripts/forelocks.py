"""Sweep the two long front sections back into the main fall. Tuck in
the tips, blending some longer lengths through the lower edge."""
import numpy as np
from crown_grain import styles,panels
from sidefit import regions
from drape import Pattern,smooth,unit,coordinates
from headroom import local

SUBJECTS={12,87,119,122,124,130,147,183,187,189,194,200,205,217,218,
          219,229,251,267,290,363,379,382,423,424,441,490,495,506,514,
          515,535,563,568,570,583,590,591,597,608,609,623,625,628,667,
          670,845,847,848,857,871,883,903,926,927,937,938,943,948,949,
          970,987,1006,1008,1018,1019,1021,1023,1034,1035,1076,1079,1097,1108,1111}

def style(p,cut,shell,locks):
    c,a=local(p,cut)
    def get(i):return (p[i]-c)@a.T*(1000./cut.s)
    def put(i,v):p[i]=c+v@a*(.001*cut.s)
    m=shell.shape[1]//2
    w=len(locks)
    line=get(shell[:,:m])
    edge=get(shell[:,m:][:,::-1])
    ang=6.283*(cut.seed%713)/713.
    # Continue the part through the back of the crown. Take the shape from
    # each actor's own scalp cage so this also works for tilted heads.
    if not cut.object['Ball cap']:
        dome=get(np.flatnonzero(cut.z=='Hair')[:288].reshape(8,36))
        u=np.linspace(-np.pi-.232,.232,m)[None,:]
        j=(u*36./(2*np.pi))%36.
        k=j.astype(int)
        rib=dome[:,k[0]%36]*(1.-(j-k))[:,:,None]+dome[:,(k[0]+1)%36]*(j-k)[:,:,None]
        axis=dome[3].mean(0)
        # The back part of the scalp starts close to the nape. Keep the
        # forward strips a little lower around the temple.
        v=np.array([.693,.542,.419,.288])[:,None]+.024*np.cos(6.7*u+ang)-.038*np.cos(u)**2
        ix=np.interp(v,[0,.053,.17,.31,.51,.689,.87,.996],np.arange(8))
        left=ix.astype(int)
        f=(ix-left)[...,None]
        rows=np.arange(m)[None,:]
        ref=rib[left,rows]*(1.-f)+f*rib[left+1,rows]
        out=unit((ref-axis)*[1.,1.,.287])
        wav=2.07*np.sin(u*16.3+ang+v*4.9)+1.12*np.cos(u*7.1+ang)
        layer=np.array([-3.16,.327,3.66,6.01])[:,None]+.68*wav
        outer=ref+out*layer[...,None]
        inner=ref+out*(layer-np.array([5.17,10.49,18.51,22.09])[:,None])[...,None]
        mix=np.array([1.,.947,.757,.325])[:,None,None]
        line[:-5:-1]+=mix*(outer-line[:-5:-1])
        edge[:-5:-1]+=mix*(inner-edge[:-5:-1])
    # Ease the cut into a shallow, curved line where it brushes the shirt.
    # Steer the longest locks away from the raised sleeves during the cheer.
    end=np.arange(len(line))[:,None,None]
    fall=1.-smooth(end/3.7)
    mid=.5*(line+edge)
    ave=.46*mid+.27*np.concatenate([mid[:,:1],mid[:,:-1]],axis=1)+.27*np.concatenate([mid[:,1:],mid[:,-1:]],axis=1)
    x=np.linspace(-1.,1.,m)
    turn=fall*(ave-mid)
    turn[:,:,2]+=fall[:,:,0]*(3.3+5.92*x[None,:]**4+1.82*np.sin(11.46*x[None,:]+ang))
    if int(cut.object.name.split()[1])==218:
        turn+=((1.-smooth(end/6.4))*np.array([0.,-11.,7.]))
    # Let the longer points curl over the back of a raised hood.
    if cut.hood:
        drop=1.-smooth(end/4.316)
        turn[:,:,2]-=drop[:,:,0]*(17.3+3.75*np.cos(9.84*x+ang)-9.72*x**2)
        turn[:,:,1]-=drop[:,:,0]*(5.4+2.83*np.cos(10.43*x+ang))
        turn[:,:,0]-=drop[:,:,0]*(9.23*x-5.93*np.sin(7.75*x+ang))
    line+=turn
    edge+=turn
    put(shell[:,:m],line)
    put(shell[:,m:][:,::-1],edge)
    # Keep a little asymmetry at the two sides. Outward-facing normals
    # come from the animated cut, following both head and shoulders.
    for k in [0,w-1]:
        ids=locks[k]
        if len(ids)==len(shell):continue
        idx=0 if not k else m-1
        guide=line[:,idx]
        inner=edge[:,idx]
        face=unit(.5*(guide+inner-line[:,1 if idx==0 else m-2]-edge[:,1 if idx==0 else m-2]))
        side=unit(guide-inner)
        v=np.linspace(0.,1.,len(ids))
        t=1.+(.121+.049*np.sin(ang+1.17*k)-1.)*v
        r=(len(shell)-1)*t
        h=np.minimum(np.floor(r).astype(int),len(shell)-2)
        def profile(base):
            return base[h]+(r-h)[:,None]*(base[h+1]-base[h])
        d=profile(face)
        e=profile(side)
        raw=get(ids[::-1])
        rad=raw-raw.mean(1,keepdims=True)
        curl=np.sin(ang+k+v*7.6)
        section=profile(.71*guide+.29*inner)
        path=section+d*((2.+3.81*curl+4.38*v)*smooth(v/.278))[:,None]+e*((2.74+3.51*np.sin(7.8*v+ang)) * smooth(v/.236))[:,None]
        blend=smooth(v/.366)
        taper=raw.mean(1)+blend[:,None]*(path-raw.mean(1))
        if not k and int(cut.object.name.split()[1])==218:
            taper+=np.exp(-((v-.536)/.242)**2)[:,None]*[14.8,-6.7,1.2]
        put(ids[::-1],taper[:,None]+rad*(1.+.31*blend[:,None,None]))
    active=np.array([g for g in locks if len(g)==len(shell)])
    n=len(active)
    ratio=np.arange(w) if n==w else np.arange(1,w-1)
    # End on the outer layer, varying length through the body of the cut.
    u=ratio/(w-1)*(m-1)
    j=np.minimum(m-2,u.astype(int))
    b=(u-j)[:,None]
    toe=line[0,j]+b*(line[0,j+1]-line[0,j])
    heel=edge[0,j]+b*(edge[0,j+1]-edge[0,j])
    back=unit(toe-heel)
    t=np.linspace(0.,1.,len(shell))[None,:,None]
    q=get(active)
    center=q.mean(2)
    wiggle=np.sin(2.46*ratio+ang)
    seek=toe+back*(1.311*wiggle-.85)[:,None]
    seek[:,2]+=2.45*wiggle+2.13*np.sin(5.19*ratio+ang)+4.3*np.abs(2.*u/(m-1)-1.)**7
    shift=seek-center[:,0]
    drift=shift[:,None]*(1.-smooth(t/.372))
    # Let the strands sink into the upper layers gradually over the crown.
    hair=center+drift
    if int(cut.object.name.split()[1])==218:
        hair+=(smooth(t/.372)*(1.-smooth(t/.54)))*[0.,-11.,7.]
    curve=(line[:,j]*(1.-b)+line[:,j+1]*b).transpose(1,0,2)
    toward=(edge[:,j]*(1.-b)+edge[:,j+1]*b).transpose(1,0,2)
    spread=unit(curve-toward)
    raised=curve+spread*(-.37+2.17*np.cos(ratio[:,None]*7.13+ang+3.96*t[:,:,0])-2.45*t[:,:,0])[:,:,None]
    hair+=smooth((t-.571)/.36)*(raised-hair)
    put(active,(q-center[:,:,None])*(1.-.54*smooth((t-.624)/.36))[:,:,None]+hair[:,:,None])

def finish(scene,whole=True):
    count=0
    for o in scene.objects:
        if not o.name.startswith("Fan ") or o.get("Detail")!='Portrait' or o.get('Rig') or o.get('Hair') not in styles:continue
        if o.get('Swept forelocks'):continue
        ids=np.flatnonzero(regions(o)=='Hair')
        trunk,locks=panels(o,ids)
        assert int(o.name.split()[1]) in SUBJECTS
        cut=Pattern(o)
        for b in [o.data.vertices]+[k.data for k in o.data.shape_keys.key_blocks]:
            p=coordinates(b)
            style(p,cut,trunk,locks)
            b.foreach_set('co',p.ravel())
        o.data.update()
        o['Swept forelocks']='Layered and turned behind the ear'
        count+=1
    if whole:assert count==len(SUBJECTS),count
    print('Tapered ends',count,flush=True)
