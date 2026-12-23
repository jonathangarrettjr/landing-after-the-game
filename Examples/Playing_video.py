"""Compose the two views from Playing.py with the original score, at 24 fps.

Run using the project's ordinary Python environment, after the Blender step.
"""
from pathlib import Path
from functools import lru_cache
import subprocess as sp
from PIL import Image,ImageFont,ImageDraw
import ast,json,hashlib,sys
import numpy as np
import soundfile as sf
import imageio_ffmpeg
here=Path(__file__).resolve().parent
studio=here.parent
root=studio/'work/playing'
name=sys.argv[1] if len(sys.argv)>1 else 'concert'
if not name or Path(name).name!=name or name in ('.','..'):raise ValueError(name)
folder=root/name
FF=imageio_ffmpeg.get_ffmpeg_exe()
start,end=2641,2880
count=end-start+1
file=folder/'Playing.mp4'
audio=studio/'renders/Northbank, After Dark.wav'
if not audio.is_file():audio=studio.parent/'renders/Northbank, After Dark.wav'
lib=ast.parse((studio/'scripts/fretwork.py').read_text(encoding='utf-8-sig'))
events={n.targets[0].id:ast.literal_eval(n.value)for n in lib.body if isinstance(n,ast.Assign) and
    n.targets[0].id in ('GUITAR','BASS')}
assert [len(events[q])for q in ['GUITAR','BASS']]==[67,70]
black=(7,15,27)
ink=(249,239,219)
alt=(159,184,201)
amber=(255,167,85)
aqua=(97,214,202)
grey=(49,75,91)
@lru_cache(None)
def face(weight,size):
    return ImageFont.truetype(str(studio/'assets/fonts'/(weight+'.ttf')),size)
def text(d,x,y,string,z,font='Lato-Bold',fg=ink,anchor='ls'):
    d.text((x,y),string,font=face(font,z),fill=fg,anchor=anchor)
def track(d,x,y,string,size,space,fg=alt):
    ft=face('Lato-Bold',size)
    for ch in string:
        d.text((round(x),y),ch,font=ft,fill=fg,anchor='ls')
        x+=ft.getlength(ch)+space
