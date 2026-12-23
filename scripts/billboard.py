"""Project the sign faces through the actual moving camera and measure line separation."""
import bpy,numpy as np,json,math
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
view=json.loads((root/'work'/'camera-path.json').read_text())
signs={'sushi':[],'koja':[],'strip':[],'american':[],'grill':[],'roof':[],'west':[],'east':[]}
s=bpy.context.scene
bpy.context.view_layer.update()
for o in s.objects:
    if o.type!='FONT' or 'Ink height' not in o:continue
    xyz=np.array([o.matrix_world@Vector(p) for p in o.bound_box])
    x,y,z=xyz.mean(axis=0)
    if y>0:lab='roof'
    elif o.data.body=='AMERICAN':lab='american'
    elif o.data.body=='GRILL':lab='grill'
    elif 'KOREAN' in o.data.body:lab='strip'
    elif 36<x<45 and z>11 and o.data.materials[0].name=='Koja • faded white face':
        lab='sushi' if z>12 else 'koja'
    else:continue
    signs[lab].extend(xyz)
signs['east']=signs['sushi']+signs['koja']+signs['strip']
signs['west']=signs['american']+signs['grill']
signs['bridge']=[(163.16+x*math.cos(.1367)-y*math.sin(.1367),-141.05+y*math.cos(.1367)+x*math.sin(.1367),z)
    for x in [-9.23,9.23] for y in (105,140) for z in (10.6,23.44)]
signs['tower']=[(163.16+x*math.cos(.1367)-y*math.sin(.1367),-141.05+y*math.cos(.1367)+x*math.sin(.1367),z)
    for x in [-10.6,10.6] for y in (51.,61.) for z in (.1,62.)]
print('Extents',[(k,len(v)) for k,v in signs.items()])
def project(row):
    f,cut,*p=row
    P,T,L=np.array(p[:3]),np.array(p[3:6]),p[6]
    D=T-P;D/=np.linalg.norm(D)
    R=np.cross(D,np.array([0.,0.,1.]));R/=np.linalg.norm(R)
    U=np.cross(R,D)
    def bb(pts):
        xyz=(np.array(pts)-P)@np.stack((R,-U,D)).T
        px=np.array([1920,1080])+xyz[:,:2]/xyz[:,2:]*L*3840/36
        return np.around(np.r_[px.min(0),px.max(0)],2).tolist()
    return {k:bb(v) for k,v in signs.items()}
boxes={int(row[0]):project(row) for row in view if row[1]==1}
for upper,lower in [('american','grill'),('sushi','koja'),('koja','strip')]:
    # For the arch on the east sign, test horizontal intervals as well as vertical gaps.
    print(upper,lower,'projected envelope gap in pixels',min((round(b[lower][1]-b[upper][3],2),f) for f,b in boxes.items()))
print('Frame 82',boxes[82],flush=True)
(root/'work'/'letterbox.json').write_text(json.dumps(boxes),encoding='utf8')
