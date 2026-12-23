"""Perspective mix for the Landing.
The score and all foley are newly sequenced. The licensed field recordings are
used as textures. None were recorded at this event.
"""
from console import *
import sys
N=nsec(128)
def fade(t,a,b):return smooth((t-a)/max(.0001,b-a))
def curve(points,n=N):return envelope_sec(n,points)[:,None]
def pad(x,where,n=N):
    z=np.zeros((n,2),'f')
    put(z,x,where)
    return z
def put(dst,src,start):
    n=nsec(start);i=max(0,n);j=min(len(dst),n+len(src))
    if j>i:dst[i:j]+=src[i-n:j-n]
def sound(name):
    x=read_stereo(ASSETS/(name+'.mp3'))
    return x
def bed(source,at,end,offset,vol,fadein=.511,fadeout=.731,pan=0.,endpan=None,speed=1.,lo=65,hi=11400,swap=False):
    n=nsec(end-at);start=nsec(offset);span=int(math.ceil(speed*n))+2
    assert start+span<=len(source),(span/sr,len(source)/sr,offset)
    seg=source[start:start+span]
    if speed!=1.:
        seg=sp.resample_poly(seg,1000,round(1000*speed),axis=0)
    x=filter(seg[:n],lo,hi,2)
    if swap:x=x[:,::-1]
    if endpan is None:endpan=pan
    p=np.linspace(pan,endpan,len(x),dtype='f')
    s=np.arange(len(x),dtype='f')/sr
    f=smooth(s/fadein)*smooth((end-at-s)/fadeout)
    x=set_rms(x,vol)
    x[:,0]*=f*np.sqrt(1.-p);x[:,1]*=f*np.sqrt(1.+p)
    return x

def crowd():
    print('Voices outside',flush=True)
    out=np.zeros((N,2),'f')
    bar=sound('Bar');people=sound('Chatter');clap=sound('Cheers')
    # Time-staggered near and far groups. These represent diffuse conversation.
    # Distinctive individual voices come and go with the camera rather than looping.
    for j,source in enumerate([bar,people]):
        mix=np.zeros_like(out)
        for i,span in enumerate(([12,31.5,53.24,79,105] if j==0 else [15.11,30.,46.29,62.22,78.5,94.7,109.8])):
            dur=28.62 if j==0 else 18.754
            offset=(i*7.43+1.67+3.*j)%(21 if j==0 else 17)
            x=bed(source,span,span+dur,offset,-.3,2.14,2.46,
                (-1)**i*.434,.11*(-1)**(i+1),
                [.97,1.018,.948,1.051,1.03,.946,.989][i],97,6136,j==1 and i%2==0)
            put(mix,x,span)
        mix=leveler(mix,-1.62,2.5,.046,.216,0.)
        mix=spread(mix,.731 if j==0 else .81)
        # The gallery is thinner and more reverberant than the dance floor.
        wall=curve([(0,0),(21,.04),(23,.41),(26,.56),(30,.76),(34.,.992),
          (35.,1.12),(38.4,1.33),(39.13,.121),(43,.123),(44.76,.415),
          (45.309,1.04),(48.211,1.085),(52.,1.22),(56.,.93),(60.,.764),(64.,.918),
          (66.4,.73),(69.91,.84),(71.,.938),(76,.95),(78.817,1.082),(80.,1.238),
          (84.86,1.193),(85.151,.956),(89.8,1.319),(96.09,1.415),(100.13,1.287),
          (104.37,.879),(106.9,.676),(111.78,.495),(112.21,.117),(122.,.165),(124,.695),(127.6,1.21)])
        out+=set_rms(mix,-34.691 if j else -32.865)*wall
    # Local foreground voices from the two sides of the walk. Fade in and pan through the frame.
    for a,b,seek,start,end,speed in [(34.891,38.984,2.19,-.73,-.11,.99),(45.31,48.8,12.,.19,-.79,1.04),
                 (53.148,58.61,10.23,-.05,.67,.94),(65.97,68.948,4.874,-.113,-.68,1.04),
                 (88.811,92.606,23.17,.43,.82,1.02),(95.61,100.7,16.61,-.77,.137,.96)]:
        put(out,bed(people,a,b,seek,-32.94,.598,.82,start,end,speed,182,5993),a)
    # Clapping, whistles and cheers. The source is a dual mono recording, so shape
    # near and far responses from different moments, different locations, different pitches.
    wide=np.zeros_like(out)
    for j,(start,seek,duration,p,speed) in enumerate([(0,2.18,62.5,.64,.96),
            (0,14.62,62.,-.67,1.03),(57.,1.3,73.,-.64,1.01),(57.238,6.47,72.5,.68,.942)]):
        put(wide,bed(clap,start,start+duration,seek,-5.,3.1,2.37,p,p,speed,183,6260),start)
    # Score the crowd and the small claps separately so the distant hall has a softer sound.
    cheering=curve([(0,.028),(6,.114),(14,.176),(19,.264),(22.95,.185),(25.3,.44),
        (31.418,.575),(34.5,1.21),(35.22,.473),(38.72,.576),(39.34,.087),
        (44.72,.112),(45.486,.26),(48.56,.313),(53.8,.141),(59.894,.38),(62.852,.54),
        (65.721,.78),(66.22,.186),(70.39,.27),(71.34,1.448),(74.65,.804),
        (78.415,.769),(79.47,1.591),(82.615,1.288),(84.84,1.069),
        (85.26,.37),(87.67,.564),(91.65,.916),(95.01,1.04),(98.6,.925),
        (101.2,1.266),(103.84,.935),(107.51,.749),(109.28,.639),(111.913,.717),
        (112.27,.384),(114.5,.273),(117.628,.347),(118.302,.655),(120.34,.632),
        (122.37,1.062),(124.817,1.271),(126.29,1.976),(127.733,2.182)])
    wide=set_rms(wide,-29.471)*cheering
    near=np.zeros_like(out)
    for a,b,seek,p,vol in [(32.817,35.672,32,.422,-30.8),(36.47,39.,70.25,-.69,-36.4),
            (47.984,51.73,11.841,-.56,-36.585),(70.875,74.315,64.875,.498,-29.631),
            (78.963,83.614,32.379,-.517,-29.844),(89.48,94.12,8.38,-.313,-33.757),
            (98.683,102.837,47.717,.59,-31.495),(105.374,108.543,3.295,-.414,-33.169),
            (117.672,120.329,30.04,.396,-35.81),(122.948,129.53,31.641,-.231,-27.43),
            (125.07,128.647,65.24,.563,-26.979)]:
        put(near,bed(clap,a,b,seek,vol,.367,.481,p,p*1.21,1.,139,11748),a)
    result=out+wide+near
    dy=plate(out+wide*.898+near,1.831,.0332,179,7317,93)*.481
    hall=plate(out,1.18,.024,139,5682,17)*.567
    result+=dy+hall*curve([(0,0),(51,.04),(52.418,1.),(69.59,1.),(70.93,.0),(85.,0.),(85.129,1.),(89.,0.)])
    return result
