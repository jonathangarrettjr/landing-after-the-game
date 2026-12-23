"""Turn down the sewn edges on portrait jerseys. Fit the four courses
to the base knit and keep the short return inside the neck."""
import numpy as np
from drape import Pattern,coordinates,unit

def rim(o):
    if not o.get("Skin reference") or not o.get('Jersey no.') or o.get("Detail")!="Portrait":return False
    pat=Pattern(o)
    n=pat.n
    collar=pat.extras[-6*n:].reshape((6,n))
    upper=pat.torso[-2*n:].reshape(2,n)
    m=o.data
    for block in [m.vertices]+[k.data for k in m.shape_keys.key_blocks]:
        p=coordinates(block)
        a,b=p[upper].astype(float)
        face=p[collar[:4]]
        f=np.array([.116,.255,.852,.994])[:,None,None]
        base=a+(b-a)*f
        if np.linalg.norm(face-base,axis=2).max()>.009:
            raise RuntimeError((o.name,'collar mismatch'))
        # Flatten the row sewn down to the chest. Leave a softly rolled
        # doubled inside edge and a few fractions of a millimetre of tension.
        offset=face-base
        wave=np.sin(np.arange(n)*(np.pi*14/n)+pat.phase)
        amount=np.array([.116,.57,.786,.661])[:,None]
        height=amount+wave[None,:]*np.array([.009,.089,.072,.039])[:,None]
        fitted=base+offset*height[:,:,None]
        p[collar[:4]]=fitted
        p[collar[4]]=fitted[-1]
        block.foreach_set('co',p.ravel())
    m.update()
    o['Rib band']='Turned down onto yoke'
    return True
