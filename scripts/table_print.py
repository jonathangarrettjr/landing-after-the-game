"""Encode the isolated architectural model orbit. The loop is silent.
Uses the camera frames from table_check.py and checks each decoded image.
"""
import argparse,subprocess as sp,hashlib,json,os,time
from pathlib import Path
import numpy as np,cv2 as cv
from PIL import Image
from inspection import inspect, FF, ROOT, WORK
OUT=ROOT/'renders'/'The Landing - Table model.mp4'
plates=WORK/'table-roll'
def frames(p):
    w,h=360,240
    args=[FF,'-hide_banner','-nostdin','-v','error','-xerror','-threads','3','-i',str(p),'-map','0:v:0','-an',
          '-fps_mode','passthrough','-filter_threads','1','-vf',f'scale={w}:{h}:flags=area:in_color_matrix=bt709:in_range=tv:out_range=pc',
          '-pix_fmt','bgr24','-threads','1','-f','rawvideo','-']
    with sp.Popen(args,stdout=sp.PIPE,bufsize=1024*1024) as proc:
        while True:
            buf=proc.stdout.read(w*h*3)
            if not buf:break
            yield np.frombuffer(buf,np.uint8).reshape((h,w,3))
        assert proc.wait()==0
def frame(i):return plates/('Table_%04d.png'%i)
def verify(p,count):
    meta=inspect(p,count,1920,1280,silent=True)
    start=last=None
    delta=[];indices=[1]
    for i,x in enumerate(frames(p),1):
        assert x.std()>12
        if i==1:start=x
        else:delta.append(float(cv.absdiff(x,last).mean()))
        last=x
    assert i==count
    delta.append(float(cv.absdiff(start,last).mean()))
    assert min(delta)>.3,min(delta)
    # The boundary of the turntable loop should have no large timing jump.
    if count==576:
        assert .66<delta[-1]/np.median(delta[:3]+delta[-4:-1])<1.6
    meta.update(decode_count=i,repeated_frames=[],step_min=round(min(delta),4),step_max=round(max(delta),4),
                step_at_loop=round(delta[-1],4),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    return meta
def webp(src,dst):
    # Reduced rate only for the silent README preview. The MP4 is native 24 fps.
    tmp=dst.with_suffix('.writing.webp')
    args=[FF,'-nostdin','-loglevel','error','-y','-threads','3','-i',str(src),'-an','-map_metadata','-1',
          '-filter_threads','2','-vf','fps=12,scale=672:448:in_color_matrix=bt709:in_range=tv:out_range=pc:flags=lanczos,format=bgra',
          '-c:v','libwebp_anim','-loop','0','-lossless','0','-compression_level','4','-quality','81',str(tmp)]
    sp.run(args,check=True)
    with Image.open(tmp) as im:
        assert im.n_frames==288 and im.info['loop']==0 and im.size==(672,448)
        total=0
        for i in range(im.n_frames):
            im.seek(i);im.load();total+=im.info['duration']
        assert abs(total-24000)<6,total
    print('Preview',tmp.stat().st_size,flush=True)
    tmp.replace(dst)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--replace',action='store_true')
    ap.add_argument('--webp',action='store_true')
    ap.add_argument('--test',action='store_true')
    ap.add_argument('--check',action='store_true')
    opt=ap.parse_args();cv.setNumThreads(1)
    number=24 if opt.test else 576
    out=WORK/'orbit-trial.mp4' if opt.test else OUT
    out.parent.mkdir(exist_ok=True,parents=True)
    if opt.check:print(verify(out,number));return
    if opt.webp:
        assert number==576
        verify(out,number)
        dest=ROOT/'gallery'/'Tabletop.webp'
        if not opt.replace and dest.exists():raise FileExistsError(str(dest))
        webp(out,dest);return
    if out.exists() and not opt.replace:raise FileExistsError(str(out))
    for i in range(1,number+1):
        with Image.open(frame(i)) as p:
            assert p.size==(1920,1280) and p.mode=='RGB'
            p.verify()
    t=time.perf_counter()
    tmp=out.with_suffix('.assembling.mp4')
    cmd=[FF,'-nostdin','-loglevel','error','-y','-xerror','-threads','3','-start_number','1','-framerate','24',
         '-i',str(plates/'Table_%04d.png'),'-frames:v',str(number),'-an','-map_metadata','-1',
         '-filter_threads','2','-vf','scale=iw:ih:flags=accurate_rnd+full_chroma_int:out_color_matrix=bt709:in_range=pc:out_range=tv,format=yuv420p,setsar=1,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=limited',
         '-threads','5','-c:v','libx264','-crf','14','-preset','slow','-pix_fmt','yuv420p','-g','48','-bf','3',
         '-keyint_min','24','-video_track_timescale','24000','-movflags','+faststart+write_colr','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
         '-metadata','title=The Jacksonville Landing | Architectural model','-metadata','comment=Model at 1 to 250. A display mechanism raises the canopy. Silent loop.',str(tmp)]
    sp.run(cmd,check=True)
    data=verify(tmp,number)
    tmp.replace(out)
    report=WORK/('orbit-trial.json' if opt.test else 'orbit.json')
    report.write_text(json.dumps(data,indent=2),encoding='utf-8')
    print('Checked',out.name,data['decode_count'],data['bytes'],round(time.perf_counter()-t,1),'s',flush=True)
if __name__=='__main__':main()