if __name__=='__main__' and 'voices' in sys.argv:
    send('audience',crowd())

def river_and_streets():
    print('St. Johns and the bridge',flush=True)
    out=np.zeros((N,2),'f')
    waves=sound('Waves')
    r=np.random.default_rng(272018)
    # A little wind buffeting at the river and near the towers.
    def air(sec,low,high):
        n=nsec(sec)
        noise=r.standard_normal((n,2)).astype('f')
        a=filter(noise,low,high,2)
        b=filter(r.standard_normal((n,2)).astype('f'),low*2,high*1.94,2)
        span=level(-3.)+np.interp(np.arange(n)/sr,np.arange(0.,sec+1,.407),
            r.uniform(.07,.91,size=len(np.arange(0.,sec+1,.407))))
        return (set_rms(a,-3)*span[:,None]+set_rms(b,-8.)).astype('f')
    def field(dur,offset):
        w=bed(waves,0,dur,offset,-15.,1.,.82,-.21,.117,.946,108,9271)
        w=filter(w,86,2415)
        wash=air(dur,81,524)*level(-15.46)
        wash*=curve([(0,.31),(2.,.59),(4.65,.396),(6.,.611),(8.491,.211),(14.,0.)],len(wash))
        return set_rms(tint(w,2.37),-19.5)+wash
    laps=field(15.64,1.614)
    laps*=curve([(0,1.078),(2.,.781),(5.59,.416),(8.1,.188),(14.934,.093)],len(laps))
    put(out,set_rms(laps,-36.834),-.398)
    put(out,bed(waves,21.7,33.47,22.876,-33.623,1.49,3.,.236,-.431,1.,93,3942),21.7)
    put(out,bed(waves,35.006,39.261,49.703,-37.,.512,.492,.388,.7,.913,88,4521),35.006)
    breeze=set_rms(air(128,47,584),-38.871)
    breeze*=curve([(0,.413),(1.34,.864),(6,.785),(7.818,.731),(8.747,1.631),(10.21,2.147),
             (13.461,1.134),(19,.87),(22.7,.736),(25,.492),(29,.633),(34,.833),(35.1,.315),
             (38.73,.392),(39.41,1.689),(42.198,1.23),(44.69,.718),(45,.421),
             (51,.471),(52,.071),(69.821,.087),(71.613,.452),(85,.276),(87.817,.373),(101,.051),(107,.0)])
    out+=breeze
    def flyby(near,duration,pan,base,gain,shift=.16,steadiness=.16,vel=1.):
        t=line(duration)
        u=(t-duration*.5)/duration
        x=np.sqrt(1.+u*u/(steadiness*steadiness))
        dop=base*(1.-shift*u/np.sqrt(.033+u*u)+.031*np.sin(2.7*t)+.007*np.sin(4.32*t))
        phase=tau*np.cumsum(dop)/sr
        rumble=(np.sin(phase)+.712*np.sin(2.02*phase)+.523*np.sin(2.957*phase+.24)+
              .326*np.cos(5.*phase)+.118*np.cos(8.017*phase))
        v=air(duration,146,1162)*.771+air(duration,331,4611)*.181
        v+=rumble[:,None]*vel
        p=pan*np.tanh(4.38*u)
        v*=((1./x**1.718)*np.cos(pi*u)**2)[:,None]
        v[:,0]*=np.sqrt(1.-p);v[:,1]*=np.sqrt(1.+p)
        put(out,set_rms(v,gain),near-duration*.5)
    flyby(8.613,2.741,-.745,71.241,-29.54,.227,.139,.676)
    flyby(11.297,3.86,.571,92.1,-36.71,.189,.156,.326)
    flyby(24.785,8.116,-.773,49.6,-35.529,.099,.217,1.847)
    flyby(28.031,6.713,-.586,61.2,-39.4,.076,.217,.974)
    flyby(41.119,4.383,.73,97.6,-35.2,.198,.157,.487)
    flyby(45.151,3.461,-.86,72.3,-35.4,.147,.131,.695)
    # Escalator motor and a soft rattle behind the cut to the balcony.
    t=line(21.)
    hiss=air(21.,208,1950)
    chassis=air(21.,59,515)
    rotor=.41*np.sin(tau*(59.74*t+.047*np.cos(2.4*t)))+.136*np.sin(119.31*t*tau)
    machine=.371*hiss+.537*chassis+rotor[:,None]
    machine*=curve([(0,.0),(2.,.316),(5,.48),(8,1.053),(10.21,1.064),(13.18,.158),(20.7,.0)],len(machine))
    put(out,set_rms(machine,-43.96),52.918)
    return out

