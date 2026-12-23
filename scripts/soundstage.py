"""Final stereo render of Northbank, After Dark. The event soundtrack is original.
All camera proximity, room sound, crowd changes and dynamic moves are mixed here.
"""
import sys,argparse,json,subprocess as spx
import imageio_ffmpeg
from place import *
EXPORT=ROOT/'renders'
EXPORT.mkdir(parents=True,exist_ok=True)
NAME='Northbank, After Dark'
def measure(path):
    ff=imageio_ffmpeg.get_ffmpeg_exe()
    result=spx.run([ff,'-hide_banner','-nostats','-threads','2','-i',str(path),'-vn','-af',
        'loudnorm=I=-14:TP=-1.5:LRA=10:print_format=json','-f','null','-'],capture_output=True,text=True)
    try:data=json.loads(result.stderr[result.stderr.rfind('{'):result.stderr.rfind('}')+1])
    except Exception:raise RuntimeError(result.stderr[-900:])
    return float(data['input_i']),float(data['input_tp']),float(data['input_lra'])

def perspective():
    direct=read_stereo(AUDIO/'direct.wav')
    # Air, PA and the long return from the concave wall of the court.
    near=plate(direct,1.547,.043,137,7627,102718)
    slap=(delay(filter(direct,138,4610),.086)*balance(-.462)
        +delay(filter(direct,148,6754),.121)*balance(.617))*.5
    lobby=plate(direct,1.94,.032,108,4618,1028)
    # Preserve the upper midrange when the music is more about score than position.
    dry=curve([(0,.704),(6.,.81),(8.12,.923),(13.68,.827),(14.,.953),
          (22.91,.912),(23.46,.824),(27.421,.869),(33.,.964),(35.,.893),
          (38.78,.862),(39.342,.789),(44.69,.69),(45.32,.527),
          (48.844,.523),(51.763,.589),(52.313,.533),(56.106,.551),(59.82,.62),
          (62.328,.679),(65.72,.746),(66.244,.579),(69.528,.581),
          (70.681,.657),(71.062,.961),(75.9,.921),(78.677,.946),(79.204,.846),
          (84.741,.892),(85.215,.566),(87.027,.626),(89.46,.742),
          (91.82,.801),(98.832,.866),(104.73,.979),(105.92,1.011),
          (110.,1.019),(112.,1.076),(115.,1.067),(118.,1.059),(121.63,1.078),
          (122.26,1.022),(125.862,1.028),(126.48,.936),(127.74,.798)])
    # Frequencies fade as the overhead cover and glass come between us and the stage.
    openness=curve([(0,.574),(6.081,.79),(8.196,.873),(14.,1.),
        (22.88,.918),(23.361,.657),(27.364,.743),(33.32,.97),(35.38,.776),(39.,.785),
        (44.71,.843),(45.32,.443),(48.23,.297),(51.448,.39),
        (52.473,.231),(57.153,.32),(60.4,.369),(64.35,.626),(65.71,.708),
        (66.496,.361),(69.781,.269),(70.71,.291),(71.193,.91),
        (77.881,.89),(79.458,.73),(84.691,.779),(85.274,.281),(87.613,.391),
        (89.771,.624),(95.83,.712),(102.628,.937),(106.039,.974),
        (111.72,.986),(112.09,1.),(122.,1.),(126,.926)])
    walls=curve([(0,.149),(21.,.134),(23.,.244),(35,.231),(39.,.164),(45,.17),
             (47.67,.441),(51.66,.489),(52.79,.831),(60.522,.721),(64.917,.53),
             (66.531,.822),(70.235,.73),(71.145,.291),
             (78.968,.311),(79.606,.478),(84.826,.374),(85.217,.822),(90.921,.393),
             (96.374,.313),(104.72,.24),(112.,.142),(122.,.166),(127.9,.314)])
    muffle=sp.sosfiltfilt(sp.butter(2,1947,btype='lowpass',fs=sr,output='sos').astype('f'),direct,axis=0)
    band=(direct*openness+(1.-openness)*muffle)*dry
    band+=(near*.446+slap*.522)*(1.344-.907*dry)*.519
    band+=lobby*walls*.308
    return band
