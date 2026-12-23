"""Make the 16-second 4K study from the CPU or GPU portrait sequence.

The soundtrack here is the last eight bars of the board mix, before placement
in the court. Only the study uses this mix. The movie has its own camera sound.
"""
from pathlib import Path
import sys, argparse, os, subprocess as sp, struct, json, hashlib
import numpy as np
import soundfile as sf
import imageio_ffmpeg
from inspection import inspect, review, decode_audio
from soundstage import measure
from shoot import ROOT, WORK, atomic
FF=imageio_ffmpeg.get_ffmpeg_exe()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--replace", action="store_true")
    ap.add_argument("--small", action="store_true", help="Create a 1080p copy for phones directly from the 4K frames.")
    ap.add_argument("--audio", type=Path, default=WORK/'audio'/'direct.wav')
    a=ap.parse_args()
    path=ROOT/'Cast'/'Two Fans - Motion study.mp4'
    folder=WORK/'duet'/'final'
    record=folder.parent/'screen.json'
    width=1920 if a.small else 3840
    if a.small:
        path=folder.parent/'Mobile.mp4'
        record=folder.parent/'Mobile.json'
    if path.exists() and not a.replace:
        raise SystemExit("Study already exists. Use --replace to regenerate it.")
    shots=[1,97,169,241,289]
    for f in range(1,385):
        key=folder/f"Fan_{f:04d}.png"
        with key.open('rb') as h:
            h.seek(16)
            assert struct.unpack(">IIBB",h.read(10))==(3840,2160,16,2),key
            h.seek(-8,2)
            assert h.read()==bytes.fromhex("49454e44ae426082"),key
    from shoot import complete
    assert all(complete(folder/f'Fan_{i:04d}.png',True) for i in range(1,385))
    audio=a.audio.resolve()
    music,rate=sf.read(audio,start=112*48000,frames=16*48000,dtype='float32')
    assert rate==48000 and music.shape==(768000,2)
    tmp=folder.parent/'motion.study.mp4'
    colors="scale=flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:in_range=pc:out_range=tv"
    if a.small:colors=colors.replace('scale=','scale=w=1920:h=1080:')
    vf=",".join([colors,"format=yuv420p","setsar=1",
        "setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=limited",
        "fade=t=in:s=0:n=10","fade=t=out:s=365:n=18"])
    af="atrim=start_sample=5376000:end_sample=6144000,asetpts=N/SR/TB,volume=-2.83dB,afade=t=in:st=0:d=0.13:curve=qsin,afade=t=out:st=15.216:d=0.784:curve=hsin"
    cmd=[FF,"-hide_banner","-nostdin","-loglevel","error","-y","-xerror",
         "-threads","2","-start_number","1","-framerate","24","-i",str(folder/'Fan_%04d.png'),
         "-i",str(audio),"-map","0:v:0","-map","1:a:0","-map_metadata","-1","-filter_threads","2",
         "-vf",vf,"-af",af,"-threads","4","-c:v","libx264","-preset","slow","-crf","14",
         "-profile:v","high","-level:v","5.1","-pix_fmt","yuv420p","-colorspace","bt709",
         "-color_primaries","bt709","-color_trc","bt709","-color_range","tv","-g","48",
         "-keyint_min","12","-sc_threshold","0","-force_key_frames","0,4,7,10,12",
         "-x264-params","open-gop=0:force-cfr=1:aq-mode=3:aq-strength=0.81:deblock=-1,-1",
         "-maxrate","84M","-bufsize","104M","-video_track_timescale","24000",
         "-c:a","aac","-b:a","320k","-ar","48000","-ac","2",
         "-metadata","title=Two Fans | Motion study","-metadata","album=The Landing After the Game",
         "-metadata","comment=Original 3D motion study of two fictional fans. Music from Northbank, After Dark.",
         "-movflags","+faststart+write_colr",str(tmp)]
    if a.small:
        for flag,val in [('-maxrate','30M'),('-bufsize','40M'),('-level:v','4.1'),('-crf','15')]:
            cmd[cmd.index(flag)+1]=val
    sp.run(cmd,check=True,creationflags=sp.BELOW_NORMAL_PRIORITY_CLASS if os.name=="nt" else 0)
    data=inspect(tmp,384,width)
    assert set(shots).issubset(data['keyframes'])
    data.update(review(tmp,384,0))
    out=decode_audio(tmp)
    data['audio_correlation']=float(np.corrcoef(music[24000:-48000].ravel(),out[24000:720000].ravel())[0,1])
    data['LUFS'],data['dBTP'],data['LRA']=measure(tmp)
    assert data['audio_correlation']>.965 and data['dBTP']<-.25
    with tmp.open('rb') as stream:
        data['sha256']=hashlib.file_digest(stream,'sha256').hexdigest()
    tmp.replace(path)
    atomic(record,json.dumps(data,indent=2))
    print('Approved',path.name, data['decode_count'],'frames',data['LUFS'],'LUFS',data['dBTP'],'dBTP',flush=True)
if __name__=='__main__':main()

