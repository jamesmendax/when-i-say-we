"""Decode the finished print, compare the superimposed writing and audit sound."""
from core import *
from letters import WORDS,Title
from render import sha,validate
import argparse,json,re

def font_check():
    from fontTools.ttLib import TTFont
    from choices import ends
    text=''.join(x[3] for x in WORDS)
    specs={'msyh.ttc':text,'simsun.ttc':''.join(x[3] for x in WORDS if x[2]!='lower'),
           'STZHONGS.TTF':''.join(c for c in text+''.join(ends)+'我不同意你呢选择未来' if '\u4e00'<=c<='\u9fff')}
    report={}
    for name,words in specs.items():
        f=TTFont(str(FONTS / name),fontNumber=0,lazy=True)
        cmap=f.getBestCmap()
        absent=sorted({c for c in words if ord(c) not in cmap})
        if absent:raise ValueError((name,absent))
        report[name]=len(set(words));f.close()
    return report
def captions(w,h,total):
    samples={}
    for j,row in enumerate(WORDS):
        if row[1]>total:continue
        r=Title(row,w);r.gradient=None
        start,stop,style,msg=row
        for kind,idx in [('entry',start+min(7,max(1,r.steps[-1]//2))),
                         ('hold',round((start+r.steps[-1]+stop-4)/2)),('exit',stop-7)]:
            if idx>=total:continue
            plate=np.full((w//2,w),255 if r.black else 0,np.uint8)
            r.paint(plate,idx)
            if r.black:plate=invert(plate)
            pad=(w*9//16-w//2)//2
            plate=cv.copyMakeBorder(plate,pad,pad,0,0,cv.BORDER_CONSTANT,value=0)
            small=resize(plate,960,540,cv.INTER_AREA)
            yp,xp=np.nonzero(small>40)
            if len(xp)<4:raise ValueError((idx,'empty reference lettering'))
            box=[max(0,min(xp)-5),max(0,min(yp)-5),min(max(xp)+6,960),min(max(yp)+6,540)]
            x,y,r0,b=box
            ref=small[y:b,x:r0]
            samples[idx]=(j,kind,r.black,box,np.copy(ref))
    return samples
def compare_lettering(frame,item):
    j,stage,dark,box,reference=item
    x,y,r,b=box
    src=frame[y:b,x:r]
    img=invert(src) if dark else src
    strong=reference>142
    vague=reference<16
    # Test the edges as well as median ink. This separates white type from a
    # merely bright area of the same size at that position.
    response=cv.matchTemplate(img,reference,cv.TM_CCOEFF_NORMED)[0,0]
    median=np.median(img[strong])
    diff=median-np.median(img[vague])
    return j+1,stage,round(float(response),3),round(float(median),2),round(float(diff),2)
def scan(path,w,total,titles=True,masks=None):
    if masks is None:masks=captions(w,w*9//16,total) if titles else {}
    output=[]
    ff=['ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-i',str(path),'-map','0:v:0','-an',
        '-filter_threads','2','-vf','scale=960:540:flags=area:in_range=tv:out_range=full,format=gray','-f','rawvideo','pipe:1']
    n=0;prev=None
    tiny=[];frozen=[];cuts=[];darkest=[];flashing=[];lastmeans=[]
    with subprocess.Popen(ff,stdout=subprocess.PIPE) as proc:
        while True:
            raw=proc.stdout.read(960*540)
            if not raw:break
            img=np.frombuffer(raw,np.uint8).reshape((540,960))
            if n in masks:output.append((n,)+compare_lettering(img,masks[n]))
            z=resize(img[30:510],192,96,cv.INTER_AREA)
            mean=cv.mean(z)[0]
            peak=int(z.max())
            if peak<=11:darkest.append(n)
            if prev is not None:
                energy=cv.mean(cv.absdiff(z,prev))[0]
                if energy<=.012:frozen.append(n)
                if energy>21:cuts.append([n,round(energy,1)])
            lastmeans.append(mean)
            if len(lastmeans)>=3 and abs(mean-lastmeans[-2])>31 and abs(mean-lastmeans[-3])<7:
                flashing.append(n-1)
            prev=z
            tiny.append(resize(z,96,48,cv.INTER_AREA))
            n+=1
        if proc.wait()!=0 or n!=total:raise RuntimeError((path,n,total))
    if len(output)!=len(masks):raise ValueError('Missing checks')
    return {'frames':n,'lettering':output,'blank_frames':darkest,'static_pairs':frozen,
            'single_frame_contrast_spikes':flashing,'cuts':cuts},np.array(tiny)
def read_sound(p):
    cmd=['ffmpeg','-v','error','-xerror','-nostdin','-i',str(p),'-map','0:a','-vn','-ac','1','-ar','12000','-f','f32le','pipe:1']
    a=subprocess.check_output(cmd)
    return np.frombuffer(a,dtype='<f4')
def sound(p,seconds):
    a=read_sound(p)
    ref=TMP/'Accord.wav'
    timed=seconds*12000
    assert timed-1<=len(a)<=timed+512,(len(a),timed)
    trackhash=subprocess.check_output(['ffmpeg','-hide_banner','-v','error','-nostdin','-i',str(p),
        '-map','0:a','-c','copy','-f','hash','-hash','sha256','pipe:1']).decode().strip()
    report={'aac':trackhash}
    if ref.exists():
        b=read_sound(ref)[:timed]
        corr=float(np.dot(a[:timed],b)/np.sqrt(np.dot(a[:timed],a[:timed])*np.dot(b,b)))
        report['correlation_with_printmaster']=round(corr,6)
        if corr<.975:raise RuntimeError(('Audio does not match print master',corr))
    cmd=['ffmpeg','-nostdin','-hide_banner','-i',str(p),'-vn','-af','ebur128=peak=true:framelog=verbose','-f','null','-']
    loudness=subprocess.run(cmd,stderr=subprocess.PIPE,check=True).stderr.decode(errors='replace').split('Summary:')[-1]
    for key,label in [('I','LUFS'),('LRA','range_LU'),('Peak','true_peak_dBTP')]:
        match=re.search(r'\b'+key+r':\s*([-0-9.]+)',loudness)
        report[label]=float(match[1]) if match else None
    return report
def words_summary(rows):
    if not rows:return {}
    weak=[r for r in rows if r[3]<.55 or r[4]<145 or r[5]<80]
    return dict(tested=len(rows),lines=len(set(r[1] for r in rows)),weak=weak,
                minimum_correlation=min(r[3] for r in rows),minimum_contrast=min(r[5] for r in rows))

def audit(file,seconds=DURATION,clean=False):
    from render import probe
    w=probe(file)['streams'][0]['width']
    print('Checking',file.name,w,flush=True)
    total=round(seconds*FPS)
    ff=validate(file,w,total,True)
    report=dict(file=file.name,sha256=sha(file),media=ff,fonts=font_check())
    result,strip=scan(file,w,total,not clean)
    report.update(result)
    report['sound']=sound(file,seconds)
    report['summary']=words_summary(result['lettering'])
    target=TMP/(file.stem+'-Check.json')
    target.write_text(json.dumps(report,indent=1),encoding='utf8')
    np.save(TMP/(file.stem+'-Frames.npy'),strip)
    print('Frames',total,'Black',result['blank_frames'][:40],'Longest inspection list',len(result['static_pairs']),
          'Single-frame spikes',result['single_frame_contrast_spikes'][:30],flush=True)
    print('Caption verification',json.dumps(report['summary'])[:900],flush=True)
    print('Sound',report['sound'],flush=True)
    if not clean and not report['summary']['tested']:raise RuntimeError('no caption tests')
    if report['summary'].get('weak'):print('Inspect flagged lettering frames in',target,flush=True)
    if any(12<i<total-22 for i in report['blank_frames']):print('Check intentionally dark passages in',target,flush=True)
    return report
if __name__=='__main__':
    q=argparse.ArgumentParser()
    q.add_argument('path',type=Path)
    q.add_argument('--duration',default=DURATION,type=int)
    q.add_argument('--clean',action='store_true')
    args=q.parse_args()
    audit(args.path,args.duration,args.clean)
