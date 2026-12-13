"""Each bright piece of type belongs to the essay."""
from negative import *
from letters import WORDS

@functools.lru_cache(1)
def matrices():
    chars=list(dict.fromkeys(c for *_,line in WORDS for c in line if '\u4e00'<=c<='\u9fff'))
    g=rng(987)
    def glyph(c,n):
        stamp=outline(c,round(n*.92),'STZHONGS.TTF')
        y,x=stamp.shape
        if max(x,y)>n*.87:stamp=resize(stamp,round(.87*n*x/max(x,y)),round(.87*n*y/max(x,y)),cv.INTER_AREA)
        a=np.zeros((n,n),np.uint8)
        over(a,stamp,(n-stamp.shape[1])/2,(n-stamp.shape[0])/2)
        if n>640:
            tex=noise(n,n,14,7,.94,178+ord(c))
            pits=u8(np.minimum(0,tex+1.84)*-114)
            a=cv.subtract(a,pits)
            a=blur(a,1.8)
        return a
    hero=np.concatenate([glyph(c,1536) for c in '我们'],axis=1)
    atlas=np.vstack([np.hstack([glyph(c,128) for c in g.choice(chars,size=16)]) for _ in range(16)])
    fibres=rng(9992).standard_normal((1024,1024),dtype=np.float32)
    ring=noise(1024,1024,16,6,.85,812)
    tree=noise(1024,1024,14,6,.88,411,5.9)
    board=u8(128+noise(1024,1024,17,6,.93,121,7.5)*20+fibres*13+cv.GaussianBlur(fibres,(29,3),9)*36+ring*14+tree*10)
    mask=word_mask(2048,1024,'我们',.84,cy=.51,name='STZHONGS.TTF',gap=.03)
    return atlas,hero,board,mask

def typecase(b,t):
    w,h=b.w,b.h
    a,lead,wood,em=matrices()
    f=sat(t,18,28.75)
    k=sm(t,17.3,21.08);z=sm(t,20.74,25.41);wave=sm(t,22.61,24.66)
    span=(.88+2.16*k)*exp(3.838*z)
    data=b.lens.run('typecase',b.blank(),a,lead,wood,em,t-18,
        span,mix(-.302,.044,k)-.044*z,mix(.94,.17,k)*sm(t,25,21),
        -.44*(1-k),mix(.18,-.05,k)+4.42*z,
        mix(-.48,.48,sm(t,17.6,21.14))-.7*z,.4,-.08,.23*(1-z),0,wave,0)
    a=selective(data,.41+.09*k,-.28+.36*k,.17+.25*k,16*(1-wave)+.2)
    if wave:
        a=blend(a,blur(a,1.05*b.s),wave*.42)
    return a

