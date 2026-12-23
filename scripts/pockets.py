"""Lay the hip pocket on the upper denim panel.

The rise is a half loop at the belt but the leg is a full loop below it.
Each course gets its own rear-pocket coordinates so that the chevron stays
on one side of the fly. No separate decal, more geometry or external image.
"""
import numpy as np
def place(o):
    me=o.data
    if not o.get('Bottom cut') or me.uv_layers.active is None:return False
    mats=[i for i,m in enumerate(me.materials) if m.name.startswith('Twill • ')]
    if not mats:return False
    which=np.empty(len(me.polygons),'i')
    count=np.empty(len(me.polygons),'i')
    me.polygons.foreach_get('material_index',which)
    me.polygons.foreach_get('loop_total',count)
    use=np.repeat(np.isin(which,mats),count)
    if not use.any():return False
    layer=me.uv_layers.active.data
    uv=np.empty((len(layer),2),'f')
    layer.foreach_get('uv',uv.ravel())
    dye=np.column_stack((uv[use,0],1.-uv[use,1])).astype(float)*2.
    tile=np.floor(dye)
    u,v=((dye-tile-.001)/.998).T
    assert np.all((u>-.0001)&(u<1.0001)) and np.all((v>-.0001)&(v<1.0001))
    short=o.get('Bottom cut')=='shorts'
    levels=[0.,.118,.151,.188,.235] if not short else [0.,.232,.297,.363,.447]
    # Remap the rear half of both panels, retaining the front section and
    # the position of the outer and inner seams. Waist, rise, seat and leg.
    knots=np.linspace(0.,.50,11)
    values=[
        [0.,.062,.130,.215,.319,.443,.454,.466,.477,.488,.5],
        [0.,.062,.130,.215,.319,.443,.454,.466,.477,.488,.5],
        [0.,.055,.113,.184,.276,.367,.403,.429,.457,.479,.5],
        [0.,.05,.101,.158,.216,.274,.321,.365,.409,.454,.5],
        knots]
    data=np.vstack([np.interp(u,knots,row) for row in values])
    j=np.clip(np.searchsorted(levels,v,side='right')-1,0,len(levels)-2)
    f=np.interp(v,levels,np.arange(len(levels)))-j
    b=np.arange(len(j))
    final=data[j,b]*(1.-f)+data[j+1,b]*f
    x=uv[use,0].copy()
    # The upper-half front bypasses the remap. Keep all tile margins.
    active=(u>1.e-5)&(u<.5-1.e-5)&(v<levels[-1])
    x[active]=(tile[active,0]+.001+.998*final[active])*.5
    if np.array_equal(x,uv[use,0]):return False
    uv[use,0]=x
    layer.foreach_set('uv',uv.ravel())
    me.update()
    o['Hip pocket']='Across the rise'
    return True
