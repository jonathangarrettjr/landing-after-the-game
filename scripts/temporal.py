"""Motion-aware noise cleanup of rendered frames, never an interpolation of camera poses.
Use neighbors only within a continuous cut. Reject uncovered pixels and disagreeing edges.
"""
from pathlib import Path
import numpy as np
import cv2 as cv
import time
from functools import lru_cache

@lru_cache(maxsize=2)
def lookup(w,h):
    return np.dstack(np.meshgrid(np.arange(w,dtype='f'),np.arange(h,dtype='f')))

def grey(x):
    small=cv.resize(x,(x.shape[1]//2,x.shape[0]//2),interpolation=cv.INTER_AREA)
    # Estimate flow from 8-bit luminance. Accumulate the original RGB precision.
    y=cv.cvtColor(small,cv.COLOR_BGR2GRAY)
    if small.dtype!=np.uint8:return cv.convertScaleAbs(y)
    return y

class Cleaner:
    def __init__(self,amount=.795):
        self.amount=amount
        self.dis=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
        self.dis.setFinestScale(1)
        self.dis.setGradientDescentIterations(16)
        self.dis.setVariationalRefinementIterations(3)
        self.dis.setPatchStride(4)
        self.rate=cv.INTER_LINEAR
        self.previous=None
        self.recent=None
    def pair(self,source,target):
        """Current pixels to the other camera position and back again."""
        a=grey(source)
        b=grey(target)
        fw=self.dis.calc(a,b,None)
        bw=self.dis.calc(b,a,None)
        return fw,bw
    def weight(self,source,other,fw,bw):
        h,w=source.shape[:2]
        grid=lookup(w//2,h//2)+fw
        back=cv.remap(bw,grid,None,cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT,borderValue=(900.,900.))
        err=fw+back
        err=cv.multiply(err,err)
        alpha1=1./(1.+1.86*(err[:,:,0]+err[:,:,1]))
        flow=cv.resize(fw,(w,h),interpolation=cv.INTER_LINEAR)
        grid=lookup(w,h)+2.*flow
        guess=cv.remap(other,grid,None,self.rate,borderMode=cv.BORDER_REFLECT101)
        delta=cv.absdiff(source,guess)
        b,g,r=cv.split(delta)
        key=cv.max(cv.max(g,r),b).astype('f')
        blurred=cv.blur(key,(5,5))
        alpha2=1./(1.+(blurred*.098)**2+(key*.061)**2)
        alpha2*=np.clip(2.13-.062*key,0.,1.)
        conf=cv.resize(alpha1,(w,h),interpolation=cv.INTER_LINEAR)
        alpha=alpha2*conf
        return guess,alpha
    def process(self,current,before=None,after=None,debug=False):
        if not self.amount or (before is None and after is None):return current
        h,w=current.shape[:2]
        tic=time.perf_counter()
        count=np.ones((h,w),np.float32)
        output=current.astype(np.float32)
        for other,prev in [(before,True),(after,False)]:
            if other is None:continue
            if prev and self.recent is current and self.previous is not None:flow=self.previous
            else:flow=self.pair(current,other)
            if not prev:
                self.previous=flow[::-1];self.recent=other
            guess,alpha=self.weight(current,other,*flow)
            # Reduce blur at the fine edges of letters, fingers and railings.
            factor=alpha*(self.amount*.642)
            output+=guess*factor[:,:,None]
            count+=factor
            if debug:print('weight',round(float(alpha.mean()),4),'time',round(time.perf_counter()-tic,3))
        output*=1./count[:,:,None]
        if debug:
            diff=output-current
            print('Max',np.abs(diff).max(),'RMS',round(float(np.sqrt(np.mean(diff*diff))),3))
        # Retain sub-code-value precision through the grade
        return output

if __name__=='__main__':
    from grade import ROOT,grade,read
    import sys
    cv.setNumThreads(3)
    k=sorted((ROOT/'work'/'reel').glob('JAX*.png'))
    f=Cleaner(.88)
    imgs=[read(path) for path in k[:5]]
    for i in range(1,len(imgs)-1):
        g=f.process(imgs[i],imgs[i-1],imgs[i+1],True)
        a=imgs[i]
        y=slice(1260,2080);x=slice(1220,2230)
        diff=np.clip((g-a)*11+128.,0,255).astype('uint8')
        cv.imwrite(str(ROOT/'studies'/f'motion{i}.png'),np.vstack([a[y,x],g[y,x].round().astype('uint8'),diff[y,x]]))
