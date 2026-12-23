"""Resume-safe native Blender render runner. Run with the same Python used to start this project.
A shot is a group of marker-bound frames. This runner stores individual RGB PNGs.
Camera cuts, character animation and geometry are evaluated by Blender.
"""
from pathlib import Path
import json, os, re, struct, time, ctypes, subprocess as sp
import sys, argparse, hashlib, shutil, contextlib, datetime, binascii

ROOT=Path(__file__).resolve().parent.parent
WORK=ROOT/'work'
HERE=ROOT/'scripts'
LOGS=WORK/'logs'
LOGS.mkdir(exist_ok=True,parents=True)
BLENDER=Path(os.environ.get('BLENDER') or shutil.which('blender') or (r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'))
def localtime():
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
def load_json(file):
    with file.open('r',encoding='utf-8-sig') as fp:return json.load(fp)
def atomic(file,txt):
    tmp=file.with_suffix('.tmp-'+str(os.getpid()))
    tmp.write_text(txt,encoding='utf-8')
    os.replace(tmp,file)
def filelog(path,txt):
    with path.open('a',encoding='utf-8') as f:f.write(txt.strip()+'\n')
def complete(path,deep=False):
    """Test both structural delimiters. Optionally verify every payload CRC."""
    try:
        if path.stat().st_size<16000:return False
        with path.open('rb') as fp:
            if fp.read(8)!=b'\x89PNG\r\n\x1a\n':return False
            if fp.read(8)!=b'\0\0\0\rIHDR':return False
            dims=struct.unpack('>II',fp.read(8))
            if dims!=(3840,2160):return False
            if deep:
                fp.seek(8)
                while True:
                    hdr=fp.read(8)
                    if len(hdr)!=8:return False
                    n,chunk=struct.unpack('>I4s',hdr)
                    if n>128*1024*1024:return False
                    buf=fp.read(n);check=fp.read(4)
                    if len(buf)!=n or len(check)!=4:return False
                    if struct.unpack('>I',check)[0]!=binascii.crc32(buf,binascii.crc32(chunk)):return False
                    if chunk==b'IEND':return fp.read(1)==b''
            fp.seek(-12,2)
            return fp.read()==b'\0\0\0\0IEND\xaeB\x60\x82'
    except (OSError,struct.error):return False
def photo(folder,f):
    return folder/f'JAX_{f:04d}.png'
def intervals(seq,limit):
    series=[]
    for f in seq:
        if not series or series[-1][1]!=f-1 or f-series[-1][0]>=limit:series.append([f,f])
        else:series[-1][1]=f
    return series
def sleep_protection(on):
    # System-required only for the life of the rendering thread. Display may turn off.
    if os.name!='nt':return
    flags=ctypes.c_uint32(0x80000001 if on else 0x80000000)
    if not ctypes.windll.kernel32.SetThreadExecutionState(flags):
        print('No temporary sleep protection available',flush=True)
def monitor_device():
    exe=shutil.which('nvidia-smi')
    if not exe:return {}
    try:
        proc=sp.run([exe,'--query-gpu=name,temperature.gpu,memory.used,memory.total,power.draw,utilization.gpu',
            '--format=csv,noheader,nounits'],timeout=3,capture_output=True,text=True,check=False)
        value=[v.strip() for v in proc.stdout.splitlines()[0].split(',')]
        return dict(zip(['gpu','temp','MiB','totalMiB','watts','load'],value))
    except (OSError,IndexError,ValueError,sp.TimeoutExpired): return {}
def plans():
    cuts=load_json(HERE/'shots.json')
    assert cuts[0]['start']==1 and all(a['end']+1==b['start'] for a,b in zip(cuts,cuts[1:]))
    return cuts
def resolve(p):
    return (ROOT/p).resolve()
def negative_for(folder,frame):
    """Keep a continuous record of which signed build shot each take."""
    result=folder/'negative.txt'
    for item in sorted(folder.glob('negative_[0-9][0-9][0-9][0-9].txt')):
        if int(item.stem.split('_')[1])<=frame:result=item
    return result
def monitor_shot(args,folder,source,cut,left,right,attempt):
    logname=f"{args.folder}_{cut['id']:02d}_{left:04d}_{right:04d}_{attempt}.log"
    logfile=LOGS/logname
    cmd=[str(BLENDER),'-b','--factory-startup','--python-exit-code','1',str(source),
         '-P',str(HERE/'negative.py'),'--','@'+args.folder,f"samples={cut['spp']}",*cut.get('options',[]),
         f'{left}-{right}']
    print(localtime(),str(cut['id']).zfill(2),cut['name'],left,right,'samples',cut['spp'],'log',logname,flush=True)
    start=prev=time.monotonic()
    count=0
    env=os.environ.copy()
    env.pop('PYTHONPATH',None)
    env['PYTHONUTF8']='1'
    env['PYTHONIOENCODING']='utf-8'
    with logfile.open('a',encoding='utf-8',buffering=1) as log:
        print(localtime(),' '.join(cmd),file=log)
        with sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.STDOUT,text=True,encoding='utf-8',errors='replace',
                      env=env,bufsize=1,cwd=ROOT) as p:
            for item in p.stdout:
                log.write(item)
                m=re.match(r'^Written (\d+) ([\d.]+)',item)
                if not m:continue
                frame,duration=int(m[1]),float(m[2])
                now=time.monotonic()
                delta=round(now-prev,3)
                prev=now;count+=1
                data={'time':localtime(),'frame':frame,'shot':cut['id'],'name':cut['name'],'spp':cut['spp'],
                    'frame_s':duration,'wall_s':delta,'total_s':round(now-start,2),'mean_s':round((now-start)/count,2),
                    'from':left,'to':right,'log':logname}
                if count==1 or frame%24==0 or frame==right:
                    data['devices']=monitor_device()
                    data['diskGB']=round(shutil.disk_usage(folder).free/1e9,2)
                atomic(WORK/(args.folder+'-current.json'),json.dumps(data,ensure_ascii=False))
                filelog(LOGS/(args.folder+'-times.jsonl'),json.dumps(data,ensure_ascii=False))
                if count in (1,2) or frame%24==0 or frame==right:
                    print(data['time'],f'{frame:04d}',f'{duration:.2f}s',data['mean_s'],'avg',flush=True)
            return p.wait()
def main():
    pa=argparse.ArgumentParser()
    pa.add_argument('--blend',default='work/Performance Master.blend')
    pa.add_argument('--folder',default='reel')
    pa.add_argument('--start',type=int,default=1)
    pa.add_argument('--end',type=int,default=plans()[-1]['end'])
    pa.add_argument('--batch',type=int,default=144)
    pa.add_argument('--shots',nargs='+',type=int)
    pa.add_argument('--inspect',action='store_true')
    pa.add_argument('--splice',action='store_true',help='Begin a new build at the start of an unrendered shot')
    pa.add_argument('--crc',action='store_true')
    args=pa.parse_args()
    assert re.fullmatch('[a-zA-Z0-9_-]+',args.folder)
    source=resolve(args.blend)
    folder=WORK/args.folder
    folder.mkdir(exist_ok=True)
    queued=[x for x in plans() if (not args.shots or x['id'] in args.shots)
            and x['start']<=args.end and x['end']>=args.start]
    assert queued
    def todo(c,strict=False):
        return [f for f in range(max(args.start,c['start']),min(args.end,c['end'])+1)
                if not complete(photo(folder,f),strict)]
    if args.inspect:
        remaining=0
        for q in queued:
            l=todo(q,args.crc);print(q['id'],q['name'],len(l),'to render',intervals(l,4096))
            remaining+=q['expected']*len(l)
        print('Remaining hours at planned sampling',round(remaining/3600,3))
        return
    assert BLENDER.is_file() and source.is_file() and source.is_relative_to(ROOT)
    renderid=f"{source.relative_to(ROOT)} | {source.stat().st_mtime_ns} | {source.stat().st_size}"
    checkfile=negative_for(folder,args.start)
    if args.splice:
        if args.start<=1 or args.start!=queued[0]['start'] or not checkfile.is_file():
            raise RuntimeError('Begin at a cut following a completed range')
        if not complete(photo(folder,args.start-1),True):raise RuntimeError('Previous range is incomplete')
        checkfile=folder/f'negative_{args.start:04d}.txt'
        if not checkfile.exists() and any(int(p.stem.split('_')[-1])>=args.start for p in folder.glob('JAX_????.png')):
            raise RuntimeError('Destination range already has frames')
    if checkfile.exists():
        if checkfile.read_text(encoding='utf-8')!=renderid:raise RuntimeError('Use the build recorded for the requested range')
    else:atomic(checkfile,renderid)
    if checkfile!=negative_for(folder,args.end):
        raise RuntimeError('Request each recorded build separately')
    request=WORK/(args.folder+'-hold.txt')
    print('Rendering',renderid,flush=True)
    sleep_protection(True)
    try:
        for c in queued:
            failures={}
            while True:
                c=next(q for q in plans() if q['id']==c['id'])
                pending=todo(c)
                if not pending:break
                if request.exists():return print('Held between ranges',flush=True)
                if shutil.disk_usage(folder).free < 16_000_000_000:raise RuntimeError('Less than 16 GB free')
                a,b=intervals(pending,args.batch)[0]
                issue=failures.get(a,0)+1
                if issue>3:raise RuntimeError(f'Frame {a} failed three times')
                failures[a]=issue
                rc=monitor_shot(args,folder,source,c,a,b,issue)
                skipped=[]
                for n in range(a,b+1):
                    path=photo(folder,n)
                    if complete(path,True):continue
                    skipped.append(n)
                    if path.exists():
                        dest=WORK/'partial'
                        dest.mkdir(exist_ok=True)
                        path.rename(dest/(path.name+'.'+str(time.time_ns())))
                if rc or skipped:
                    print('Exited',rc,'incomplete frames',skipped[:5],flush=True)
                if issue==3 and skipped:raise RuntimeError('Please check the last log')
            print('READY',localtime(),c['id'],c['name'],flush=True)
    finally:
        sleep_protection(False)
    print('Finished all requested frames',localtime(),flush=True)
if __name__=='__main__':main()
