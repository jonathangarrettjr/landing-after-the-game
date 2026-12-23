"""Original radial iris pigments. No image libraries or external photographs."""
import numpy as np,cv2
from pathlib import Path
folder=Path(__file__).resolve().parents[1]/'assets'/'portraits'
def pigment(i):
    rng=np.random.default_rng(i+99)
    x,y=np.meshgrid(np.linspace(-1,1,512),np.linspace(1,-1,512))
    angle=np.arctan2(y,x)
    r=np.sqrt(x*x+y*y)
    def fibre(n,k,phi):
        u=rng.normal(0.,1.,n)
        a=(angle+phi+.027*np.sin(k*r+1.912*angle))*n/(2*np.pi)
        j=np.floor(a).astype(int)
        return u[j%n]*(1.-a%1)+u[(j+1)%n]*(a%1)
    ring=(np.sin(42*r+1.4*np.sin(33*angle))*.1+np.cos(8*r+.39*np.sin(22*angle))*.13)
    coarse=fibre(128,3.683,.41)
    fine=fibre(291,6.18,-.76)
    light=np.clip(.88+ring+.173*coarse+.182*fine+.091*fibre(654,5.41,1.12),.291,1.62)
    light*=.94-.23*y
    light*=1.-.763*np.clip((r-.811)*11,0,1)
    light*=.616+.389*np.clip((r-.403)*13,0,1)
    light+= .152*np.exp(-((r-.59+.026*coarse)/.064)**2)
    pigment=((86,62,44),(74,80,65),(68,85,98),(56,38,30))[i]
    warm=np.exp(-((r-.521)/.132)**2)
    vals=light[:,:,None]*np.array(pigment)[None,None,:]+np.array([21.,11.,2.])*warm[:,:,None]
    vals+=rng.normal(0,5,(512,512,1))
    return np.uint8(np.clip(vals,3,237))[:,:,::-1]
for i in range(4):cv2.imwrite(str(folder/('Iris%d.png'%i)),pigment(i))
