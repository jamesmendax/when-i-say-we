"""Linear time, monochrome image operations, sources and optical bench."""
import os, math, ctypes, functools, sys, csv, subprocess, shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from math import sin, cos, pi, exp, sqrt
import cv2 as cv
import numpy as np
from PIL import Image, ImageFont, ImageDraw
ROOT=Path(__file__).resolve().parent.parent
SRC=ROOT/'src'; TMP=ROOT/'scratch'; OUT=ROOT/'screening'; MEDIA=ROOT/'assets'
FPS=24
DURATION=204
FRAMES=DURATION*FPS
FONTS=Path(os.environ.get("WINDIR",r"C:\Windows"))/'Fonts'
cv.setNumThreads(1)
cv.ocl.setUseOpenCL(False)
def clamp(x):return min(1.,max(0.,x))
def mix(a,b,x):return a+(b-a)*x
def sat(t,a,b):return clamp((t-a)/(b-a))
def sm(t,a=0,b=1):
    f=sat(t,a,b)
    return (3-2*f)*f*f
def bump(t,a,b,c,d):return sm(t,a,b)*sm(t,d,c)
def smoother(t,a=0,b=1):
    x=sat(t,a,b)
    return x*x*x*(x*(x*6-15)+10)
def rng(seed=0):return np.random.default_rng(seed)
def u8(a):return np.minimum(np.maximum(a,0),255).astype('uint8')
def tone(a,xp,yp):
    return cv.LUT(a,np.interp(np.arange(256),xp,yp).clip(0,255).astype(np.uint8))
def linear(a,g=1.,lift=0.):return cv.addWeighted(a,g,a,0,lift)
def invert(a):return cv.bitwise_not(a)
def blur(a,s):
    if s<.22:return a
    if s>4.5:
        h,w=a.shape[:2]; div=min(s/2.8,min(h,w)/4)
        small=cv.resize(a,(max(int(w/div),1),max(int(h/div),1)),interpolation=cv.INTER_AREA)
        return cv.resize(cv.GaussianBlur(small,(0,0),s/div),(w,h),interpolation=cv.INTER_LINEAR)
    return cv.GaussianBlur(a,(0,0),s)
def blend(a,b,f):
    if f<=.00001:return a
    if f>=.99999:return b
    return cv.addWeighted(a,1-f,b,f,0)
def plus(a,b,g=1.):return cv.addWeighted(a,1.,b,g,0)
def mul(a,b):return cv.multiply(a,b,scale=1./255.)
def screen(a,b,g=1.):
    return cv.add(a,cv.multiply(invert(a),b,scale=g/255.))
def matte(a,b,weight):
    if weight.dtype==np.uint8:
        return cv.add(mul(a,invert(weight)),mul(b,weight))
    return cv.blendLinear(a,b,1.-weight,weight)
def resize(a,w,h,how=cv.INTER_LINEAR):return cv.resize(a,(int(w),int(h)),interpolation=how)
def scalar(a):return np.float32(a)
def unit(x):return np.minimum(1.,np.maximum(0.,x))
def ease(x):return x*x*(3.-2.*x)
def edge(x,a,b):return ease(unit((x-a)/(b-a)))
def grid(w,h,center=False):
    x=np.arange(w,dtype=np.float32)+.5;y=np.arange(h,dtype=np.float32)+.5
    if center:return (x[None,:]-.5*w)/h,(y[:,None]-.5*h)/h
    return x[None,:]/w,y[:,None]/h
def field(w,h,n,seed=0,ratio=1):
    f=rng(seed).standard_normal((max(round(n*h/w*ratio),2),n),dtype=np.float32)
    return resize(f,w,h,cv.INTER_CUBIC)
def noise(w,h,n=6,octaves=6,decay=.64,seed=0,ratio=1):
    v=0
    for i in range(octaves):
        v=v+field(w,h,int(n*2**i),seed+17*i,ratio)*decay**i
    return (v-v.mean())/max(v.std(),.0001)
def lens(img,w,h,box=1,cx=.5,cy=.5,angle=0,pers=0,fill=None,method=cv.INTER_LINEAR):
    """Window with fractional center and a width in fractions of the source."""
    H,W=img.shape[:2]
    a=math.radians(angle); ca,sa=cos(a),sin(a); k=W*box/w
    A=np.array([[ca*k,-sa*k,0],[sa*k,ca*k,0],[0,pers/h,1.]],np.float64)
    M=np.array([[1,0,cx*W],[0,1,cy*H],[0,0,1.]])@A@np.array([[1,0,-w*.5],[0,1,-h*.5],[0,0,1.]])
    edge=cv.BORDER_REFLECT_101 if fill is None else cv.BORDER_CONSTANT
    if pers:
        return cv.warpPerspective(img,M,(w,h),flags=cv.WARP_INVERSE_MAP|method,borderMode=edge,borderValue=fill or 0)
    return cv.warpAffine(img,M[:2],(w,h),flags=cv.WARP_INVERSE_MAP|method,borderMode=edge,borderValue=fill or 0)
