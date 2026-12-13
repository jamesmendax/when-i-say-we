"""The two visible possibilities and the field of alternatives."""
from answer import *
from helix import helix

@functools.lru_cache(56)
def title_image(word,sz):
    return typeset(word,sz,'STZHONGS.TTF',max(1,round(sz*.15)))

def distant_world(b,t):
    # Observed cloud detail is printed onto an imagined ringed planet.
    size=b.h
    a=b.media.clip('EarthSurface01',.145+min(6.78,max(0,t-57.81)*.84))
    q=sat(t,57.8,65.99)
    m=min(size,980)
    x,y=grid(m,m); r=.177+.044*q
    u=x-.50;v=y-.314
    X=(u*.962-v*.274)/r
    Y=(u*.274+v*.962)/r
    d2=X*X+Y*Y
    z=np.sqrt(np.maximum(0,1-d2))
    rim=abs(1.-d2)
    light=unit(-.787*X-.626*Y+.103*z)
    tx=(.50+.278*np.arctan2(X,z)+.128*q)*a.shape[1]
    ty=(.5+np.arcsin(np.clip(Y,-1,1))*.31)*a.shape[0]
    study=cv.remap(a,tx,ty,cv.INTER_LINEAR,borderMode=cv.BORDER_WRAP)
    body=(study.astype('f')*.79+63)*(light**.72+.042)+3.5
    edgeGlow=(91*np.exp(-53*rim)+33*np.exp(-9*rim))*(light+.1)
    planet=edge(d2,1.006,.996)
    ring=np.sqrt(X**2+((Y-.08*X)/.212)**2)
    disc=(70+27*np.sin(84*ring)+11*np.sin(227*ring)+28*np.sin(39*ring))
    disc*=edge(ring,1.22,1.41)*edge(ring,2.09,2.03)*(1.-.96*edge(abs(ring-1.714),.034,.009))
    disc*=1-.96*edge(Y-.08*X,.024,-.02)*planet
    disc*=.94-.74*edge(X,.42,1.22)
    base=(body*planet+edgeGlow+disc)
    cap=resize(u8(base),size,size)
    stars=pinholes(size*2,331,14347)
    bg=lens(stars,size,size,.479,.48+.015*q,.49,0)
    a=screen(linear(bg,.62),cap)
    return screen(a,blur(cv.subtract(cap,52),.004*size),.57)

def duo(b,t,caption=True):
    w,h=b.w,b.h;u=t-54.5
    space=sm(t,57.81,58.95)
    part=helix(h,u)
    # The frame first belongs to the helix alone. Its axis slides left as
    # the other half is exposed. The revealing line is a narrow reflected edge.
    a=b.blank()
    x=int((1-space)*.5*h)
    a[:,x:x+h]=part
    if space>0:
        view=distant_world(b,t)
        a[:,x+h:]=view[:,:h-x]
        if space<1:
            a[:,x+h:]=linear(a[:,x+h:],space)
    xg,yg=grid(512,256)
    strength=.87*edge(yg,.39,.713)
    glow=edge(np.abs(xg-.5),.142,.013)
    ends=edge(np.abs(xg-.5),.42,.5)
    mat=1.-strength-.08*ends
    if space>0:mat=mat*(1-.62*glow*space)
    else:mat=mat*edge(abs(xg-.5),.254,.204)
    a=mul(a,resize(u8(255*mat),w,h))
    if space>0:
        mark=round(h+x)
        level=round(112*space)
        cv.line(a,(mark,round(.07*h)),(mark,round(.79*h)),level,max(1,round(.89*b.s)),cv.LINE_AA)
    if not caption:return a
    for j,(s,op,cx) in enumerate([('延长寿命',sm(t,54.58,55.51),.25+.25*(1-space)),('移居太空',sm(t,58.72,59.61),.75)]):
        if op>0:
            txt=title_image(s,round(.102*h))
            over(a,linear(txt,op*.98),cx*w-txt.shape[1]*.5,h*.671-txt.shape[0]*.5)
    return a

# Each proposed end is an equal-sized setting of four printed characters.
# The same two expressions remain at the center as the aperture opens.
ends=('延长寿命','移居太空','消除贫困','结束战争',
    '治愈疾病','保护海洋','理解生命','普及教育','减缓变暖','守护家园','寻找生命','恢复森林',
    '探索宇宙','消除饥饿','改善养老','保护物种','消除偏见','保护隐私','探索深海','开发能源',
    '预防灾害','探索极地','研究意识','保护水源','理解宇宙','改善居住','保存语言','保护文化',
    '寻找新药','减少污染','共享知识','消除歧视','保护冰川','认识自己','守护自由','减少痛苦')
