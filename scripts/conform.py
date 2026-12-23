"""Finish one or more complete 24p shots. The Blender source frames are read-only.
Windows example with the dependencies on PYTHONPATH
    python scripts/conform.py 1 2 3
"""
from pathlib import Path
import sys,os,subprocess as sp,datetime,json,hashlib,argparse,math,time
import imageio_ffmpeg
import numpy as np
import cv2 as cv
from shoot import negative_for,WORK,LOGS,ROOT,plans,localtime,photo,complete,atomic
from grade import grade,read
from temporal import Cleaner
from titles import add as title,smooth

FF=imageio_ffmpeg.get_ffmpeg_exe()
SOURCE=WORK/'reel'
OUT=WORK/'conform'
FOLD=WORK/'proofs'
OUT.mkdir(exist_ok=True)
FOLD.mkdir(exist_ok=True)
# 7 to 9 and 13 to 15 are continuations of the same two camera moves.
JOIN={1248,1440,2184,2544}
W,H,FPS=3840,2160,24
TOTAL=3072

def encode_cmd(file,crf=14.85,preset='slow',fps=FPS,threads=5,high=False):
    enc='bgr48le' if high else 'bgr24'
    flags='lanczos+accurate_rnd+full_chroma_int'
    vf='scale=out_color_matrix=bt709:in_range=pc:out_range=tv:flags='+flags+',format=yuv420p,setsar=1,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=limited'
    args=[FF,'-hide_banner','-loglevel','warning','-y','-nostdin','-threads','1',
        '-f','rawvideo','-pixel_format',enc,'-video_size',f'{W}x{H}','-framerate',str(fps),
        '-i','pipe:0','-filter_threads','2','-vf',vf,'-an',
        '-c:v','libx264','-preset',preset,'-crf',str(crf),'-threads',str(threads),'-profile:v','high',
        '-level:v','5.1','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709',
        '-color_primaries','bt709','-color_range','tv','-chroma_sample_location','left',
        '-bf','3','-refs','4','-g','48','-keyint_min','48','-sc_threshold','0',
        '-x264-params','open-gop=0:force-cfr=1:aq-mode=3:aq-strength=0.82:deblock=-1,-1:rc-lookahead=33',
        '-maxrate','112M','-bufsize','140M','-video_track_timescale','24000',
        '-movflags','+faststart+write_colr',str(file)]
    return args

def open_pipe(args):
    flags=sp.BELOW_NORMAL_PRIORITY_CLASS if os.name=='nt' else 0
    return sp.Popen(args,stdin=sp.PIPE,stdout=sp.DEVNULL,creationflags=flags)

def display(frame,src,titlecard=True,fade=True):
    # Keep a float working buffer until output.
    x=grade(src,sharp=.88,overlay=True)
    if titlecard and frame<182:x=title(x,frame)
    if fade:
        v=(frame-1)/FPS
        envelope=smooth(v/.81)*smooth((TOTAL-frame)/(FPS*.86))
        if envelope<1:x*=envelope
    return x

def compatible(file,expected):
    probe=cv.VideoCapture(str(file))
    if not probe.isOpened():return False
    a=tuple(int(round(probe.get(i))) for i in (3,4,5,7))
    valid=probe.read()[0] and a==(W,H,FPS,expected)
    probe.release()
    return valid

def stats(x):
    # Tiny samples are for checking continuity, not rendering.
    lin=cv.resize(x,(256,144),interpolation=cv.INTER_AREA)
    y=cv.cvtColor(lin,cv.COLOR_BGR2GRAY)
    return lin,y
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def validate_src(first,last):
    for k in range(first,last+1):
        if not complete(photo(SOURCE,k)):return False
    return True
