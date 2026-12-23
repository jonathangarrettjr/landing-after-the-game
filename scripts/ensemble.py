def finish(scene):
    """Motion pass after the rising ground, props and clothing are fitted."""
    import heelrise,hinge,attack,flexion,underarm,response,boardwalk,infolds,resonance,opposition,headrise
    seated=hinge.finish(scene)
    attack.finish(scene)
    attack.frame(scene)
    elbow=flexion.finish(scene)
    response_cards=response.apply(scene)
    quay=boardwalk.apply(scene)
    gussets=underarm.finish(scene)
    rises=heelrise.finish(scene)
    seams=sum(ease_sides(o) for o in scene.objects if o.get('Performance seed'))
    assert seams==4
    infolds.finish(scene)
    resonance.finish(scene)
    opposition.finish(scene)
    headrise.finish(scene)
    finish_fittings(scene)
    assert len(seated)==45 and len(quay)==6 and len(response_cards)==223 and rises==52
    return dict(seated=len(seated),lowered=len(elbow),arms=sum(elbow.values()),
                responses=len(response_cards),walkers=len(quay),underarms=gussets,heel_rises=rises,side_fittings=seams)


def ease_sides(o):
    """Give the cloth room to fall again on the deepest dips."""
    if o.get('Role') not in ('dance','clap') or o.get('Side shaping'):return 0
    if int(o.name.split()[1]) not in (130,162,241,621):return 0
    import numpy as np
    from drape import Pattern,coordinates,unit,cross,smooth
    b=Pattern(o)
    assert b.full and not b.numbered and len(b.bag)==0 and not b.rig
    for key in [o.data.vertices]+[k.data for k in o.data.shape_keys.key_blocks]:
        p=coordinates(key)
        raw=p[b.rows].astype(float)
        centers=raw.mean(1)
        h=(centers[:,2]-centers[0,2])/b.s
        local=raw[:,:,:2]-centers[:,None,:2]
        T=(b.a.T@local)*(2./b.n)
        X=unit(T[:,0]-cross(T[:,1]))
        Y=cross(X)
        # Work on the radius across the side seams, leaving the waist
        # tape, shoulders and the original front and back folds in place.
        radius=np.linalg.norm(local-np.roll(local,b.n//2,axis=1),axis=-1)*.5
        d=(h[None,:]-h[:,None])
        weights=np.exp(-(d/.077)**2)
        m=weights.sum(1,keepdims=True)
        x=(weights*d).sum(1,keepdims=True)
        a=(weights*d*d).sum(1,keepdims=True)
        filt=weights*(a-x*d)/np.maximum(1.e-11,m*a-x*x)
        width=smooth((h-.014)/.043)*smooth((.202-h)/.061)
        shift=width[:,None]*b.a[None,:,0]**4*(filt@radius-radius)
        shift=np.clip(shift,-.0035*b.s,.0035*b.s)
        change=unit(local-np.roll(local,b.n//2,axis=1))*shift[:,:,None]
        delta=np.zeros_like(raw)
        delta[:,:,:2]=change
        p[b.rows]+=delta
        b.lining(p,delta,centers,X,Y)
        key.foreach_set('co',p.ravel())
    o.data.update()
    o['Side shaping']='Blended side seams at the waist'
    return 1

def finish_fittings(scene):
    """Apply the last surface changes once the motion curves are in place."""
    import sleeve_fit,leg_fit,contact_fit,fan_hands
    totals=[0]*4
    for o in scene.objects:
        if not o.get('Performance seed'):continue
        totals[0]+=int(bool(sleeve_fit.fit(o)))
        totals[1]+=int(bool(leg_fit.tailor(o)))
        totals[2]+=contact_fit.fixband(o) or contact_fit.dancing(o) or 0
        totals[3]+=len(fan_hands.hands(o,scene) or [])
    import round_yoke
    round_yoke.finish(scene)
    import inside_turn
    inside_turn.finish(scene)
    import overcoat
    overcoat.finish(scene)
    import stage_hair,gallery_hair,step_fit
    stage_hair.finish(scene)
    gallery_hair.finish(scene)
    step_fit.finish(scene)
    inside_turn.settle(scene)
    import railspace
    railspace.leave_room(scene)
    gallery_hair.short_cuts(scene)
    sleeve_fit.final_folds(scene)
    wrists=contact_fit.finish_phones(scene)
    assert len(wrists)==127
    openings=contact_fit.cuffs(scene)
    assert len(openings)==22
    import buttons
    buttons.final_fitting(scene)
    print('Sleeves, bottoms, grips and articulated hands',totals,flush=True)
    return totals


