"""Sound of the band, before it reaches the listener. Instruments are pulled from
a Northbank session. Archive files, crowd beds and location sound stay separate.
"""
from players import *
import json,argparse

def read_stereo(p):
    x,f=sf.read(p,dtype='float32',always_2d=True)
    if f!=sr:
        d=math.gcd(f,sr)
        x=sp.resample_poly(x,sr//d,f//d,axis=0)
    if x.shape[1]==1:x=np.repeat(x,2,axis=1)
    return x
def send(filename,x):
    print(filename,'peak',round(db(peak(x)),1),'rms',round(db(rms(x)),1),flush=True)
    sf.write(AUDIO/(filename+'.wav'),x,sr,subtype='FLOAT')

def delay(x,seconds):
    pts=nsec(seconds)
    if pts==0:return x
    y=np.zeros_like(x)
    y[pts:]=x[:-pts]
    return y
def amp_at(x,index):
    j=np.clip(index.astype(np.int32),0,len(x)-2)
    f=np.minimum(1.,np.maximum(0.,index-j)).astype('f')
    return x[j]+(x[j+1]-x[j])*f
def doubler(x,delay0=.022,lfo0=.57,amt=.0023,phase=.32):
    t=line(len(x)/sr)
    y=[]
    for j in range(2):
        span=delay0+.0031*j+amt*np.sin(tau*(lfo0*t+phase+.465*j))+.00054*np.sin(1.623*t-.9*j)
        y.append(amp_at(x[:,j],sr*(t-span)))
    return np.column_stack(y)

def leveler(x,threshold=-21.,ratio=2.12,attack=.008,release=.129,makeup=1.5,peak_weight=.15,block=120):
    """Stereo-linked feed-forward compressor with a soft knee. One block look-ahead."""
    n=len(x)
    pad=(-n)%block
    b=np.pad(x,((0,pad),(0,0))).reshape(-1,block,2)
    env=np.mean(b*b,axis=(1,2))**.5*(1.-peak_weight)+(np.max(abs(b),axis=(1,2))*.631)*peak_weight
    margin=np.maximum(-5.5,20.*np.log10(env+.00001)-threshold)
    gr=np.where(margin>=5.5,margin,(margin+5.5)**2/22.)*(1/ratio-1.)
    gain=np.zeros(len(gr),'f');hold=0.
    att=math.exp(-block/sr/attack);rel=math.exp(-block/sr/release)
    for k,target in enumerate(gr.tolist()):
        a=att if target<hold else rel
        hold=target+(hold-target)*a
        gain[k]=hold
    gain=10**((gain+makeup)/20.)
    up=np.interp(np.arange(n)/block,np.arange(len(gain)),gain).astype('f')
    return x*up[:,None]

def plate(x,decay=1.52,predelay=.024,hpf=183,lpf=9450,seed=1711,depth=1.):
    """Stereo diffuse decay with a separate early field and frequency-dependent tail."""
    src=filter(x,hpf,lpf)
    r=np.random.default_rng(seed)
    t=line(decay*1.18+predelay)
    late=np.maximum(.0,t-predelay)
    impulse=np.zeros((len(t),2),'f')
    for i in range(2):
        room=r.standard_normal(len(t)).astype('f')
        low=filter(room,92,2710)
        medium=filter(room,1628,5840)
        high=filter(room,4988,13640)
        bed=low*np.exp(-6.91*late/decay)+.779*medium*np.exp(-9.*late/decay)+.721*high*np.exp(-14*late/decay)
        bed*=smooth(late/.024)
        impulse[:,i]=bed/np.sqrt(np.sum(bed**2))
        for j in range(9):
            where=predelay+r.uniform(.001,.094)
            impulse[nsec(where),i]+=r.choice([-1,1])*r.uniform(.141,.274)*math.exp(-9.66*(where-predelay))
    out=np.zeros_like(x)
    for i in range(2):
        v=src[:,i]*.73+src[:,1-i]*.27
        out[:,i]=sp.oaconvolve(v,impulse[:,i])[:len(x)]
    return out*(depth*rms(src)/max(rms(out),.00001))

def amp(x,role):
    lead=role in ['lead','harmony']
    bass=role=='bass'
    v=x.mean(axis=1)
    if bass:
        a=filter(v,32,7250)
        body=eq(a,[(73,1.58,1.),(253,-2.375,.956),(1462,1.25,.85)])
        edge=filter(np.tanh(3.48*a+.058)-math.tanh(.058),102,3152)
        u=.784*body+.148*edge
        return leveler(np.column_stack((u,u)),-17.6,3.32,.0091,.125,1.311)
    a=eq(filter(v,108 if lead else 133,10500),[(392,-1.37,.86),(1848,2.63,.814)])
    drive=6.31 if lead else 2.18
    # Two stages with asymmetric bias, then a virtual 12-inch cabinet.
    q=sp.resample_poly(a,2,1)
    u=np.tanh(drive*q+.128)-math.tanh(.128)
    if lead:
        u=.386*u+.654*np.tanh(u*1.66)
    u=sp.resample_poly(u,1,2)[:len(a)]
    u=filter(u,97 if lead else 151,5567 if lead else 7108,order=3)
    u=eq(u,[(162,2.64,.79),(347,-2.24,1.04),(942,.843,.751),
            (2131,1.23,1.037),(3865,-2.,1.285),(5312,-3.6,.816)])
    z=.147*a+u*(.137 if lead else .432)
    y=np.column_stack((z,z))
    return leveler(y,-20.1,2.62,.0095,.108,2.23)

def set_rms(x,val):return x*np.float32(level(val)/max(rms(x),1.e-6))
def print_buses(name):
    folder=AUDIO/name
    session=json.loads((folder/'session.json').read_text())
    n=session['n']
    origin=session['origin']
    assert session['start']==0 and session['end']==64
    get=lambda k:read_stereo(folder/(k+'.wav'))
    def trim(x):return x[nsec(origin):nsec(128+origin)]
    def ride(keys):return envelope_sec(n,[(t+origin,g) for t,g in keys])[:,None]
    # Separate tracks are kept through the mix so that the guitarist and drummer
    # can come forward as the lens moves onto them.
    kick=get('kick')
    bass=amp(get('bass'),'bass')
    snare=get('snare')
    toms=get('toms')
    oh=get('hats')
    snare=eq(snare,[(176,1.74,1.445),(377,-1.426,.69),(1312,.71,.872),(7480,.773,.823)])
    kit=kick+1.367*snare+1.049*toms+.892*oh
    room=plate(.18*kick+1.46*snare+.84*toms+.43*oh,1.08,.015,153,9460,21)
    kit+=room*.336+plate(kit,.587,.007,170,7889,316)*.169
    kit=leveler(kit,-18.84,2.83,.022,.117,1.412,.38)
    kit=eq(kit,[(77,1.158,.952),(496,-.891,1.51),(3840,1.08,1.412),(9370,.4,.62)])
    # Kick drum and bass guitar leave a little breathing room for each other.
    key=filter(kick[:,0]**2,None,8.785,1)
    bass*=1.-np.clip(key*4.7,0,.167)[:,None]
    kit=set_rms(kit,-19.9)*ride([(0,1.),(15,1.),(48,1.032),(110,1.),(114.895,1.),
                      (115.079,1.281),(117.78,1.28),(118.234,1.017),(121,1.022),(125.15,1.036),(126.,1.06)])
    bass=set_rms(bass,-21.81)*ride([(0,.954),(17,1.),(112,1.),(116,.921),(118,.963),(126,1.044)])
    send('rhythm_section',trim(kit+bass))
    
    # Keys, rotor and the second guitar amp.
    piano=eq(filter(get('piano'),94,14286),[(315,-1.39,.612),(2113,1.756,.907)])
    ep=tint(piano,1.48)
    t=line(n/sr)
    mod=(1.+.099*np.sin(tau*3.97*t)).astype('f')
    ep[:,0]*=mod;ep[:,1]*=2.-mod
    ep=spread(.834*ep+.377*doubler(ep,.017,.812,.00238),1.376)
    ep=set_rms(ep,-27.43)*balance(.221)
    ep+=plate(ep,1.736,.033,181,9111,393)*.232
    ep*=ride([(0,1.331),(6.4,1.292),(13.34,.957),(14.,.871),(36,.984),
        (42.,1.083),(45.,.98),(52.,.951),(57,1.146),(61,1.328),(67.,1.284),(71,1.),(110,1.),
        (112,.854),(117.89,.851),(118.436,.986),(126,1.01)])
    org=filter(get('organ'),138,6031)
    rotation=tau*np.cumsum((.891+5.47*ride([(0,0),(30,0),(33,1),(38,1),(43,0),
        (60,0),(68,1),(80,1),(87,0),(100,0),(118,1),(127,1)])[:,0]).astype(np.float64))/sr
    rotor=org*.623+.542*doubler(org,.006,4.06,.000743)
    rotpan=(.373*np.sin(rotation)).astype('f')
    rotor[:,0]*=1.+rotpan;rotor[:,1]*=1.-rotpan
    org=set_rms(rotor+plate(rotor,1.181,.032,216,6109,49)*.287,-31.12)
    gtr=amp(get('rhythm'),'rhythm')
    gtr=balance(-.368)*gtr+.332*balance(.647)*doubler(gtr,.0183,.436,.001544)
    gtr+=.227*plate(gtr,1.166,.038,203,7625,53)
    gtr=set_rms(gtr,-25.85)
    gtr*=ride([(0,.886),(17,1.12),(19,1.127),(31,.937),(36,1.09),(41,1.),(45,.975),
          (85,1.),(112,1.071),(112.52,1.123),(117.8,1.12),(118.81,.955),(125.,1.001)])
    send('keys_and_rhythm',trim(ep+org+gtr))


    solo=amp(get('lead'),'lead')
    harmony=amp(get('harmony'),'harmony')
    harmony=set_rms(harmony,-32.691)
    dry=set_rms(solo,-22.587)
    dry*=ride([(0,.686),(6.7,.738),(8,.912),(12,.857),(14,.974),(19.,1.0),
               (35,1.036),(39,.864),(43,.934),(51,.911),(62,.817),(66,.882),(71.,1.),
               (80,1.),(86,.883),(91,.936),(105,1.),(111.913,1.),(112.12,1.281),(114.771,1.3),
               (115.,1.016),(117.,1.),(119.,1.064),(126.,1.044)])
    dry*=balance(-.111)
    dry+=balance(.272)*harmony
    slap=delay(filter(dry,213,4512),.112)
    lead=dry+.132*balance(.416)*slap+.119*doubler(dry,.018,.786,.001331)
    width=ride([(0,.392),(3.,.318),(8,.199),(13.,.142),(19.,.115),(39.,.224),(50.,.137),
                (61,.191),(66,.232),(71.,.13),(114.,.131),(115.,.225),(119.,.128),(126,.201)])
    e=filter(dry,270,5313)
    for j in range(3):
        e=delay(e,.377)
        lead+=e*balance(.78 if j%2==0 else -.684)*width*(.536**j)
    wet=ride([(0,.531),(8.,.452),(14.,.243),(38.,.287),(42,.466),(50.,.289),(63.,.404),
              (71.,.247),(112.,.218),(118.,.224),(124.,.286),(126.,.422)])
    lead+=plate(lead,2.082,.044,275,7049,83)*wet
    lead=eq(lead,[(564,-.718,1.04),(1182,-1.1,1.28),(2852,.718,.938)])
    send('lead_amp',trim(lead))
    print('Signals ready',flush=True)

def read_buses():
    return (read_stereo(AUDIO/'rhythm_section.wav'),read_stereo(AUDIO/'keys_and_rhythm.wav'),read_stereo(AUDIO/'lead_amp.wav'))
def music(amount=(1.,1.,1.)):
    rhythm,keys,lead=read_buses()
    x=rhythm*amount[0]+keys*amount[1]+lead*amount[2]
    x+=plate(x,1.037,.0237,131,8161,903)*.118
    x=leveler(x,-15.93,2.24,.023,.144,.984,.376)
    return eq(filter(x,25,18800),[(107,.67,.94),(517,-1.,.59),(1792,.76,1.),(7400,1.51,.81)])

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--name',default='take2')
    ap.add_argument('--mix',action='store_true')
    args=ap.parse_args()
    if not args.mix:print_buses(args.name)
    x=music()
    send('direct',x)
    sf.write(AUDIO/'board.wav',tint(x,1.66)*1.536,sr)

