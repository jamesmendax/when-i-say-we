"""Light returned by the same surface after one character has been taken away."""
from core import *
from negative import outline

def sentence(b,cut,join):
    w,h=b.w,b.h
    plate=b.blank()
    gap=.167*w
    size=round(.259*h)
    for i,c in enumerate('我不同意'):
        glyph=outline(c,size,'STZHONGS.TTF')
        x=w*.5+(i-1.5)*gap
        if i==1 and cut>0:
            H,W=glyph.shape;X,Y=grid(W,H)
            mask=1.-edge(Y-.18*(X-.5),1.18-cut*1.36,1.3-cut*1.36)
            glyph=mul(glyph,u8(255*mask))
        elif i>1:x-=gap*.5*join
        elif i==0:x+=gap*.5*join
        over(plate,glyph,x-glyph.shape[1]*.5,h*.423-glyph.shape[0]*.5)
    return plate

@functools.lru_cache(3)
def screen_space(w):
    # Keep the ripples in world space and project their normals with distance.
    h=w//2
    x,y=grid(w,round(h*.302))
    return x,y,.475+.39*(x-.5)/(1.+.66*y),.113+y*.145/(1.+1.03*y)

def lake(b,t,plate,words):
    gain=bump(t,136.15,137.85,142.85,143.54)
    if gain<.00001:return plate
    w,h=b.w,b.h
    m=min(w,1440)
    x,y,u,v=screen_space(m)
    z=b.sea.at(142.04+t*.228)
    a=cv.remap(z,u*512+8.6*t,np.broadcast_to(v*512+3.17*t,u.shape),cv.INTER_LINEAR,borderMode=cv.BORDER_WRAP)
    c=cv.remap(z,u*1687-5.8*t,np.broadcast_to(v*2382-1.19*t,u.shape),cv.INTER_LINEAR,borderMode=cv.BORDER_WRAP)
    slope=a[:,:,1]+.27*c[:,:,1]
    pitch=a[:,:,0]+.24*c[:,:,0]
    wake=sm(t,142.09,143.56)
    # The lower edge of the missing stroke sends ripples across its reflection.
    r=np.sqrt(((x-.4165)*2)**2+((y-.38)*.613)**2)
    reach=max(0.,t-139.42)*.267
    ring=np.exp(-np.square((r-reach)*9.16))*np.sin(96*(r-reach))*sm(t,139.48,140.11)
    slope=slope+.76*ring
    amplification=.0062+.109*y*y+.149*wake
    xm=w*(x+pitch*amplification*.179)
    ym=h*(.566-y*.492+amplification*slope)
    reflection=cv.remap(words,xm,ym,cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT)
    # Narrow grazing highlights mark the waterline without drawing a boundary.
    shine=(.20+.80*np.cos(5.58*x-.15*t)**4)
    light=46.*np.exp(-np.square((slope-.54)*6.13))
    light+=88.*np.exp(-np.square((slope+.16)*9.56))*np.exp(-6.2*y)
    light+=8.91*np.exp(-np.square((pitch+.5)*3.67))
    light+=.63*np.exp(-np.square((y-.044-.013*slope)*90.))*(.24+.76*shine)*121.
    k=edge(y,.003,.064)*edge(y,.923,.527)*edge(np.abs(x-.50),.50,.29)
    result=u8((reflection*(.437-.129*y+.141*rise(t))+light*shine)*k)
    height=round(.302*h)
    strip=resize(blur(result,.36*m/1440),w,height,cv.INTER_CUBIC)
    y0=round(.566*h)
    dst=plate[y0:y0+height]
    dst[:]=screen(dst,strip,gain)
    return plate

def rise(t):return bump(t,139.2,141.3,142.52,143.04)

def double_image(b,t,plate):
    # The reflection lags by a single phrase. Both images disappear into
    # the original phase of water at the beginning of the intertitle.
    cut=sm(t,139.12,141.39)
    join=sm(t,140.44,142.21)
    written=sentence(b,cut,join)
    mirrored=written if cut==0. else sentence(b,0.,0.)
    plate=lake(b,t,plate,mirrored)
    return screen(plate,written,sm(t,135.7,136.78))
