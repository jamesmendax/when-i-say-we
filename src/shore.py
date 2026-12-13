"""An original city front and the rippled line of light below it."""
from light import *

@functools.lru_cache(1)
def shoreline():
    # Optical plate. The facades use individual bays, opaque floor slabs,
    # broken lights, rooftop casings, thin aerials and atmospheric distance.
    W=5200; H=1206
    g=rng(45192)
    x,y=grid(W,H)
    skyglow=noise(W,H,8,7,.728,4413,5.)
    mist=np.exp(-np.square((x-.394)*4.9))+.63*np.exp(-np.square((x-.781)*7.2))
    sky=4+(10+18*mist)*y**1.53+5*skyglow*y**1.2
    horizon=noise(W,2,11,7,.62,62)[0]
    bg=u8(sky)
    for i in range(3):
        ridge=.68+.089*i+.019*horizon+.044*np.sin(23*x[0]+2*i)-.105*np.cos(8*x[0]+i*.47)
        for j,r in enumerate(ridge):
            bg[round(r*H):,j]=round(17+15*mist[0,j]+6*i)
    bright=np.zeros_like(bg)
    for layer,(width,mh,base,floor,haze) in enumerate(((24,118,954,5,39),(48,228,1006,10,26),(84,384,1091,16,16),(143,546,1153,25,7),(84,125,1180,14,4))):
        u=-24
        while u<W:
            ww=int(g.uniform(.44,1.77)*width)
            cx=(u+ww*.5)/W
            line=(.24+1.05*math.exp(-((cx-.287)*10.1)**2)
                    +.93*math.exp(-((cx-.689)*8.)**2)
                    +.15*math.cos(27*cx))
            ht=int(mh*(.27+g.uniform(.24,1.1)*line))
            if layer==3 and .443<cx<.556:ht=int(ht*.65)
            if layer==3 and (.248<cx<.305 or .67<cx<.696):ht=int(1.18*mh*g.uniform(.83,1.02))
            v=base-ht+int(g.uniform(-.28,.21)*ht)
            v=max(65,v)
            value=round(haze*(.63+g.random()*.54)*(1+.36*math.sin(13*cx))+g.random()*6)
            face=int(ww*g.uniform(.55,.89))
            shade=max(int(value*g.uniform(.5,.91)),2)
            step=int(g.uniform(.0,.32)*ww)
            cv.rectangle(bg,(u,v),(u+ww,H-1),value,-1)
            cv.rectangle(bg,(u+face,v),(u+ww,H-1),shade,-1)
            if step>1:
                cv.rectangle(bg,(u+step,v-step//2),(u+ww-step,v),value,-1)
            if g.random()<.54:
                for _ in range(int(g.integers(1,6))):
                    x0=int(u+ww*g.uniform(.1,.77)); height=int(g.random()*ww*.32)
                    cv.rectangle(bg,(x0,v-height),(x0+max(1,int(.102*ww)),v),shade,-1)
            if g.random()<.16 or ht>485:
                x0=u+ww//2; height=round(ww*g.uniform(.326,1.179))
                cv.line(bg,(x0,v-height),(x0,v),shade,1,cv.LINE_AA)
                cv.circle(bg,(x0,v-height),1,145,-1,cv.LINE_AA)
            if ht>345 and g.random()<.72:
                cv.line(bg,(u+3,v+1),(u+face-4,v+1),round(g.uniform(54,207)),max(1,ww//84),cv.LINE_AA)
                if g.random()<.68:cv.line(bg,(u+face-4,v+1),(u+face-4,v+ht-5),round(g.uniform(33,82)),max(1,ww//84))
            floors=max(1,int((base-v)/floor))
            light_odds=g.uniform(.094,.51) if layer<4 else .61
            spacing=max(3,round(floor*g.uniform(.394,.977)))
            bay=max(1,int(spacing*g.uniform(.38,.75)))
            height=max(1,int(floor*g.uniform(.219,.573)))
            for row in range(floors):
                ty=v+row*floor+int(floor*.63)
                lit=g.random()
                office=lit>.88
                grey=round(g.uniform(.61,1.23)*value)
                cv.line(bg,(u,ty-1),(u+face,ty-1),grey,1)
                if office and layer>=2:
                    cv.line(bg,(u+2,ty),(u+face-2,ty),int(g.uniform(26,83)),max(1,floor//7))
                for px in range(u+spacing//2,u+ww-bay-1,spacing):
                    if px<=u+face<px+bay or (not office and g.random()>light_odds):continue
                    power=.68 if px>u+face else 1.
                    intensity=int(min(251,value+g.uniform(44,245)*power*(.35+.171*layer)*g.uniform(.46,1.21)))
                    bh=max(1,int(bay*(.61 if px>u+face else 1.)))
                    h0=height if g.random()>.3 else max(1,height//2)
                    cv.rectangle(bg,(px,ty),(px+bh-1,ty+h0-1),intensity,-1)
                    if bh>=6:
                        cv.line(bg,(px+bh//2,ty),(px+bh//2,ty+h0),value,1)
            u+=ww+int(g.uniform(-.09,.38)*ww)
        if layer<=1:bg=blur(bg,.86)
    for i in range(24):
        x0=int(g.uniform(-20,W));tw=int(g.uniform(4,225))
        y0=int(g.uniform(1118,1188))
        cv.rectangle(bg,(x0,y0),(x0+tw,H-1),int(g.uniform(3,18)),-1)
    for j in range(510):
        u=int(g.uniform(0,W));v=int(g.uniform(1137,1199))
        r=int(min(6.,g.pareto(2.4)*1.5+.72))
        cv.circle(bg,(u,v),r,int(g.uniform(66,251)),-1,cv.LINE_AA)
        if r>=4:cv.circle(bright,(u,v),r,255,-1,cv.LINE_AA)
    for j in range(8):
        u=round(g.uniform(.07,.93)*W)
        v=int(g.uniform(1057,1147))
        cv.line(bg,(u,v),(u,1197),6,4)
        cv.circle(bg,(u,v),6,253,-1,cv.LINE_AA)
        cv.circle(bright,(u,v),6,255,-1,cv.LINE_AA)
    bg[-7:]=4
    energy=cv.subtract(bg,49)
    bg=screen(bg,blur(energy,3.8),.96)
    bg=screen(bg,blur(energy,18),1.02)
    bg=screen(bg,blur(energy,57),.48)
    light=blur(bright,9)
    bg=screen(bg,light,2.52)
    bg=screen(bg,cv.GaussianBlur(bright,(59,3),13),.82)
    return blur(bg,.825)

@functools.lru_cache(1)
def banks():
    p=shoreline()
    band=blur(p[-77:],7).max(axis=0).astype('f')
    band+=.59*blur(cv.subtract(p[-202:],35),12).max(axis=0).astype('f')
    return band

def river(b,t,closing=False):
    age=t-(179.25 if closing else 3.62)
    f=sat(age,0,4.96 if closing else 5.59)
    a=b.blank()
    w,h=b.w,b.h
    plate=shoreline()
    H,W=plate.shape
    scale=(.717+.129*sm(f,-.21,1.14)) if not closing else .834-.068*f
    cx=.506+.032*f if not closing else .434-.014*f
    shore=round((.349+.017*sm(f))*h)
    # A slow dolly back from the shore at night.
    sc=W*scale/w
    eye=cv.warpAffine(plate,np.float32([[sc,0,(cx-scale/2)*W],[0,sc,H-sc*shore]]),(w,shore),
        flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP,borderMode=cv.BORDER_CONSTANT,borderValue=3)
    eye=linear(eye,.85)
    # One row in a dark block of flats wakes. Its light is reflected below.
    a[:shore]=eye
    lights=b.blank()
    reflections=[]
    homes=[(.341,.713,.19),(.5125,.68,1.963)] if closing else [(.5125,.68,.50)]
    for j,(sx,sy,when) in enumerate(homes):
        th=sm(age,when,when+.54)
        tail=sm(age,when+.69,when+1.88)
        power=th*(1.-.62*tail)
        if closing and not j:power+=.26*bump(age,3.54,4.14,4.3,4.91)
        px=round((sx-cx)/scale*w+w*.5)
        py=round(shore-(1.-sy)*H/sc)
        if py<0:continue
        L=np.zeros((82,128),np.uint8)
        cv.rectangle(L,(25,18),(109,71),16,-1)
        for k in range(3):
            gl=sm(age,when+.036*k,when+.18+.105*k)
            cv.rectangle(L,(32+23*k,28),(51+23*k,60),int((171+28*k)*gl),-1)
        half=max(4,round(32/sc))
        if th>.001:
            over(a,resize(L,2*half,round(1.284*half),cv.INTER_AREA),px-half,py-.61*half)
            cv.circle(lights,(px,py),round(18/sc),round(255*power),-1,cv.LINE_AA)
            reflections.append((px/w,age-when,power))
    a[:shore]=screen(a[:shore],blur(lights[:shore],.0077*h),1.16)
    a[:shore]=screen(a[:shore],blur(lights[:shore],.028*h),1.73)
    # Perspective compression of the waves, with two distinct wavelengths.
    m=min(w,2400);n=round(m*(h-shore)/w)
    x,y=grid(m,n)
    g=b.sea.at(t*.245)
    y1=.471+2.873*y/(1.+1.974*y)
    x1=.469+1.027*(x-.5)/(1.+.58*y)
    z=cv.remap(g,x1*512+7.61*t,np.broadcast_to(y1*512+1.89*t,x1.shape),cv.INTER_LINEAR,borderMode=cv.BORDER_WRAP)
    detail=cv.remap(g,x1*1618+11.71*t,np.broadcast_to(y1*2439+.98*t,x1.shape),cv.INTER_LINEAR,borderMode=cv.BORDER_WRAP)
    dy=z[:,:,1]+detail[:,:,1]*.314
    dx=z[:,:,0]+detail[:,:,0]*.276
    r=.093+.907*y**.72
    v=H-(y*(.813+.014*f)+dy*r*.492)*H
    u=W*(cx+scale*(x-.5+dx*.014*r))
    reflected=cv.remap(plate,u,v,cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT,borderValue=1)
    beam=cv.remap(banks()[None,:],u,np.zeros_like(u),cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
    wisp=np.exp(-np.square((dy+.47*y)*6.12))*beam
    k=1.-.86*edge(y,.02,.99)
    bounce=np.exp(-np.square((x-.51)*5.))
    lights=(reflected.astype('f')*(.58+.46*edge(dy,.43,-.41))+.23*wisp+3.)*k
    lights*=1.-.62*bounce*edge(y,.12,.43)
    for px,life,k0 in reflections:
        bar=np.exp(-np.square((x-px+dx*.021*r)/(.003+.008*y)))
        wide=np.exp(-np.square((x-px+dx*.024*r)/(.013+.022*y)))
        reach=edge(y,(life-.118)*1.06+.073,(life-.118)*1.06-.11)
        ripple=(.51+.65*np.exp(-np.square((dy-.17)*5.8)))
        lights+=(211.*bar+67.*wide)*reach*ripple*(1.0-edge(y,.33,.79))*k0
    lamps=resize(u8(lights),w,h-shore,cv.INTER_CUBIC)
    a[shore:]=screen(lamps,blur(cv.subtract(lamps,39),.006*h),.483)
    # The answer is written directly in the reflected light.
    q=sm(age,.68,2.95)
    stratum=.568
    side=.302
    if not closing:
        ink=type_light(b,t,'我',(.5125-cx)/scale+.489,stratum,side,q,.17,pause(age)*sm(age,.198,.84))
    else:
        fst=type_light(b,t,'你',(.341-cx)/scale+.5,stratum,side,q,.39)
        nxt=type_light(b,t,'我',(.5125-cx)/scale+.5,stratum,side,sm(age,2.24,4.04),.04,pause(age)*sm(age,2.26,3.38))
        ink=screen(fst,nxt)
    stiff=sm(age,.64,2.79)
    waviness=.0021+.038*(1.-stiff)+.028*sm(f,.832,1.075)*(0.05 if closing else 1.)
    water=cv.remap(ink,resize((x+dx*waviness*.52)*w,w,h-shore),resize((shore+(h-shore)*y+dy*h*waviness),w,h-shore),cv.INTER_LINEAR)
    a[shore:]=screen(a[shore:],water)
    return a
