"""Pulp, water, and focused typography."""
from core import *

@functools.lru_cache(2)
def paper(w,seed=211):
    h=w//2
    q=3*noise(w,h,7,7,.93,seed)
    fine=rng(seed).standard_normal((h,w),dtype=np.float32)
    fiber=field(w,h,max(24,w//11),seed+42,8.0)
    x,y=grid(w,h,1); t=232+q+fine*3+fiber*3.5
    t-=9*(x-.2)**2+2.1*noise(w,h,34,5,.73,seed+3)
    return u8(t)

def vignette(a,center,slope,strength=.8,span=.45,vertical=False):
    h,w=a.shape; z=min(w,672)
    x,y=grid(z,z//2)
    if vertical:x,y=y,x
    d=x-center+(y-.5)*slope
    light=1-strength+strength*edge(abs(d),span*1.48,span*.24)
    return mul(a,resize(u8(light*255),w,h))
def selective(a,focus=.48,slope=.2,depth=.29,blurpx=14):
    h,w=a.shape
    x,y=grid(320,160)
    d=y-focus+slope*(x-.5)
    gate=resize(u8(255*edge(np.abs(d),depth*.38,depth*1.4)),w,h)
    return matte(a,blur(a,blurpx*w/1920),gate)
@functools.lru_cache(5)
def outline(text,px,name='simkai.ttf',tracking=0):
    return typeset(text,px,name,tracking,stroke=0)
def word_mask(w,h,text,size,cy=.5,cx=.5,name='simkai.ttf',gap=0):
    a=outline(text,round(size*h),name,round(gap*w))
    m=np.zeros((h,w),np.uint8)
    return over(m,a,w*cx-a.shape[1]/2,h*cy-a.shape[0]/2)

@functools.lru_cache(8)
def brushfield(res,seed,angle):
    h=res//2;x,y=grid(res,h)
    fuzz=noise(res,h,5,7,.82,seed)+.55*noise(res,h,12,6,.87,seed+30,5)
    return (x*cos(angle)+y*sin(angle)+.03*fuzz).astype(np.float32)
def running_ink(pic,key,seed=8,angle=0,reverse=False,width=.05):
    h,w=pic.shape
    height=brushfield(768,seed,angle)
    k=sat(key,0,1)
    lo=min(0,cos(angle))+min(0,sin(angle))
    hi=max(0,cos(angle))+max(0,sin(angle))
    mid=mix(lo-.11,hi+.11,k)
    v=resize(u8(255*edge(height,mid+width,mid-width)),w,h)
    return mul(pic,invert(v) if reverse else v)
def figure(b,t):
    w,h=b.w,b.h
    # A sheet of liquid silver becomes a page of ink.
    if t<4:
        rise=sm(t,-.1,.65); s=sm(t,.57,3.95)
        img=b.water(t*.47+2.71,rough=.044-.017*rise+.027*s,tilt=.54-.24*s,
             scale=.225+.86*s,yaw=.14*s,locy=.02*t,lamp=-.26-.054*s,
             sky=.45-.22*s,width=56-13*s,broad=.035+.15*(1-rise),dx=bump(t,.47,.61,2.6,3.76)*1.25,
             rad=.004+max(0,t-.48)**.75*.151,exposure=1.35+.72*rise)
        return vignette(img,.239,-.035,.82,.185)
    return None

def sheet(b,t):
    w,h=b.w,b.h
    page=paper(w)
    v=sm(t,11.2,13.6)*sm(t,18,16.4)
    s=sm(t,16.32,18.)
    a=b.water(t*.36,rough=.028,tilt=.8,scale=.33,yaw=-.12,locx=t*.014,
              lamp=.23,sky=.82,width=48,broad=.08,dx=bump(t,12,12.4,13.1,14.3),
              rad=.08+.115*max(0,t-12),exposure=1.92)
    img=blend(page,a,.126-.065*v+.15*s)
    return vignette(img,.48,.2,.45-.15*v,.595)