def finish(cut,args):
    tic=time.monotonic()
    ci=cut['id']
    f1,f2=cut['start'],cut['end']
    isproof=isinstance(args.span,list)
    dest=OUT/f'Take_{ci:02d}.mp4'
    if isproof:
        f1=max(f1,args.span[0]);f2=min(f2,args.span[1])
        if f2<f1:return
        dest=FOLD/f'{args.name}_{f1:04d}_{f2:04d}.mp4'
    meta=dest.with_suffix('.json')
    mtimefile=negative_for(SOURCE,f1)
    assert mtimefile==negative_for(SOURCE,f2)
    if dest.is_file() and meta.is_file() and not args.replace:
        data=json.loads(meta.read_text(encoding='utf8'))
        assert data['source']==mtimefile.read_text(encoding='utf8')
        assert compatible(dest,f2-f1+1) and digest(dest)==data['sha256']
        print('Already finished',dest.name,flush=True)
        return
    print('Finishing',dest.name,f1,'to',f2,localtime(),flush=True)
    a0=f1-int(f1-1 in JOIN);a1=f2+int(f2 in JOIN)
    if not validate_src(a0,a1):
        print('Waiting for coverage through',a1,flush=True)
        return
    cleaner=Cleaner(amount=args.amount)
    logs=[]
    def img(f):
        # Keep 16-bit RGB source renders accurate through filtering and titles.
        raw=read(photo(SOURCE,f))
        if raw.dtype==np.uint16:
            x=raw.astype('f')
            x*=1./257.
            return x
        return raw
    tmp=dest.with_name(dest.stem+'.writing.mp4')
    prev=None;previous_tiny=None
    if a0<f1:prev=img(a0)
    curr=img(f1)
    settings=encode_cmd(tmp,args.crf,args.preset,threads=args.threads,high=args.deep)
    proc=open_pipe(settings)
    try:
        for k in range(f1,f2+1):
            s0=time.perf_counter()
            after=img(k+1) if k<a1 else None
            # Rig 17 cuts from the bass to the drum kit on the snare.
            # Never blend across that boundary, even in a partial render.
            out=cleaner.process(curr,None if k==2797 else prev,None if k==2796 else after)
            raw=display(k,out,not args.clean,not args.clean)
            if args.walk:
                assert args.span and f1>=2041 and f2<=2688
                raw*=smooth((k-2041)/14.)*smooth((2688-k)/22.)
            if args.deep:
                sent=np.clip(raw*257.+.5,0,65535).astype('<u2')
            else:
                sent=np.clip(raw+.5,0,255).astype('uint8')
            if k in args.proof:
                cv.imwrite(str(FOLD/f'raw_{k:04d}.png'),np.clip(raw+.5,0,255).astype('uint8'))
            tiny,y=stats(raw)
            contrast=float(y.std())
            distance=None if previous_tiny is None else float(np.abs(tiny-previous_tiny).mean())
            diff=0 if previous_tiny is None else round(distance,4)
            previous_tiny=tiny
            assert np.isfinite(contrast)
            if 2*FPS<k<TOTAL-1*FPS and (not args.walk or 2056<=k<=2665):assert contrast>9 and y.mean()>7.,(k,contrast,y.mean())
            if k%24==0 or k in (f1,f2) or (isproof and k%4==0):
                print(k,round(time.monotonic()-tic,2),'s','contrast',round(contrast,2),'step',diff,flush=True)
            n=proc.stdin.write(memoryview(sent).cast('B'))
            assert n==sent.nbytes
            prev=curr;curr=after
            logs.append(dict(frame=k,avg=round(float(y.mean()),3),std=round(contrast,3),delta=diff,cost=round(time.perf_counter()-s0,3)))
            del sent,out,raw
    finally:
        proc.stdin.close()
        rc=proc.wait()
    assert rc==0 and compatible(tmp,f2-f1+1),rc
    tmp.replace(dest)
    data=dict(shot=ci,start=f1,end=f2,date=localtime(),name=cut['name'],
        source=mtimefile.read_text(encoding='utf8'),elapsed=round(time.monotonic()-tic,2),
        amount=args.amount,cmd=settings,frames=logs,sha256=digest(dest))
    atomic(meta,json.dumps(data,indent=1))
    print('Ready',dest.name,round(dest.stat().st_size*8*FPS/(f2-f1+1)/1e6,3),'Mb/s',data['elapsed'],'s',flush=True)
    return dest
def main():
    pa=argparse.ArgumentParser()
    global SOURCE
    pa.add_argument('--folder',default='reel',help='Source directory within work')
    pa.add_argument('cuts',type=int,nargs='*')
    pa.add_argument('--span',type=int,nargs=2)
    pa.add_argument('--amount',type=float,default=.84)
    pa.add_argument('--preset',default='slow')
    pa.add_argument('--crf',type=float,default=14.85)
    pa.add_argument('--threads',type=int,default=5)
    pa.add_argument('--name',default='proof')
    pa.add_argument('--proof',type=int,nargs='*',default=[])
    pa.add_argument('--deep',action='store_true')
    pa.add_argument('--replace',action='store_true')
    pa.add_argument('--walk',action='store_true')
    pa.add_argument('--clean',action='store_true')
    args=pa.parse_args();cv.setNumThreads(3)
    if not args.folder or Path(args.folder).name!=args.folder or args.folder in ('.','..'):
        pa.error('Choose a source folder within work')
    SOURCE=WORK/args.folder
    assert not args.clean or args.span
    assert args.name.isidentifier()
    if os.name=='nt':
        import ctypes
        kernel=ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype=ctypes.c_void_p
        kernel.SetPriorityClass.argtypes=(ctypes.c_void_p,ctypes.c_uint32)
        try:kernel.SetPriorityClass(kernel.GetCurrentProcess(),0x4000)
        except OSError:pass
    for c in plans():
        if args.cuts and c['id'] not in args.cuts:continue
        finish(c,args)
if __name__=='__main__':main()
