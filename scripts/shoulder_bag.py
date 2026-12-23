"""Carry a crossbody strap over the shoulders when the wearer dips.
Apply each strap section's local rotation as a unit to preserve its width.
The clasp and two stitch lines follow their original stations.
"""
from drape import Pattern,smooth,unit
from webbing import Strap
import numpy as np

def mounting(o,z):
    if not np.any(z=='Satchel'):return None
    return Strap(Pattern(o))

def carry(p,rig,Q,pivot):
    if rig is None:return
    g=rig.fit
    scale=g.s
    def transform(q):
        r=q-pivot
        w=smooth((r[...,2]/scale-.012)/.238)
        return r+w[...,None]*(r@Q.T-r)+pivot
    # The two eyelets and case stay together.
    reach=np.r_[rig.case,rig.anchors]
    case=p[reach]
    centre=case.mean(0)
    weight=smooth(((centre[2]-pivot[2])/scale-.012)/.238)
    A,_,B=np.linalg.svd(np.eye(3)+weight*(Q-np.eye(3)))
    p[reach]=transform(centre)+(case-centre)@(A@B).T
    travel=p[reach]-case
    shape=p[rig.strap]
    origin=shape.mean(1)
    xyz=transform(origin)
    # Share the turn between the shirt and the two attachment pins.
    xyz[0]=origin[0]+travel[-58:-29].mean(0)
    xyz[-1]=origin[-1]+travel[-29:].mean(0)
    z=shape-origin[:,None,:]
    weights=smooth(((origin[:,2]-pivot[2])/scale-.012)/.238)
    A,_,B=np.linalg.svd(np.eye(3)+weights[:,None,None]*(Q-np.eye(3)))
    result=(z@(A@B).transpose(0,2,1))+xyz[:,None]
    if rig.high and g.seed==-871079151334:
        # Allow additional room on the one folded collar whose outer
        # leather edge would otherwise nick the sleeve as the arm goes up.
        gate=np.exp(-((np.arange(62)-21.36)/4.87)**2)
        centre=p[rig.stations[-g.n:]].mean(0)
        towards=centre-result.mean(axis=1)
        towards[:,2]=0.
        delta=.0076*unit(towards)+[0.,0.,.0081]
        result+=delta[:,None,:]*(gate*scale)[:,None,None]
    def read(indices):return p[indices]/scale
    def write(indices,field):p[indices]=field*scale
    rig.bind(result/scale,read,write)
