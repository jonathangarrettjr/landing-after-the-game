"""The house band. Synthesis, single-note instruments and acoustic drum microphones.
All arrangements, articulations, amps and effects are specific to this cut. No song samples.
"""
from pathlib import Path
import math, re, random, os, time
from functools import lru_cache
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[k]='1'
import numpy as np
import soundfile as sf
import scipy.signal as sp
import scipy.ndimage as ndi
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets'
VOICES=ASSETS/'instruments'
KIT=VOICES/'big-rusty-drums'/'Samples'
GTR=VOICES/'emilyguitar'
BASS=VOICES/'black-and-blue-basses'/'Samples'/'darkblack'
AUDIO=ROOT/'work'/'audio'
AUDIO.mkdir(exist_ok=True,parents=True)
sr=48000
beat=.5
pi,tau=math.pi,2*math.pi
def nsec(secs):return round(secs*sr)
def line(secs):return np.arange(nsec(secs),dtype=np.float64)/sr
def level(db):return float(10**(db/20))
def rms(x):return float(np.mean(np.square(x),dtype=np.float64)**.5)
def db(x):return 20*np.log10(max(1e-9,float(x)))
def peak(x):return float(abs(x).max())
def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)
def env(t,duration,attack=.001,release=.06):
    return smooth(t/attack)*np.exp(-4.2*np.maximum(t-duration,0.)/release)
def filter(x,lo=None,hi=None,order=2):
    if lo is not None:x=sp.sosfilt(sp.butter(order,lo,'highpass',fs=sr,output='sos').astype('f'),x,axis=0)
    if hi is not None:x=sp.sosfilt(sp.butter(order,hi,'lowpass',fs=sr,output='sos').astype('f'),x,axis=0)
    return x
def eq(x,marks):
    # Parametric bell filters. Frequencies are in Hz, gain in dB.
    sos=[]
    for center,gain,q in marks:
        a=10.0**(gain/40.)
        theta=tau*center/sr
        r=math.sin(theta)/(2*q)
        z=1+r/a
        sos.append([(1+r*a)/z,-2*math.cos(theta)/z,(1-r*a)/z,1.,-2*math.cos(theta)/z,(1-r/a)/z])
    return sp.sosfilt(np.asarray(sos,'f'),x,axis=0)
def balance(pan=0.,width=1.):
    return np.array([math.cos((pan+1)*pi/4),math.sin((pan+1)*pi/4)],'f')*np.float32(1.41421356)
def spread(x,width):
    a=x.mean(axis=1)
    return x*width+a[:,None]*(1.-width)
