"""Fine-grained extinction inside the two spiral arms of the original negative."""
from core import *

@functools.lru_cache(1)
def dustmap():
    n=2048
    x,y=grid(n,n,True)
    x=x*5.6;y=y*5.6
    r=np.sqrt(x*x+y*y)
    band=np.log1p(r*5.4)*3.85+.16*np.sin(8.1*r)+.037*np.sin(35.4*r)
    phi=np.arctan2(y,x)-band
    coarse=noise(n,n,38,6,.712,6016)
    fine=noise(n,n,144,5,.81,137)
    m=coarse+.38*fine
    primary=np.sin(phi+.102*m+.161-.056*np.sin(r*8.61))
    branch=np.sin(phi+.278+.088*coarse+.044*np.sin(r*19))
    channel=np.exp(-np.square(11.6*primary))+.53*np.exp(-np.square(21.*branch))
    cloud=.21+.72*edge(m,-.95,1.09)
    connected=np.exp(-np.square(4.6*primary))
    scatter=.36*edge(coarse+.59*fine,-1.7,2.09)
    patch=channel*cloud+.21*connected+.47*scatter
    cut=edge(r,.053,.176)*edge(r,2.16,1.68)
    transmission=.895-.265*connected*cloud-.73*patch
    transmission+=.168*edge(fine,-.53,.77)
    transmission=np.clip(transmission,.149,1.12)
    return u8(211*(1.-(1.-transmission)*cut))
def opacity(b,t,yaw,inc,roll,depth,zoom,x0,y0):
    width=min(b.w,1912);height=width//2
    x,y=grid(width,height)
    u=x-.50-x0;v=.50*(y-.5)-y0
    east=(u*cos(roll)+v*sin(roll))
    north=(v*cos(roll)-u*sin(roll))
    d=np.maximum(.017,zoom*cos(inc)-north*sin(inc))
    vx=depth*cos(inc)*east/d
    vy=depth*north/d
    r=np.sqrt(vx*vx+vy*vy)
    theta=yaw+t*.054/(.43+r)**.91
    cs,sn=cv.polarToCart(np.ones(r.shape,'f'),theta)
    mx=(vx*cs+vy*sn)*(2048./5.6)+1023.5
    my=(-vx*sn+vy*cs)*(2048./5.6)+1023.5
    atlas=dustmap()
    m=cv.remap(atlas,mx,my,cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT,borderValue=211)
    return resize(blur(m,.47),b.w,b.h)

@functools.lru_cache(5)
def diffraction(res):
    # The cross is very close to the emulsion. Only a small minority of
    # foreground stars resolve the aperture edges.
    x,y=np.meshgrid(np.arange(-res,res+1,dtype='f'),np.arange(-res,res+1,dtype='f'))
    s=res/14.
    r=np.sqrt(x*x+y*y)/s
    spikes=np.maximum(np.exp(-(np.abs(x+.069*y)/(.514*s))**1.6),np.exp(-(np.abs(y-.069*x)/(.36*s))**1.6))
    m=1.02*np.exp(-.85*r*r)+.283*np.exp(-.314*r)+.843*spikes/(1+(.34*r)**2)
    return m*edge(r,14.,10.)

def pinlights(b,t,sky,p,yaw,inc,roll,depth,zoom,x0,y0,level):
    pts=p[p[:,10]>8.2]
    r,phi,z=pts[:,4:7].T
    a=phi+yaw+t*pts[:,11]
    x=r*np.cos(a);y=r*np.sin(a)
    v=cos(inc)*y-sin(inc)*z
    dz=depth+sin(inc)*y+cos(inc)*z
    scale=zoom/np.maximum(.14,dz)
    px=b.w*(.5+x0+scale*(x*cos(roll)-v*sin(roll)))
    py=b.w*(.25+y0+scale*(x*sin(roll)+v*cos(roll)))
    keep=(px>0)&(px<b.w)&(py>0)&(py<b.h)&(dz>.2)&(pts[:,9]>.43)
    amp=.2+.8*np.cos(t*1.24+phi+pts[:,7]*13.71)**6
    amp*=.22+1.4*np.power(pts[:,9],6)
    amp*=np.minimum(1.74,3./np.maximum(.32,dz))
    ink=b.blank()
    for x,y,m,seed in zip(px[keep],py[keep],amp[keep],pts[keep,8]):
        size=round(b.s*(13 if seed<.84 else 24))
        over(ink,u8(diffraction(size)*m*level*247),x-size,y-size)
    return screen(sky,ink)
def refract(b,p,plate,clock,yaw,inc,roll,depth,zoom,px,py,ev,amount):
    tau=opacity(b,clock,yaw,inc,roll,depth,zoom,px,py)
    # Extinguish the hot core gently so the two dust lanes stay distinct
    # during the original camera move. Preserve individual points above them.
    narrow=blur(plate,max(.44,.76*b.s))
    wide=blur(narrow,6.6*b.s)
    back=blur(wide,27.*b.s)
    halo=blur(back,59.*b.s)
    fog=cv.addWeighted(back,.208,halo,.044,0.)
    grains=cv.addWeighted(narrow,.719,plate,.281,0.)
    gas=cv.addWeighted(grains,.773,wide,.304,0.)
    layer=cv.multiply(gas,tau,scale=1./211.,dtype=cv.CV_32F)
    layer=cv.addWeighted(layer,1.,fog,.44,0.)
    y=b.lens.run('develop',b.blank(),layer,ev*(.864-.328*sm(clock,1.,7.64)),0.)
    y=screen(y,blur(cv.subtract(y,115),4.61*b.s),.397)
    y=screen(y,blur(cv.subtract(y,173),18.*b.s),.792)
    return pinlights(b,clock,y,p,yaw,inc,roll,depth,zoom,px,py,amount)
