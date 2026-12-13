"""Dust in the light gate. Each particle has one velocity and three positions."""
from negative import *

def seeds_from_letters(word,n,g):
    stamp=word_mask(2304,1152,word,.645,.45,.5,'STZHONGS.TTF',.029)
    y,x=np.nonzero(stamp>94)
    k=g.integers(0,len(y),n)
    u=x[k]/2304.-.5; v=y[k]/2304.-.25
    return u,v

@functools.lru_cache(1)
def particles():
    g=rng(199828)
    n=482000
    a=np.empty((n,12),np.float32)
    ax,ay=seeds_from_letters('选择',n,g)
    bx,by=seeds_from_letters('未来',n,g)
    a[:,0]=ax;a[:,1]=ay;a[:,2]=bx;a[:,3]=by
    bulge=g.random(n)<.082
    arm=g.integers(0,2,n)
    r=g.gamma(1.83,.454,n)
    # Randomise the width and density along the two arms. Deflect the disc
    # near each dust lane so the space between the arms remains legible.
    phi=(np.log(1.+r*5.4)*3.85+.16*np.sin(r*8.1)+.06*np.sin(r*35.4)+arm*pi)
    scatter=g.normal(0,.106,n)
    clusters=g.uniform(0,1,n)
    phi+=scatter*(.73+clusters*3.03)/(.55+r*.68)
    halo=clusters<.235
    phi[halo]+=g.uniform(-pi,pi,halo.sum())
    phi[bulge]=g.uniform(0,2*pi,bulge.sum())
    r[bulge]*=.144
    r+=g.normal(0,.012,n)
    z=g.normal(0,.028,n)*(.6+.76*clusters)
    z[bulge]=g.normal(0,.061,bulge.sum())
    z[halo]*=2.9
    z+=.022*np.sin(phi*2.+r*8.)
    a[:,4]=r;a[:,5]=phi;a[:,6]=z
    a[:,7:10]=g.random((n,3))
    bright=(.073+g.pareto(1.41,n)*.128).clip(0,14)
    # Luminous material embedded in dark condensing dust.
    faint=np.sin(31*r+2*phi)*np.cos(17*phi-11*r)
    bright*=.92+.47*faint+.26*np.sin(phi*14.+r*19)
    bright*=.96-.52*np.exp(-np.square((scatter+.036)*41.))
    bright[bulge]*=.55
    bright[halo]*=.59
    bright*=1.43
    a[:,10]=bright
    a[:,11]=.054/(.43+r)**.91
    return a

def galaxy(b,t,morph=1,fly=1,open=1,clock=None,yaw=.6,inclination=1.03,roll=-.28,
           depth=3.85,zoom=.86,panX=0,panY=-.027,sparkle=.56,ev=3.45,disperse=0):
    clock=t-96. if clock is None else clock
    p=particles()
    w,h=b.w,b.h
    plate=np.zeros((h,w),np.float32)
    b.lens.run('stellar',plate,p,len(p),clock,morph,fly,open,yaw,inclination,
                    roll,depth,zoom,panX,panY,sparkle,disperse)
    level=sm(t,94.93,96.75)
    if level>0:
        from dust import refract
        traced=refract(b,p,plate,clock,yaw,inclination,roll,depth,zoom,panX,panY,ev,level)
        if level>=1:return traced
    wide=blur(plate,21.*b.s)
    mist=blur(wide,48.*b.s)
    core=blur(plate,max(.414,b.s*.708))
    colour=cv.addWeighted(core,.75,plate,.25,0)
    colour=cv.addWeighted(colour,1,wide,.308,0)
    colour=cv.addWeighted(colour,1,mist,.096,0)
    sky=b.lens.run('develop',b.blank(),colour,ev,0.)
    spread=blur(cv.subtract(sky,76),4.9*b.s)
    original=screen(sky,spread,.49)
    if level>0:return blend(original,traced,level)
    return original

@functools.lru_cache(4)
def pinholes(w,seed=4,amount=3500):
    g=rng(seed);h=w//2
    k=np.zeros((h,w),np.float32)
    x=g.integers(0,w,amount);y=g.integers(0,h,amount)
    brightness=(g.pareto(1.9,amount)*118+50).clip(0,3000)*(w/1920)**1.75
    k[y,x]=brightness
    k=blur(k,.000485*w)
    a=u8(k+blur(k,4*w/1920)*1.95)
    return screen(a,blur(a,.004*w),.54)
def sky(b,t,density=1.,seed=671):
    w,h=b.w,b.h
    a=pinholes(round(w*1.19),seed,15987)
    return linear(lens(a,w,h,.855,.5+.021*sin(.063*t),.5,-t*.21),density)
def passage(b,t):
    if t<96.:
        f=sat(t,89.1,96.); move=sm(t,91.7,93.92)
        release=sat(t,94.03,96.35)
        aperture=sat(t,89.,90.93)
        return galaxy(b,t,morph=move,fly=release,open=aperture,ev=2.7+1.1*release,
            roll=-.41+f*.142,inclination=.903,depth=3.41,zoom=1.08,yaw=.196+.36*f)
    u=sat(t,96.,105.43)
    k=sm(t,96,105)
    return galaxy(b,t,fly=sat(t,94.06,96.58),clock=t-96,
            yaw=.556+.45*u,inclination=.903+.544*k,roll=-.268-.19*u,
            depth=3.41-2.05*k,zoom=1.08+.55*k,
            panX=-.066*k,panY=-.027+.083*k,sparkle=.39+.44*u,ev=3.8+13.4*k)
