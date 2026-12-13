"""Film delivery. Only verified renders are promoted to screening."""
from core import *
from render import validate,sha,probe,ensure_color
from letters import srt,WORDS
import argparse,json
def encode_hd(movie,small,threads):
    validate(movie,3840,FRAMES,True)
    pending=TMP/'Playback.part.mp4'
    args=['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-y','-threads',str(min(threads,4)),
          '-i',str(movie),'-map','0:v:0','-map','0:a:0','-map_metadata','0','-filter_threads','2',
          '-vf','scale=1920:1080:flags=lanczos+accurate_rnd:in_range=tv:out_range=tv,format=yuv420p',
          '-c:v','libx264','-preset','fast','-crf','17','-threads',str(threads),'-g','96',
          '-x264-params','aq-mode=3:aq-strength=0.82:ref=3:bframes=3','-pix_fmt','yuv420p',
          '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
          '-video_track_timescale','24000','-c:a','copy','-movflags','+faststart',str(pending)]
    subprocess.run(args,check=True)
    validate(pending,1920,FRAMES,True)
    ensure_color(pending)
    pending.replace(small)
    print('Playback',small,sha(small),flush=True)
def compare(a,b,clean=False):
    # One low-resolution image per frame was saved during decode. A one-frame
    # shift, wrong cut or visible replacement is conspicuous in this test.
    d,e=[json.loads((TMP/(p.stem+'-Check.json')).read_text()) for p in (a,b)]
    for info,path in [(d,a),(e,b)]:
        if info['frames']!=FRAMES or sha(path)!=info['sha256']:raise ValueError('Stale assessment for '+str(path))
    if d['sound']['aac']!=e['sound']['aac']:raise ValueError('Different soundtracks')
    m,n=[np.load(TMP/(p.stem+'-Frames.npy'),mmap_mode='r') for p in (a,b)]
    assert len(m)==len(n)==FRAMES
    errors=np.array([cv.mean(cv.absdiff(u,v))[0] for u,v in zip(m,n)])
    print('Mean frame difference:',round(errors.mean(),3),'Max:',round(errors.max(),3),'At:',int(np.argmax(errors)))
    if errors.max()>4:raise ValueError('Investigate differences between deliveries')
    expected=0 if clean else len(WORDS)*3
    if any(test['summary'].get('tested',0)!=expected for test in (d,e)):
        raise ValueError('Caption checks incomplete')
    print('Identical AAC packets. Both prints have all frames.',expected,'caption checkpoints per print.')
def cover(threads):
    from film import Film
    film=Film(3840,threads,True)
    # An actual frame with the superimposed caption disabled.
    a=film.frame(671)
    film.close()
    image=OUT/'WhenISayWe-Cover.jpg'
    if not cv.imwrite(str(image),a,[cv.IMWRITE_JPEG_QUALITY,97]):raise IOError(image)
    if load_gray(image).shape!=(2160,3840):raise ValueError('Cover')
    print(image,flush=True)
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('action',choices=('playback','compare','cover','srt','all'))
    ap.add_argument('--threads',type=int,default=5)
    ap.add_argument('--clean',action='store_true')
    args=ap.parse_args()
    a=OUT/('WhenISayWe-Silver-4K'+('-Clean' if args.clean else '')+'.mp4')
    b=OUT/('WhenISayWe-Silver'+('-Clean' if args.clean else '')+'.mp4')
    if args.action in ('srt','all'):srt(OUT/'Essay.zh-CN.srt')
    if args.action in ('cover','all'):cover(args.threads)
    if args.action in ('playback','all'):encode_hd(a,b,args.threads)
    if args.action=='all':
        from check import audit
        audit(a,clean=args.clean);audit(b,clean=args.clean)
    if args.action in ('compare','all'):compare(a,b,clean=args.clean)
if __name__=='__main__':main()
