"""Display-referred finishing for AgX renders. Keep source dimensions and bit depth."""
from pathlib import Path
import sys,math,time,os,json,hashlib
from functools import lru_cache
import cv2 as cv
import numpy as np
ROOT=Path(__file__).resolve().parent.parent
WORK=ROOT/'work'
RENDERS=ROOT/'renders'
PORTFOLIO=RENDERS/'Photographs'
PRINTER=WORK/'photosRaw'

@lru_cache(maxsize=4)
def falloff(w,h):
    x=np.linspace(-1,1,w,dtype=np.float32)
    y=np.linspace(-1,1,h,dtype=np.float32)
    a=.58*x[None,:]**2+.49*y[:,None]**2
    return 1.0-.092*a*a

@lru_cache(maxsize=4)
def tone(strength):
    ramp=np.arange(65536,dtype=np.float32)
    colors=[(0,(2.15,1.14,1.0)),(12,(13.9,12.65,11.6)),(32,(34.2,32.35,30.8)),
            (64,(65.9,65.2,64.2)),(110,(112.4,113.2,113.18)),
            (144,(145.4,147.1,148.4)),(194,(193.95,195.4,197.2)),
            (231,(229.5,231.,233.)),(255,(252.6,254.,255.))]
    a,b=zip(*colors)
    table=np.stack([np.interp(ramp/257,a,col) for col in zip(*b)],axis=1).astype(np.float32)
    return ramp[:,None]/257*(1.-strength)+table*strength

def read(path,ensure16=False):
    rgb=cv.imread(str(path),cv.IMREAD_UNCHANGED)
    if rgb is None or rgb.shape!=(2160,3840,3):raise ValueError(str(path))
    if ensure16:assert rgb.dtype==np.uint16
    return rgb

def grade(raw,strength=1.0,sharp=1.0,output16=False,overlay=False):
    h,w=raw.shape[:2]
    scale=1./257 if raw.dtype==np.uint16 else 1.
    x=raw.astype(np.float32)*scale
    # Luminance-guided: preserve bright signs, lettering and the sky. Do not
    # amplify low frequency noise on the water or halo along the roof line.
    lum=cv.transform(x,np.array([[.0722,.7152,.2126]],np.float32))
    small=cv.GaussianBlur(lum,(7,7),1.03)
    edge=lum-small
    local=cv.resize(small,(w//4,h//4),interpolation=cv.INTER_AREA)
    local=cv.GaussianBlur(local,(0,0),3.73)
    big=small-cv.resize(local,(w,h),interpolation=cv.INTER_LINEAR)
    shadow=np.clip((small-4)*.021,.13,1.)
    edge=np.clip(edge,-19.,19.)
    big=np.clip(big,-36.,36.)
    correction=shadow*(sharp*.258*edge+strength*.074*big)
    rolled=falloff(w,h)
    # Preserve a few levels at both ends for 8 bit playback.
    v=1.-strength*(1.-rolled)*np.clip((264.-small)/124,.03,1.)
    lut=tone(strength)
    out=np.empty_like(x)
    for j in range(3):
        channel=x[:,:,j]
        diff=channel-lum
        g=channel+correction+.016*strength*diff
        g*=v
        a=np.clip(g*257+.5,0,65535).astype('uint16')
        out[:,:,j]=lut[:,j][a]
    if overlay:return out
    if output16:return np.clip(out*257.+.5,0,65535).astype('uint16')
    return np.clip(out+.5,0,255).astype('uint8')


def pnginfo(payload,title):
    import struct,zlib
    def chunk(code,bytestr):
        return struct.pack('>I',len(bytestr))+code+bytestr+struct.pack('>I',zlib.crc32(code+bytestr))
    extra=chunk(b'sRGB',b'\0')+chunk(b'gAMA',struct.pack('>I',45455))
    for key,v in [('Title',title),('Description','The Landing After the Game | Jacksonville, Florida | October 27, 2018 | 3D reconstruction'),('Software','Blender 5.3.1 / Cycles')]:
        extra+=chunk(b'tEXt',key.encode('ascii')+b'\0'+v.encode('ascii'))
    return payload[:33]+extra+payload[33:]
def print_one(src,clobber=False,contrast=1.0):
    from PIL import Image,ImageCms
    import io
    dest=PORTFOLIO/src.name
    jpeg=PORTFOLIO/'Share'/src.with_suffix('.jpg').name
    PORTFOLIO.mkdir(exist_ok=True,parents=True)
    jpeg.parent.mkdir(exist_ok=True)
    if dest.is_file() and jpeg.is_file() and not clobber:return
    t=time.monotonic()
    raw=read(src,True)
    name=src.stem[3:].replace('_',' ')
    g=grade(raw,strength=contrast,sharp=.955,output16=True)
    ok,buf=cv.imencode('.png',g,[cv.IMWRITE_PNG_COMPRESSION,5])
    assert ok
    photo=pnginfo(buf.tobytes(),name)
    temp=WORK/(src.stem+'-proof.png')
    temp.write_bytes(photo)
    assert np.array_equal(read(temp,True),g)
    temp.replace(dest)
    rgb=cv.cvtColor(np.rint(g/np.float32(257)).astype('uint8'),cv.COLOR_BGR2RGB)
    im=Image.fromarray(rgb)
    profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    exif=Image.Exif()
    exif[0x010E]='The Landing After the Game | '+name+' | 3D reconstruction of Jacksonville, October 27, 2018'
    exif[0x0131]='Blender 5.3.1 / Cycles'
    im.save(jpeg,'JPEG',quality=95,optimize=True,subsampling=0,icc_profile=profile,exif=exif)
    test=read(jpeg)
    p=cv.PSNR(test,rgb[:,:,::-1])
    print(dest.name, round(time.monotonic()-t,2), 's',round(len(photo)/1e6,2),'MB', round(jpeg.stat().st_size/1e6,2),'MB JPEG', round(p,2),'dB',flush=True)
    return dest

if __name__=='__main__':
    import argparse
    cv.setNumThreads(3)
    pa=argparse.ArgumentParser()
    pa.add_argument('select',nargs='*',type=int)
    pa.add_argument('--replace',action='store_true')
    pa.add_argument('--adjust',type=float,default=1.)
    args=pa.parse_args()
    for f in sorted(PRINTER.glob('*.png')):
        if args.select and int(f.stem[:2]) not in args.select:continue
        print_one(f,args.replace,args.adjust)

