"""Light on the water and moving type. The characters come from the film itself."""
from answer import *
from letters import WORDS

@functools.lru_cache(2)
def lead_plate(c):
    # A full-size photographic print made only of characters already in the essay.
    n=1792
    ws=''.join(ch for _,_,_,line in WORDS for ch in line if '\u4e00'<=ch<='\u9fff')
    drawing=outline(c,round(n*.944),'STZHONGS.TTF')
    ref=np.zeros((n,n),np.uint8)
    over(ref,drawing,.5*(n-drawing.shape[1]),.5*(n-drawing.shape[0]))
    rows=52
    def glyph(lt):
        ink=outline(lt,round(.94*40),'STZHONGS.TTF')
        res=np.zeros((40,40),np.uint8)
        return over(res,ink,.5*(40-ink.shape[1]),.5*(40-ink.shape[0]))
    stamps={ch:glyph(ch) for ch in set(ws)}
    film=np.vstack([np.hstack([stamps[ws[(j*rows+i)%len(ws)]] for i in range(rows)]) for j in range(rows)])
    letters=resize(film,n,n,cv.INTER_AREA)
    # Sharpen the exposure on the same streets that appear below.
    urban=lens(globe_map(),n,n,.0624,.52912,.2354,-28.3)
    g=rng(50967)
    dust=noise(n,n,71,4,.72,771)
    lit=linear(blur(letters,2.),.72)
    x,y=grid(n,n)
    edge_lum=np.maximum(0,(ref.astype('f')-blur(ref,9))*.52)
    # The base remains opaque enough to read when seen on the small print.
    ink=(52+letters*.54+lit*.37+urban*.43+dust*26+edge_lum)
    ink+=g.normal(0.,13.,(n,n)).astype('f')
    spectrum=mul(u8(ink),ref)
    fine=np.zeros_like(ref)
    y0,x0=np.nonzero(ref>190)
    ix=g.choice(len(y0),8255,replace=False)
    fine[y0[ix],x0[ix]]=g.integers(30,256,len(ix),dtype='B')
    fine=u8(blur(fine.astype('f'),1.4)*14)
    spectrum=screen(spectrum,fine)
    # Keep a sparse field of pinholes in the space just beyond each lead edge.
    halo=mul(blur(ref,34),invert(ref))
    glow=mul(halo,linear(letters,.81))
    lamp=cv.addWeighted(glow,.66,spectrum,1.,0.)
    return lamp,ref,fine

def type_light(b,t,letter,cx,cy,scale,k,beat=0,cursor=0):
    """Registration is subpixel. The strokes remain upright during the move."""
    w,h=b.w,b.h
    side=h*scale
    a=b.blank()
    if k<=0 and not cursor:return a
    lamp,ref,dots=lead_plate(letter)
    n=round(side)
    plate=resize(lamp,n,n,cv.INTER_AREA)
    dust=resize(dots,n,n,cv.INTER_AREA)
    m=min(n,460);u,v=grid(m,m)
    # Light comes up in separate granular exposures instead of a wipe.
    phase=.36*np.sin(9.4*u+8.9*v+2.17*t)+.64*np.sin(21.3*v-13.6*u-2.86*t)
    rank=.54*v+.31*u+.068*phase+.046*np.sin(17*u+36*v+t*.87)
    veil=edge(rank,k*1.35-.101,k*1.35-.45)
    flare=np.exp(-np.square((rank-(k*1.35-.29))*12.))
    gain=(.92+.137*phase+.31*flare+.21*beat)*veil
    plume=resize(u8(gain*186),n,n)
    ink=cv.multiply(plate,plume,scale=1/155.)
    ink=screen(ink,cv.multiply(dust,plume,scale=1./238.),1.28)
    over(a,ink,w*cx-side*.5,h*cy-side*.5)
    if cursor:
        # Same low horizontal cursor as the intertitles.
        cut=side*.067
        x=w*cx+.473*side; y=h*cy+.383*side
        cv.line(a,(round(x*16),round(y*16)),(round((x+cut*3.48)*16),round(y*16)),
            round(244*cursor),max(1,round(.028*side)),cv.LINE_AA,4)
    broad=blur(cv.subtract(a,67),.008*h)
    glint=blur(cv.subtract(a,89),.00235*h)
    return screen(screen(a,broad,.62),glint,.98)

def pause(t):
    return .28+.72*(.5+.5*math.cos(2*pi*t/.971))**.61

def draw_cursor(img,cx,cy,side,strength):
    h,w=img.shape
    px=(cx+.473*side*h/w)*w
    py=h*(cy+.383*side)
    size=side*h
    if strength>0.:
        c=round(239.*strength)
        cv.line(img,(round(px*16),round(py*16)),(round((px+.222*size)*16),round(py*16)),
                c,max(1,round(size*.027)),cv.LINE_AA,4)
    return img

def solo(b,t):
    # The moving type cursor belongs to the initial speaker. It comes to rest
    # before the caption about human refusal and stays with the same letter.
    from reflection import lake,sentence
    w,h=b.w,b.h
    img=quiet(b,t,.49 if t<135.2 else (.49-.34*sm(t,135.2,137)+.64*sm(t,142.8,143.54)))
    if t<136.88:
        k=sm(t,131.08,132.98)
        settle=smoother(t,133.31,135.53)
        side=mix(.454+.094*k,.2744,settle)
        cx=mix(.5,.2495,settle);cy=mix(.419,.423,settle)
        ink=type_light(b,t,'我',cx,cy,side,k,.078)
        sig=sm(t,131.08,132.35)
        if sig<1:img=blend(words_in_water(b,t),img,sig)
        glyph=outline('我',round(side*.944*h),'STZHONGS.TTF')
        flat=b.blank()
        over(flat,glyph,cx*w-glyph.shape[1]/2,cy*h-glyph.shape[0]/2)
        ink=blend(ink,flat,sm(t,134.11,135.52))
        if t>=136.15:img=lake(b,t,img,ink)
        draw_cursor(ink,cx,cy,side,sm(t,132.42,132.96)*(.42+.58*pause(t)))
        return screen(img,ink)
    cut=sm(t,139.12,141.39)
    join=sm(t,140.44,142.21)
    written=sentence(b,cut,join)
    if t<138.46:
        # Keep the new sentence attached to the same initial without creating
        # a second 'I'. The reflection gains each letter at the same instant.
        current=sum(t>=mark for mark in (137.04,137.29,137.58))
        if current<3:written[:,round(w*(.333+.167*current)):]=0
        bg=lake(b,t,img,written)
        cursor=.42+.58*pause(t) if not current else .98
        draw_cursor(written,.2495+current*.167,.423,.2744,cursor*sm(t,138.42,137.79))
        return screen(bg,written)
    mirrored=written if cut==0. else sentence(b,0.,0.)
    return screen(lake(b,t,img,mirrored),written)