def note(n):
    return ('C','C#','D','Eb','E','F','F#','G','G#','A','Bb','B')[n%12]+str(n//12-1)
def label(f,at,midi,track_name):
    if track_name=='GUITAR':
        if at==2749 and f>2761:return 'rest'
        if at in (2689,2905) and f-at>=5:return 'F#5'
    return note(midi)
def kind(f):
    if f<2689 or f>=2833:return 0
    return 1 if f<2761 else 2
def panel(f,preview=False):
    shot=kind(f)
    canvas=Image.new('RGB',(1920,1080),black)
    d=ImageDraw.Draw(canvas)
    top=90
    def render(q,x,y,w,h):
        with Image.open(folder/(str(f)+'_'+q+'.png'))as image:
            if preview:image=image.resize((w,h),Image.Resampling.LANCZOS)
            assert image.size==(w,h)
            canvas.paste(image,(x,y))
    if shot==0:
        render('g_both',60,top,1800,424)
        render('b_both',60,top+434,1800,424)
        d.rectangle([44,top,49,top+423],fill=amber)
        d.rectangle([44,top+434,49,top+857],fill=aqua)
    else:
        name='g' if shot==1 else 'b'
        render(name+'_pluck',60,top+4,892,850)
        render(name+'_fret',968,top+4,892,850)
        d.rectangle([44,top+4,49,top+853],fill=amber if shot==1 else aqua)
    text(d,60,63,'Northbank, After Dark',54,'CrimsonText-Regular')
    desc=['GUITAR   +   BASS','GUITAR     /     PICK   +   FRETBOARD','BASS     /     PLUCK   +   FRETBOARD'][shot]
    text(d,1859,55,desc,24,fg=alt if not shot else amber if shot==1 else aqua,anchor='rs')
    track(d,627,55,'THE LANDING AFTER THE GAME',18,3.25,fg=alt)
    # Two rows, one mark per struck note. Exact nearest-frame onset in the mix.
    def X(t):return 311+int(round((t-start)/(count-1)*1546))
    a=X(f)
    for j,(name,col) in enumerate([('GUITAR',amber),('BASS',aqua)]):
        row=990+j*46
        notes=events[name]
        last,midi=max(p for p in notes if p[0]<=f)
        text(d,60,row+9,name,23,fg=col)
        caption=label(f,last,midi,name)
        text(d,242,row+11,caption,27 if caption=='rest' else 30,fg=alt if caption=='rest' else ink,anchor='rs')
        d.rectangle([311,row-1,1857,row+1],fill=grey)
        for k,n in notes:
            if not start<=k<=end:continue
            x=X(k)
            h=10 if k%12==1 else 7
            past=col if k==last and caption!='rest' else tuple(round(q*.66)for q in col)
            d.rectangle([x-3,row-h,x+3,row+h],fill=past if k<=f else (86,103,127))
    d.rectangle([a-1,971,a+1,1054],fill=ink)
    return canvas
def make():
    sr=48000
    assert sf.info(audio).samplerate==sr and sf.info(audio).channels==2
    assert not file.exists(),file
    vf='scale=out_color_matrix=bt709:in_range=pc:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,setsar=1,fade=t=out:st=9.74:d=0.25'
    af='atrim=start_sample=5280000:end_sample=5760000,asetpts=N/SR/TB,afade=t=in:st=0:d=0.08:curve=qsin,afade=t=out:st=9.7:d=0.3:curve=hsin'
    cmd=[FF,'-hide_banner','-nostdin','-v','warning','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','24','-i','-','-i',str(audio),
      '-map','0:v','-map','1:a','-map_metadata','-1','-vf',vf,'-af',af,'-threads','3','-filter_threads','1','-c:v','libx264','-profile:v','high','-crf','14','-preset','slow',
      '-bf','3','-g','48','-sc_threshold','0','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv',
      '-c:a','aac','-b:a','320k','-ar','48000','-movflags','+faststart','-metadata','title=The Landing After the Game | Northbank, After Dark',
      '-metadata','comment=Original music and an interpreted performance. Four hand cameras and two instrument views in Blender.',str(file)]
    proc=sp.Popen(cmd,stdin=sp.PIPE)
    try:
        for f in range(start,end+1):
            img=panel(f)
            if f in (2645,2691,2794):img.save(folder/('playing_'+str(f)+'.png'))
            proc.stdin.write(img.tobytes())
    finally:proc.stdin.close()
    assert proc.wait()==0
def verify():
    import cv2 as cv
    cv.setNumThreads(2)
    cp=cv.VideoCapture(str(file))
    assert cp.get(cv.CAP_PROP_FPS)==24
    ok=[];previous=None
    for f in range(start,end+1):
        success,p=cp.read()
        assert success and p.shape==(1080,1920,3)
        if previous is not None:ok.append(float(cv.absdiff(previous[97:946,60:1860],p[97:946,60:1860]).mean()))
        previous=p
    assert not cp.read()[0]
    cp.release()
    print('Frame differences',round(min(ok),3),round(max(ok),3))
    raw=sp.check_output([FF,'-v','error','-i',str(file),'-map','0:a:0','-f','f32le','-'])
    q=np.frombuffer(raw,'<f').reshape(-1,2)
    assert 480000<=len(q)<=481024
    y,r=sf.read(audio,start=5280000,stop=5760000)
    corr=[np.corrcoef(q[24000:456000,k],y[24000:456000,k])[0,1]for k in range(2)]
    assert min(corr)>.98 and min(ok)>.01,(corr,min(ok))
    print('240 frames, stereo correlation',np.round(corr,6),len(q))
    sha=hashlib.sha256(file.read_bytes()).hexdigest()
    print(file.name,sha)
    receipt=dict(source_frames=[2641,2880],decode_count=len(ok)+1,minimum_difference=round(min(ok),6),
       stereo_samples=len(q),audio_correlation=np.round(corr,6).tolist(),sha256=sha,bytes=file.stat().st_size,
       fps=24,width=1920,height=1080,video='H.264',sample_rate=48000,source_sample_start=5280000,source_sample_end_exclusive=5760000)
    (folder/'study.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
    print('Verified hand camera study',file.stat().st_size)
if __name__=='__main__':
    if 'preview' in sys.argv:
        for q in sys.argv[3:]:
            img=panel(int(q),True)
            img.resize((960,540),Image.Resampling.LANCZOS).save(folder/(q+'_layout.png'))
            print('Study layout',q)
    else:
        if 'verify' not in sys.argv:make()
        verify()