def cuttail(x,n):
    if len(x)<=n:return x
    out=x[:n].copy()
    tail=min(n//3,nsec(.165));out[-tail:]*=np.linspace(1,0,tail,dtype='f').reshape((tail,)+(1,)*(x.ndim-1))
    return out
def norm(x,what=.14):
    return x*np.float32(what/max(1.e-7,rms(x[:nsec(.112)])))
def hit_mic(path,gain=.14,tmax=2.):
    x,f=sf.read(path,dtype='float32')
    if x.ndim==1:x=np.column_stack((x,x))
    if f!=sr:x=sp.resample_poly(x,160,147,axis=0)
    return norm(cuttail(x,nsec(tmax)),gain)
def envelope_sec(length,points):
    j=np.arange(length,dtype='f')/sr
    return np.interp(j,*zip(*points)).astype('f')
def tint(x,color=.84):
    return np.tanh(x*color)/color

recordings={(f.stem,f.parent.name):f for f in KIT.rglob('*.flac')}
pan={'t14':-.219,'t15':.028,'t18':.247,'sn_center':.047,'sn_rims':.023,'sn_ss':-.057,'crs':.36,'cr':-.371,'k':0.}
@lru_cache(maxsize=100)
def kitpiece(name,v=1,r=1):
    tag=f'{name}_vl{v}_rr{r}'
    length=5.4 if name in ('cr','crs') else (2.9 if name.startswith('rd') else 1.642)
    def mic(which):return hit_mic(recordings[(tag,which)],.18,length)
    p=pan.get(name,-.272 if 'rd' in name else .28)
    overhead=spread(mic('oh'),.77)
    if name=='k':
        close=mic('kick')
        x=.85*close+.227*overhead
        x=eq(filter(x,32,11700),[(64,2.6,.77),(332,-4.1,.88),(3640,2.3,1.24)])
        t=line(len(x)/sr)
        x*=np.exp(-7.3*np.maximum(0.,t-.111)).astype('f')[:,None]
        body=np.sin(tau*(54*t+1.272*(1-np.exp(-t/.016)))-.511)*np.exp(-t/.073)*smooth(t/.0044)
        x+=.212*body[:,None]
        return norm(tint(x,1.64),.195)
    if name.startswith('sn'):
        a,b=mic('top'),mic('btm')
        # Snare wires pick up the opposite polarity on the other side of the head.
        x=(.65*a-.24*b)*balance(p)+.56*overhead
        x=eq(filter(x,91,16700),[(215,2.3,1.33),(742,-3.1,1.16),(3710,1.8,.72),(9490,1.25,.94)])
        x*=np.exp(-4.6*np.maximum(0.,line(len(x)/sr)-.19)).astype('f')[:,None]
        return norm(tint(x,2.15),.131 if name!='sn_ss' else .084)
    if name.startswith('t'):
        x=mic('cl')*balance(p)*.75+.42*overhead
        x=eq(filter(x,45,14230),[(125,1.6,1.11),(398,-3.6,.91),(3810,3.2,.69)])
        return norm(tint(x,1.56),.148)
    x=.422*mic('cl')*balance(p)+.73*overhead
    x=filter(x,352,17800)
    xv=eq(x,[(652,-2.7,1.12),(3815,-2.4,1.51),(11291,1.26,.8)])
    return norm(xv,.063 if name.startswith('cr') else .043)

index={s:k for k,s in enumerate('c db d eb e f gb g ab a bb b'.split())}
def midiname(stem,delta=0):
    note=stem.split('_')[0]
    return index[note[:-1]]+(int(note[-1])+1)*12+delta
glut={midiname(p.stem):p.stem.split('_')[0] for p in (GTR/'notes').glob('*.wav')}
blut={midiname(p.stem[10:],-12):p.stem[10:].split('_')[0] for p in (BASS/'reg').glob('*.wav')}
@lru_cache(maxsize=136)
def pluck_src(key,strength,rr,bass=False):
    src=(BASS/'reg'/f'darkblack_{blut[key]}_{strength}_rr1.wav' if bass else
         GTR/'notes'/f'{glut[key]}_{strength}_rr{rr}.wav')
    x,rate=sf.read(src,dtype='float32')
    assert rate==44100
    threshold=max(1.e-5,peak(x)*.019)
    first=int(np.nonzero(abs(x)>threshold)[0][0])
    offset=max(0,first-(136 if bass else 77))
    x=x[offset:offset+int(rate*4.13)]
    x-=np.mean(x)
    x=norm(x,.141 if bass else .123)
    # Interpolate from a bandlimited 3x buffer when adding a bend, fret slide or vibrato.
    return sp.resample_poly(x,3,1).astype('f')

def pluck(note,dur=1.,vel=1.,rr=1,bass=False,bend=0.,lift=0.,dip=0.,vib=0.,attack=.0013,rel=.07,detune=0.,finger=0):
    duration=dur*beat
    table=blut if bass else glut
    key=min(table,key=lambda n: (abs(n-note),-n))
    x=pluck_src(key,'f' if vel>=.79 else 'mf',rr if not bass else 1,bass)
    t=line(duration+rel*1.74)
    pitch=detune+(note-key)
    if vib:
        pitch=pitch+vib*smooth((t-.134)/.119)*np.sin(tau*t*(5.64+.284*rr)+.86)
    if lift:pitch=pitch+lift*(1.-smooth(t/min(.124,duration*.61)))
    if bend:pitch=pitch+bend*smooth((t-.026)/min(.241,duration*.5))
    if dip:
        v=min(.075,duration*.376)
        pitch=pitch+dip*smooth((t-duration+v)/(v+.016))
    step=(3*44100/sr)*np.exp2(pitch/12.)
    if np.isscalar(step):pos=t*sr*step
    else:pos=np.cumsum(step)-step[0]
    ix=np.minimum(len(x)-2,np.maximum(0,pos.astype('int32')))
    frac=pos-ix
    y=(x[ix]*(1.-frac)+x[ix+1]*frac)*(pos<len(x)-1)
    y*=env(t,duration,attack,rel)
    if finger:y*=.31+.69*smooth(t/.011)
    return (y*vel).astype('f')


@lru_cache(maxsize=60)
def noise_src(bass,no,rr):
    path=BASS/'ghost'/f'darkblack_a{no}_ghost_f_rr{rr}.wav' if bass else GTR/'noises'/f'{no}_rr{rr}.wav'
    x,rate=sf.read(path,dtype='float32')
    return norm(sp.resample_poly(x,160,147),.068)
def electric(n,dur,v,key=0):
    """Tine piano and a dark console organ for the chorus."""
    hz=440.*(2**((n-69)/12.))
    length=beat*dur
    tail=.731 if not key else .39
    t=line(length+tail*1.51)
    ph=tau*t*hz
    if not key:
        a=1.15+.018*(n-51)
        fm=(1.37*v*np.exp(-t*a*7.76)+.26*np.exp(-t*2.15*a))*np.sin(ph*2.001)
        main=np.sin(ph+fm)+.044*np.sin(2.012*ph+fm*.53)+.077*np.sin(ph*1.0015+.32+.36*fm)
        tine=.225*np.sin(4.027*ph+.39*np.sin(2.078*ph))*np.exp(-13.85*t)
        reed=.212*np.sin(2.0065*ph+.19+.29*np.cos(ph*3))*np.exp(-1.98*t)
        bell=.076*np.sin(6.51*ph+1.7*np.sin(ph*2.002))*np.exp(-11.8*t)
        u=(main+reed+tine+bell)*np.exp(-.423*t*(.796+a*.205))
        u*=env(t,length,.0055,tail)
    else:
        wobble=.153*np.sin(tau*5.63*t+.06*n)
        w=ph+wobble
        u=(np.sin(w)+.513*np.sin(w*2+.23)+.411*np.sin(w*3+.6)+.19*np.sin(w*4)+
           .28*np.sin(w*6+.412)*np.exp(-3.64*t)+.093*np.sin(.5*w))
        u*=env(t,length,.072,tail)
    return (u*.174*v).astype('f')

class Session:
    def __init__(self,start=0,end=64,seed=102718):
        self.start=start;self.end=end
        self.rng=random.Random(seed)
        self.leadin=.692
        self.n=nsec((end-start)*2.+self.leadin+2.69)
        self.origin=self.leadin-start*2.
        self.stems={}
        self.book=[]
        self.count={}
    def off(self,t=0.,slop=.004,sw=.009):
        swing=sw if round(4*t)%2==1 else 0.
        return self.rng.uniform(-slop,slop)+swing
    def take(self,k):
        i=self.count.get(k,self.rng.randrange(2))%2+1
        self.count[k]=i
        return i
    def stem(self,k):
        if k not in self.stems:self.stems[k]=np.zeros((self.n,2),np.float32)
        return self.stems[k]
    def put(self,tag,b,s,gain=1.,pan=0,ofs=0.):
        first=nsec(self.origin+b*beat+ofs)
        lo=max(0,first);hi=min(self.n,first+len(s))
        if hi>lo:
            buf=s[lo-first:hi-first]
            if s.ndim==1:buf=buf[:,None]
            self.stem(tag)[lo:hi]+=buf*(gain*balance(pan))
    def drum(self,b,name,v,g=1.,seed=None,choke=None,delta=0):
        bus='hats' if name.startswith(('ht','cr','rd')) else 'kick' if name=='k' else 'toms' if name.startswith('t') else 'snare'
        wav=kitpiece(name,v,self.take(name) if seed==None else seed)
        if choke:
            n=nsec(choke*beat);l=min(len(wav),n+nsec(.082))
            wav=wav[:l].copy()
            if l>n:wav[n:]*=np.exp(-np.arange(l-n)/939.).astype('f')[:,None]
        late=(.002,.003) if bus=='kick' else (.0026,.004) if bus=='snare' else (.0006,.0045)
        swing=self.off(b,late[1],.00981)+late[0]+delta
        self.put(bus,b,wav,g*self.rng.uniform(.934,1.026),ofs=swing)
        self.book.append((round(beat*b+swing,4),bus,name,round(g,2)))
    def low(self,b,n,d=.764,g=.84,pre=0.,fall=0.,bend=0.,lag=0.):
        v=pluck(n,d,g,bass=True,lift=pre,bend=bend,dip=fall,detune=self.rng.uniform(-.021,.014),attack=.001,rel=.055 if d<.26 else .116)
        ofs=self.off(b,.005,.0091)+.0017+lag
        self.put('bass',b,v,ofs=ofs)
        self.book.append((round(beat*b+ofs,4),'bass',n,round(g,2)))
    def ghost(self,b,g=.55):
        x=noise_src(True,self.rng.choice((2,3)),self.take('ghost'))[:nsec(.141)]
        self.put('bass',b,cuttail(x,nsec(.121)),g,ofs=self.off(b,.0035))
    def keys(self,b,notes,d=1.,g=1.,organ=False,roll=.009):
        for i,n in enumerate(notes):
            y=electric(n,d*self.rng.uniform(.935,1.05),g*self.rng.uniform(.847,1.065),int(organ))
            self.put('organ' if organ else 'piano',b,y,1./max(1,len(notes))**.49,
                     pan=max(-.61,min(.57,(n-65.)*.0216)),ofs=roll*i+self.off(b,.0049))
    def strum(self,b,notes,d=.41,g=.77,up=False,roll=.006,delta=0.,oct=0):
        if up:notes=notes[::-1]
        for j,p in enumerate(notes):
            n=p+oct
            wav=pluck(n,d*self.rng.uniform(.89,1.044),g*self.rng.uniform(.824,1.086),self.take(n),
                detune=self.rng.uniform(-.037,.038),rel=.041 if d<.3 else .122)
            self.put('rhythm',b,wav,1./len(notes)**.543,pan=self.rng.uniform(-.059,.061),
                     ofs=self.off(b,.0025)+delta+(j-.451)*roll)
        self.book.append((round(beat*b+delta,4),'chords',notes,round(g,2)))
    def scratch(self,b,g=.39,finger=False):
        x=noise_src(False,'fingering1' if finger else 'muted1',self.rng.randint(1,3))
        self.put('rhythm',b,cuttail(x,nsec(.119)),g,ofs=self.off(b))
    def lead(self,b,n,d,g=.88,lift=0.,bend=0.,dive=0.,vib=.125,slur=False,lag=0.,harm=False,swell=0.):
        note=pluck(n,d,g,self.take(('lead',n)),bend=bend,lift=lift,dip=dive,vib=vib,
            detune=self.rng.uniform(-.022,.024),rel=.097 if d<.535 else .225,finger=slur)
        if swell:
            note*=smooth(line(len(note)/sr)/swell).astype('f')
        off=self.off(b,.006,.011)+lag
        self.put('harmony' if harm else 'lead',b,note,ofs=off)
        self.book.append((round(beat*b+off,4),'gtr2' if harm else 'lead',n,round(g,2)))
    def serialize(self,name):
        import json
        folder=AUDIO/name;folder.mkdir(exist_ok=True)
        for k,x in self.stems.items():
            sf.write(folder/(k+'.wav'),x,sr,subtype='FLOAT')
            print('recorded',k,'rms',round(db(rms(x)),1),'peak',round(db(peak(x)),1),flush=True)
        data=dict(start=self.start,end=self.end,origin=self.origin,n=self.n,
            tracks=list(self.stems),events=sorted(self.book,key=lambda item:item[0]))
        (folder/'session.json').write_text(json.dumps(data,indent=1),encoding='utf8')
        return folder
