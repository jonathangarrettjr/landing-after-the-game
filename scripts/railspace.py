"""Clear nearby people and give hands space around the railings.
These offsets were measured with the motion of each shirt and sleeve
enabled. Each stationary figure moves as a unit, including its portrait.
The through walks keep their original trajectories and speed.
"""
from mathutils import Vector

MOVES={
    66: (0.1900, -0.1500),
    115: (0.0200, -0.2050),
    143: (-0.0930, 0.0420),
    157: (0.0280, 0.1190),
    162: (-0.1070, 0.0420),
    182: (0.1000, -0.0240),
    202: (-0.1700, 0.0900),
    231: (0.0060, -0.0140),
    400: (-0.1720, -0.0450),
    425: (0.0440, -0.0840),
    432: (-0.0800, 0.0450),
    459: (-0.1960, -0.0680),
    490: (-0.1120, 0.0410),
    503: (-0.0630, -0.1050),
    627: (-0.0443, 0.0232),
    628: (-0.1151, 0.0687),
    629: (0.0556, 0.0649),
    630: (0.0888, 0.2158),
    633: (-0.0126, 0.0628),
    635: (-0.0103, 0.1196),
    639: (-0.0380, 0.0140),
    640: (0.0399, 0.0069),
    641: (-0.1164, 0.1664),
    642: (-0.0091, 0.1210),
    643: (0.1950, 0.0772),
    644: (0.0271, 0.0879),
    646: (-0.0990, 0.0680),
    647: (-0.0800, 0.0496),
    648: (0.0585, 0.1284),
    649: (0.0923, -0.0372),
    650: (-0.0070, 0.0172),
    651: (0.0186, 0.0010),
    652: (0.0285, 0.0410),
    654: (-0.1072, 0.1349),
    655: (-0.0715, 0.1055),
    656: (-0.0256, 0.0634),
    657: (-0.0747, 0.0937),
    658: (-0.0669, 0.0892),
    659: (0.0813, -0.0764),
    662: (-0.0041, 0.0252),
    663: (0.0217, -0.0133),
    665: (0.1274, 0.1062),
    666: (0.1521, 0.0101),
    669: (0.1790, 0.0300),
    670: (0.0850, 0.0610),
    672: (-0.1060, 0.0000),
    673: (-0.1120, 0.0570),
    674: (-0.1900, 0.0000),
    676: (-0.1200, 0.0000),
    679: (-0.1340, 0.0000),
    682: (-0.1060, 0.0000),
    684: (-0.1340, 0.0000),
    691: (0.0000, 0.1480),
    692: (0.0000, 0.0640),
    695: (0.0000, 0.0640),
    697: (0.0000, 0.0220),
    700: (0.0000, 0.1060),
    703: (0.0000, 0.1200),
    704: (0.0000, 0.0220),
    705: (0.0000, 0.1060),
    742: (-0.0100, 0.0196),
    743: (-0.0033, 0.0218),
    746: (-0.0220, 0.0000),
    748: (0.1200, 0.0000),
    749: (0.1400, 0.0810),
    755: (0.0500, 0.0000),
    760: (0.1340, 0.0000),
    761: (0.1340, 0.0000),
    762: (0.1340, 0.0000),
    769: (0.0142, 0.2035),
    770: (0.3200, 0.2380),
    772: (0.0000, 0.1340),
    774: (0.0000, 0.0500),
    775: (0.0000, 0.1620),
    778: (0.0000, 0.1200),
    782: (0.2180, 0.1420),
    783: (0.0000, 0.0780),
    784: (0.0000, 0.0500),
    823: (0.0230, 0.0007),
    825: (-0.0230, -0.0007),
    835: (0.0000, 0.1340),
    839: (0.0866, 0.0312),
    840: (-0.0470, 0.0171),
    842: (-0.0062, 0.0304),
    843: (0.0062, -0.0304),
    852: (-0.0495, 0.0070),
    1042: (0.0000, 0.1250),
    1047: (0.0000, 0.1230),
    1055: (0.0000, 0.6040),
    1058: (0.0000, 0.1820),
    1098: (-0.1840, -0.0770),
    1099: (0.1840, 0.0740),
    1102: (-0.1600, -0.0450),
    1103: (0.1600, 0.0450),
}

