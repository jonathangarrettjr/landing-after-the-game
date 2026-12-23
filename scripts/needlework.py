"""Map a knit neckband and the seams in a ball cap onto the actual cloth.

Uses unoccupied loops in the original tailoring chart. The existing cap bill
and its crown still share exactly the same edge vertices. Separate material
slots let an artist change stitch depth without editing either mesh.
"""
import numpy as np
import bpy
from patina import Graph
from drape import Pattern,coordinates,unit
from math import tau

def cloth(source,name):
    label='Finish / '+name+' '+source.name.rsplit('• ',1)[-1]
    m=bpy.data.materials.get(label)
    if m:return m
    m=source.copy();m.name=label
    q=Graph(m);bs=q.bs
    uv=q.node('TexCoord',39,1179,'Stitch map').outputs['UV']
    xy=q.node('SeparateXYZ',251,1179,'Length and width')
    q.connect(uv,xy.inputs[0])
    X,Y=xy.outputs[:2]
    def stripe(v,rate,shift,x,y,tag):
        angle=q.op('MULTIPLY_ADD',v,tau*rate,x,y,tag,shift)
        wave=q.op('COSINE',angle,0.,x+186,y)
        return q.op('MULTIPLY_ADD',wave,.5,x+371,y,'',.5)
    def groove(v,offset,w,x,y,tag):
        d=q.op('SUBTRACT',v,offset,x,y,tag)
        a=q.op('ABSOLUTE',d,0,x+186,y)
        g=q.op('MULTIPLY_ADD',a,-1./w,x+371,y,'',1.)
        g.node.use_clamp=True
        return g
    # Gentle changes in shine along the weft, plus a few darker threads.
    case=name=='Rib'
    if case:
        knit=stripe(X,212.,.64,457,1829,'Raised ribs')
        a=groove(Y,.142,.041,457,1471,'Back stitch')
        b=groove(Y,.817,.041,457,1189,'Fold line')
        puncture=stripe(X,107.,0.,457,897,'Needle')
    elif name=='Visor':
        knit=stripe(X,136.,.0,457,1829,'Woven peak')
        # Six lines of curved lockstitch following the shape of the edge.
        a=stripe(Y,14.,-1.86,457,1471,'Reinforcing seams')
        clip=q.op('GREATER_THAN',Y,.55,457,1166,'Outside edge')
        a=q.op('POWER',a,4.0,1015,1471)
        a=q.op('MULTIPLY',a,clip,1204,1471)
        b=groove(Y,.978,.015,619,1172,'Binding')
        puncture=stripe(X,49.,2.,457,897,'Needle')
    else:
        knit=stripe(X,279.,0.,457,1829,'Woven cotton')
        # Six panels. Both lines follow the piping around the peak.
        main=stripe(X,6.,-tau*1.5,388,1488,'Six panel cap')
        a=groove(main,.963,.026,971,1412,'Topstitch')
        b=groove(Y,.063,.012,702,1169,'Lower seam')
        puncture=stripe(Y,47.,0.,457,897,'Needle')
    line=q.op('MAXIMUM',a,b,1542,1344,'Seams')
    light=q.op('MULTIPLY',line,puncture,1760,1172,'Individual stitches')
    raised=q.op('MULTIPLY_ADD',light,1.861 if case else 1.47,1962,1116,'Cotton',.0)
    trough=q.op('MULTIPLY_ADD',line,-.418,1760,1436,'Needle holes',.98)
    yarn=q.op('ADD',trough,raised,2184,1274,'Yarn')
    w=q.op('MULTIPLY_ADD',knit,.467 if case else .179,1572,1719,'Fine threads',.721 if case else .884)
    shade=q.op('MULTIPLY',yarn,w,2420,1542,'Stitch and warp')
    paint=bs.inputs['Base Color']
    orig=paint.links[0].from_socket if paint.is_linked else tuple(paint.default_value)
    # Use the actual local UVs to model weft instead of dragging a
    # world-space texture across moving shoulders and hats.
    extra=q.noise(uv,184. if case else 228.,646,607,'Yarn tension')
    amount=q.op('MULTIPLY_ADD',extra,.418,1141,613,'Fine lint',.779)
    both=q.op('MULTIPLY',shade,amount,2637,1238,'Dyed thread')
    q.connect(q.coat(orig,both,.942,2859,879,'Small shadows'),paint)
    q.bump(both,.00068 if case else .00055,.578,2870,382,'Raised stitching')
    bs.inputs['Roughness'].default_value=.595
    bs.inputs['Sheen Weight'].default_value=.142 if case else .087
    q.relocate(3134,778)
    return m

