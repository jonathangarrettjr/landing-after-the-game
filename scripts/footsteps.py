"""Foreground shoe contacts in the camera mix.

One entry per measured step within nine metres of the camera. We can hear
people to either side even after their shoes have moved past the edge of the
frame. The larger groups remain a separate, quieter track in place.py.
"""
from console import *
from pathlib import Path
import json

def stamp_pool():
    # Short individual samples from Shoes.mp3. Separate the onset from
    # the rising low-frequency wind in the field recording.
    source=read_stereo(ASSETS/'Shoes.mp3')
    source=filter(source.mean(axis=1),162.,11900.,3)
    marks=[2.65,3.25,5.02,5.62,6.80,7.41,8.,9.16,9.72,10.32,11.48,
           12.64,13.25,13.86,14.47,15.66,16.85,17.45,18.04,23.39,24.,25.2]
    out=[]
    for mark in marks:
        i=nsec(mark)
        window=source[i-nsec(.027):i+nsec(.033)]
        power=np.mean(window.reshape(-1,48)**2,axis=1)
        hit=int(np.argmax(power))
        while hit and power[hit-1]>np.max(power)*.047:hit-=1
        i+=48*(hit-27)
        x=source[i-nsec(.009):i+nsec(.167)].copy()
        t=np.arange(len(x))/sr
        x*=smooth(t/.0076)*smooth((.176-t)/.107)
        out.append(x)
    return out

def shoe(take,bank,rng,signature):
    tile=take["surface"]=='tile'
    shade,rate,start=signature
    side=take["side"]=='L'
    source=bank[int((start+rng.choice((0,3,7,14))+side*5)%len(bank))]
    slope=rate*rng.uniform(.967,1.041)*(1.035 if side else 1.)
    # Vary the impact and release without moving the strike.
    shift=-.009/slope
    t=line(.291)
    x=np.interp(t*slope*sr,np.arange(len(source)),source,right=0.).astype('f')
    x=filter(x,122.,(8440 if tile else 5671)*shade)
    x=set_rms(x,-18.8)
    # A short low thump, a sole slap after the heel, then the grit of
    # the tread. Give each shoe a consistent degree of compliance.
    after=rng.uniform(.038,.071)
    t0=np.maximum(t+shift,0.)
    phase=rng.uniform(0.,.8)
    r0=109.*rate*(1.15 if tile else 1.)*rng.uniform(.958,1.052)
    impact=(np.sin(tau*r0*(t0+.0031*(1.-np.exp(-83.*t0)))+phase)*.335
            +.148*np.sin(tau*r0*2.752*t0)) * np.exp(-66.8*t0)*smooth(t0/.0037)
    tire=filter(rng.standard_normal(len(t)).astype('f'),72.,4930.*shade)
    tire*=smooth(t0/.0029)*np.exp(-90.*t0)+.381*smooth((t0-after)/.0027)*np.exp(-49.*np.maximum(t0-after,0.))
    grit=filter(rng.standard_normal(len(t)).astype('f'),781.,7904.)
    grit*=smooth((t0-.024)/.028)*np.exp(-36.*np.maximum(t0-.053,0.))
    x+=impact+.752*tire+.083*grit
    m=take["metres"]
    gain=-30.96+(-.86 if not tile else .13)+rng.uniform(-1.27,.93)
    gain+=20.*np.log10(2.8/(m+.79))-(1.-max(0.,take["direct"]))*1.31
    x=filter(x,68.,9800.-422.*m,2)
    x=x*(level(gain)/max(rms(x[:nsec(.074)]),1.e-7))
    x=np.tanh(2.52*x)/2.52
    pan=np.clip(.854*take["lateral"],-.836,.836)
    sound=x[:,None]*balance(pan)
    farther=int(pan<0)
    lag=round(25.*abs(pan))
    if lag:
        side=filter(x,None,12540.-5124.*abs(pan))
        sound[lag:,farther]=side[:-lag]*balance(pan)[farther]
        sound[:lag,farther]=0.
    return sound.astype('f'),shift

def mix(fx):
    script=Path(__file__).resolve().parent
    cues=json.loads((script/'steps.json').read_text(encoding='utf-8-sig'))
    bank=stamp_pool()
    direct=np.zeros_like(fx)
    inside=np.zeros_like(fx)
    for a in cues:
        tag=a['id']
        rr=np.random.default_rng(837220+tag)
        person=(rr.uniform(.715,1.122),rr.uniform(.861,1.042),int(rr.integers(len(bank))))
        rng=np.random.default_rng(41641*tag+int(4.*a['frame']))
        x,offset=shoe(a,bank,rng,person)
        drop=(a['frame']-1.)/24.+a['metres']/343.2+offset
        j=nsec(drop)
        direct[j:j+len(x)]+=x
        if a['surface']=='tile':
            inside[j:j+len(x)]+=x
    # Reflections under cover are longer and brighter. There is a
    # slap from the shutters on one side and a softer outdoor return.
    wet=plate(direct,.632,.016,154,4974,897,.189)
    lo,hi=44*sr,67*sr
    wet[lo:hi]+=plate(inside[lo:hi],1.29,.019,159,7993,24361,.352)
    for lag,gain in [(.031,.107),(.067,.074)]:
        n=nsec(lag)
        wet[n:]+=filter(inside[:-n,::-1],211.,5160.)*gain
    print('Footfalls',len(cues),'walkers',len({a['id'] for a in cues}),'peak',round(db(peak(direct+wet)),2),flush=True)
    return fx+direct+wet