@functools.lru_cache(42)
def setting(word):
    sz=186
    cols=251
    out=np.zeros((4*cols,cols),np.uint8)
    for i,c in enumerate(word):
        im=outline(c,sz,'STZHONGS.TTF')
        over(out,im,cols*.5-im.shape[1]/2,(i+.5)*cols-im.shape[0]/2)
    ink=blur(out,.67)
    bevel=cv.subtract(ink,cv.warpAffine(ink,np.float32([[1,0,0],[0,1,2.6]]),(cols,len(out))))
    res=screen(mul(ink,u8(203+11*noise(cols,len(out),12,4,.74,86))),bevel)
    return res
def print_column(img,word,x,y,H,op,slant=0):
    if op<=0 or H<=8:return
    h,w=img.shape; hh=round(H);ww=round(H/4)
    if x<-ww*.75 or x>w+.75*ww or y<-hh*.6 or y>h+.6*hh:return
    v=setting(word)
    if slant:
        v=cv.warpAffine(v,np.float32([[1,slant,-slant*len(v)/2],[0,1,0]]),(v.shape[1],len(v)),flags=cv.INTER_LINEAR)
    ink=resize(v,ww,hh,cv.INTER_AREA if hh<len(v) else cv.INTER_LINEAR)
    over(img,linear(ink,op),x-ww/2,y-hh/2)
def words(b,t,letters=True):
    # Moving from two possible answers to dozens. The two initial options
    # stay in place as the viewer is shown what the question left outside.
    w,h=b.w,b.h
    trim=78.65<=t<84.31
    reveal=sm(t,72.16,76.65)
    close=sm(t,80.31,84.2)
    roll=(reveal-close)
    field=sky(b,t,.356+.521*roll,582)
    x,y=grid(532,266,True)
    fog=9*np.exp(-np.square((y+.077)*3.1))*(.5+.5*np.cos(7*x+.89*t))
    field=plus(field,resize(u8(fog),w,h))
    center=.431+.021*sin((t-65.29)*.69)
    spread=.39-.114*roll-.088*sm(t,67.,70.)+.096*close
    shift=.014*sin(t*.33)
    decay=sm(t,81.97,82.64) if trim else sm(t,79.4,82.58)
    intensity=sm(t,65.25,65.74)
    positions=[-.5,.5,-1.5,1.5]+[offset*sign for offset in (2.5,3.5,4.5,5.5) for sign in (-1,1)]
    if roll>.005:
        for m in range(24):
            ring=1 if m<12 else 2
            level=.21+.21*sin(m*8.76+t*.87)**2
            x1=((m%12)-5.58)*.194+.05*sin(.42*t)
            v=((t-73)*.028+.47*ring+.17*(m%3))%1
            y1=v*1.67-.30
            k=roll*sm(abs(y1-.427),.235,.322)
            print_column(field,ends[12+m],w*(.5+x1/2.),h*y1,h*(.213+.085*roll),level*k)
    if not letters:return field
    for i,p in reversed(list(enumerate(positions))):
        a=abs(p)
        depth=1./(1+.066*a*a*roll)
        x0=spread*p*(1.-.018*max(0,a-2.)*roll)+shift*roll
        y0=center+.024*roll*sin(.84*t+p*1.78)+.032*a*roll
        H=.624-.25*roll+.028*sin(2*a+t*.54)
        if i<2:op=1.
        elif i<4:
            q=69.12 if i==2 else 70.48
            op=sm(t,q,q+.94)*(1.-decay)
            y0-=.13*(1-sm(t,q,q+.94))
        else:
            q=72.71+(a-2.5)*.45
            op=sm(t,q,q+1.46)*(1.-(sm(t,81.41,82.52) if trim else sm(t,78.65+a*.095,81.43+a*.055)))
            op*=.86-.043*a
        if i<2:
            H+=.091*close
            y0-=.021*close
        op*=intensity*min(1.,1.19*depth)
        print_column(field,ends[i],(.5+.5*x0)*w,h*y0,h*H*depth,op,.016*sin(t*.39+.64*p)*roll)
    if trim and 79.79<t<83.94:field=close_shutters(b,t,field)
    wide=blur(cv.subtract(field,48),8*b.s)
    field=screen(field,wide,.41)
    if t>84.7:
        dark=sm(t,84.7,87.25)
        a=b.water(t*.32,rough=.01+.14*dark,tilt=.63,scale=.393,yaw=.2,source=field,
            lamp=-.157,sky=.44,broad=.13,refract=.08+2.4*dark,amount=1.)
        field=blend(field,a,sm(t,84.75,86.12))
    return field

# The two pairs of four sorts turn on the page. No character rotates.
@functools.lru_cache(40)
def cuts(word,px):
    a=linear(title_image(word,px),.98)
    col=(a.max(axis=0)>0)
    stops=[0]
    for j in range(1,4):
        m=a.shape[1]*j*.25
        blank=np.flatnonzero(~col)
        stops.append(int(blank[np.argmin(np.abs(blank-m))]))
    stops.append(a.shape[1])
    return a,stops

