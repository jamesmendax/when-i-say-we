"""Typesetting the Chinese essay on the exposed negative."""
from core import *

def load_words():
    lines=[]
    with open(SRC/'Essay.tsv',encoding='utf8') as f:
        for row in csv.reader(f,delimiter='\t'):
            if not row:continue
            start,end,style,words=row
            a,b=round(float(start)*FPS),round(float(end)*FPS)
            if lines:assert lines[-1][1]<=a
            assert a<b and b<=FRAMES
            lines.append((a,b,style,words))
    return lines

WORDS=load_words()
def srt(output):
    def stamp(frame):
        msec=round(1000*frame/FPS)
        return f'{msec//3600000:02d}:{msec//60000%60:02d}:{msec//1000%60:02d},{msec%1000:03d}'
    with open(output,'w',encoding='utf-8-sig') as f:
        for j,(a,b,_,line) in enumerate(WORDS):
            f.write(f'{j+1}\n{stamp(a)} --> {stamp(b)}\n{line}\n\n')

def timing(text,duration,kind):
    spacing=[.57 if c in ' ，。？！、「」' else 1.0 for c in text]
    for j in range(1,len(text)):
        if text[j-1] in '。，？':spacing[j]+=.97
        if ord(text[j])<128:spacing[j]*=.70
    cps=14.0 if kind=='lower' else 8.0
    scale=min(FPS/cps,(duration*.47)/sum(spacing))
    frames=[round((sum(spacing[:j]))*scale) for j in range(len(text))]
    return frames

class Title:
    def __init__(self,row,w):
        self.a,self.b,self.style,self.words=row
        kind=self.style;text=self.words
        self.w=w;self.h=w//2
        s=w/1920.; self.s=s
        self.independent=kind!='lower'
        self.black=(kind=='oath' and self.a<50*FPS) or (kind=='quote' and self.a>153*FPS)
        px,track,face,stroke=dict(lower=(53,1.6,'msyh.ttc',0),
            intro=(78,8,'simsun.ttc',.58),oath=(76,5.6,'simsun.ttc',.75),
            reply=(124,15,'STZHONGS.TTF',.4),question=(75,5.5,'simsun.ttc',.75),quote=(74,4.5,'simsun.ttc',.74),
            verdict=(84,5.4,'simsun.ttc',.75),close=(82,6.0,'simsun.ttc',.75))[kind]
        # 2x supersampling protects fine Song serifs in the intertitles.
        ss=2
        self.px=px*s
        typeface=font(face,px*s*ss)
        space=[typeface.getlength(c)/ss+track*s for c in text]
        size=sum(space)-track*s
        if size>w*.89:raise ValueError((size,w,text))
        self.start=round((w-size)/2)
        self.y=round(self.h*(.884 if kind=='lower' else (.483 if kind!='intro' else .457)))
        self.y0=self.y-round(px*s*1.14)
        cw=round(size+px*s*2.)
        ch=round(px*s*2.23)
        canvas=Image.new('L',(ss*cw,ss*ch),0)
        draw=ImageDraw.Draw(canvas)
        pos=px*s
        self.cursor=[pos]
        for j,c in enumerate(text):
            draw.text((round(ss*pos),round(px*s*ss*1.49)),c,255,font=typeface,anchor='ls',stroke_width=round(stroke*s*ss))
            pos+=space[j];self.cursor.append(pos)
        self.window=resize(np.asarray(canvas),cw,ch,cv.INTER_AREA)
        self.x0=self.start-round(px*s)
        self.steps=timing(text,self.b-self.a,kind)
        self.drop=blur(self.window,2.35*s)
    def paint(self,img,idx):
        a,b=self.a,self.b;step=idx-a
        if idx<a or idx>=b:return
        opacity=sm(b-idx,0,5) if b-idx<5 else 1.
        count=sum(t<=step for t in self.steps)
        x=self.x0;y=self.y0
        cursor=self.cursor[count]
        needed=round(cursor) if count<len(self.words) else self.window.shape[1]
        ink=self.window[:,:needed]
        drop=self.drop[:,:needed]
        gate=opacity
        light=8 if self.black else 248
        if not self.black:
            over(img,linear(drop,gate*.84),x,y+round(1.7*self.s),0)
        over(img,ink if opacity==1. else linear(ink,opacity),x,y,light)
        dt=step-self.steps[-1]
        if self.style not in ['close'] and dt<10 and step>=1:
            u=round(x+cursor+.065*self.px);v=round(self.y+.415*self.px)
            x1=u+round(self.px*.45)
            y1=v+max(1,round(.075*self.px))
            r=img[v:y1,u:x1]
            r[:]=cv.addWeighted(r,1-sm(dt,10,5),r,0.,light*sm(dt,10,5))

class Lettering:
    def __init__(self,w):
        self.w=w;self.h=w//2
        self.rows=[Title(r,w) for r in WORDS]
        self.map={i:r for r in self.rows for i in range(r.a,r.b)}
        # Precompute a continuous exposure curve at the lower edge. Brief
        # spaces between lines don't make it pulse between light and dark.
        arr=np.zeros(FRAMES,np.float32)
        for r in self.rows:
            if r.style=='lower':
                arr[r.a:r.b]=1
                for k in range(1,14):
                    for j in (r.a-k,r.b+k-1):
                        if 0<=j<FRAMES:arr[j]=max(arr[j],sm(k,14,0))
        self.arr=arr
        x,y=grid(512,135)
        z=y-.115*(x-.5)**2+.008*np.sin(5*x)
        gradient=1-.826*edge(z,.0,.897)**1.48
        self.gradient=resize(u8(255*gradient),w,round(self.h*.433))
        # Select a short list of exposure masks with smoothly changing depth.
        self.masks={}
    def paint(self,img,idx):
        op=self.arr[idx]
        if op>0:
            key=round(op*20)
            if key not in self.masks:self.masks[key]=linear(self.gradient,key/20,255*(1-key/20))
            cut=img[-len(self.gradient):]
            cut[:]=mul(cut,self.masks[key])
        row=self.map.get(idx)
        if row:row.paint(img,idx)