def slot_for(o,tag,m):
    source=o.data
    base=source.materials[m]
    material=cloth(base,tag)
    source.materials.append(material)
    return len(source.materials)-1

def chart(o):
    if not o.get('Skin reference') or o.get('Detail')!='Portrait':return 0
    if not o.get('Jersey no.') and not o.get('Cap V'):return 0
    m=o.data;g=Pattern(o)
    assert not o.get('Needlework')
    count=0
    uv=np.empty((len(m.loops),2),'f')
    m.uv_layers['Tailoring'].data.foreach_get('uv',uv.ravel())
    vertex=np.empty(len(uv),'i')
    m.loops.foreach_get('vertex_index',vertex)
    def unwrap(face_ids,points,group,cyclic):
        nonlocal count
        initial=m.polygons[int(face_ids[0])]
        slot=slot_for(o,group,initial.material_index)
        for ix in face_ids:
            face=m.polygons[int(ix)]
            assert face.loop_total==4
            j=slice(face.loop_start,face.loop_start+4)
            w=points[vertex[j]]
            if cyclic and np.ptp(w[:,0])>.8:w[w[:,0]<.25,0]+=1.
            uv[j]=w
            face.material_index=slot
        count+=1
    if g.numbered:
        n=g.n
        collar=g.extras[-6*n:].reshape(6,n)
        points=np.full((len(m.vertices),2),np.nan)
        points[collar,0]=np.arange(n)/n
        points[collar,1]=np.array([0.,.156,.838,1.,1.,1.76])[:,None]
        loops=np.empty(len(m.polygons),'i')
        m.polygons.foreach_get('loop_start',loops)
        ids=np.flatnonzero(np.isfinite(points[vertex[loops],0]))
        assert len(ids)==4*n,(o.name,len(ids),n)
        unwrap(ids,points,'Rib',True)
    if o.get('Cap V'):
        n=int(o['Crown sides'])
        assert n in (36,60)
        start=int(o['Cap start']);face=int(o['Cap base'])
        width=n//6*2
        h=13 if n==60 else 8
        levels=np.array([.0,.039,.31,.621,.852,.976,1.] if n==60 else [.0,.06,.615,.98,1.])
        assert n*h+(width+1)*2*(len(levels)-1)==o['Cap V']
        field=np.full((len(m.vertices),2),np.nan)
        panel=np.arange(start,start+n*h).reshape(h,n)
        field[panel,0]=np.arange(n)/n
        y=np.array([0.,.026,.042,.131,.303,.425,.519,.628,.739,.845,.921,.975,1.])
        field[panel,1]=(y if n==60 else y[[0,1,3,5,7,9,11,12]])[:,None]
        num=(h-1)*n-width
        unwrap(np.arange(face,face+num),field,'Gores',True)
        # The first row is on the crown itself. Retain both UVs on the seam.
        root=panel[1,n//4-width//2:n//4+width//2+1]
        other=np.arange(start+n*h,start+o['Cap V']).reshape(2,len(levels)-1,width+1)[1]
        rim=np.vstack([root,other])
        field[rim,0]=np.arange(width+1)/width
        field[rim,1]=levels[:,None]
        size=(len(levels)-1)*width
        top=face+num+2+size
        unwrap(np.arange(top,top+size),field,'Visor',False)
    assert np.isfinite(uv).all(),o.name
    m.uv_layers['Tailoring'].data.foreach_set('uv',uv.ravel())
    m.update()
    o['Needlework']=count
    return count
