"""Master delivery MP4s. Concatenate the original 4K H.264 takes without a video transcode.
Use --until 1 for the title sequence, --walk for the unbroken walk, --phone for a compact
companion, or no flags for the complete program. All durations are in whole 24p frames.
"""
from pathlib import Path
import os,sys,subprocess as sp,math,time,json,argparse,re,hashlib
import imageio_ffmpeg
from shoot import negative_for,WORK,LOGS,ROOT,plans,localtime,atomic
FF=imageio_ffmpeg.get_ffmpeg_exe()
CUTS=WORK/'conform'
PROOFS=WORK/'proofs'
FINAL=ROOT/'renders'
QC=WORK/'screening'
QC.mkdir(exist_ok=True)
SOUND=FINAL/'Northbank, After Dark.wav'
TITLE='The Landing After the Game'
MOVIE=FINAL/(TITLE+' - 4K.mp4')
LIGHT=FINAL/(TITLE+' - 1080p.mp4')
WALK=FINAL/'Follow the Music - 27 seconds - 4K.mp4'
CHAPTERS=[(0,'The St. Johns and the blue bridge'),(14,'Over the Landing and down to the docks'),
          (35,'The Riverwalk and Independent Drive'),(52,'Inside the Landing'),
          (71,'Out on the balcony'),(85,'Through the crowd'),(106,'The band on the riverfront')]
N=3072
FPS=24
SR=48000
TEXT='A 3D reconstruction of the Jacksonville Landing on Georgia-Florida Saturday night, October 27, 2018. Original score, Northbank, After Dark. The band and performance are imagined.'
def digest(path):
    with path.open('rb') as file:return hashlib.file_digest(file,'sha256').hexdigest()
def run(cmd,log):
    flags=sp.BELOW_NORMAL_PRIORITY_CLASS if os.name=='nt' else 0
    with log.open('wb') as out:
        p=sp.run(cmd,stdout=out,stderr=sp.STDOUT,creationflags=flags)
    if p.returncode:raise RuntimeError(log.read_text(encoding='utf8',errors='replace')[-1500:])
SOURCE=WORK/'reel'
def check(parts,check_source=True):
    n=0
    for path,first,last in parts:
        assert path.is_file(),path
        meta=json.loads(path.with_suffix('.json').read_text(encoding='utf8'))
        assert (meta['start'],meta['end'])==(first,last) and len(meta['frames'])==last-first+1
        assert meta['sha256']==digest(path),path
        if check_source:
            proof=negative_for(SOURCE,first)
            assert proof==negative_for(SOURCE,last)
            assert meta['source']==proof.read_text(encoding='utf8'),path
        n+=last-first+1
    return n
def metadata(label,title,chapters,secs):
    md=QC/(label+'.ffmeta')
    lines=[';FFMETADATA1','title='+title,'album='+TITLE,'comment='+TEXT,'genre=Short Film']
    for i,(s,txt) in enumerate(chapters):
        e=chapters[i+1][0] if i<len(chapters)-1 else secs
        if e<=s:continue
        lines+=['[CHAPTER]','TIMEBASE=1/1000','START='+str(int(s*1000)),'END='+str(int(e*1000)),'title='+txt]
    md.write_text('\n'.join(lines)+'\n',encoding='utf8')
    return md
