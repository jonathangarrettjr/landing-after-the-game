"""Bias folds on near garments, with the original transfer print intact.
The second chart follows the warp and the side seam. Away from the
garments its neutral corner does not tint the shared cloth materials.
"""
from pathlib import Path
import bpy,json
import numpy as np
from drape import Pattern,coordinates,smooth
from patina import Graph
local=Path(__file__).resolve().parents[1]/'assets/cloth'
CHART='Seam tension'
spec=json.loads((local/'index.json').read_text(encoding='utf8'))

def thread():
    path=local/'Sewn.png'
    img=next((i for i in bpy.data.images if i.source=='FILE' and Path(i.filepath).name==path.name),None)
    if img is None:
        img=bpy.data.images.load(str(path),check_existing=False)
        img.colorspace_settings.name='Non-Color'
        img.pack()
        img.filepath_raw='//'+'./'*165+path.name
        img.filepath_raw='//../assets/cloth/'+path.name
        for packed in img.packed_files:
            packed.filepath='//'+'./'*165+path.name
            packed.filepath=img.filepath
    assert img.packed_file
    return img

def shade(m):
    if m.get(CHART):return
    q=Graph(m)
    cloth=m.name.startswith('Stadium ')
    x,y=(184,272) if cloth else (591,486)
    seam=q.node('UVMap',x-985,y-1014,'Bias and roll')
    seam.uv_map=CHART
    h=q.node('TexImage',x-771,y-927,'Seam tension')
    h.image=thread()
    q.connect(seam.outputs['UV'],h.inputs['Vector'])
    h.extension='EXTEND'
    # The packed monochrome field uses the same greys in all channels.
    f=h.outputs['Color']
    tint=q.op('MULTIPLY_ADD',f,1.043,x-421,y-725,'Gathered knit',1.-1.043*128./255.)
    dst=q.bs.inputs['Base Color']
    paint=dst.links[0].from_socket if dst.is_linked else tuple(dst.default_value)
    color=q.coat(paint,tint,1.,x+46,y,'Crests and recesses')
    q.connect(color,dst)
    q.bump(f,.00851,.697,x+56,y-356,'Fabric under tension')
    q.relocate(x+298,y)
    m[CHART]='Waist and shoulder'

def press(o):
    if o.get('Detail')!='Portrait' or not o.get('Top design'):return False
    me=o.data
    if not me.uv_layers.get('Tailoring'):return False
    pat=Pattern(o)
    layer=me.uv_layers.active_index
    assert CHART not in me.uv_layers
    n=len(me.polygons)
    slots=np.empty(n,'i');me.polygons.foreach_get('material_index',slots)
    sizes=np.empty(n,'i');me.polygons.foreach_get('loop_total',sizes)
    starts=np.empty(n,'i');me.polygons.foreach_get('loop_start',starts)
    who=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',who)
    old=np.empty((len(who),2),'f')
    me.uv_layers['Tailoring'].data.foreach_get('uv',old.ravel())
    uv=np.zeros_like(old)
    cloth=[i for i,m in enumerate(me.materials) if m.name.startswith('Stadium ')]
    ids=np.flatnonzero((sizes==4)&np.isin(slots,cloth))
    if not len(ids):return False
    used=set(slots[ids].tolist())
    loops=(starts[ids,None]+np.arange(4)).ravel()
    cell=int(o['Top design'].split('/')[-1])
    nx,ny=spec['columns'],spec['rows']
    u=(old[loops,0]*nx-cell%nx-.002)/.996
    v=(1.-old[loops,1])*ny-cell//nx
    assert u.min()>-.001 and u.max()<1.001,(o.name,'grain',u.min(),u.max())
    # Vary tension on the bias, preserving width and collar. Keep the UV
    # split continuous when the cloth passes the origin of the texture.
    phase=pat.phase
    t=u*6.283185307
    slack=np.sin(np.pi*np.clip(v,0,1))
    v+=slack*(.029*np.sin(2.*t+phase)+.022*np.cos(t+2.1*phase+v*6.1))
    u+=slack*np.sin(t*.5)**2*(.021*np.cos(2.*t+7.845*v+phase))
    if pat.seed%2==0:u=1.-u
    uv[loops,0]=(6.5+1267.*u)/1280.
    uv[loops,1]=1.-(6.5+755.*np.clip(v,0.,1.))/1088.
    pts=coordinates(me.vertices)
    for di,arm in enumerate(pat.sleeves):
        # The first line shares the armhole. From there to the turned
        # edge, distance is measured on the tapered sleeve.
        if len(arm)<4:continue
        start=arm[0,0];end=arm[-1,-1]
        nr,na=arm.shape
        faces=np.flatnonzero((sizes==4)&(who[starts]>=start)&(who[starts]<=end))
        ll=starts[faces,None]+np.arange(4)
        ok=((who[ll]>=start)&(who[ll]<=end)).all(axis=1)
        used.update(slots[faces[ok]].tolist())
        ll=ll[ok]
        if not len(ll):continue
        block=pts[arm]
        dy=np.mean(np.linalg.norm(block[:-1]-block[1:],axis=2),axis=1)
        r=np.r_[0.,np.cumsum(dy)]
        r/=r[-1]
        j,angle=np.divmod(who[ll]-start,na)
        angle[(np.ptp(angle,axis=1)>na-2)[:,None]&(angle==0)]=na
        u=angle/na
        v=r[j]
        u+=.0096*np.sin(5.*v+phase)*np.sin(u*np.pi)
        v+=.018*np.sin(u*12.566+phase*.621)*np.sin(np.pi*v)
        pos=(di+int(pat.seed%2))%2
        uv[ll,0]=(pos*640+6.5+627.*u)/1280.
        uv[ll,1]=1.-(774.5+307.*v)/1088.
    assert np.isfinite(uv).all()
    chart=me.uv_layers.new(name=CHART,do_init=False)
    chart.data.foreach_set('uv',uv.ravel())
    me.uv_layers.active_index=layer
    me.uv_layers[layer].active_render=True
    for i in sorted(used):shade(me.materials[i])
    o['Panel tension']=len(used)
    me.update()
    return True
