"""Preserve volume where the singer's hand bends toward the microphone.
Leave finger articulation, grip and the buttons at the cuff undisturbed.
"""
from pathlib import Path
import numpy as np
from suede import tag
from drape import smooth

def fit(s):
    o=s.objects['Live • Vocal']
    if o.get('Wrist contour'):return
    me=o.data
    ids=np.flatnonzero(tag(me)<-.5)
    with np.load(Path(__file__).resolve().parents[1]/'assets/portraits/knuckles.npz') as K:
        root=K['frest']*1000.
    assert len(ids)==len(root)
    def group(name,weight):
        g=o.vertex_groups.new(name=name)
        amount=np.rint(255.*weight).astype(int)
        for v in np.unique(amount):
            if v:g.add(ids[amount==v].tolist(),float(v)/255.,'REPLACE')
        return g.name
    x,y,z=root.T
    lift=smooth((z+49.)/25.)*(1.-smooth((z-3.)/29.))
    # The little-finger side folds in when the microphone comes up.
    # Limit the added volume there to leave space inside that crease.
    inner=smooth((x-.483*y+23.26)/26.)
    lift*=.015+.985*inner
    even=smooth((z+46.)/36.)*(1.-smooth((z-1.)/34.))
    m=o.modifiers
    smooth_name=group('Detail | Radius and ulna',even)
    weight=group('Detail | Carpal arch',lift)
    base=m.find('Finish / playing hands')
    assert base>0
    # Round off the top edge of the palm, then fill the sides of the bend.
    mod=m.new("Finish / flexion","SMOOTH")
    mod.vertex_group=smooth_name
    mod.factor=.61
    mod.iterations=5
    m.move(len(m)-1,base)
    mod=m.new("Finish / wrist volume","DISPLACE")
    mod.vertex_group=weight
    mod.direction='NORMAL'
    mod.strength=.00532
    mod.mid_level=0.
    m.move(len(m)-1,base+1)
    mod=m.new("Finish / wrist fold","SMOOTH")
    mod.vertex_group=smooth_name
    mod.factor=.43
    mod.iterations=4
    m.move(len(m)-1,base+2)
    o['Wrist contour']='Adjust wrist volume below the playing hand'