def row_to_column(b,t):
    w,h=b.w,b.h
    dial=sm(t,64.38,65.33)
    fro=duo(b,t,False) if dial<1 else None
    to=words(b,t,False) if dial>0 else None
    am=fro if dial==0 else (to if dial>=1 else blend(fro,to,dial))
    ink=b.blank()
    for j,word in enumerate(ends[:2]):
        u=sm(t,64.38+j*.115,65.98+j*.115)
        group=.25+.5*j
        x1=(.5+.195*(j-.5))*w
        center=.431+.021*sin((t-65.29)*.69)
        y1=center*h
        H=(.624+.028*sin(1+t*.54))*h
        eh=round(H);ew=round(H/4)
        top=round(y1-eh/2);left=round(x1-ew/2)
        vert=resize(setting(word),ew,eh,cv.INTER_AREA if eh<1004 else cv.INTER_LINEAR)
        full,stops=cuts(word,round(.102*h))
        ox=round(w*group-.5*full.shape[1])
        oy=round(h*.671-full.shape[0]*.5)
        for k in range(4):
            i0,i1=stops[k],stops[k+1]
            j0,j1=round(eh*k/4),round(eh*(k+1)/4)
            r=full[:,i0:i1];c=vert[j0:j1,:]
            v1,v2,v3,v4=cv.boundingRect(r)
            p1,p2,p3,p4=cv.boundingRect(c)
            if not u:
                over(ink,r,ox+i0,oy)
                continue
            if u>=1:
                over(ink,c,left,top+j0)
                continue
            cx0=ox+i0+v1+v3*.5
            cy0=oy+v2+v4*.5
            cx1=left+p1+p3*.5
            cy1=top+j0+p2+p4*.5
            # The centre of each line moves inward while its reading direction
            # swings through a quarter turn. The actual sorts stay upright.
            an=u*math.pi*.5
            advance=1+.088*sin(pi*u)
            dx=cx0-w*group;dy=cy1-y1
            X=mix(w*group,cx1,u)+dx*cos(an)*advance
            Y=mix(cy0,y1,u)+dy*sin(an)*advance
            pw=round(mix(v3,p3,u));ph=round(mix(v4,p4,u))
            shot=blend(resize(r[v2:v2+v4,v1:v1+v3],pw,ph),resize(c[p2:p2+p4,p1:p1+p3],pw,ph),sm(u,.25,.96))
            over(ink,shot,X-pw*.5,Y-ph*.5)
    field=screen(am,ink)
    return screen(field,blur(cv.subtract(field,48),8*b.s),.41*dial)


def close_shutters(b,t,ink):
    # The reflected edge from the first division returns from both sides.
    w,h=b.w,b.h
    phase=sat(t,80.57,82.48)
    width=.128+.387*(1.-phase)**1.92
    op=bump(t,80.43,80.93,82.31,83.17)
    if op<1.e-5:return ink
    x,y=grid(w,224)
    x=x+.011*(y-.457)*sin(pi*phase)
    d=np.abs(x-.5)-width
    win=edge(d,-.0012,.0012)
    bar=1.-.942*op*win
    clipped=mul(ink,resize(u8(bar*255+.49),w,h))
    soft=np.exp(-np.square(121*d))
    specular=np.exp(-np.square(1172*d))
    fall=edge(y,.03,.19)*edge(y,.798,.648)
    glint=.61+.34*np.cos(10.*y+t*.77)
    veil=op*fall*((12*soft+93*specular)*glint)
    return screen(clipped,resize(u8(veil),w,h))

def material(b,t,q):
    # Let the left and right possibilities hang outside the new word.
    glow=bump(t,86.41,88.78,92.09,93.94)
    if glow<=0:return q
    a=b.blank()
    w,h=b.w,b.h
    age=sm(t,86.55,94.08)
    for i in range(2):
        x=.50+(2*i-1)*(.395+.022*age)
        y=.44+.033*sin(.562*t+1.79*i)
        print_column(a,ends[2+i],w*x,h*y,h*(.346-.052*age),(.5+.059*i)*glow)
    return screen(q,screen(a,blur(a,.005*h),.37))

def decision(b,t):
    if t<64.38:return duo(b,t)
    if t<66.1:return row_to_column(b,t)
    if t<86.25:return words(b,t)
    if t<96.:
        enter=sm(t,86.25,88.0)
        morph=sat(t,90.97,93.27)
        fly=sat(t,94.06,96.58)
        f=sat(t,86.,96.)
        shot=galaxy(b,t,morph=morph,fly=fly,open=sat(t,86.18,87.75),ev=2.7+1.1*fly,
            roll=-.41+f*.142,inclination=.903,depth=3.41,zoom=1.08,yaw=.196+.36*f)
        frame=blend(words(b,t),shot,enter) if enter<1 else shot
        return material(b,t,frame) if 86.41<=t<93.94 else frame
    return passage(b,t)