def combine(parts,dest,title,chapters=(),start=0,rise=0,tail=0,clobber=False):
    n=check(parts)
    sec=n/FPS
    print('Master',title,len(parts),'pieces',n,'frames',sec,'s',flush=True)
    if dest.exists() and not clobber:raise RuntimeError('A master already exists. Review it before passing --replace.')
    label=dest.stem
    ffconcat=QC/(label+'.ffconcat')
    lines=['ffconcat version 1.0']
    for path,a,b in parts:
        assert "'" not in path.name
        rel=os.path.relpath(path,QC).replace(os.sep,'/')
        lines+=["file '"+rel+"'","duration "+f'{(b-a+1)/FPS:.12f}']
    ffconcat.write_text('\n'.join(lines)+'\n',encoding='utf8')
    md=metadata(label,title,chapters,sec)
    # Accurate audio trim in samples. All video cut points are exact multiples of 2000 samples.
    first=start*SR
    end=first+n*(SR//FPS)
    af=[f'atrim=start_sample={first}:end_sample={end}','asetpts=N/SR/TB']
    if rise:af.append(f'afade=t=in:st=0:d={rise}:curve=qsin')
    if tail:af.append(f'afade=t=out:st={sec-tail:.6f}:d={tail}:curve=hsin')
    tmp=QC/(label+'.new.mp4')
    cmd=[FF,'-hide_banner','-loglevel','info','-y','-nostdin','-stats_period','30','-nostats',
        '-f','concat','-safe','0','-i',str(ffconcat),'-i',str(SOUND),'-f','ffmetadata','-i',str(md),
        '-map','0:v:0','-map','1:a:0','-map_metadata','2','-map_chapters','2','-c:v','copy','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv',
        '-af',','.join(af),'-c:a','aac','-b:a','320k','-ar','48000','-ac','2','-aac_coder','twoloop',
        '-metadata:s:a:0','title=Northbank, After Dark','-metadata:s:a:0','handler_name=Northbank, After Dark',
        '-metadata:s:v:0','handler_name=Jacksonville 2018','-video_track_timescale','24000',
        '-movflags','+faststart+write_colr',str(tmp)]
    log=QC/(label+'.log')
    run(cmd,log)
    from inspection import verify
    report=verify(tmp,n,3840,start,chapters,full=False)
    tmp.replace(dest)
    report.update(dict(file=dest.name,source_frames=[x[0].name for x in parts],date=localtime()))
    atomic(QC/(label+'.json'),json.dumps(report,indent=2))
    print('Wrote',str(dest),dest.stat().st_size,'bytes',round(8*dest.stat().st_size/sec/1e6,3),'Mbps',flush=True)
    return dest
def compact(src,dest,clobber=False):
    if dest.exists() and not clobber:raise RuntimeError('Use --replace only if needed')
    label=dest.stem
    tmp=QC/(label+'.new.mp4')
    # One high-quality downsample for easier phone sharing. Keep the unaltered AAC and chapters.
    cmd=[FF,'-hide_banner','-y','-nostdin','-threads','3','-i',str(src),'-map','0:v:0','-map','0:a:0',
        '-map_metadata','0','-map_chapters','0','-c:a','copy','-c:v','libx264','-threads','5','-profile:v','high',
        '-level:v','4.1','-filter_threads','2','-vf','scale=1920:1080:flags=lanczos+accurate_rnd+full_chroma_int:in_color_matrix=bt709:out_color_matrix=bt709,setsar=1,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=limited',
        '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv',
        '-pix_fmt','yuv420p','-preset','slow','-crf','18.8','-maxrate','12M','-bufsize','19M',
        '-g','48','-keyint_min','24','-bf','3','-refs','4','-force_key_frames',','.join(str(t) for t,_ in CHAPTERS),
        '-x264-params','open-gop=0:force-cfr=1:aq-mode=3:aq-strength=0.83:deblock=-1,-1',
        '-video_track_timescale','24000','-movflags','+faststart+write_colr',str(tmp)]
    run(cmd,QC/(label+'.log'))
    from inspection import verify
    report=verify(tmp,N,1920,0,CHAPTERS,full=False)
    tmp.replace(dest)
    report.update(file=dest.name,date=localtime())
    atomic(QC/(label+'.json'),json.dumps(report,indent=2))
    print('Wrote',dest.name,dest.stat().st_size,flush=True)
def main():
    p=argparse.ArgumentParser()
    f=p.add_mutually_exclusive_group()
    f.add_argument('--until',type=int,choices=range(1,20))
    f.add_argument('--walk',action='store_true')
    f.add_argument('--phone',action='store_true')
    f.add_argument('--test',action='store_true')
    p.add_argument('--replace',action='store_true')
    global SOURCE
    p.add_argument('--folder',default='reel',help='Source directory within work')
    a=p.parse_args()
    if not a.folder or Path(a.folder).name!=a.folder or a.folder in ('.','..'):
        p.error('Choose a source folder within work')
    SOURCE=WORK/a.folder
    if a.phone:return compact(MOVIE,LIGHT,a.replace)
    if a.test:
        shot=PROOFS/'river_0001_0012.mp4'
        return combine([(shot,1,12)]*4,PROOFS/'test.mp4',TITLE,[(0,'One'),(1,'Two')],clobber=True)
    units=[(CUTS/('Take_%02d.mp4'%p['id']),p['start'],p['end']) for p in plans()]
    if a.walk:
        units=units[12:15]
        for i in (0,2):
            f,s,e=units[i]
            units[i]=(PROOFS/('walk_%04d_%04d.mp4'%(s,e)),s,e)
        assert units[0][1]==2041 and units[-1][2]==2688
        return combine(units,WALK,'Follow the Music',start=85,rise=.515,tail=1.038,clobber=a.replace)
    if a.until:
        subset=units[:a.until]
        e=subset[-1][-1]//FPS
        chapters=[(t,k) for t,k in CHAPTERS if t<e] if e>=14 else []
        dest=PROOFS/('Opening.mp4' if a.until==1 else 'Reel_%02d.mp4'%a.until)
        return combine(subset,dest,TITLE+'  |  Preview',chapters,tail=.683,clobber=a.replace)
    assert units[0][1]==1 and units[-1][2]==N
    return combine(units,MOVIE,TITLE,CHAPTERS,clobber=a.replace)
if __name__=='__main__':main()