def limiter(x,ceiling=.835):
    """Short lookahead peak gain with a slower recovery, linked in stereo."""
    # Test inter-sample maxima before shaping gain. Overlap each block by 32 samples.
    z=np.empty(len(x),'f')
    for i in range(0,len(x),sr*5):
        a=max(0,i-32);j=min(len(x),i+sr*5)
        y=sp.resample_poly(x[a:j+32],4,1,axis=0)
        z[i:j]=np.max(abs(y[4*(i-a):4*(j-a)]).reshape(j-i,8),axis=1)
    v=ndi.maximum_filter1d(z,nsec(.0095)+1,mode='nearest')
    target=np.minimum(1.,ceiling/np.maximum(.01,v))
    n=48
    a=target.reshape(-1,n).min(axis=1)
    aa=math.exp(-.001/.092)
    gain=1.
    for k,u in enumerate(a.tolist()):
        gain=min(u,u+aa*(gain-u))
        a[k]=gain
    z=np.interp(np.arange(len(x))/n,np.arange(len(a)),a).astype('f')
    z=ndi.uniform_filter1d(z,nsec(.004)+1,mode='nearest')
    return x*z[:,None]

def bounce(x,gain=.71,ceiling=.811):
    x=leveler(filter(x,26,19550),-15.634,1.748,.034,.234,.713,.318)
    x=eq(x,[(63,.37,.85),(392,-.64,.64),(5754,.718,.914),(12000,.512,.67)])
    x*=np.float32(gain)
    x=np.tanh(x*.817)/.817
    x=limiter(x,ceiling)
    return x
def locations():
    band=perspective()
    room=read_stereo(AUDIO/'audience.wav')
    fx=read_stereo(AUDIO/'surroundings.wav')
    fx=leveler(tint(fx,4.925),-26.87,2.633,.0031,.081,.81,.51)
    fx*=curve([(0,.895),(9.,.927),(23.,.736),(29,.818),(41,.783),(45,.921),
               (53.,1.021),(60.,1.),(66.,.916),(70.,1.),(88.,.931),(95.,1.)])
    room*=curve([(0,.861),(25.,.851),(32.,.991),(35.,.899),(45.371,.902),(50.45,.82),
            (61.381,.862),(66.173,.883),(70.992,.945),(78.862,.841),(81.817,.986),
            (85.17,.902),(89.173,.842),(96.,.778),(102.78,.857),(110.613,.886),
            (117.,.762),(121.796,.953),(124.376,.978),(126.,1.097),(127.76,1.218)])
    # Spread the lap into the distance as the opening crane lifts away from the water.
    water=sound('Waves')
    fx*=curve([(0,.263),(4.,.459),(7.94,1.)])
    for k,(offset,start,speed,pol) in enumerate([(15.,-.333,.891,-.477),(4.,-1.281,.684,.573),(26.79,-2.191,.783,.021)]):
        foam=bed(water,start,8.75,offset,-42.73,.721,4.873,pol,pol*.83,speed,49,1334,k==0)
        put(fx,tint(foam,15.),start)
    distant=bed(sound('Cheers'),0,9.7,53.23,-43.351,.68,3.45,.143,.491,.907,191,1501)
    room[:len(distant)]+=distant
    from footsteps import mix as close_shoes
    return band,room,close_shoes(fx)

def build(gain=1.,clapping=1.,steps=1.,usecache=False):
    if not usecache:
        band,room,fx=locations()
        send('band_from_camera',band);send('people',room);send('foley',fx)
    else:
        band,room,fx=[read_stereo(AUDIO/(n+'.wav')) for n in ('band_from_camera','people','foley')]
    master=band+room*clapping+fx*steps
    master=bounce(master,gain)
    t=line(128.)
    fade=smooth(t/.147)*smooth((128.-t)/.768)
    master*=fade[:,None]
    return master
def export(master,path):
    assert master.shape==(6144000,2)
    assert np.isfinite(master).all()
    sf.write(path,master,sr,subtype='PCM_24')
    lufs,tp,lra=measure(path)
    print(path.name,'integrated',lufs,'LUFS. True peak',tp,'dBTP. Loudness range',lra,'LU.',flush=True)
    return lufs,tp,lra

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--gain',type=float,default=1.24)
    p.add_argument('--voices',type=float,default=1.)
    p.add_argument('--steps',type=float,default=1.)
    p.add_argument('--cached',action='store_true')
    p.add_argument('--name',default='listen')
    p.add_argument('--save',action='store_true')
    args=p.parse_args()
    x=build(args.gain,args.voices,args.steps,args.cached)
    export(x,EXPORT/(NAME+'.wav') if args.save else AUDIO/(args.name+'.wav'))
