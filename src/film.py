"""The 24 fps master cut. All boundaries are in absolute seconds."""
from silver import *
from letters import Lettering
from answer import open_question

CHAPTERS=(0,18,33,45,54,65,78,89,102,116,131,144,160,171,184,195,204)
class Film:
    def __init__(self,w=1920,threads=4,clean=False):
        self.b=Bench(w,threads)
        self.titles=None if clean else Lettering(w)
    def scene(self,t):
        if t<54.5:return open_question(self.b,t)
        if t<102.:
            from choices import decision
            return decision(self.b,t)
        from conclusion import closing
        return closing(self.b,t)
    def frame(self,frame):
        b=self.b
        t=frame/FPS
        a=self.scene(t)
        if a is None or a.shape!=(b.h,b.w) or a.dtype!=np.uint8:raise ValueError((frame,t,'bad image'))
        # The picture is printed once. Superimposed writing stays steady.
        a=b.print(a,t,grain=.88,fade=sm(t,0,.43)*sm(t,203.96,201.4))
        if self.titles:self.titles.paint(a,frame)
        return b.mount(a)
    def close(self):self.b.close()

def proof(times,width,thumb,cols,path):
    import time
    c=Film(width)
    arr=np.zeros((((len(times)+cols-1)//cols)*(thumb*9//16+22),cols*thumb),np.uint8)
    start=time.perf_counter()
    for j,t in enumerate(times):
        id=round(t*FPS); img=c.frame(id)
        a=resize(img,thumb,thumb*9//16,cv.INTER_AREA)
        x=(j%cols)*thumb;y=(j//cols)*(thumb*9//16+22)
        arr[y:y+len(a),x:x+thumb]=a
        cv.putText(arr,f'{id/FPS:6.2f}s',(x+8,y+len(a)+16),cv.FONT_HERSHEY_PLAIN,1,190,1,cv.LINE_AA)
    c.close()
    print('Frames:',len(times),'Elapsed:',round(time.perf_counter()-start,3),flush=True)
    cv.imwrite(str(path),arr,[cv.IMWRITE_JPEG_QUALITY,94])
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('times')
    p.add_argument('--width',type=int,default=1280)
    p.add_argument('--thumb',type=int,default=480)
    p.add_argument('--cols',type=int,default=3)
    p.add_argument('--sheet',default='Proof')
    a=p.parse_args()
    proof(list(map(float,a.times.split(','))),a.width,a.thumb,a.cols,TMP/(a.sheet+'.jpg'))