def pan(img,w,h,box=.92,cx=.5,cy=.5,angle=0,pers=0,**kw):
    H,W=img.shape[:2]
    return lens(img,w,h,box*min(1,H*w/(W*h)),cx,cy,angle,pers,**kw)
def over(dst,src,x,y,ink=255):
    x,y=int(round(x)),int(round(y))
    h,w=dst.shape[:2];H,W=src.shape[:2]
    if x+W<=0 or y+H<=0 or x>=w or y>=h:return dst
    a=dst[max(0,y):min(h,y+H),max(0,x):min(w,x+W)]
    mask=src[max(0,-y):min(H,h-y),max(0,-x):min(W,w-x)]
    if ink==255:a[:]=screen(a,mask)
    elif ink==0:a[:]=mul(a,invert(mask))
    else:a[:]=cv.add(mul(a,invert(mask)),linear(mask,ink/255.))
    return dst
@functools.lru_cache(128)
def font(name,px,index=0):
    return ImageFont.truetype(str(FONTS/name),max(5,round(px)),index=index)
def typeset(text,px=84,name='simsun.ttc',tracking=0,stroke=0,index=0,trim=True):
    f=font(name,px,index)
    advance=[f.getlength(c)+tracking for c in text]
    canvas=Image.new('L',(int(sum(advance)+px*1.5),int(px*2.1)))
    draw=ImageDraw.Draw(canvas);x=px*.6
    for c,dx in zip(text,advance):
        draw.text((round(x),round(px*1.28)),c,255,font=f,anchor='ls',stroke_width=stroke)
        x+=dx
    if trim and canvas.getbbox():canvas=canvas.crop(canvas.getbbox())
    return np.asarray(canvas)
def load_gray(path,scale=1):
    flags={1:cv.IMREAD_GRAYSCALE,2:cv.IMREAD_REDUCED_GRAYSCALE_2,4:cv.IMREAD_REDUCED_GRAYSCALE_4,8:cv.IMREAD_REDUCED_GRAYSCALE_8}
    a=cv.imread(str(path),flags[scale])
    if a is None: raise FileNotFoundError(path)
    return a
@functools.lru_cache(4)
def still(name,scale=1):
    if '.' not in name:name+='.jpg'
    return load_gray(MEDIA/'stills'/name,scale)
class Projector:
    def __init__(self):
        self.media={}
    def clip(self,name,t):
        if name not in self.media:
            file=MEDIA/'motion'/(name+'.mp4')
            cap=cv.VideoCapture(str(file),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
            if not cap.isOpened():raise FileNotFoundError(file)
            self.media[name]=[cap,int(cap.get(cv.CAP_PROP_FRAME_COUNT)),cap.get(cv.CAP_PROP_FPS),-1,None]
        data=self.media[name]
        cap,count,fps,last,img=data
        idx=min(count-1,max(0,round(t*fps)))
        if idx!=last:
            if idx<last or idx-last>8:
                cap.set(cv.CAP_PROP_POS_FRAMES,idx)
            else:
                for _ in range(idx-last-1):cap.grab()
            ok,img=cap.read()
            if not ok:raise RuntimeError((name,idx))
            img=cv.cvtColor(img,cv.COLOR_BGR2GRAY)
            data[3:]=idx,img
        return img
    def close(self):
        for v in self.media.values():v[0].release()
        self.media.clear()
class Lens:
    """C image kernels. Each band owns disjoint output scan lines."""
    def __init__(self,threads):
        self.threads=threads
        self.pool=ThreadPoolExecutor(threads) if threads>1 else None
        self.lib=ctypes.CDLL(str(TMP/'Optics.dll'))
    def run(self,fn,dst,*args):
        h,w=dst.shape[:2]
        op=getattr(self.lib,fn)
        raw=[dst]+list(args)
        for a in raw:
            if isinstance(a,np.ndarray) and not a.flags.c_contiguous:raise ValueError('strided buffer for '+fn)
        args=[ctypes.c_void_p(a.ctypes.data) if isinstance(a,np.ndarray) else ctypes.c_float(float(a)) for a in raw]
        def band(i):op(w,h,i*h//self.threads,(i+1)*h//self.threads,*args)
        if self.pool:tuple(self.pool.map(band,range(self.threads)))
        else:band(0)
        return dst
    def close(self):
        if self.pool:self.pool.shutdown()
