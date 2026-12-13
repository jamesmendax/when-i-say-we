"""Opening and reply. The image has two speakers and only one answer."""
from exchange import *
from press import typecase

def open_question(b,t):
    if t<3.62:return figure(b,t)
    if t<9.21:
        from shore import river
        q=river(b,t)
        if t<4.96:
            k=sm(t,3.62,4.87)
            v=b.water(t*.39,rough=.159-.126*k,tilt=.84,scale=.81,locy=.37,source=q,
                lamp=-.13,amount=.77+.23*k,refract=2.*(1.-k),broad=.23)
            if t<4.:v=blend(figure(b,t),v,sm(t,3.62,4.))
            q=blend(v,q,sm(t,3.96,4.81))
        return q
    if t<11.98:
        w,h=b.w,b.h
        p=sheet(b,t)
        # The moving ink focuses once before the paper receives the sentence.
        mark=legend(w,h,'我们',.716,.426,.50,.034)
        gather=bump(t,9.21,10.19,10.57,11.61)
        k=sm(t,10.61,11.94)
        wet=b.water(t*.286,rough=.025+.081*(1.-gather),tilt=.747,scale=.43,
                    source=mark,amount=.991,refract=.139+1.15*(1.-gather)**1.52,
                    lamp=.13,sky=.37)
        wet=cv.addWeighted(wet,.75,blur(wet,5.*b.s),.25,0)
        return cv.subtract(p,linear(wet,(.42+.243*gather)*(1.-k)))
    if t<18.:return sheet(b,t)
    if t<28.75:return typecase(b,t)
    return admission(b,t)

@functools.lru_cache(18)
def legend(w,h,s,size,cy=.439,cx=.5,gap=.012,face='STZHONGS.TTF'):
    return word_mask(w,h,s,size,cy,cx,face,gap)

def pool(b,t,power=1):
    return b.water(9.43+t*.255,rough=.059,tilt=.48,scale=.58,yaw=.13,locy=-.8,
        lamp=.13+.07*sin(.5*t),sky=.264,broad=.05,width=52,exposure=1.22*power)
def quiet(b,t,power=.46):
    w,h=b.w,b.h
    globe=pool(b,t)
    x,y=grid(256,128)
    cut=.04+.96*edge(abs(y-.465),.13,.37)
    return mul(globe,resize(u8(255*power*cut),w,h))

def words_in_water(b,t):
    w,h=b.w,b.h
    txt=legend(w,h,'我也同意',.268,.426,.5,.056)
    # The one unambiguous reply stays legible before its reflection breaks.
    u=sm(t,126.67,130.95)
    k=sm(t,121.88,123.36)
    src=b.water(t*.36,rough=.012+.15*(1-k+u),tilt=.61,scale=.52,locy=-.12,
                source=txt,lamp=.02,sky=.33,amount=.985,refract=1.77*(1-k+u)+.07,broad=.03)
    return screen(linear(pool(b,t),.14+.42*u),linear(src,.98-.44*u))

def admission(b,t):
    w,h=b.w,b.h
    if t<33.0:return quiet(b,t,.93)
    if t<38.67:
        # With the second character gone, only "I" is left.
        x=sm(t,34.32,37.96);k=sm(t,33.,33.56)
        hold=legend(w,h,'我',.525,.438,.351,.0)
        change=legend(w,h,'们',.525,.438,.649,.0)
        a=b.blank()
        over(a,hold,w*.149*x,0)
        if x<1:
            v=b.water(10.+t*.395,rough=.001+.186*x,tilt=.67,scale=.532,
                      source=change,amount=1.,refract=.13+2.6*x,broad=.05,lamp=.2)
            a=screen(a,v,1.-x**1.55)
        return screen(linear(pool(b,t),.3+.23*x),linear(a,.86*k))
    if t<44.54:
        a=linear(pool(b,t),.3)
        # The viewer's response is never supplied.
        mask=legend(w,h,'我同意',.175,.397,.292,.013)
        over(a,mask,0,0,235)
        right=legend(w,h,'你',.175,.397,.641,.0)
        over(a,linear(right,sm(t,40.18,40.97)),0,0,224)
        response=outline('呢？',round(.171*h),'STZHONGS.TTF')
        over(a,linear(response,sm(t,41.01,41.87)),.795*w-response.shape[1]/2,.391*h-response.shape[0]/2,233)
        mid=round(w*.506)
        cv.line(a,(mid,round(h*.215)),(mid,round(h*.589)),97,max(1,round(b.s*1.55)),cv.LINE_AA)
        return a
    rise=sat(t,44.54,54.68)
    a=pan(b.media.clip('EarthHorizon01',.34+.625*(t-44.54)),w,h,.985-.044*rise)
    a=tone(a,[0,20,57,115,180,254],[0,10,36,122,204,255])
    return screen(a,sky(b,t,.235),sm(t,44.54,46.))
