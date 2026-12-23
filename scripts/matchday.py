"""The spectators' final fitting after animation, props and stage lighting.

Everything here uses the existing topology and native shape keys. Loading
the finished file needs no handler, Python, cache or network connection.
"""
from collections import Counter
import time
import drape, bracelets, patina, needlework, neckband, combing, enamel, barber, trimline, denim, bias, trouser

def spectators(s):
    return [o for o in s.objects if o.get('Performance seed') is not None
            and o.get('Detail')!='Concert']

def report(s):
    crowd=spectators(s)
    counts=Counter()
    counts['Spectators']=len(crowd)
    for key in ['Lower panels','Hip pocket','Warm skin','Rib band','Cornea','Smile','Tied section','Cut','Denim bias','Dye','Timepiece','Centre seam','Panel tension']:
        counts[key]=sum(bool(o.get(key)) for o in crowd)
    for key in ['Wrist fitting','Needlework']:
        counts[key]=sum(int(o.get(key,0)) for o in crowd)
    for o in crowd:
        assert o.get('Lower panels')
        if o.get('Bottom cut')=='jeans':assert o.get('Shin cut') and o.get('Dye') and o.get('Ankle knit')
        if o.get('Skin reference'):
            assert o.get('Warm skin') and 'Blush and sheen' in o.data.color_attributes
        if o.get('Cornea'):
            assert 0<=o.get('Glance calibration um',-1)<2.1 and o.get('Rig')
        if o.get('Performance seed') in ('308','7801'):
            assert o.get('Denim bias') and o.get('Smile') and o.get('Rib band') and o.get('Hip pocket')
    print('Audience fitting',dict(counts),flush=True)
    return dict(counts)

def fit(s):
    tic=time.perf_counter()
    crowd=spectators(s)
    assert not any(a.get('Wrist fitting') for a in crowd)
    n=drape.dress(s)
    from pathlib import Path
    denim.renew(Path(__file__).resolve().parents[1]/'assets/cloth')
    assert n==len(crowd)
    for o in crowd:
        bracelets.fit(o)
    patina.enhance(s)
    for o in crowd:
        needlework.chart(o)
        combing.tune(o)
        neckband.rim(o)
        enamel.smile(o)
        barber.grain(o)
        trimline.groom(o)
        denim.sew(o)
        denim.courses(o)
        trouser.finish(o)
        bias.press(o)
        trouser.stairs(o)
        trouser.inside(o)
    print('Audience fitted in',round(time.perf_counter()-tic,2),'s',flush=True)
    return report(s)
