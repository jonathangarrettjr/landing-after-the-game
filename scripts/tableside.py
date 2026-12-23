"""Seated conversations in the restaurants and on the two boat decks.
Solve each elbow against the moving shoulder. Preserve the hand, bracelets
and stitching and give the listening hand a quieter, lower gesture.
"""
import numpy as np
from armspan import FreeArm
from cadence import Hand,Timing
from drape import coordinates,Pattern,smooth,unit
from toast import turn

# At the quieter place settings one hand settles beside the knee.
LAP={1023,1025,1027,1030,1031,1034,1035,1036,1037,1068,1070,
     1071,1074,1076,1077,1079,1080,1091,1092,1094,1095,1097}
SERVICE={1097:1,1093:0,1079:1,1078:0,1073:0,1069:0,1036:1,1035:1,1030:1,1024:1,1023:1}
UP=np.array([0.,0.,1.])
class Table:
    def __init__(self,o):
        self.o=o
        self.k=int(o.name.split()[1])
        self.b=b=Pattern(o)
        assert b.seat and not b.rig
        self.scale=b.s
        self.size=b.s*.001
        self.idle=(b.seed*23+self.k)%5
        self.deck=self.k>=1112
        self.mirror=(b.seed//7+self.k*5)%2
        self.ph=(b.seed*31%177)*np.pi*2./177.
        self.arms=[]
        for j in (0,1):
            f=FreeArm(self.k,b,j)
            if not f.live:
                who='m' if any(m.name.startswith('Arm ') and ' m' in m.name for m in o.data.materials) else 'f'
                f=Hand(b,j,who)
            self.arms.append(f)
        # The final motion key repeats the rest pose. Blender may read
        # either key at exactly one whole cycle, so they must agree.
        self.cycle=len(o.data.shape_keys.key_blocks)-1
    def pose(self,p,f):
        b=self.b
        shoulder=p[b.sleeves[:,0]].mean(1).astype(float)
        x=unit((shoulder[0]-shoulder[1])*[1.,1.,0.])
        y=np.cross(UP,x)
        line=p[b.rows[0]].mean(0)
        start=np.array([*line[:2],0])
        offset=np.sin(self.ph)
        size=self.scale
        # Use the same bone lengths on both sides and in every pose.
        u=.284+.009*offset
        v=.248+.009*offset
        for j,arm in enumerate(self.arms):
            d=1-2*j
            side=x*d
            a=shoulder[j]
            if isinstance(arm,Hand):
                e0=p[arm.full[arm.joint]].mean(0).astype(float)
                w0=p[arm.full[arm.cuff]].mean(0).astype(float)
            else:
                e0=p[arm.e].mean(0).astype(float)
                w0=p[arm.wrist].mean(0).astype(float)
            r=(w0-start)/size
            pos=(a-start)/size
            ax=pos@side
            ay=pos@y
            ex=r@side
            ey=r@y
            pulse=2.*np.pi*f/self.cycle+self.ph+j*2.4
            lift=np.sin(pulse)
            lead=(self.mirror==j)
            style=self.idle
            if lead:
                forward=.414+.029*np.cos(pulse)+.013*(style-2)+.24*(ay-.124)
                width=.166+.043*np.sin(pulse-.56)+.022*np.cos(self.ph)
                height=1.048+.051*lift+.013*(style-2)
            else:
                forward=.339+.021*np.cos(pulse)+.011*(style-2)+.22*(ay-.124)
                width=.213+.027*lift-.012*(style-2)
                height=.95+.026*np.sin(pulse+1.)+.009*(style-2)
            if self.deck:
                forward=.445+.038*np.cos(pulse)-.04*(not lead)
                width=.197+.048*lift
                height=(.825 if lead else .72)+.046*lift
            # The nearer hand passes above a paper cup on some tables.
            if SERVICE.get(self.k)==j:
                height+=.086
                width+=.026
                forward-=.012
            quiet=not lead and self.k in LAP
            if quiet:
                # Draw the other hand back to the lap, relaxed on the side
                # of the knee while leaving room for the underside of the table.
                height=.676+.009*lift+.006*(style-2)
                width=.315+.016*np.sin(self.ph)+.01*lift
                forward=.261+.023*np.cos(pulse)
            # On the reaching side keep a little of the actor's original
            # timing. Avoid dragging the elbow toward a short forearm.
            keep=.0 if quiet else .28 if lead else .115
            goal=width*side+forward*y+height*UP
            w=start+size*((1.-keep)*goal+keep*r)
            A=(w-a)/size
            d0=np.linalg.norm(A)
            length=np.clip(d0,.269,u+v-.023)
            n=unit(A)
            w=a+size*length*n
            along=(length**2+u**2-v**2)/(2.*length)
            bend=np.sqrt(max(1.e-7,u**2-along**2))
            pole=(.57+.04*style)*side-.24*y-UP
            if not self.deck:
                # Roll the elbow away from the edge of the cafe table.
                # Let the other hand stay close to the diner's side.
                pole=(.929+.056*style)*side-.143*y-.81*UP
            if quiet:pole=.756*side-y-.52*UP
            pole=unit(pole-n*(pole@n))
            e=a+size*(along*n+bend*pole)
            if not self.deck and not quiet:
                # Rotate the upper arm in its own reach plane around the
                # axis connecting the shoulder and hand. Both lengths
                # remain fixed while the joint clears the tabletop.
                stop=.862 if not self.b.hood else .882
                margin=stop-e[2]
                if margin>-.021:
                    turn_up=unit(np.cross(n,pole))
                    if turn_up@UP<0:turn_up=-turn_up
                    delta=.5*(margin+np.sqrt(margin**2+.0036**2))
                    radius=size*bend
                    h0=pole@UP
                    h1=turn_up@UP
                    apex=np.hypot(h0,h1)
                    z=np.clip((h0+delta/max(.01,radius))/max(apex,.001),-.999,.999)
                    angle=np.clip(np.arctan2(h1,h0)-np.arccos(z),0.,.686)
                    e=a+size*(along*n+bend*(pole*np.cos(angle)+turn_up*np.sin(angle)))
            if isinstance(arm,Hand):
                q=p[arm.full].astype(float)/self.size
                posed=(q-w0/self.size)@turn(w0-e0,w-e).T
                original=p[arm.top].copy()
                Timing.bend(self,p,arm,q,a/self.size,e0/self.size,w0/self.size,e/self.size,w/self.size,posed)
                if quiet and not arm.long:
                    # Give the shoulder seam room to turn when an elbow
                    # moves back past the rib cage. The cuff still follows
                    # the upper arm, including the two return loops.
                    t=arm.xt[:,None,None]
                    base=original-a
                    axis=unit(e0-a)
                    ext=np.linalg.norm(e-a)/np.linalg.norm(e0-a)-1.
                    target=a+(base+ext*(base@axis)[...,None]*axis)@turn(e0-a,e-a).T
                    weight=smooth((t-.008)/.209)
                    p[arm.top]=original+weight*(target-original)
                    # Seat the skin inside the changing sleeve.
                    at=arm.t
                    original=q[:372]*self.size
                    ids=arm.full[:372]
                    p[ids]=original+smooth((at-.004)/.206)[:,None]*(p[ids]-original)
            else:self.bend(p,arm,a,e0,w0,e,w)
    def bend(self,p,b,a,E,W,e,w):
        up=turn(E-a,e-a)
        low=turn(W-E,w-e)
        u=unit(E-a)
        d=unit(W-E)
        inc=(np.linalg.norm(e-a)/np.linalg.norm(E-a))-1.
        dif=(np.linalg.norm(w-e)/np.linalg.norm(W-E))-1.
        def skin(q,t):
            t=t[:,None]
            start=smooth((t-.074)/.412)
            elbow=smooth((t-.744)/.523)
            wrist=smooth((t-1.59)/.22)
            upper=a+((q-a)+inc*((q-a)@u)[...,None]*u)@up.T
            lower=e+((q-E)+dif*((q-E)@d)[...,None]*d)@low.T
            hand=w+(q-W)@low.T
            return q+(start-elbow)[...,None]*(upper-q)+(elbow-wrist)[...,None]*(lower-q)+wrist[...,None]*(hand-q)
        p[b.hem]=skin(p[b.hem].astype(float),b.t)
        if not b.long:
            p[b.indices]=skin(p[b.indices].astype(float),b.times)
        p[b.other]=w+(p[b.other]-W)@low.T
    def apply(self):
        o=self.o
        me=o.data
        for f,key in enumerate([me.vertices]+[k.data for k in me.shape_keys.key_blocks]):
            p=coordinates(key)
            self.pose(p,max(0,f-1)%self.cycle)
            assert np.isfinite(p).all()
            key.foreach_set("co",p.ravel())
        keys=me.shape_keys.key_blocks
        delta=float(np.max(np.abs(coordinates(keys[0].data)-coordinates(keys[-1].data))))
        assert delta<.0001,(o.name,delta)
        me.update()
        o['Seated conversation']='Lead hand and listening hand'
def gesture(o):
    if not o.get('Seated conversation') and o.get('Role')=='sit':Table(o).apply()
def finish(scene):
    diners=[o for o in scene.objects if o.name.startswith('Fan ') and o.get('Role')=='sit']
    for o in diners:gesture(o)
    assert len(diners)==45

