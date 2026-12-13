"""A continuous dolly towards the inhabited night side of Earth."""
from cosmos import *

@functools.lru_cache(1)
def globe_map():
    img=still('EarthNight')
    return tone(img,[0,5,9,12,18,28,47,85,144,202,255],[1,2,7,12,26,49,92,168,218,239,255])

def local_print(layer,x,y,radius,level,pulse,fountain):
    # Every bloom starts at luminous pixels of the actual photograph.
    h,w=layer.shape
    d=math.ceil(radius*4.8)
    x0=max(0,int(x)-d);y0=max(0,int(y)-d)
    x1=min(w,int(x)+d+1);y1=min(h,int(y)+d+1)
    if x0>=x1 or y0>=y1:return
    q=layer[y0:y1,x0:x1]
    dx=(np.arange(x0,x1,dtype='f')-x)[None,:]
    dy=(np.arange(y0,y1,dtype='f')-y)[:,None]
    rr=(dx*dx+dy*dy)/radius**2
    lum=np.maximum(q.astype('f')-44,0.)
    on=np.exp(-rr*1.12)
    high=lum*on
    # The patch stays visible throughout. Its neighbours change independently.
    halo=blur(high,radius*.53)*1.72+blur(high,radius*1.53)*3.63
    k=level+pulse
    q[:]=u8(q.astype('f')+high*(k-1.)+k*halo*fountain)
def individual(b,t):
    w,h=b.w,b.h
    f=sat(t,171.03,179.25)
    source=globe_map()
    travel=sm(f,-.03,1.076)
    easein=smoother(f,-.08,1.204)
    box=.163*math.exp(-1.166*easein)
    cx=.711-.02263*travel
    cy=.32+.01083*travel
    a=10.3-11.1*travel
    pers=.24-.188*travel
    q=lens(source,w,h,box,cx,cy,a,pers=pers,fill=0,method=cv.INTER_CUBIC)
    land=screen(q,blur(cv.subtract(q,37),6.*b.s),.84)
    length=box*source.shape[1]/w
    k=sm(t,172.0,176.1)
    field=linear(land,1.-.19*k)
    theta=math.radians(a)
    for i,(px,py,span,when) in enumerate(((9163,2190,6.,173.32),(9189,2164,4.4,173.82),(9213,2188,7.37,174.59),(9241,2215,4.7,174.9),(9219,2193,7.03,175.62))):
        x1=px-cx*source.shape[1]
        y1=py-cy*source.shape[0]
        u=(x1*cos(theta)+y1*sin(theta))/length
        v=(-x1*sin(theta)+y1*cos(theta))/length
        z=1./(1.-pers*v/h)
        xx=w*.5+u*z;yy=h*.5+v*z
        peak=sm(t,when,when+.734)
        if i<4:peak*=1.-.94*sm(t,when+.938,when+1.79)
        else:peak*=.94+.06*cos((t-when)*4.27)
        local_print(field,xx,yy,span/length*z,1.-.618*k,peak*1.01,peak*(.77 if i<4 else 1.65))
    return field