def position(scene,subset=False):
    cast={int(o.name.split()[1]):o for o in scene.objects
          if o.name.startswith('Fan ') and o.get('Performance seed') is not None}
    for i,(x,y) in MOVES.items():
        if subset and i not in cast:
            continue
        figure=cast[i]
        if 'Rail clearance' in figure:
            continue
        assert figure.parent is None and not figure.animation_data
        assert figure['Role'] not in ('transit','sit'), figure.name
        figure.location+=Vector((x,y,0.))
        figure['Rail clearance']=(x,y)
    # Allow for the seated visitor's jacket as well as the passing walker.
    for ob in scene.objects:
        if (ob.name.startswith('Cafe  |  chair') and
                (ob.location-Vector((50.54254,-27.01189,0.))).length<.002):
            ob.location.y+=0.049
            ob['Riverwalk clearance']=0.049
    import treads
    treads.fit(cast)
    treads.beams(scene,subset)
    if not subset:
        check(scene)

def check(scene):
    import treads
    treads.check(scene)
    assert sum('Rail clearance' in q for q in scene.objects)==len(MOVES)
    assert sum('Riverwalk clearance' in q for q in scene.objects)==1

# The fitted grips give elbows and cuffs a different range of motion.
# Shift the whole group member while keeping the gesture and timing.
# The gallery offsets follow the tangent of the curved inner railing.
AFTER_FITTING={
    483: (0.112, 0.028),
    659: (0.166, -0.179),
    660: (0.225, -0.253),
}

def final_fit(scene):
    cast={int(o.name.split()[1]):o for o in scene.objects
          if o.name.startswith('Fan ') and o.get('Performance seed') is not None}
    for i,(x,y) in AFTER_FITTING.items():
        figure=cast[i]
        assert figure.parent is None and not figure.animation_data
        assert figure['Role']=='drink'
        if 'Fitting clearance' in figure:
            continue
        figure.location+=Vector((x,y,0.))
        figure['Fitting clearance']=(x,y)
    assert sum('Fitting clearance' in q for q in scene.objects)==len(AFTER_FITTING)
    assert len(MOVES.keys()|AFTER_FITTING.keys())==96

# Leave room for the ends of the fingers in a wave or a conversation.
# These are small, paired floor offsets in mm. All animation and
# parented geometry follow the actor. No adjustment to walking routes.
FINGERTIPS_MM={
    26: (-6, -15),
    209: (-10, 14),
    369: (6, 15),
    458: (10, -14),
    823: (12, 0.35),
    825: (-12, -0.35),
}

def leave_room(scene):
    cast={int(o.name.split()[1]):o for o in scene.objects
          if o.name.startswith('Fan ') and o.get('Performance seed') is not None}
    for i,(x,y) in FINGERTIPS_MM.items():
        actor=cast[i]
        assert actor.parent is None and actor.animation_data is None
        assert actor['Role'] in ('dance','chat','cheer')
        if 'Space for gesture' in actor:continue
        actor.location+=Vector((x*.001,y*.001,0.))
        actor['Space for gesture']=(x,y)
    assert sum('Space for gesture' in q for q in scene.objects)==len(FINGERTIPS_MM)
    clear_hands(scene)

# After the fully articulated hands are turned on, allow for the reach
# of a raised finger and a cup at the rail. Keep conversations together.
# All offsets are in millimetres along the horizontal plane.
FINISH_MM={
    627: (-36, 18),
    628: (-27, 18),
    673: (-116, 0),
    697: (0, 40),
    735: (-116, 0),
    749: (75, 0),
    756: (136, 0),
    783: (0, 50),
    1063: (0, 140),
}

def clear_hands(scene):
    cast={int(o.name.split()[1]):o for o in scene.objects
          if o.name.startswith('Fan ') and o.get('Performance seed') is not None}
    for i,(x,y) in FINISH_MM.items():
        actor=cast[i]
        assert actor.parent is None and not actor.animation_data
        assert actor['Role'] not in ('transit','sit')
        if 'Tread stance' in actor:assert x==0
        if 'Final hand clearance' in actor:
            assert tuple(actor['Final hand clearance'])==(x,y)
            continue
        actor.location+=Vector((x*.001,y*.001,0.))
        actor['Final hand clearance']=(x,y)
    assert sum('Final hand clearance' in q for q in scene.objects)==len(FINISH_MM)