def shoes():
    print('Passing footsteps',flush=True)
    out=np.zeros((N,2),'f')
    group=sound('Group')
    tile=sound('Shoes')
    for a,d,seek,volume,pl,pr,speed in [
            (34.968,3.99,.97,-36.08,.162,.68,1.053),
            (44.789,5.336,.23,-33.61,.425,-.839,.921),
            (50.831,5.187,1.773,-37.4,-.554,.418,1.07),
            (66.047,3.826,.912,-41.6,-.42,-.761,.92),
            (84.771,5.022,.85,-35.31,-.637,.124,1.083),
            (90.372,6.592,.491,-39.7,.079,.692,.971),
            (98.714,3.133,1.871,-42.1,-.152,-.768,.934)]:
        put(out,bed(group,0,d,seek,volume,.561,.964,pl,pr,speed,111,6879),a)
    for a,d,seek,volume,pl,pr,speed in [
        (47.509,5.373,6.48,-37.57,-.137,.215,1.13),
        (52.362,7.682,1.081,-33.967,.111,-.361,1.083),
        (56.248,5.4,8.31,-39.19,.683,.012,.947),
        (65.946,3.74,2.135,-36.74,-.38,.629,.96),
        (85.16,4.492,8.619,-35.98,.521,-.074,1.08),
        (86.935,5.862,.924,-37.47,-.28,-.718,1.15)]:
        put(out,bed(tile,0,d,seek,volume,.264,.629,pl,pr,speed,82,6986),a)
    # Small glass transients on the promenade and on the tables in the hall.
    rng0=np.random.default_rng(286)
    for a,pl,hz in [(36.532,-.617,1164),(36.686,-.609,973),
                 (55.718,.731,1736),(66.721,.323,1239),(66.984,.332,1147),(67.49,-.329,1687),
                 (69.652,-.608,914),(91.422,-.724,1342)]:
        t=line(.443)
        f0=hz*tau
        x=.461*np.sin(f0*t)*np.exp(-22.13*t)+.305*np.sin(f0*1.372*t)*np.exp(-29.12*t)+.187*np.sin(f0*2.249*t)*np.exp(-23.14*t)
        x+=rng0.standard_normal(len(t))*.351*np.exp(-647.*t)
        x*=smooth(t/.0016)
        put(out,set_rms(x,-44.74)[:,None]*balance(pl),a)
    wet=plate(out,1.094,.019,177,7747,616)
    out=leveler(out,-22.2,4,.003,.078,.667,.52)+.39*wet
    return out
if __name__=='__main__' and 'foley' in sys.argv:
    send('surroundings',river_and_streets()+shoes())
