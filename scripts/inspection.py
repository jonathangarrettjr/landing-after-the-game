"""Inspect MP4 structure, frame count, timestamps, chapters, audio sync and decoded images."""
import os,sys,hashlib,subprocess as sp,math,json,struct,mmap,re
from pathlib import Path
import numpy as np
import imageio_ffmpeg
from shoot import ROOT,WORK,plans,atomic
FF=imageio_ffmpeg.get_ffmpeg_exe()
def u(b,i,n=4,signed=False):return int.from_bytes(b[i:i+n],'big',signed=signed)
def boxes(b,a,z):
    while a+8<=z:
        start=a
        size=u(b,a);key=bytes(b[a+4:a+8]).decode('latin1');a+=8
        if size==1:size=u(b,a,8);a+=8
        if size==0:size=z-start
        end=start+size
        assert a<=end<=z,(a,end,z,key)
        yield key,a,end
        a=end
def items(b,pos,key):return [(i,j) for k,i,j in boxes(b,*pos) if k==key]
def lookup(b,pos,*keys):
    for key in keys:pos=items(b,pos,key)[0]
    return pos
def inspect(path,frames,width,height=None,silent=False):
    with path.open('rb') as stream,mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as b:
        root=(0,len(b))
        base=lookup(b,root,'moov')
        assert base[1]<lookup(b,root,'mdat')[0],'fast start'
        movie=lookup(b,base,'mvhd')[0]
        n=8 if b[movie] else 4
        timebase=u(b,movie+4+2*n);window=u(b,movie+8+2*n,n)
        assert abs(window/timebase-frames/24)<.002,(window,timebase,frames)
        out={'frames':frames,'fps':24,'seconds':frames/24,'bytes':len(b),'progressive_download':True}
        for tr in items(b,base,'trak'):
            head=lookup(b,tr,'mdia','hdlr')[0]
            kind=b[head+8:head+12]
            if kind not in (b'vide',b'soun'):continue
            h=lookup(b,tr,'mdia','mdhd')[0]
            n=8 if b[h] else 4
            tb=u(b,h+4+2*n);duration=u(b,h+8+2*n,n)
            table=lookup(b,tr,'mdia','minf','stbl')
            sizes=lookup(b,table,'stsz')[0]
            count=u(b,sizes+8)
            desc,end=lookup(b,table,'stsd')
            a=desc+8
            codec=bytes(b[a+4:a+8]).decode('ascii')
            if kind==b'vide':
                assert codec=='avc1' and tb==24000 and duration==1000*frames and count==frames,(codec,tb,duration,count)
                w,h=u(b,a+32,2),u(b,a+34,2)
                assert (w,h)==(width,height if height is not None else width*9//16),(w,h)
                t=lookup(b,table,'stts')[0]
                assert (u(b,t+4),u(b,t+8),u(b,t+12))==(1,frames,1000)
                p=lookup(b,table,'ctts')[0]
                offsets=[]
                for i in range(u(b,p+4)):
                    q=p+8+i*8
                    value=u(b,q+4,signed=bool(b[p]))
                    offsets+=[value]*u(b,q)
                pts=sorted(1000*f+d for f,d in enumerate(offsets))
                assert pts==list(range(pts[0],pts[0]+1000*frames,1000)),'irregular frames'
                edit=lookup(b,tr,'edts','elst')[0]
                assert b[edit]==0
                trim=u(b,edit+12,4,True)
                assert trim==pts[0],(trim,pts[0])
                arr=lookup(b,table,'stss')[0]
                keys=[u(b,arr+8+4*i) for i in range(u(b,arr+4))]
                max_gop=max(k-j for j,k in zip(keys,keys[1:]+[count+1]))
                assert keys[0]==1 and max_gop<=48
                col=b.find(b'colrnclx',desc,end)
                assert col!=-1,'color tags absent'
                colors=[u(b,col+8+i*2,2) for i in range(3)]
                assert colors==[1,1,1] and b[col+14]<128,colors
                out.update(width=w,height=h,codec=codec,presentation_frames=len(pts),max_gop=max_gop,
                           keyframes=keys,color='BT.709 / limited',video_timescale=tb)
            else:
                assert codec=='mp4a' and tb==48000
                edit=lookup(b,tr,'edts','elst')[0]
                assert b[edit]==0
                priming=u(b,edit+12,4,True)
                assert abs(duration-priming-2000*frames)<=1,(duration,priming,frames)
                assert abs(u(b,edit+8)/timebase-frames/24.)<.002
                out.update(audio_codec='AAC',audio_rate=tb,samples=duration-priming,priming=priming)
        assert ('samples' in out) != silent and 'keyframes' in out
        return out
def probe_chapters(path,expected):
    data=sp.run([FF,'-hide_banner','-nostdin','-loglevel','error','-i',str(path),'-f','ffmetadata','-'],
                capture_output=True,check=True).stdout.decode('utf8')
    result=[]
    for sec in data.split('[CHAPTER]')[1:]:
        fields=dict(ln.split('=',1) for ln in sec.splitlines() if '=' in ln)
        a,b=map(int,fields['TIMEBASE'].split('/'))
        t=int(fields['START'])*a/b
        result.append((t,fields['title']))
    assert result==list(expected),(result,expected)
    return result
def decode_audio(path):
    cmd=[FF,'-hide_banner','-v','error','-nostdin','-xerror','-threads','2','-i',str(path),'-vn',
             '-c:a','pcm_f32le','-ac','2','-ar','48000','-f','f32le','-']
    return np.frombuffer(sp.run(cmd,capture_output=True,check=True).stdout,'<f4').reshape(-1,2)
def sound_sync(path,n,start):
    import soundfile as sf
    from scipy.signal import correlate
    with sf.SoundFile(str(ROOT/'renders'/'Northbank, After Dark.wav')) as f:
        f.seek(48000*start);clean=f.read(n*2000,dtype='float32')
    # Compare against the same *edited* master at both ends of short cuts.
    # The 27-second edit has a quarter-sine lead-in and half-sine fade-out.
    # The feature retains the original 128-second master without gain changes.
    fade=0.
    if start==85 and n==648:
        fade=1.038
        count=round(.515*48000)
        clean[:count]*=np.sin(np.arange(count)*np.pi/(2*count))[:,None]
    elif start==0 and n<3072 and (path.name=='Opening.mp4' or path.name.startswith('Reel_')):
        fade=.683
    if fade:
        count=round(48000*fade)
        clean[-count:]*=(.5+.5*np.cos(np.arange(count)*np.pi/count))[:,None]
    audio=decode_audio(path)
    assert len(clean)<=len(audio)<len(clean)+1024 and np.isfinite(audio).all()
    assert np.max(abs(audio))<1.
    results=[]
    for t in np.linspace(.25,n/24.-.85,min(10,max(1,int(n/24.)))):
        q=int(t*48000)
        margin=min(5000,q,len(clean)-q-24000)
        a=clean[q:q+24000].mean(axis=1)
        b=audio[q-margin:q+24000+margin].mean(axis=1)
        shift=np.argmax(correlate(b,a,mode='valid',method='fft'))-margin
        corr=np.corrcoef(a,b[margin:margin+24000])[0,1]
        results.append([float(round(t+start,2)),int(shift),float(round(corr,5))])
        assert abs(shift)<=4 and corr>.952,results[-1]
    return results
def review(path,n,start):
    import cv2 as cv
    cv.setNumThreads(1)
    w,h=320,180
    # A full decode at source resolution. Downsample for comparison only.
    args=[FF,'-hide_banner','-nostdin','-v','error','-xerror','-threads','4','-i',str(path),'-map','0:v:0','-an',
          '-fps_mode','passthrough','-filter_threads','2','-vf',f'scale={w}:{h}:flags=area:in_color_matrix=bt709:in_range=tv:out_range=pc',
          '-pix_fmt','bgr24','-threads','2','-f','rawvideo','-']
    frames=0;rows=[];previous=None
    with sp.Popen(args,stdout=sp.PIPE,bufsize=1024*1024) as p:
        while True:
            buf=p.stdout.read(w*h*3)
            if not buf:break
            x=np.frombuffer(buf,np.uint8).reshape((h,w,3))
            frame=frames+24*start+1
            y=cv.cvtColor(x,cv.COLOR_BGR2GRAY)
            diff=float(cv.absdiff(x,previous).mean()) if previous is not None else 0.
            rows.append((frame,float(y.mean()),float(y.std()),diff))
            frames+=1
            previous=x
        assert p.wait()==0
    assert frames==n,(frames,n)
    black=[f for f,mu,sigma,d in rows if mu<3 or sigma<2]
    assert not [f for f in black if 24<f<=3048 and 24<f-start*24<=frames-24],black
    if n==3072:
        assert rows[0][1]<2 and rows[-1][1]<2
    cuts={p['start'] for p in plans()}-{1249,1441,2185,2545}
    mid=[(round(d,3),f) for f,mu,sigma,d in rows[1:] if f not in cuts]
    same=[f for d,f in mid if d<.04 and 26<f-start*24<frames-24]
    assert not same,same
    return dict(decode_count=frames,black_or_nearly_black=black,highest_steps=sorted(mid,reverse=True)[:9],
              repeated_frames=same,visual_cut_steps=[[f,round(d,3)] for f,_,_,d in rows if f in cuts])
def verify(path,frames,width,start,chapters=(),full=True):
    data=inspect(path,frames,width)
    data['chapters']=probe_chapters(path,chapters)
    print('MP4 table',data['width'],data['height'],data['presentation_frames'],'frames',data['samples'],'audio samples',len(chapters),'chapters',flush=True)
    if full:
        data['sync']=sound_sync(path,frames,start)
        print('Audio sync',data['sync'],flush=True)
        from soundstage import measure
        data['LUFS'],data['dBTP'],data['LRA']=measure(path)
        print('Integrated',data['LUFS'],'LUFS','Peak',data['dBTP'],'dBTP',flush=True)
        data.update(review(path,frames,start))
        print('Decoded',data['decode_count'],'repeated',data['repeated_frames'],'largest changes',data['highest_steps'][:4],flush=True)
        with path.open('rb') as f:data['sha256']=hashlib.file_digest(f,'sha256').hexdigest()
    return data
if __name__=='__main__':
    from premiere import MOVIE,WALK,LIGHT,PROOFS,CHAPTERS,QC
    for key in sys.argv[1:] or ['movie']:
        path,n,w,start,chapters={'movie':(MOVIE,3072,3840,0,CHAPTERS),'walk':(WALK,648,3840,85,[]),
            'phone':(LIGHT,3072,1920,0,CHAPTERS),'opening':(PROOFS/'Opening.mp4',192,3840,0,[]),
            'test':(PROOFS/'test.mp4',48,3840,0,[(0,'One'),(1,'Two')])}[key]
        report=verify(path,n,w,start,chapters)
        atomic(QC/(path.stem+'.inspection.json'),json.dumps(report,indent=2))
        print('Approved',key,flush=True)
