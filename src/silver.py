"""Two travelling spectra. A physical water surface and a silver print."""
from core import *

class Spectrum:
    def __init__(self,seed=168,n=512):
        self.n=n
        v=(np.fft.fftfreq(n)*n).astype(np.float32)
        kx,ky=np.meshgrid(v,v)
        k=np.sqrt(kx*kx+ky*ky+.0001)
        # Damp very long waves, set the wind direction and capillary cutoff.
        mag=(1-np.exp(-.032*k*k))*np.exp(-(.0145*k)**1.62)/k**2.28
        mag*=.17+.83*((ky*.923+kx*.383)/k)**2
        phase=rng(seed).uniform(-np.pi,np.pi,(n,n)).astype(np.float32)
        amp=(mag*rng(seed+13).rayleigh(1.,k.shape).astype(np.float32))
        amp/=np.sqrt(((amp*k)**2).sum())*1.5
        self.omega=-np.sqrt(6.8*k*(1+.00030*k*k))
        self.phase=phase
        self.amp=amp
        self.kx=kx;self.ky=ky
        self.z=np.empty((n,n,2),np.float32)
    def at(self,t):
        # Two real derivatives in one complex inverse FFT.
        re,im=cv.polarToCart(self.amp,self.phase+t*self.omega)
        re+=cv.flip(cv.copyMakeBorder(re,0,1,0,1,cv.BORDER_WRAP)[1:,1:],-1)
        im-=cv.flip(cv.copyMakeBorder(im,0,1,0,1,cv.BORDER_WRAP)[1:,1:],-1)
        self.z[:,:,0]=-self.kx*im-self.ky*re
        self.z[:,:,1]=self.kx*re-self.ky*im
        return cv.idft(self.z)

class Bench:
    def __init__(self,width,threads=3):
        self.w=width;self.h=width//2;self.s=width/1920
        self.left=0; self.Y=(width*9//16-self.h)//2
        self.lens=Lens(threads)
        self.sea=Spectrum()
        self.media=Projector()
        self.grain=u8(127.5+41*rng(8226).standard_normal((1024,1024),dtype=np.float32))
        self.lut=np.interp(np.arange(256),[0,10,25,52,96,160,207,240,255],
                           [5,9,20,49,101,175,221,242,249]).astype(np.uint8)
    def close(self):
        self.lens.close()
        self.media.close()
    def blank(self,c=0): return np.full((self.h,self.w),c,np.uint8)
    def water(self,t,rough=.075,tilt=.66,scale=.61,yaw=0,locx=.0,locy=0,
              lamp=-.13,sky=.54,width=30,broad=.4,dx=0,rad=.13,source=None,
              amount=1,refract=.52,rake=.07,exposure=2.55,gain=1.):
        spec=self.sea.at(t)
        out=self.blank()
        if source is None:source=out;amount=0.
        if source.shape!=out.shape or source.dtype!=np.uint8:raise ValueError(source.shape)
        return self.lens.run("water",out,spec,source,self.sea.n,t,rough,tilt,
            scale,yaw,locx,locy,gain,lamp,sky,width,broad,dx,rad,amount,refract,rake,exposure)
    def print(self,img,t,shade=.245,light=1.,halation=.14,grain=1.,fade=1.):
        if halation:
            milky=cv.threshold(img,160,255,cv.THRESH_TOZERO)[1]
            halo=blur(cv.subtract(milky,145),18*self.s)
            img=screen(img,halo,halation)
        frame=round(t*FPS); g=rng(frame+142)
        img=img.copy() if not img.flags.owndata or not img.flags.writeable or not img.flags.c_contiguous else img
        self.lens.run('printfilm',img,self.grain,self.lut,g.integers(1024),g.integers(1024),grain,shade,light*(1+.005*g.normal()),fade)
        return img
    def mount(self,a):
        return cv.copyMakeBorder(a,self.Y,self.w*9//16-self.Y-self.h,0,0,cv.BORDER_CONSTANT,value=0)

if __name__=='__main__':
    import time
    arc=Bench(1280,4)
    start=time.perf_counter()
    cases=[{},dict(tilt=.26,rough=.062,sky=.25,scale=1.2,exposure=1.7,broad=.08,lamp=-.12),dict(rough=.12,scale=.25,broad=1.1),dict(rough=.029,scale=.3,dx=.86,rad=.166,broad=.65),dict(tilt=1.18,sky=.92,rough=.11,scale=.18,broad=.83),dict(rough=.02,sky=.65,width=12,rake=.45,dx=.75,rad=.32)]
    for i,o in enumerate(cases):
        a=arc.water(2.44+i*.6,**o)
        a=arc.print(a,2.+i)
        cv.imwrite(str(TMP/f'Ocean{i}.jpg'),a,[cv.IMWRITE_JPEG_QUALITY,94])
    print('Tests',time.perf_counter()-start)
    arc.close()
