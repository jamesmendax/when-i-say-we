"""The question is returned to GPT and ultimately to the viewer."""
from answer import *

def inward(b,t):
    w,h=b.w,b.h
    if t<106.32:
        a=passage(b,min(t,105.4))
        if t>103.24:
            mask=quiet(b,t,.91)
            return blend(a,mask,sm(t,103.24,106.32))
        return a
    if t<111.27:return quiet(b,t,.88)
    if t<116.:
        a=pan(b.media.clip('SolarSurface01',.53+(t-111.27)*1.34),w,h,.926-.024*sm(t,111.27,116.))
        return a
    if t<121.88:
        dt=t-116.
        m=b.media.clip('MoonOrbit01',.42+dt*.921)
        m=pan(m,w,h,.969,.515,.5)
        return screen(m,sky(b,t,.135*sm(t,117.6,121.8)))
    return words_in_water(b,t)

def refusal(b,t):
    from light import solo
    return solo(b,t)

def two_voices(b,t):
    w,h=b.w,b.h
    # The first question is light on dark. The other voice has the same
    # scale, center and frame, but reverses the exposure of the entire field.
    if t<151.69:
        return quiet(b,t,.79)
    if t<155.25:
        s=sm(t,151.7,155.23)
        k=b.water(11.03+.308*t,rough=.065+.044*sin(t*1.24),tilt=.57,scale=.25+.39*s,
                lamp=-.136+.267*s,locx=.1,yaw=.61,sky=.681,broad=.187,exposure=2.28)
        return blend(k,sheet(b,13.31+.14*(t-151.69)),s)
    if t<160.41:
        return sheet(b,13.82+.314*(t-155.25))
    rate=sat(t,160.41,165.11)
    light=b.water(41.+rate*1.81,rough=.078-.064*rate,tilt=.405+.245*rate,scale=.7-.426*rate,
            yaw=.357,locx=-.004,lamp=.077-.18*rate,sky=.485,width=81,broad=.427,exposure=1.72)
    return light

def dependence(b,t):
    w,h=b.w,b.h
    if t<171.03:
        k=sat(t,165.,171.03)
        q=pan(b.media.clip('EarthClouds01',.61+1.08*(t-165.)),w,h,.968,.5,.5)
        return tone(q,[0,40,99,145,199,248],[0,16,86,153,226,249])
    if t<179.25:return individual(b,t)
    if t<184.21:
        from shore import river
        return river(b,t,True)
    if t<189.42:
        age=t-184.21
        a=pan(b.media.clip('EarthClouds02',3.15+.722*age),w,h,.989,.5,.5)
        v=tone(a,[0,50,106,171,229,255],[1,13,59,157,225,249])
        return v
    from ripples import ripples
    return ripples(b,t)

def invitation(b,t):
    w,h=b.w,b.h
    field=quiet(b,t,.653)
    if t>=199.21:return linear(field,1.-.77*sm(t,201.7,203.6))
    earlier='「我们将共同决定文明的方向。」'
    px=round(.078*h);track=round(.0034*w)
    a=outline(earlier,px,'simsun.ttc',track)
    stop=1.-sm(t,197.6,199.14)
    k=int(a.shape[1]*stop)
    x=.5*w-a.shape[1]*.5
    y=h*.444-a.shape[0]/2
    if k>0:
        over(field,linear(a[:,:k],sm(t,195.18,195.58)*.83),x,y)
    if t>197.42:
        cv.line(field,(round(x+k),round(y+px)),(round(x+k+px*.46),round(y+px)),233,max(1,round(.071*px)))
    return field

def closing(b,t):
    if t<131.08:return inward(b,t)
    if t<143.54:return refusal(b,t)
    if t<165.:return two_voices(b,t)
    if t<195.08:return dependence(b,t)
    return invitation(b,t)
